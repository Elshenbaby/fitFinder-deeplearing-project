"""The FitFinder model engine: loads the sentence-transformer ONCE per process and embeds texts.

* Prefers the fine-tuned model in ../fitfinder-minilm (saved by the notebook); otherwise uses the pretrained
  all-MiniLM-L6-v2, exactly like app.py.
* Picks the device automatically: cuda, then mps (Apple Silicon), then cpu.
* embed() is the chunk-and-average logic copied from app.py: each text is split into 180-word chunks (max 8),
  each chunk is embedded with normalize_embeddings=True, the chunk vectors are averaged and re-normalised.
* score() is cosine similarity, which for normalised vectors is just a dot product.
"""
import os
import threading

import numpy as np
from django.conf import settings

from .text import chunk_text, clean_text, extract_skills  # noqa: F401  (re-exported for callers)

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

MAX_SEQ_LENGTH = 256   # the model reads at most 256 tokens at once (same as app.py)


def pick_device(preference="auto"):
    if preference and preference != "auto":
        return preference
    import torch
    if torch.cuda.is_available():
        return "cuda"
    if getattr(torch.backends, "mps", None) is not None and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


class Engine:
    """Wraps a model with an .encode() method (a SentenceTransformer, or a fake one in tests)."""

    def __init__(self, model, model_id, is_finetuned, device):
        self.model = model
        self.model_id = model_id
        self.is_finetuned = is_finetuned
        self.device = device
        self._lock = threading.Lock()   # one encode at a time (runserver is threaded; MPS is not thread-safe)

    @property
    def label(self):
        return "fine-tuned model (M3)" if self.is_finetuned else "pretrained model (M2)"

    @property
    def dim(self):
        # sentence-transformers >= 6 renamed get_sentence_embedding_dimension to get_embedding_dimension
        for name in ("get_embedding_dimension", "get_sentence_embedding_dimension"):
            get = getattr(self.model, name, None)
            if get:
                return get()
        return None

    def embed(self, texts):
        """Embed a list of (already cleaned) texts -> float32 array (n, dim), each row L2-normalised."""
        texts = list(texts)
        if not texts:
            return np.zeros((0, self.dim or 0), dtype=np.float32)
        # ---- copied from app.py embed() ----
        flat, owner = [], []
        for i, t in enumerate(texts):
            cs = chunk_text(t); flat += cs; owner += [i] * len(cs)
        with self._lock:
            F = self.model.encode(flat, batch_size=64, normalize_embeddings=True, show_progress_bar=False)
        E = np.zeros((len(texts), F.shape[1]), dtype=np.float32); np.add.at(E, owner, F)
        return E / np.linalg.norm(E, axis=1, keepdims=True).clip(min=1e-9)

    def embed_one(self, text):
        return self.embed([text])[0]


def score(query_vec, matrix):
    """Cosine similarity between one normalised query vector and each row of a normalised matrix."""
    return np.asarray(matrix, dtype=np.float32) @ np.asarray(query_vec, dtype=np.float32)


def load_engine():
    from sentence_transformers import SentenceTransformer

    device = pick_device(settings.FITFINDER_DEVICE)
    ft_dir = settings.FITFINDER_FT_DIR
    if ft_dir.exists():
        model_id, is_ft = str(ft_dir), True
    else:
        model_id, is_ft = settings.FITFINDER_BASE_MODEL, False
    try:
        # Use the local Hugging Face cache if the model is there: no network round-trips, works offline.
        model = SentenceTransformer(model_id, device=device, local_files_only=True)
    except Exception:
        model = SentenceTransformer(model_id, device=device)      # first run: download (~90 MB)
    model.max_seq_length = MAX_SEQ_LENGTH
    return Engine(model, expected_model()[0], is_ft, device)


_engine = None
_engine_lock = threading.Lock()


def get_engine():
    """Return the process-wide engine, loading the model on first use."""
    global _engine
    if _engine is None:
        with _engine_lock:
            if _engine is None:
                _engine = load_engine()
    return _engine


def engine_loaded():
    return _engine is not None


def set_engine(engine):
    """Replace the engine (used by tests to plug in a fast fake model). Returns the previous one."""
    global _engine
    previous, _engine = _engine, engine
    return previous


def expected_model():
    """(model_id, is_finetuned) of the model that will be loaded, without loading it.

    The id is stored with every embedding so the dashboard can spot vectors made by another model. For the
    fine-tuned folder it includes the weights file's timestamp, so copying in a newly trained model changes it.
    """
    ft_dir = settings.FITFINDER_FT_DIR
    if ft_dir.exists():
        stamp = ""
        for name in ("model.safetensors", "pytorch_model.bin"):
            if (ft_dir / name).exists():
                stamp = "@" + str(int((ft_dir / name).stat().st_mtime))
                break
        return f"fine-tuned:{ft_dir.name}{stamp}", True
    return settings.FITFINDER_BASE_MODEL, False
