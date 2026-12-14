"""Create the demo accounts, ~140 fictional jobs and a realistic set of applications.

    python manage.py seed_demo            # adds what is missing (safe to re-run)
    python manage.py seed_demo --reset    # removes demo rows first, then seeds again

Only rows created here are touched by --reset: users with Profile.is_demo, jobs/CVs with source="demo".
Imported Kaggle CVs and hf-fit jobs are never deleted.
"""
import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from matching.index import candidate_index, reset_all
from matching.management.commands._common import embed_in_batches
from matching.models import Application, Candidate, Job
from matching.services import create_candidate, text_key
from matching.text import clean_text, extract_skills
from portal import demo_data as D
from portal.demo import DEMO_ACCOUNTS, DEMO_PASSWORD
from portal.models import Profile

User = get_user_model()
SOURCE = "demo"


def slug(company):
    return "".join(ch for ch in company.lower() if ch.isalnum())[:20]


class Command(BaseCommand):
    help = "Create demo users (recruiter, candidate, admin), fictional jobs and applications."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete demo rows before seeding.")
        parser.add_argument("--per-category", type=int, default=5, help="Jobs per category from other companies.")
        parser.add_argument("--seed", type=int, default=42)

    def handle(self, *args, **opts):
        self.rng = random.Random(opts["seed"])
        if opts["reset"]:
            self.reset()
        accounts = self.make_accounts()
        self.make_jobs(accounts, opts["per_category"], opts["seed"])
        reset_all()                      # bulk_create skips signals; rebuild indexes on next search
        omar = self.make_candidate(accounts["candidate"])
        self.make_applications(accounts["recruiter"], omar)
        self.spread_dates()
        self.summary()

    # ------------------------------------------------------------------ reset
    def reset(self):
        with transaction.atomic():
            n_users = User.objects.filter(profile__is_demo=True).count()
            Application.objects.filter(job__source=SOURCE).delete()
            Job.objects.filter(source=SOURCE).delete()
            Candidate.objects.filter(source=SOURCE).delete()
            User.objects.filter(profile__is_demo=True).delete()
        reset_all()
        self.stdout.write(f"Removed demo data ({n_users} users).")

    # ------------------------------------------------------------------ users
    def user(self, email, name, role, company="", staff=False):
        first, _, last = name.partition(" ")
        u, created = User.objects.get_or_create(username=email, defaults={
            "email": email, "first_name": first, "last_name": last, "is_staff": staff, "is_superuser": staff})
        if created:
            u.set_password(DEMO_PASSWORD)
            u.save()
        Profile.objects.update_or_create(user=u, defaults={"role": role, "company": company, "is_demo": True})
        return u

    def make_accounts(self):
        acc = {a["role"]: a for a in DEMO_ACCOUNTS}
        out = {
            "recruiter": self.user(acc["recruiter"]["email"], acc["recruiter"]["name"], Profile.RECRUITER,
                                   "Cedarline Accounting"),
            "candidate": self.user(acc["candidate"]["email"], acc["candidate"]["name"], Profile.CANDIDATE),
            "admin": self.user(acc["admin"]["email"], acc["admin"]["name"], Profile.ADMIN, staff=True),
            "companies": {},
        }
        for company, _, _ in D.COMPANIES:
            if company == "Cedarline Accounting":
                continue
            name, email = D.OTHER_RECRUITERS.get(company, (D.GENERIC_RECRUITER[0],
                                                           D.GENERIC_RECRUITER[1].format(slug=slug(company))))
            out["companies"][company] = self.user(email, name, Profile.RECRUITER, company)
        out["companies"]["Cedarline Accounting"] = out["recruiter"]
        return out

    # ------------------------------------------------------------------ jobs
    def make_jobs(self, accounts, per_category, seed):
        if Job.objects.filter(source=SOURCE).exists():
            self.stdout.write("Demo jobs already exist (use --reset to recreate).")
            return
        own, others = D.generate_jobs(seed=seed, per_category=per_category)
        rows = [("Cedarline Accounting", j) for j in own] + others
        seen = set(Job.objects.exclude(source_key=None).values_list("source_key", flat=True))
        jobs = []
        for company, f in rows:
            desc = clean_text(f.pop("description"))
            key = text_key(desc)
            if key in seen:
                continue
            seen.add(key)
            jobs.append(Job(**f, description=desc, skills=sorted(extract_skills(desc)), source=SOURCE,
                            source_key=key, owner=accounts["companies"][company]))
        # A few closed roles so "closed" states show up in the recruiter and admin views.
        for j in self.rng.sample(jobs[12:], k=min(6, max(0, len(jobs) - 12))):
            j.is_active = False
        embed_in_batches(jobs, "description", 64, "Embedding demo jobs",
                         lambda batch: Job.objects.bulk_create(batch))
        self.stdout.write(self.style.SUCCESS(f"Created {len(jobs)} demo jobs."))

    # ------------------------------------------------------------------ candidate
    def make_candidate(self, user):
        cand = Candidate.objects.filter(user=user).first()
        if cand:
            return cand
        return create_candidate(user=user, name=user.get_full_name(), headline="Backend Python Developer",
                                location="Cairo", category="INFORMATION-TECHNOLOGY", cv_text=D.CANDIDATE_CV,
                                source=SOURCE)

    # ------------------------------------------------------------------ applications
    def add_app(self, job, cand, status, origin, note=""):
        Application.objects.get_or_create(job=job, candidate=cand,
                                          defaults={"status": status, "origin": origin, "note": note})

    def make_applications(self, recruiter, omar):
        if Application.objects.filter(job__source=SOURCE).exists():
            return
        rng, idx = self.rng, candidate_index()
        statuses = ["applied"] * 5 + ["shortlisted"] * 3 + ["interview"] * 2 + ["offer", "rejected", "rejected"]

        # The demo recruiter: every open role gets 4-9 people from the top 25 of the pool.
        for job in Job.objects.filter(owner=recruiter, is_active=True):
            hits = [pk for pk, _ in idx.search(job.vector, k=25, exclude_id=omar.pk)]
            picks = rng.sample(hits, k=min(len(hits), rng.randint(4, 9)))
            for pk in picks:
                self.add_app(job, Candidate(pk=pk), rng.choice(statuses),
                             rng.choice(["applied", "applied", "invited"]))

        # Other companies: a lighter pipeline on about half their open jobs.
        others = list(Job.objects.filter(source=SOURCE, is_active=True).exclude(owner=recruiter))
        for job in rng.sample(others, k=len(others) // 2):
            hits = [pk for pk, _ in idx.search(job.vector, k=15, exclude_id=omar.pk)]
            for pk in rng.sample(hits, k=min(len(hits), rng.randint(1, 4))):
                self.add_app(job, Candidate(pk=pk), rng.choice(statuses), "applied")

        # The demo candidate: applications at three stages plus one recruiter invite.
        from matching.services import rank_jobs
        tech = [m.job for m in rank_jobs(omar.vector, omar.skills, k=12) if m.job.source == SOURCE]
        own_backend = Job.objects.filter(owner=recruiter, category="INFORMATION-TECHNOLOGY").first()
        plan = [("applied", "applied"), ("interview", "applied"), ("shortlisted", "applied"),
                ("rejected", "applied"), ("shortlisted", "invited")]
        targets = ([own_backend] if own_backend else []) + [j for j in tech if j != own_backend]
        for job, (status, origin) in zip(targets, plan):
            note = "Strong Django + PostgreSQL background; ask about Celery at scale." if job == own_backend else ""
            self.add_app(job, omar, status, origin, note)

    # ------------------------------------------------------------------ realism
    def spread_dates(self):
        """Back-date demo rows over the last five weeks so 'posted 3 days ago' looks natural."""
        rng, now = self.rng, timezone.now()
        for pk in Job.objects.filter(source=SOURCE).values_list("pk", flat=True):
            Job.objects.filter(pk=pk).update(created_at=now - timedelta(days=rng.uniform(0, 35),
                                                                        hours=rng.uniform(0, 23)))
        for app in Application.objects.filter(job__source=SOURCE).select_related("job"):
            start = max(app.job.created_at, now - timedelta(days=30))
            span = max((now - start).total_seconds(), 3600)
            when = start + timedelta(seconds=rng.uniform(0.1, 1.0) * span)
            Application.objects.filter(pk=app.pk).update(created_at=when, updated_at=when)

    def summary(self):
        self.stdout.write(self.style.SUCCESS(
            f"Demo ready: {User.objects.filter(profile__is_demo=True).count()} demo users, "
            f"{Job.objects.filter(source=SOURCE).count()} demo jobs, "
            f"{Application.objects.filter(job__source=SOURCE).count()} applications."))
        self.stdout.write(f"Sign in with any of these (password: {DEMO_PASSWORD}):")
        for a in DEMO_ACCOUNTS:
            self.stdout.write(f"  {a['label']:<10} {a['email']}")
