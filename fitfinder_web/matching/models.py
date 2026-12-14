"""Database models. Embeddings are stored as float32 bytes (np.ndarray.tobytes) and restored with np.frombuffer.

Match scores are computed live (one matrix product per search) instead of being stored, so they never go stale
when a candidate is added or the model is swapped. Applications store only the pipeline status, never a score.
"""
import numpy as np
from django.conf import settings
from django.db import models
from django.urls import reverse


def to_bytes(vec):
    return np.asarray(vec, dtype=np.float32).tobytes()


def from_bytes(blob):
    return np.frombuffer(bytes(blob), dtype=np.float32) if blob else None


class EmbeddedText(models.Model):
    """Fields shared by CVs and jobs: the embedding, its skills and which model produced the vector."""

    embedding = models.BinaryField(null=True, blank=True, editable=False)
    embedding_model = models.CharField(max_length=300, blank=True, editable=False,
                                       help_text="Model that produced the stored embedding.")
    skills = models.JSONField(default=list, blank=True, help_text="Skills found in the text (fixed skills list).")
    source = models.CharField(max_length=20, default="manual", help_text="manual, upload, demo or a dataset name.")
    source_key = models.CharField(max_length=32, unique=True, null=True, blank=True, editable=False,
                                  help_text="Hash of the cleaned text, used to skip duplicates on import.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    @property
    def vector(self):
        return from_bytes(self.embedding)

    @property
    def skill_set(self):
        return set(self.skills or [])


class Candidate(EmbeddedText):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE,
                                related_name="candidate", help_text="Set when the CV belongs to a signed-up user.")
    name = models.CharField(max_length=200)
    headline = models.CharField(max_length=200, blank=True)
    location = models.CharField(max_length=120, blank=True)
    category = models.CharField(max_length=100, blank=True, db_index=True)
    cv_text = models.TextField(help_text="Cleaned CV text (e-mails, phones and URLs removed).")
    cv_file = models.FileField(upload_to="cvs/", blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.name

    @property
    def preview(self):
        return self.cv_text[:160].replace("\n", " ") + ("..." if len(self.cv_text) > 160 else "")

    @property
    def initials(self):
        parts = [p for p in self.name.replace("#", " ").split() if p[:1].isalpha()]
        return "".join(p[0] for p in parts[:2]).upper() or "CV"


class Job(EmbeddedText):
    EMPLOYMENT = [("full-time", "Full-time"), ("part-time", "Part-time"), ("contract", "Contract"),
                  ("internship", "Internship")]
    SENIORITY = [("entry", "Entry level"), ("mid", "Mid level"), ("senior", "Senior"), ("lead", "Lead / Manager")]

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="jobs", help_text="Recruiter who posted the job (empty for imports).")
    title = models.CharField(max_length=200)
    company = models.CharField(max_length=200, blank=True)
    category = models.CharField(max_length=100, blank=True, db_index=True)
    location = models.CharField(max_length=120, blank=True)
    employment_type = models.CharField(max_length=20, choices=EMPLOYMENT, blank=True)
    seniority = models.CharField(max_length=20, choices=SENIORITY, blank=True)
    salary_min = models.PositiveIntegerField(null=True, blank=True, help_text="Yearly, USD")
    salary_max = models.PositiveIntegerField(null=True, blank=True, help_text="Yearly, USD")
    is_active = models.BooleanField(default=True, db_index=True, help_text="Open jobs are shown to candidates.")
    description = models.TextField(help_text="Cleaned job description.")

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.title} ({self.company})" if self.company else self.title

    @property
    def preview(self):
        return self.description[:160].replace("\n", " ") + ("..." if len(self.description) > 160 else "")

    @property
    def company_initial(self):
        return (self.company or self.title or "?")[:1].upper()


class Application(models.Model):
    """A candidate in a job's hiring pipeline: they applied, or a recruiter invited them from the talent pool."""

    STATUS = [("applied", "Applied"), ("shortlisted", "Shortlisted"), ("interview", "Interview"),
              ("offer", "Offer"), ("rejected", "Not selected")]
    ORIGIN = [("applied", "Applied"), ("invited", "Invited by recruiter")]

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications")
    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE, related_name="applications")
    status = models.CharField(max_length=20, choices=STATUS, default="applied", db_index=True)
    origin = models.CharField(max_length=20, choices=ORIGIN, default="applied")
    note = models.TextField(blank=True, help_text="Private recruiter note.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [models.UniqueConstraint(fields=["job", "candidate"], name="one_application_per_job")]

    def __str__(self):
        return f"{self.candidate} → {self.job} ({self.get_status_display()})"
