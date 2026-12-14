from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.views import LoginView
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from matching.engine import get_engine
from matching.models import Candidate, Job
from matching.services import MIN_QUERY_CHARS, embedding_map, keyword_vs_meaning, quick_match
from matching.text import SKILLS, clean_text, extract_skills

from ..auth import home_url
from ..demo import DEMO_ACCOUNTS, demo_user
from ..forms import EmailLoginForm, SignupForm, TryForm


def landing(request):
    engine, demo = None, None
    try:
        engine = get_engine()
        demo = keyword_vs_meaning()
    except Exception:
        pass
    ctx = {
        "engine": engine,
        "demo": demo,
        "n_cvs": Candidate.objects.count(),
        "n_jobs": Job.objects.filter(is_active=True).count(),
        "n_categories": Candidate.objects.exclude(category="").values("category").distinct().count(),
        "n_skills": len(SKILLS),
        "demo_ready": all(demo_user(r) for r in ("recruiter", "candidate")),
    }
    return render(request, "portal/public/landing.html", ctx)


def map_data(request):
    return JsonResponse(embedding_map())


@require_POST
def try_it(request):
    """Anonymous live demo on the landing page: nothing is saved, and CV text is not shown (only category + skills)."""
    form = TryForm(request.POST)
    ctx = {"error": None, "results": [], "mode": request.POST.get("mode") or "candidates"}
    if not form.is_valid():
        ctx["error"] = f"Paste at least {MIN_QUERY_CHARS} characters."
    else:
        try:
            results, _, skills = quick_match(form.cleaned_data["text"], ctx["mode"], k=5)
            ctx.update(results=results or [], query_skills=skills)
        except Exception as exc:
            ctx["error"] = f"The model is not ready: {exc}"
    return render(request, "portal/partials/try_results.html", ctx)


def skills_preview(request):
    """Live skill detection while a job or CV is being typed (HTMX)."""
    text = request.POST.get("description") or request.POST.get("cv_text") or ""
    skills = sorted(extract_skills(clean_text(text))) if text else []
    return render(request, "portal/partials/skills_preview.html", {"skills": skills, "has_text": bool(text.strip())})


class SignInView(LoginView):
    template_name = "portal/auth/login.html"
    authentication_form = EmailLoginForm
    redirect_authenticated_user = True

    def get_success_url(self):
        return self.get_redirect_url() or home_url(self.request.user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["side"] = self.request.GET.get("as", "recruiter")
        ctx["demo_accounts"] = [a for a in DEMO_ACCOUNTS if demo_user(a["role"])]
        return ctx


def signup(request):
    if request.user.is_authenticated:
        return redirect(home_url(request.user))
    initial_role = request.GET.get("as") if request.GET.get("as") in ("recruiter", "candidate") else "recruiter"
    form = SignupForm(request.POST or None, initial={"role": initial_role})
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome to FitFinder, {user.first_name or 'there'}.")
        return redirect(home_url(user))
    return render(request, "portal/auth/signup.html", {"form": form, "role": form["role"].value() or initial_role})


@require_POST
def demo_login(request, role):
    user = demo_user(role)
    if user is None:
        messages.error(request, "Demo accounts are not set up yet. Run `python manage.py seed_demo`.")
        return redirect("login")
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    return redirect(home_url(user))


@require_POST
def sign_out(request):
    logout(request)
    return redirect("landing")


def csrf_failure(request, reason=""):
    """Friendly page instead of Django's bare 403 (settings.CSRF_FAILURE_VIEW).

    A multipart upload that is cut off (double submit, file still downloading) arrives with no readable form data,
    which Django reports as "CSRF token missing", so say what really happened.
    """
    upload = request.content_type == "multipart/form-data"
    back = request.path if request.path.startswith("/") else "/"
    return render(request, "portal/errors/csrf.html", {"upload": upload, "back": back}, status=403)
