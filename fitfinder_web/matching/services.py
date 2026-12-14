"""Matching services used by views and management commands.

Every text goes through clean_text before it is embedded or its skills are extracted. Stored objects keep their
embedding, so ranking an existing job or CV embeds nothing; only a pasted query is embedded (once).
All scores are cosine similarities of normalised embeddings (a dot product), reported as is.
"""
import hashlib
import threading
from collections import Counter
from dataclasses import dataclass, field

import numpy as np

from .engine import get_engine
from .index import candidate_index, job_index
from .models import Candidate, Job, to_bytes
from .text import clean_text, extract_skills

MIN_QUERY_CHARS = 30      # same threshold as app.py ("Paste a longer job description.")


def text_key(cleaned):
    return hashlib.md5(cleaned.encode()).hexdigest()


def prepare(obj, text_field):
    """Clean the object's text, extract its skills and embed it with the loaded model (does not save)."""
    cleaned = clean_text(getattr(obj, text_field) or "")
    setattr(obj, text_field, cleaned)
    engine = get_engine()
    obj.skills = sorted(extract_skills(cleaned))
    obj.embedding = to_bytes(engine.embed_one(cleaned))
    obj.embedding_model = engine.model_id
    return obj


def create_candidate(**fields):
    cand = prepare(Candidate(**fields), "cv_text")
    cand.save()       # post_save signal adds it to the in-memory index
    return cand


def create_job(**fields):
    job = prepare(Job(**fields), "description")
    job.save()
    return job


def title_from(description, limit=120):
    """Use the first non-empty line of a job description as its title (as the import does)."""
    for line in description.splitlines():
        line = line.strip(" -•*:\t")
        if line:
            return line if len(line) <= limit else line[: limit - 3].rsplit(" ", 1)[0] + "..."
    return "Untitled job"


# ---------------------------------------------------------------------------- ranking
@dataclass
class CandidateMatch:
    rank: int
    score: float
    candidate: Candidate
    matched: list = field(default_factory=list)
    missing: list = field(default_factory=list)


@dataclass
class JobMatch:
    rank: int
    score: float
    job: Job
    have: list = field(default_factory=list)
    to_add: list = field(default_factory=list)


def cosine(a, b):
    if a is None or b is None or a.shape != b.shape:
        return None
    return float(np.dot(a, b))


def skill_split(job_skills, cv_skills):
    need, have = set(job_skills or []), set(cv_skills or [])
    return sorted(need & have), sorted(need - have)


def rank_candidates(job_vec, job_skills, k=10, category=None):
    """Top-k CVs for a job vector. Matched/missing skills = job skills found / not found in each CV."""
    hits = candidate_index().search(job_vec, k=k, category=category or None)
    objs = Candidate.objects.in_bulk([i for i, _ in hits])
    out = []
    for r, (pk, s) in enumerate(hits, 1):
        c = objs.get(pk)
        if c is not None:
            out.append(CandidateMatch(r, s, c, *skill_split(job_skills, c.skills)))
    return out


def rank_jobs(cv_vec, cv_skills, k=10, category=None):
    """Top-k open jobs for a CV vector. 'Skills to add' = skills the job asks for that the CV does not mention."""
    hits = job_index().search(cv_vec, k=k, category=category or None)
    objs = Job.objects.in_bulk([i for i, _ in hits])
    out = []
    for r, (pk, s) in enumerate(hits, 1):
        j = objs.get(pk)
        if j is not None:
            have, to_add = skill_split(j.skills, cv_skills)
            out.append(JobMatch(r, s, j, have, to_add))
    return out


def quick_match(text, mode="candidates", k=10, category=None):
    """Embed a pasted text once and rank without saving anything. Returns (results, cleaned_text, skills)."""
    cleaned = clean_text(text or "")
    if len(cleaned) < MIN_QUERY_CHARS:
        return None, cleaned, []
    vec = get_engine().embed_one(cleaned)
    skills = sorted(extract_skills(cleaned))
    if mode == "jobs":
        return rank_jobs(vec, skills, k=k, category=category), cleaned, skills
    return rank_candidates(vec, skills, k=k, category=category), cleaned, skills


def fit(job, cand):
    """Score + skills for one job/CV pair (no embedding: both vectors are stored)."""
    matched, missing = skill_split(job.skills, cand.skills)
    return {"score": cosine(job.vector, cand.vector), "matched": matched, "missing": missing}


def rank_applications(job, applications):
    """Attach the live fit score to each application of a job and sort best first."""
    jv = job.vector
    rows = []
    for app in applications:
        app.fit_score = cosine(jv, app.candidate.vector)
        app.matched, app.missing = skill_split(job.skills, app.candidate.skills)
        rows.append(app)
    return sorted(rows, key=lambda a: -(a.fit_score if a.fit_score is not None else -9))


def skill_gaps(cand, top_n=20, limit=8):
    """Skills most often asked for by the candidate's top-N jobs that the CV does not mention.

    Returns [(skill, n_jobs_asking), ...] and the number of jobs looked at.
    """
    matches = rank_jobs(cand.vector, cand.skills, k=top_n)
    counts = Counter(s for m in matches for s in m.to_add)
    return counts.most_common(limit), len(matches)


def weakest_supply(limit=6):
    """Open jobs whose best-matching CV scores lowest: where the talent pool is thinnest. One matrix product."""
    j_ids, J, _ = job_index().snapshot()
    c_ids, C, _ = candidate_index().snapshot()
    if not len(j_ids) or not len(c_ids) or J.shape[1] != C.shape[1]:
        return [], np.zeros(0)
    best = (J @ C.T).max(axis=1)
    order = np.argsort(best)[:limit]
    jobs = Job.objects.in_bulk([int(j_ids[i]) for i in order])
    return [(jobs[int(j_ids[i])], float(best[i])) for i in order if int(j_ids[i]) in jobs], best


# ---------------------------------------------------------------------------- landing-page visuals
_map_cache = {}
_map_lock = threading.Lock()


def embedding_map(max_points=900, seed=42):
    """A 2-D PCA projection of (a sample of) the stored CV embeddings, for the landing-page map.

    Real data: each dot is one CV; nearby dots have similar embeddings along the two main directions of variance.
    """
    ids, C, cats = candidate_index().snapshot()
    key = (len(ids), candidate_index()._signature)
    with _map_lock:
        if _map_cache.get("key") == key:
            return _map_cache["data"]
        if len(ids) < 3:
            data = {"points": [], "categories": [], "explained": 0.0}
        else:
            rng = np.random.default_rng(seed)
            take = rng.choice(len(ids), size=min(max_points, len(ids)), replace=False)
            X = C[take] - C[take].mean(axis=0)
            U, S, _ = np.linalg.svd(X, full_matrices=False)
            P = U[:, :2] * S[:2]
            P = P / (np.percentile(np.abs(P), 98, axis=0) + 1e-9)
            P = np.clip(P, -1.15, 1.15)
            explained = float((S[:2] ** 2).sum() / (S ** 2).sum())
            cat_list = sorted({c for c in cats[take] if c})
            pts = [[round(float(x), 4), round(float(y), 4), cat_list.index(c) if c in cat_list else -1]
                   for (x, y), c in zip(P, cats[take])]
            data = {"points": pts, "categories": cat_list, "explained": round(explained, 3)}
        _map_cache.update(key=key, data=data)
        return data


_demo_cache = {}

KEYWORD_DEMO = {
    "job": "Backend Python developer to build and maintain web APIs.",
    "cv": "Built REST services in Django and Flask for an online shop; deployed them with Docker.",
}
STOPWORDS = set("a an and the to of in for on with by at from is are was were be it its this that them as or".split())


def keyword_vs_meaning():
    """Live example for the landing page: shared keywords vs the model's cosine similarity for two short texts."""
    engine = get_engine()
    if _demo_cache.get("model") != engine.model_id:
        words = lambda t: {w.strip(".,;:").lower() for w in t.split()} - STOPWORDS - {""}
        shared = sorted(words(KEYWORD_DEMO["job"]) & words(KEYWORD_DEMO["cv"]))
        E = engine.embed([clean_text(KEYWORD_DEMO["job"]), clean_text(KEYWORD_DEMO["cv"])])
        _demo_cache.update(model=engine.model_id, shared=shared, score=float(E[0] @ E[1]), **KEYWORD_DEMO)
    return _demo_cache
