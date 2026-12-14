"""Re-embed every CV and job with the model that is loaded now (e.g. after copying in ../fitfinder-minilm).

Texts are already cleaned in the database; skills are recomputed too, in case the skills list changed.
"""
from django.core.management.base import BaseCommand

from matching.models import Candidate, Job
from matching.text import extract_skills

from ._common import embed_in_batches


class Command(BaseCommand):
    help = "Re-embed all candidates and jobs with the currently selected model."

    def add_arguments(self, parser):
        parser.add_argument("--only", choices=["candidates", "jobs"], default=None,
                            help="Re-embed only candidates or only jobs.")
        parser.add_argument("--stale", action="store_true",
                            help="Only re-embed items whose embedding came from a different model.")
        parser.add_argument("--batch-size", type=int, default=128)

    def handle(self, *args, only=None, stale=False, batch_size=128, **opts):
        from matching.engine import get_engine

        engine = get_engine()
        self.stdout.write(f"Model: {engine.model_id} ({engine.label}) on {engine.device}")
        targets = [(Candidate, "cv_text"), (Job, "description")]
        if only:
            targets = [t for t in targets if t[0].__name__.lower() + "s" == only]

        for model, text_field in targets:
            qs = model.objects.all()
            if stale:
                qs = qs.exclude(embedding_model=engine.model_id)
            objs = list(qs.only("id", text_field))
            if not objs:
                self.stdout.write(f"{model.__name__}: nothing to re-embed")
                continue
            for o in objs:
                o.skills = sorted(extract_skills(getattr(o, text_field)))

            def save(batch, model=model):
                model.objects.bulk_update(batch, ["embedding", "embedding_model", "skills"])
                # bulk_update skips auto_now; touch updated_at so running servers notice and rebuild their index
                model.objects.filter(pk__in=[o.pk for o in batch]).update(updated_at=_now())

            _, secs = embed_in_batches(objs, text_field, batch_size, f"Re-embedding {model.__name__}s", save)
            self.stdout.write(self.style.SUCCESS(f"{model.__name__}: re-embedded {len(objs):,} in {secs:.0f}s"))


def _now():
    from django.utils import timezone
    return timezone.now()
