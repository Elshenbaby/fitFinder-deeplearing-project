"""Import the unique job descriptions of "cnamuangtoun/resume-job-description-fit" (train + test) as Jobs.

Like app.py: job_description_text cleaned with clean_text, then de-duplicated. The first line becomes the title.
Jobs already in the database (same cleaned text) are skipped.
"""
import pandas as pd
from django.core.management.base import BaseCommand

from matching.models import Job
from matching.services import text_key, title_from
from matching.text import clean_text, extract_skills

from ._common import embed_in_batches

DATASET = "cnamuangtoun/resume-job-description-fit"


class Command(BaseCommand):
    help = "Load the unique job descriptions (train + test) from Hugging Face, embed and save as Jobs."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=None, help="Import only the first N unique jobs.")
        parser.add_argument("--batch-size", type=int, default=64, help="Jobs per embedding batch (default 64).")

    def handle(self, *args, limit=None, batch_size=64, **opts):
        from datasets import load_dataset

        self.stdout.write(f"Loading {DATASET} (train + test) from Hugging Face ...")
        fit = load_dataset(DATASET)
        raw = pd.concat([fit["train"].to_pandas(), fit["test"].to_pandas()])
        jobs = pd.Series(raw.job_description_text.map(clean_text).unique())
        jobs = jobs[jobs.str.len() > 0]
        self.stdout.write(f"{len(raw):,} CV-job pairs -> {len(jobs):,} unique job descriptions")
        if limit:
            jobs = jobs.head(limit)

        existing = set(Job.objects.filter(source_key__isnull=False).values_list("source_key", flat=True))
        objs = []
        for text in jobs:
            key = text_key(text)
            if key in existing:
                continue
            existing.add(key)
            objs.append(Job(title=title_from(text), company="", description=text,
                            skills=sorted(extract_skills(text)), source="hf-fit", source_key=key))
        if len(objs) < len(jobs):
            self.stdout.write(f"Skipping {len(jobs) - len(objs):,} jobs already in the database")
        if not objs:
            self.stdout.write(self.style.SUCCESS("Nothing to import."))
            return

        engine, secs = embed_in_batches(objs, "description", batch_size, "Embedding jobs",
                                        lambda batch: Job.objects.bulk_create(batch))
        self.stdout.write(self.style.SUCCESS(
            f"Imported {len(objs):,} jobs with the {engine.label} on {engine.device} in {secs:.0f}s "
            f"({Job.objects.count():,} jobs in total)."))
