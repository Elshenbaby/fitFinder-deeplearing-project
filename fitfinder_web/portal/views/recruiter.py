import numpy as np
from django.contrib import messages
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from matching.index import candidate_index
from matching.models import Application, Candidate, Job
from matching.services import (create_job, fit, prepare, quick_match, rank_applications, rank_candidates)

from ..auth import role_of, role_required
from ..forms import JobPostForm, StatusForm
from ..models import Profile
from .common import categories, clamp_k, is_htmx

recruiter_only = role_required(Profile.RECRUITER)


def my_jobs(request):
    qs = Job.objects.all()
    return qs if role_of(request.user) == Profile.ADMIN else qs.filter(owner=request.user)


def own_job(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if role_of(request.user) != Profile.ADMIN and job.owner_id != request.user.id:
        raise Http404("Not your job")
    return job


def best_pool_scores(jobs):
    """{job_id: best CV score in the pool} with one matrix product."""
    _, C, _ = candidate_index().snapshot()
    vecs = [(j.pk, j.vector) for j in jobs if j.vector is not None]
    if not vecs or C.size == 0:
        return {}
    J = np.vstack([v for _, v in vecs])
    if J.shape[1] != C.shape[1]:
        return {}
    best = (J @ C.T).max(axis=1)
    return {pk: float(b) for (pk, _), b in zip(vecs, best)}


@recruiter_only
def dashboard(request):
    jobs = list(my_jobs(request).annotate(
        n_pipeline=Count("applications"),
        n_new=Count("applications", filter=Q(applications__status="applied")),
        n_active=Count("applications", filter=Q(applications__status__in=["shortlisted", "interview", "offer"])),
    ).order_by("-is_active", "-created_at"))
    best = best_pool_scores([j for j in jobs if j.is_active])
    for j in jobs:
        j.best_score = best.get(j.pk)
    apps = Application.objects.filter(job__in=[j.pk for j in jobs]).select_related("job", "candidate")
    by_status = dict(apps.values_list("status").annotate(n=Count("id")))
    recent = rank_recent(apps.order_by("-created_at")[:8])
    ctx = {
        "jobs": jobs,
        "kpi": {"open": sum(j.is_active for j in jobs), "pipeline": sum(by_status.values()),
                "new": by_status.get("applied", 0),
                "progress": sum(by_status.get(s, 0) for s in ("shortlisted", "interview", "offer"))},
        "recent": recent,
        "pool_size": len(candidate_index()),
    }
    return render(request, "portal/recruiter/dashboard.html", ctx)


def rank_recent(apps):
    out = []
    for a in apps:
        a.fit_score = fit(a.job, a.candidate)["score"]
        out.append(a)
    return out


@recruiter_only
def job_new(request):
    company = getattr(getattr(request.user, "profile", None), "company", "")
    form = JobPostForm(request.POST or None, initial={"company": company, "employment_type": "full-time",
                                                      "seniority": "mid"})
    if request.method == "POST" and form.is_valid():
        job = create_job(**form.cleaned_data, owner=request.user, source="manual")
        messages.success(request, "Job published. The talent pool is already ranked for it.")
        return redirect("r_job", pk=job.pk)
    return render(request, "portal/recruiter/job_form.html", {"form": form, "categories": categories(),
                                                              "editing": False})


@recruiter_only
def job_edit(request, pk):
    job = own_job(request, pk)
    old_text = job.description
    form = JobPostForm(request.POST or None, instance=job)
    if request.method == "POST" and form.is_valid():
        job = form.save(commit=False)
        if job.description != old_text or job.embedding is None:
            prepare(job, "description")           # re-clean and re-embed only when the text changed
        job.save()
        messages.success(request, "Job updated.")
        return redirect("r_job", pk=job.pk)
    return render(request, "portal/recruiter/job_form.html", {"form": form, "categories": categories(),
                                                              "editing": True, "job": job})


@recruiter_only
@require_POST
def job_toggle(request, pk):
    job = own_job(request, pk)
    job.is_active = not job.is_active
    job.save(update_fields=["is_active", "updated_at"])
    messages.success(request, "Job reopened: candidates can see it again." if job.is_active
                     else "Job closed: it no longer appears to candidates.")
    return redirect("r_job", pk=job.pk)


@recruiter_only
def job_workspace(request, pk):
    job = own_job(request, pk)
    tab = request.GET.get("tab", "matches")
    k, category = clamp_k(request.GET.get("k"), 10), request.GET.get("category", "")
    in_pipeline = set(job.applications.values_list("candidate_id", flat=True))
    ctx = {"job": job, "tab": tab, "k": k, "category": category, "categories": categories(),
           "in_pipeline": in_pipeline, "n_pipeline": len(in_pipeline), "error": None}
    if tab == "pipeline":
        ctx["board"] = board_for(job)
    elif tab == "matches":
        try:
            ctx["results"] = rank_candidates(job.vector, job.skills, k=k, category=category)
        except ValueError as exc:
            ctx["error"], ctx["results"] = str(exc), []
    if is_htmx(request) and request.GET.get("partial") == "matches":
        return render(request, "portal/recruiter/_matches.html", ctx)
    return render(request, "portal/recruiter/job_workspace.html", ctx)


def board_for(job):
    apps = rank_applications(job, job.applications.select_related("candidate"))
    columns = [{"key": key, "label": label, "items": [a for a in apps if a.status == key]}
               for key, label in Application.STATUS]
    return {"columns": columns, "total": len(apps)}


@recruiter_only
@require_POST
def invite(request, pk, cid):
    job = own_job(request, pk)
    cand = get_object_or_404(Candidate, pk=cid)
    Application.objects.get_or_create(job=job, candidate=cand,
                                      defaults={"origin": "invited", "status": "shortlisted"})
    return render(request, "portal/partials/pipeline_button.html", {"job": job, "cand": cand, "added": True})


@recruiter_only
@require_POST
def set_status(request, app_id):
    app = get_object_or_404(Application.objects.select_related("job"), pk=app_id)
    own_job(request, app.job_id)
    form = StatusForm(request.POST)
    if form.is_valid():
        app.status = form.cleaned_data["status"]
        app.save(update_fields=["status", "updated_at"])
    if request.POST.get("from") == "candidate":
        return render(request, "portal/partials/status_control.html", {"app": app, "saved": True})
    return render(request, "portal/recruiter/_board.html", {"job": app.job, "board": board_for(app.job)})


@recruiter_only
def candidate_view(request, pk, cid):
    job = own_job(request, pk)
    cand = get_object_or_404(Candidate, pk=cid)
    app = Application.objects.filter(job=job, candidate=cand).first()
    if request.method == "POST" and app is not None:
        app.note = request.POST.get("note", "")[:5000]
        app.save(update_fields=["note", "updated_at"])
        if is_htmx(request):
            return render(request, "portal/partials/note_saved.html")
        return redirect("r_candidate", pk=job.pk, cid=cand.pk)
    rank = None
    if job.vector is not None and cand.vector is not None:
        ids, C, _ = candidate_index().snapshot()
        if C.size and C.shape[1] == job.vector.shape[0]:
            scores = C @ job.vector
            rank = int((scores > float(cand.vector @ job.vector)).sum()) + 1
    ctx = {"job": job, "cand": cand, "app": app, "fit": fit(job, cand), "rank": rank,
           "pool_size": len(candidate_index())}
    return render(request, "portal/recruiter/candidate.html", ctx)


@recruiter_only
def talent_search(request):
    ctx = {"categories": categories(), "results": None, "error": None, "text": "", "k": 10, "category": ""}
    if request.method == "POST":
        ctx.update(text=request.POST.get("text", ""), k=clamp_k(request.POST.get("k"), 10),
                   category=request.POST.get("category", ""))
        try:
            results, _, skills = quick_match(ctx["text"], "candidates", ctx["k"], ctx["category"])
        except ValueError as exc:
            results, skills, ctx["error"] = [], [], str(exc)
        if results is None:
            ctx["error"] = "Paste a longer job description."
        ctx.update(results=results or [], query_skills=skills)
        if is_htmx(request):
            return render(request, "portal/recruiter/_search_results.html", ctx)
    return render(request, "portal/recruiter/search.html", ctx)
