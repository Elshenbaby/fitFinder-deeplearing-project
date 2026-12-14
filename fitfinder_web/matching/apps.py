import os
import sys
import time

from django.apps import AppConfig


class MatchingConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "matching"
    verbose_name = "FitFinder matching"

    def ready(self):
        from . import signals  # noqa: F401  (connect the index-refresh signals)

        # Under `runserver`, load the model once at startup so the first page is fast. This runs in the main
        # thread on purpose: importing torch/transformers from a background thread while Django imports its own
        # modules can deadlock on Python's import lock. (RUN_MAIN is set in the autoreloader's child process,
        # which is the one that serves requests.) The in-memory index is built from the DB on the first search.
        serving = "runserver" in sys.argv and (os.environ.get("RUN_MAIN") == "true" or "--noreload" in sys.argv)
        if serving:
            _load_model_at_startup()


def _load_model_at_startup():
    from .engine import get_engine
    t0 = time.time()
    try:
        engine = get_engine()
    except Exception as exc:       # e.g. first run without internet; the dashboard shows the error
        print(f"[FitFinder] model could not be loaded yet: {exc}", flush=True)
        return
    print(f"[FitFinder] {engine.label} loaded on {engine.device} in {time.time() - t0:.1f}s "
          f"({engine.model_id})", flush=True)
