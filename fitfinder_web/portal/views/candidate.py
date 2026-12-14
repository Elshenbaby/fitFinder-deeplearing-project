from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from matching.index import job_index
from matching.models import Application, Job
from matching.services import create_candidate, fit, prepare, rank_jobs, skill_gaps

from ..auth import candidate_profile_required, role_required
from ..forms import CVForm
from ..models import Profile
from .common import categories, is_htmx

candidate_only = role_required(Profile.CANDIDATE)


def me(request):
    return request.user.candidate


@candidate_only
def onboarding(request):
    if getattr(request.user, "candidate", None) is not None:
        return redirect("c_profile")
    form = CVForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        create_candidate(user=request.user, name=request.user.get_full_name() or request.user.email,
                         headline=d["headline"], category=d["category"], location=d["location"],
                         cv_text=d["text"], cv_file=d.get("cv_file") or "", source="upload")
        messages.success(request, "Your CV is in. Here are the jobs it fits best.")
        return redirect("c_dashboard")
    return render(request, "portal/candidate/onboarding.html", {"form": form, "categories": categories()})


@candidate_only
@candidate_profile_required
def dashboard(request):
    cand = me(request)
    top = rank_jobs(cand.vector, cand.skills, k=6)
    gaps, n_looked = skill_gaps(cand, top_n=20)
    apps = list(cand.applications.select_related("job").order_by("-updated_at"))
    invites = [a for a in apps if a.origin == "invited" and a.status != "rejected"]
    ctx = {"cand": cand, "top": top, "gaps": gaps, "gaps_max": gaps[0][1] if gaps else 1, "n_looked": n_looked,
           "apps": apps[:5], "n_apps": len(apps), "invites": invites, "n_open": len(job_index()),
           "applied_ids": {a.job_id for a in apps}}
    return render(request, "portal/candidate/dashboard.html", ctx)


@candidate_only
@candidate_profile_required
def jobs(request):
    cand = me(request)
    q = request.GET.get("q", "").strip()
    category, etype, level = request.GET.get("category", ""), request.GET.get("type", ""), request.GET.get("level", "")
    sort = request.GET.get("sort", "fit")
    scores = job_index().all_scores(cand.vector)              # every open job, one matrix product
    qs = Job.objects.filter(is_active=True)
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(company__icontains=q) | Q(description__icontains=q) |
                       Q(location__icontains=q))
    if category:
        qs = qs.filter(category=category)
    if etype:
        qs = qs.filter(employment_type=etype)
    if level:
        qs = qs.filter(seniority=level)
    rows = list(qs.only("id", "title", "company", "category", "location", "employment_type", "seniority",
                        "salary_min", "salary_max", "skills", "created_at", "description"))
    for j in rows:
        j.fit_score = scores.get(j.pk)
        j.have = sorted(j.skill_set & cand.skill_set)
        j.to_add = sorted(j.skill_set - cand.skill_set)
    if sort == "new":
        rows.sort(key=lambda j: j.created_at, reverse=True)
    else:
        rows.sort(key=lambda j: -(j.fit_score if j.fit_score is not None else -9))
    page = Paginator(rows, 12).get_page(request.GET.get("page"))
    applied = set(cand.applications.values_list("job_id", flat=True))
    ctx = {"page": page, "q": q, "category": category, "etype": etype, "level": level, "sort": sort,
           "categories": sorted(set(Job.objects.filter(is_active=True).exclude(category="")
                                    .values_list("category", flat=True))),
           "types": Job.EMPLOYMENT, "levels": Job.SENIORITY, "applied": applied, "total": len(rows)}
    if is_htmx(request):
        return render(request, "portal/candidate/_job_results.html", ctx)
    return render(request, "portal/candidate/jobs.html", ctx)


@candidate_only
@candidate_profile_required
def job_view(request, pk):
    cand = me(request)
    job = get_object_or_404(Job, pk=pk)
    app = Application.objects.filter(job=job, candidate=cand).first()
    if not job.is_active and app is None:
        messages.info(request, "This job is closed.")
        return redirect("c_jobs")
    rank, n_open = None, len(job_index())
    scores = job_index().all_scores(cand.vector)
    if job.pk in scores:
        rank = 1 + sum(1 for s in scores.values() if s > scores[job.pk])
    return render(request, "portal/candidate/job.html", {"job": job, "cand": cand, "app": app,
                                                         "fit": fit(job, cand), "rank": rank, "n_open": n_open})


@candidate_only
@candidate_profile_required
@require_POST
def apply(request, pk):
    cand = me(request)
    job = get_object_or_404(Job, pk=pk, is_active=True)
    app, created = Application.objects.get_or_create(job=job, candidate=cand, defaults={"origin": "applied"})
    if is_htmx(request):
        return render(request, "portal/partials/apply_button.html", {"job": job, "app": app, "just_applied": created})
    messages.success(request, "Application sent." if created else "You already applied to this job.")
    return redirect("c_job", pk=job.pk)


@candidate_only
@candidate_profile_required
def applications(request):
    cand = me(request)
    apps = list(cand.applications.select_related("job").order_by("-updated_at"))
    steps = [s for s, _ in Application.STATUS if s != "rejected"]
    for a in apps:
        a.fit_score = fit(a.job, cand)["score"]
        a.step_index = steps.index(a.status) if a.status in steps else -1
    return render(request, "portal/candidate/applications.html", {"apps": apps, "steps": steps})


@candidate_only
def profile(request):
    cand = getattr(request.user, "candidate", None)
    if cand is None:
        return redirect("c_onboarding")
    initial = {"headline": cand.headline, "category": cand.category, "location": cand.location,
               "cv_text": cand.cv_text}
    form = CVForm(request.POST or None, request.FILES or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        cand.headline, cand.category, cand.location = d["headline"], d["category"], d["location"]
        if d.get("cv_file"):
            cand.cv_file = d["cv_file"]
        cand.cv_text = d["text"]
        prepare(cand, "cv_text")
        cand.save()
        messages.success(request, "Profile updated and re-embedded. Your matches are refreshed.")
        return redirect("c_dashboard")
    return render(request, "portal/candidate/profile.html", {"form": form, "cand": cand,
                                                             "categories": categories()})
