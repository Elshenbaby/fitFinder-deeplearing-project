import ast
from pathlib import Path
from unittest import SkipTest

from django.conf import settings
from django.test import SimpleTestCase

from matching import text
from matching.text import SKILLS, chunk_text, clean_text, extract_skills


class CleanTextTests(SimpleTestCase):
    def test_removes_personal_data(self):
        out = clean_text("Mail jane.doe+cv@mail.example.com, call +1 (555) 123-4567 or see https://x.io/me "
                         "and www.site.com")
        self.assertNotIn("jane", out)
        self.assertNotIn("555", out)
        self.assertNotIn("x.io", out)
        self.assertNotIn("site.com", out)
        for tag in ("[EMAIL]", "[PHONE]", "[URL]"):
            self.assertIn(tag, out)

    def test_splits_glued_words_but_keeps_protected_ones(self):
        out = clean_text("SummaryWith 5 years in JavaScript.Managed ReconciliationsFinancial reports")
        self.assertIn("Summary With", out)
        self.assertIn("JavaScript", out)           # protected word is not split into "Java Script"
        self.assertIn("Reconciliations Financial", out)
        self.assertIn("JavaScript. Managed", out)  # glued after punctuation

    def test_strips_html_and_whitespace(self):
        self.assertEqual(clean_text("  <b>Hello</b> &amp;   world \n\n  next  "), "Hello & world\nnext")

    def test_accepts_non_strings(self):
        self.assertEqual(clean_text(None), "None")    # same behaviour as app.py (str(t))


class ExtractSkillsTests(SimpleTestCase):
    def test_finds_skills_case_insensitively(self):
        found = extract_skills("Built REST API services in PYTHON with Django, PostgreSQL and Docker on AWS.")
        self.assertTrue({"rest api", "python", "django", "postgresql", "docker", "aws"} <= found)

    def test_special_characters_and_boundaries(self):
        found = extract_skills("C++ and C# developer, Node.js, CI/CD pipelines, Power BI dashboards")
        self.assertTrue({"c++", "c#", "node.js", "ci/cd", "power bi"} <= found)
        self.assertNotIn("java", extract_skills("JavaScript only"))   # no match inside a longer word
        self.assertNotIn("sql", extract_skills("MySQL"))

    def test_only_listed_skills(self):
        self.assertEqual(extract_skills("juggling and unicycling"), set())
        self.assertTrue(extract_skills("python") <= set(SKILLS))


class ChunkTextTests(SimpleTestCase):
    def test_chunk_sizes(self):
        self.assertEqual(chunk_text(""), [""])
        self.assertEqual(chunk_text("one two"), ["one two"])
        chunks = chunk_text(" ".join(f"w{i}" for i in range(400)))
        self.assertEqual([len(c.split()) for c in chunks], [180, 180, 40])

    def test_at_most_eight_chunks(self):
        chunks = chunk_text(" ".join(["w"] * 5000))
        self.assertEqual(len(chunks), 8)
        self.assertTrue(all(len(c.split()) == 180 for c in chunks))


class SameAsAppPyTests(SimpleTestCase):
    """The shared module must stay a verbatim copy of the definitions in ../app.py."""

    NAMES = ["CHUNK_WORDS", "PROTECTED", "_prot", "EMAIL", "URL", "PHONE", "GLUE", "GLUE_PUNCT", "clean_text",
             "SKILLS", "_SK", "extract_skills", "chunk_text"]

    @staticmethod
    def _defs(path):
        src = path.read_text(encoding="utf-8")
        out = {}
        for node in ast.parse(src).body:
            if isinstance(node, ast.FunctionDef):
                out[node.name] = ast.get_source_segment(src, node)
            elif isinstance(node, ast.Assign):
                for t in node.targets:
                    for name in ([t] if isinstance(t, ast.Name) else getattr(t, "elts", [])):
                        if isinstance(name, ast.Name):
                            out[name.id] = ast.get_source_segment(src, node)
        return out

    def test_definitions_match_app_py(self):
        app = settings.PROJECT_ROOT / "app.py"
        if not app.exists():
            raise SkipTest("../app.py not found")
        theirs, ours = self._defs(app), self._defs(Path(text.__file__))
        for name in self.NAMES:
            with self.subTest(name=name):
                self.assertEqual(ours.get(name), theirs.get(name))
