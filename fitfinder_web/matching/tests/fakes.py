"""A fast, deterministic stand-in for the sentence-transformer, so tests never load torch or download a model."""
import hashlib
import re

import numpy as np
from django.test import TestCase

from matching import engine as engine_mod
from matching import index as index_mod

DIM = 384


class FakeModel:
    """Hashed bag-of-words embeddings: texts that share words get similar vectors (enough to test ranking)."""

    def __init__(self):
        self.calls = []          # list of the sentence lists passed to encode()

    def get_sentence_embedding_dimension(self):
        return DIM

    def encode(self, sentences, batch_size=32, normalize_embeddings=False, show_progress_bar=False):
        self.calls.append(list(sentences))
        out = np.zeros((len(sentences), DIM), dtype=np.float32)
        for i, s in enumerate(sentences):
            for w in re.findall(r"[a-z0-9+#.]+", s.lower()):
                h = int(hashlib.md5(w.encode()).hexdigest(), 16)
                out[i, h % DIM] += 1.0 if (h >> 9) % 2 else -1.0
        if normalize_embeddings:
            out /= np.linalg.norm(out, axis=1, keepdims=True).clip(min=1e-9)
        return out


def fake_engine():
    return engine_mod.Engine(FakeModel(), "fake-model", is_finetuned=False, device="cpu")


class FakeEngineTestCase(TestCase):
    """TestCase that plugs in the fake engine and starts every test with empty in-memory indexes."""

    def setUp(self):
        super().setUp()
        self.engine = fake_engine()
        self._previous = engine_mod.set_engine(self.engine)
        index_mod.reset_all()
        self.addCleanup(self._restore)

    def _restore(self):
        engine_mod.set_engine(self._previous)
        index_mod.reset_all()
