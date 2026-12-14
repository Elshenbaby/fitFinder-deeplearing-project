from django.conf import settings
from django.db import models


class Profile(models.Model):
    """The role that decides which side of FitFinder a user sees."""

    RECRUITER, CANDIDATE, ADMIN = "recruiter", "candidate", "admin"
    ROLES = [(RECRUITER, "Recruiter"), (CANDIDATE, "Candidate"), (ADMIN, "Admin")]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=ROLES, db_index=True)
    company = models.CharField(max_length=200, blank=True, help_text="Recruiters: company they hire for.")
    is_demo = models.BooleanField(default=False, help_text="Created by `manage.py seed_demo`.")

    def __str__(self):
        return f"{self.user.get_username()} ({self.get_role_display()})"
