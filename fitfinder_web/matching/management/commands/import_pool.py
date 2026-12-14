"""Import the Kaggle resume pool (Hugging Face "Divyaamith/Kaggle-Resume") as Candidates.

Same preparation as app.py / the notebook: Category stripped, Resume_str cleaned with clean_text, CVs of 200
characters or fewer dropped. CVs already in the database (same cleaned text) are skipped, so the command can be
re-run safely, e.g. first with --limit 200 and later without a limit.
"""
import pandas as pd
from django.core.management.base import BaseCommand

from matching.models import Candidate
from matching.services import text_key
from matching.text import clean_text, extract_skills

from ._common import embed_in_batches

DATASET = "Divyaamith/Kaggle-Resume"


class Command(BaseCommand):
    help = "Load the Kaggle resume pool from Hugging Face, clean, embed in batches and save as Candidates."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=None,
                            help="Import only N CVs (a random sample with seed 42, so all categories appear).")
        parser.add_argument("--batch-size", type=int, default=128, help="CVs per embedding batch (default 128).")

    def handle(self, *args, limit=None, batch_size=128, **opts):
        from datasets import load_dataset

        self.stdout.write(f"Loading {DATASET} from Hugging Face ...")
        raw = load_dataset(DATASET)["train"].to_pandas()
        pool = pd.DataFrame({"category": raw.Category.astype(str).str.strip(),
                             "resume": raw.Resume_str.map(clean_text),
                             "ext_id": raw["ID"].astype(str) if "ID" in raw else raw.index.astype(str)})
        pool = pool[pool.resume.str.len() > 200].reset_index(drop=True)
        pool["key"] = pool.resume.map(text_key)
        pool = pool.drop_duplicates("key")
        self.stdout.write(f"{len(raw):,} rows -> {len(pool):,} usable CVs after cleaning and de-duplication")

        if limit:
            pool = pool.sample(n=min(limit, len(pool)), random_state=42)
        existing = set(Candidate.objects.filter(source_key__isnull=False).values_list("source_key", flat=True))
        todo = pool[~pool.key.isin(existing)]
        if len(todo) < len(pool):
            self.stdout.write(f"Skipping {len(pool) - len(todo):,} CVs already in the database")
        if todo.empty:
            self.stdout.write(self.style.SUCCESS("Nothing to import."))
            return

        objs = [Candidate(name=f"{r.category} CV #{r.ext_id}", category=r.category, cv_text=r.resume,
                          skills=sorted(extract_skills(r.resume)), source="kaggle", source_key=r.key)
                for r in todo.itertuples()]
        engine, secs = embed_in_batches(objs, "cv_text", batch_size, "Embedding CVs",
                                        lambda batch: Candidate.objects.bulk_create(batch))
        self.stdout.write(self.style.SUCCESS(
            f"Imported {len(objs):,} CVs with the {engine.label} on {engine.device} in {secs:.0f}s "
            f"({Candidate.objects.count():,} candidates in total)."))
