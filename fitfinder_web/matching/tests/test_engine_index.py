import numpy as np
from django.test import SimpleTestCase

from matching.engine import score
from matching.index import candidate_index, job_index
from matching.models import Candidate, from_bytes, to_bytes
from matching.services import create_candidate, create_job, quick_match, rank_candidates, rank_jobs
from matching.text import chunk_text

from .fakes import DIM, FakeEngineTestCase, FakeModel, fake_engine


class EmbedTests(SimpleTestCase):
    def setUp(self):
        self.engine = fake_engine()

    def test_shape_dtype_and_normalisation(self):
        long_text = " ".join(f"word{i}" for i in range(1000))      # 6 chunks
        E = self.engine.embed(["short cv about python", long_text, ""])
        self.assertEqual(E.shape, (3, DIM))
        self.assertEqual(E.dtype, np.float32)
        np.testing.assert_allclose(np.linalg.norm(E[:2], axis=1), 1.0, atol=1e-5)
        self.assertTrue(np.all(np.isfinite(E)))                     # empty text does not divide by zero

    def test_long_text_is_mean_of_chunk_vectors(self):
        text = " ".join(f"w{i}" for i in range(500))               # 180 + 180 + 140 words
        chunks = chunk_text(text)
        self.assertEqual(len(chunks), 3)
        C = FakeModel().encode(chunks, normalize_embeddings=True)
        expected = C.mean(axis=0) / np.linalg.norm(C.mean(axis=0))
        np.testing.assert_allclose(self.engine.embed([text])[0], expected, atol=1e-5)

    def test_all_chunks_encoded_in_one_call(self):
        self.engine.embed(["a b c", " ".join(["x"] * 400)])
        self.assertEqual(len(self.engine.model.calls), 1)
        self.assertEqual(len(self.engine.model.calls[0]), 1 + 3)

    def test_empty_list(self):
        self.assertEqual(self.engine.embed([]).shape, (0, DIM))

    def test_score_is_dot_product(self):
        E = self.engine.embed(["python django", "nurse patient care", "python flask"])
        s = score(E[0], E)
        self.assertAlmostEqual(float(s[0]), 1.0, places=5)
        np.testing.assert_allclose(s, E @ E[0], atol=1e-6)

    def test_bytes_round_trip(self):
        v = self.engine.embed(["round trip"])[0]
        blob = to_bytes(v)
        self.assertEqual(len(blob), DIM * 4)                        # float32
        np.testing.assert_array_equal(from_bytes(blob), v)


CVS = [
    ("Ana", "ACCOUNTANT", "Accountant: reconciliation, general ledger, GAAP, accounts payable, Excel, SAP. "
                          "Month-end close and financial reporting."),
    ("Ben", "INFORMATION-TECHNOLOGY", "Python developer building REST API services with Django and Flask, "
                                      "PostgreSQL, Docker, AWS, Git."),
    ("Cara", "HEALTHCARE", "Registered nurse: patient care, medication, wound care, teamwork and communication."),
]
JOB = ("Staff Accountant", "Accountant needed for reconciliation, general ledger, GAAP, accounts payable, "
                           "month-end close, SAP and Excel.")


class IndexAndSearchTests(FakeEngineTestCase):
    def setUp(self):
        super().setUp()
        self.cands = [create_candidate(name=n, category=c, cv_text=t) for n, c, t in CVS]

    def test_stored_embedding_is_cleaned_normalised_float32(self):
        c = create_candidate(name="D", category="X", cv_text="Python dev, mail d@x.com, call 555-123-4567")
        self.assertNotIn("d@x.com", c.cv_text)
        v = Candidate.objects.get(pk=c.pk).vector
        self.assertEqual(v.shape, (DIM,))
        self.assertAlmostEqual(float(np.linalg.norm(v)), 1.0, places=5)
        self.assertIn("python", c.skills)
        self.assertEqual(c.embedding_model, "fake-model")

    def test_search_sorted_by_score_descending(self):
        job = create_job(title=JOB[0], description=JOB[1])
        hits = candidate_index().search(job.vector, k=3)
        scores = [s for _, s in hits]
        self.assertEqual(len(hits), 3)
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertEqual(hits[0][0], self.cands[0].pk)               # the accountant ranks first
        # the scores are exactly the cosine similarities (dot products of stored vectors)
        for pk, s in hits:
            self.assertAlmostEqual(s, float(Candidate.objects.get(pk=pk).vector @ job.vector), places=5)

    def test_k_and_category_filter(self):
        job = create_job(title=JOB[0], description=JOB[1])
        self.assertEqual(len(candidate_index().search(job.vector, k=1)), 1)
        hits = candidate_index().search(job.vector, k=10, category="HEALTHCARE")
        self.assertEqual([pk for pk, _ in hits], [self.cands[2].pk])

    def test_index_refreshes_when_candidate_added(self):
        idx = candidate_index()
        idx.ensure_fresh()
        self.assertEqual(len(idx), 3)
        new = create_candidate(name="Dan", category="ACCOUNTANT", cv_text=CVS[0][2] + " CPA, payroll, tax.")
        self.assertEqual(len(idx), 4)
        hits = idx.search(new.vector, k=1)
        self.assertEqual(hits[0][0], new.pk)
        self.assertAlmostEqual(hits[0][1], 1.0, places=5)

    def test_index_picks_up_rows_written_elsewhere(self):
        idx = candidate_index()
        idx.ensure_fresh()
        # bulk_create sends no signals (like the import command running in another process)
        Candidate.objects.bulk_create([Candidate(name="Eve", category="X", cv_text="x",
                                                 embedding=to_bytes(np.ones(DIM) / np.sqrt(DIM)))])
        idx.search(np.ones(DIM, dtype=np.float32) / np.sqrt(DIM), k=1)
        self.assertEqual(len(idx), 4)

    def test_index_removes_deleted(self):
        idx = candidate_index()
        idx.ensure_fresh()
        self.cands[1].delete()
        self.assertEqual(len(idx), 2)

    def test_search_does_not_re_embed_the_pool(self):
        job = create_job(title=JOB[0], description=JOB[1])
        calls = len(self.engine.model.calls)
        rank_candidates(job.vector, job.skills, k=3)                  # stored job: no embedding at all
        self.assertEqual(len(self.engine.model.calls), calls)
        quick_match("Python developer with Django and Flask experience", "candidates", k=3)
        self.assertEqual(len(self.engine.model.calls), calls + 1)    # only the pasted query
        self.assertEqual(len(self.engine.model.calls[-1]), 1)

    def test_rank_candidates_skills(self):
        job = create_job(title=JOB[0], description=JOB[1])
        top = rank_candidates(job.vector, job.skills, k=3)
        self.assertEqual([m.rank for m in top], [1, 2, 3])
        self.assertEqual(top[0].candidate.name, "Ana")
        self.assertIn("gaap", top[0].matched)
        self.assertEqual(set(top[0].matched) | set(top[0].missing), set(job.skills))
        self.assertEqual(set(top[0].matched) & set(top[0].missing), set())

    def test_rank_jobs(self):
        create_job(title="Nurse", description="Ward nurse for patient care, medication and wound care.")
        create_job(title="Backend dev", description="Python developer with Django, REST API, Docker and AWS.")
        res = rank_jobs(self.cands[1].vector, self.cands[1].skills, k=5)
        self.assertEqual(res[0].job.title, "Backend dev")
        self.assertEqual([r.score for r in res], sorted([r.score for r in res], reverse=True))
        self.assertEqual(len(job_index()), 2)

    def test_quick_match_rejects_short_text(self):
        results, _, _ = quick_match("too short", "candidates")
        self.assertIsNone(results)
