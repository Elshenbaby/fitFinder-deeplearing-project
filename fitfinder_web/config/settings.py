"""Django settings for the FitFinder local prototype.

This is a local demo: DEBUG is on and the secret key is a fixed development key. Do not deploy it as is.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent          # .../fitfinder_web
PROJECT_ROOT = BASE_DIR.parent                             # the FitFinder project folder (notebook, app.py)

SECRET_KEY = "django-insecure-fitfinder-local-prototype-only"
DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]", "testserver"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "matching",
    "portal",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "portal.context_processors.portal",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("FITFINDER_DB", BASE_DIR / "db.sqlite3"),
        "OPTIONS": {"timeout": 20},
    }
}

AUTH_PASSWORD_VALIDATORS = []

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"

LOGIN_URL = "login"
LOGOUT_REDIRECT_URL = "landing"
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------- FitFinder
# The fine-tuned model folder saved by the notebook (ft_model.save("fitfinder-minilm")), copied next to app.py.
FITFINDER_FT_DIR = Path(os.environ.get("FITFINDER_FT_DIR", PROJECT_ROOT / "fitfinder-minilm"))
# Fallback when the fine-tuned folder is missing (same default and env variable as app.py).
FITFINDER_BASE_MODEL = os.environ.get("FITFINDER_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
# "auto" picks cuda, then mps (Apple Silicon), then cpu. Set FITFINDER_DEVICE=cpu to force the CPU.
FITFINDER_DEVICE = os.environ.get("FITFINDER_DEVICE", "auto")
FITFINDER_MAX_UPLOAD_MB = 5

# Friendly page when a form (often an interrupted CV upload) fails the CSRF check.
CSRF_FAILURE_VIEW = "portal.views.public.csrf_failure"
