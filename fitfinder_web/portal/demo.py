"""Demo accounts created by `python manage.py seed_demo` (local prototype only)."""
from django.contrib.auth import get_user_model

DEMO_PASSWORD = "fitfinder-demo"
DEMO_ACCOUNTS = [
    {"role": "recruiter", "email": "recruiter@fitfinder.demo", "name": "Nour Hassan", "label": "Recruiter",
     "blurb": "Hires for Cedarline Accounting: 12 open roles with applicants."},
    {"role": "candidate", "email": "candidate@fitfinder.demo", "name": "Omar Farouk", "label": "Candidate",
     "blurb": "Backend Python developer with an uploaded CV."},
    {"role": "admin", "email": "admin@fitfinder.demo", "name": "Platform Admin", "label": "Admin",
     "blurb": "Sees the whole platform, the model and the data."},
]


def demo_user(role):
    email = next((a["email"] for a in DEMO_ACCOUNTS if a["role"] == role), None)
    if not email:
        return None
    return get_user_model().objects.filter(username=email, is_active=True).first()
