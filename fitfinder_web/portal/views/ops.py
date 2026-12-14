from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from matching.engine import expected_model, get_engine
from matching.index import candidate_index, job_index
from matching.models import Application, Candidate, Job
from matching.services import weakest_supply
from matching.text import SKILLS

from ..auth import role_required
from ..models import Profile

User = get_user_model()
admin_only = role_required(Profile.ADMIN)


@admin_only
def dashboard(request):
    error, engine = None, None
    try:
        engine = get_engine()
    except Exception as exc:
        error = f"The model could not be loaded: {exc}"
    model_id = engine.model_id if engine else expected_model()[0]

    roles = dict(Profile.objects.values_list("role").annotate(n=Count("id")))
    status_counts = dict(Application.objects.values_list("status").annotate(n=Count("id")))
    funnel = [{"key": k, "label": label, "n": status_counts.get(k, 0)} for k, label in Application.STATUS]

    # Supply: CVs per open job, by category (only categories that have open jobs)
    cv_by_cat = dict(Candidate.objects.exclude(category="").values_list("category").annotate(n=Count("id")))
    jobs_by_cat = dict(Job.objects.filter(is_active=True).exclude(category="")
                       .values_list("category").annotate(n=Count("id")))
    supply = sorted(({"category": c, "cvs": cv_by_cat.get(c, 0), "jobs": n,
                      "ratio": round(cv_by_cat.get(c, 0) / n, 1)} for c, n in jobs_by_cat.items()),
                    key=lambda r: r["ratio"])
    weakest, best = [], []
    try:
        weakest, best = weakest_supply(6)
    except ValueError as exc:
        error = str(exc)
    hist = []
    if len(best):
        edges = [0.0, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1.0001]
        for lo, hi in zip(edges[:-1], edges[1:]):
            hist.append({"label": f"{lo:.1f}–{min(hi, 1):.1f}", "n": int(((best >= lo) & (best < hi)).sum())})

    ctx = {
        "engine": engine, "error": error, "model_id": model_id, "n_skills": len(SKILLS),
        "kpi": {"users": User.objects.count(), "recruiters": roles.get("recruiter", 0),
                "candidates_users": roles.get("candidate", 0), "cvs": Candidate.objects.count(),
                "jobs_open": Job.objects.filter(is_active=True).count(),
                "jobs_closed": Job.objects.filter(is_active=False).count(),
                "applications": Application.objects.count()},
        "sources": Candidate.objects.values("source").annotate(n=Count("id")).order_by("-n"),
        "job_sources": Job.objects.values("source").annotate(n=Count("id")).order_by("-n"),
        "stale": {"cvs": Candidate.objects.exclude(embedding_model=model_id).count(),
                  "jobs": Job.objects.exclude(embedding_model=model_id).count()},
        "index": {"cvs": len(candidate_index()), "jobs": len(job_index()), "dim": candidate_index().dim},
        "funnel": funnel, "funnel_max": max([f["n"] for f in funnel] + [1]),
        "supply": supply, "supply_max": max([r["ratio"] for r in supply] + [1]),
        "weakest": weakest, "hist": hist, "hist_max": max([h["n"] for h in hist] + [1]), "n_best": len(best),
        "recent_users": User.objects.select_related("profile").order_by("-date_joined")[:6],
    }
    return render(request, "portal/ops/dashboard.html", ctx)


@admin_only
def users(request):
    role = request.GET.get("role", "")
    qs = User.objects.select_related("profile").annotate(n_jobs=Count("jobs")).order_by("-date_joined")
    if role:
        qs = qs.filter(profile__role=role)
    page = Paginator(qs, 25).get_page(request.GET.get("page"))
    return render(request, "portal/ops/users.html", {"page": page, "role": role, "roles": Profile.ROLES})


@admin_only
@require_POST
def user_toggle(request, uid):
    user = get_object_or_404(User, pk=uid)
    if user == request.user:
        messages.error(request, "You can't deactivate your own account.")
    else:
        user.is_active = not user.is_active
        user.save(update_fields=["is_active"])
        messages.success(request, f"{user.get_username()} {'activated' if user.is_active else 'deactivated'}.")
    return redirect(request.POST.get("next") or "ops_users")


@admin_only
def jobs(request):
    q, state = request.GET.get("q", "").strip(), request.GET.get("state", "")
    qs = Job.objects.select_related("owner").annotate(n_apps=Count("applications")).order_by("-created_at")
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(company__icontains=q) | Q(category__icontains=q))
    if state in ("open", "closed"):
        qs = qs.filter(is_active=(state == "open"))
    page = Paginator(qs.defer("description", "embedding"), 30).get_page(request.GET.get("page"))
    return render(request, "portal/ops/jobs.html", {"page": page, "q": q, "state": state})


@admin_only
@require_POST
def job_toggle(request, pk):
    job = get_object_or_404(Job, pk=pk)
    job.is_active = not job.is_active
    job.save(update_fields=["is_active", "updated_at"])
    return redirect(request.POST.get("next") or "ops_jobs")


@admin_only
def candidates(request):
    q, source = request.GET.get("q", "").strip(), request.GET.get("source", "")
    qs = Candidate.objects.select_related("user").annotate(n_apps=Count("applications")).order_by("-created_at")
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(category__icontains=q) | Q(cv_text__icontains=q))
    if source:
        qs = qs.filter(source=source)
    page = Paginator(qs.defer("cv_text", "embedding"), 30).get_page(request.GET.get("page"))
    sources = Candidate.objects.values_list("source", flat=True).distinct().order_by("source")
    return render(request, "portal/ops/candidates.html", {"page": page, "q": q, "source": source,
                                                          "sources": sources})


@admin_only
def candidate_detail(request, cid):
    cand = get_object_or_404(Candidate, pk=cid)
    return render(request, "portal/ops/candidate.html", {"cand": cand,
                                                         "apps": cand.applications.select_related("job")})
