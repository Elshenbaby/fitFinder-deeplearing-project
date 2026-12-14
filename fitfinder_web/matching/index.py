"""In-memory search index: one numpy matrix holding every stored embedding of a model (Candidate or Job).

search() = one matrix product (cosine similarity, since rows are normalised) + argsort. Nothing is re-embedded:
the query vector is either already stored (an existing job/CV) or embedded once for a pasted text.

The matrix is built from the database on the first search after the server starts (a fast read; the model itself
is loaded at startup by MatchingConfig.ready under runserver). Saving a Candidate/Job updates the matrix in place via signals
(see signals.py). Changes made by another process, e.g. `manage.py import_pool` while the server is running,
are picked up by a cheap (count, last update) check before every search, which triggers a rebuild.
"""
import threading

import numpy as np
from django.db.models import Count, Max


class EmbeddingIndex:
    def __init__(self, model, filters=None):
        self.model = model
        self.filters = dict(filters or {})       # e.g. {"is_active": True}: only open jobs are searchable
        self._lock = threading.RLock()
        # (ids, matrix, categories) is always replaced as one tuple, so a search never sees a half-updated index.
        self._state = (np.zeros(0, dtype=np.int64), np.zeros((0, 0), dtype=np.float32), np.zeros(0, dtype=object))
        self._signature = None
        self._built = False

    # ------------------------------------------------------------------ building
    def _queryset(self):
        return self.model.objects.exclude(embedding=None).filter(**self.filters)

    def _db_signature(self):
        # Last update over ALL rows (so closing a job is noticed), count over the searchable rows.
        last = self.model.objects.aggregate(last=Max("updated_at"))["last"]
        return self._queryset().count(), last

    def _matches_filters(self, obj):
        return all(getattr(obj, k) == v for k, v in self.filters.items())

    def rebuild(self):
        with self._lock:
            signature = self._db_signature()
            ids, vecs, cats = [], [], []
            fields = ["id", "embedding"] + (["category"] if self._has_category else [])
            for row in self._queryset().values_list(*fields).iterator(chunk_size=1000):
                vecs.append(np.frombuffer(bytes(row[1]), dtype=np.float32))
                ids.append(row[0])
                cats.append(row[2] if self._has_category else "")
            dims = {v.shape[0] for v in vecs}
            if len(dims) > 1:
                raise ValueError(f"{self.model.__name__} embeddings have different sizes {sorted(dims)}: "
                                 "run `python manage.py rebuild_embeddings`.")
            matrix = np.vstack(vecs).astype(np.float32) if vecs else np.zeros((0, 0), dtype=np.float32)
            self._state = (np.array(ids, dtype=np.int64), matrix, np.array(cats, dtype=object))
            self._signature = signature
            self._built = True

    @property
    def _has_category(self):
        return any(f.name == "category" for f in self.model._meta.get_fields())

    def ensure_fresh(self):
        if not self._built or self._db_signature() != self._signature:
            self.rebuild()

    def upsert(self, obj):
        """Add or replace one row after a save, without rebuilding the whole matrix."""
        with self._lock:
            if not self._built:
                return                      # will be built (including this object) on first search
            vec = obj.vector
            if vec is None or not self._matches_filters(obj):
                self.remove(obj.pk)
                return
            ids, matrix, cats = self._state
            if matrix.shape[0] and vec.shape[0] != matrix.shape[1]:
                self.rebuild()              # model was swapped; rebuild raises a clear error if sizes are mixed
                return
            cat = getattr(obj, "category", "")
            pos = np.flatnonzero(ids == obj.pk)
            if pos.size:
                matrix, cats = matrix.copy(), cats.copy()
                matrix[pos[0]], cats[pos[0]] = vec, cat
            else:
                ids = np.append(ids, obj.pk)
                matrix = vec[None, :].copy() if matrix.size == 0 else np.vstack([matrix, vec])
                cats = np.append(cats, np.array([cat], dtype=object))
            self._state = (ids, matrix, cats)
            self._signature = self._db_signature()

    def remove(self, pk):
        with self._lock:
            if not self._built:
                return
            ids, matrix, cats = self._state
            keep = ids != pk
            self._state = (ids[keep], matrix[keep], cats[keep])
            self._signature = self._db_signature()

    def reset(self):
        with self._lock:
            self._built = False
            self._signature = None

    # ------------------------------------------------------------------ searching
    def __len__(self):
        return int(self._state[0].shape[0])

    @property
    def dim(self):
        return int(self._state[1].shape[1])

    def search(self, query_vec, k=10, category=None, exclude_id=None):
        """Return [(id, score), ...] for the top-k rows, sorted by cosine similarity, highest first."""
        self.ensure_fresh()
        ids, matrix, cats = self._state                          # snapshot, consistent under concurrent upserts
        if ids.size == 0:
            return []
        q = np.asarray(query_vec, dtype=np.float32)
        if q.shape[0] != matrix.shape[1]:
            raise ValueError(f"Query has {q.shape[0]} dims but the index has {matrix.shape[1]}: the stored "
                             "embeddings come from another model. Run `python manage.py rebuild_embeddings`.")
        scores = matrix @ q                                      # one matrix product
        mask = np.ones(ids.shape[0], dtype=bool)
        if category:
            mask &= cats == category
        if exclude_id is not None:
            mask &= ids != exclude_id
        scores = np.where(mask, scores, -np.inf)
        order = np.argsort(-scores, kind="stable")[: max(int(k), 0)]
        return [(int(ids[i]), float(scores[i])) for i in order if np.isfinite(scores[i])]

    def all_scores(self, query_vec):
        """{id: cosine score} for every searchable row (one matrix product)."""
        self.ensure_fresh()
        ids, matrix, _ = self._state
        if ids.size == 0:
            return {}
        scores = matrix @ np.asarray(query_vec, dtype=np.float32)
        return dict(zip(ids.tolist(), scores.astype(float).tolist()))

    def snapshot(self):
        """(ids, matrix, categories) as currently indexed (read-only use)."""
        self.ensure_fresh()
        return self._state


_indexes = {}
_indexes_lock = threading.Lock()


def get_index(model, filters=None):
    with _indexes_lock:
        if model not in _indexes:
            _indexes[model] = EmbeddingIndex(model, filters)
        return _indexes[model]


def candidate_index():
    from .models import Candidate
    return get_index(Candidate)


def job_index():
    from .models import Job
    return get_index(Job, {"is_active": True})


def reset_all():
    for idx in list(_indexes.values()):
        idx.reset()
