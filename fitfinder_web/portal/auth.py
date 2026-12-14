"""Roles: every signed-in user is a recruiter, a candidate or an admin, and sees only their side."""
from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse

from .models import Profile


def role_of(user):
    if not user.is_authenticated:
        return None
    if user.is_superuser:
        return Profile.ADMIN
    profile = getattr(user, "profile", None)
    return profile.role if profile else None


def home_url(user):
    role = role_of(user)
    if role == Profile.RECRUITER:
        return reverse("r_dashboard")
    if role == Profile.CANDIDATE:
        return reverse("c_dashboard")
    if role == Profile.ADMIN:
        return reverse("ops_dashboard")
    return reverse("landing")


def role_required(*roles):
    """Allow only signed-in users with one of these roles (admins may open everything)."""

    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            role = role_of(request.user)
            if role not in roles and role != Profile.ADMIN:
                raise PermissionDenied("This page belongs to another side of FitFinder.")
            return view(request, *args, **kwargs)
        return wrapped
    return decorator


def candidate_profile_required(view):
    """Candidates must upload a CV before using their side of the app."""

    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if getattr(request.user, "candidate", None) is None:
            return redirect("c_onboarding")
        return view(request, *args, **kwargs)
    return wrapped
