from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from .engine import engine_loaded, expected_model, get_engine
from .forms import CandidateUploadForm, JobForm, QuickMatchForm
from .index import candidate_index, job_index
from .models import Candidate, Job
from .services import (MIN_QUERY_CHARS, create_candidate, create_job, quick_match, rank_candidates,
                       rank_jobs)
from .text import SKILLS

K_MIN, K_MAX = 5, 50


def is_htmx(request):
    return request.headers.get("HX-Request") == "true"


def get_k(request, default=10):
    try:
        return max(K_MIN, min(K_MAX, int(request.GET.get("k", default))))
    except (TypeError, ValueError):
        return default


def categories():
    return list(Candidate.objects.exclude(category="").values_list("category", flat=True)
                .distinct().order_by("category"))


def model_warning(obj, engine):
    if obj.embedding_model and obj.embedding_model != engine.model_id:
        return (f"This item was embedded with “{obj.embedding_model}”, but the loaded model is "
                f"“{engine.model_id}”. Run `python manage.py rebuild_embeddings` so scores are comparable.")
    return None


# ---------------------------------------------------------------------------- dashboard
def dashboard(request):
    error, engine = None, None
    try:
        engine = get_engine()
    except Exception as exc:          # e.g. first run without internet: the model can't be downloaded
        error = f"The model could not be loaded: {exc}"
    model_id = engine.model_id if engine else expected_model()[0]
    stale = {
        "candidates": Candidate.objects.exclude(embedding_model=model_id).count(),
        "jobs": Job.objects.exclude(embedding_model=model_id).count(),
    }
    ctx = {
        "engine": engine, "error": error, "model_id": model_id,
        "n_candidates": Candidate.objects.count(), "n_jobs": Job.objects.count(),
        "n_uploaded": Candidate.objects.exclude(source="kaggle").count(),
        "n_categories": Candidate.objects.exclude(category="").values("category").distinct().count(),
        "top_categories": Candidate.objects.exclude(category="").values("category")
                          .annotate(n=Count("id")).order_by("-n", "category")[:12],
        "stale": stale, "n_skills": len(SKILLS),
        "recent_jobs": Job.objects.all()[:5],
    }
    if engine:
        try:
            ctx["index_sizes"] = {"candidates": _size(candidate_index()), "jobs": _size(job_index())}
        except ValueError as exc:
            ctx["error"] = str(exc)
    return render(request, "matching/dashboard.html", ctx)


def _size(index):
    index.ensure_fresh()
    return len(index)


# ---------------------------------------------------------------------------- jobs
def job_list(request):
    form = JobForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        job = create_job(**form.cleaned_data, source="manual")
        messages.success(request, "Job saved and embedded. Here is its shortlist.")
        return redirect(job)
    q = request.GET.get("q", "").strip()
    jobs = Job.objects.all()
    if q:
        jobs = jobs.filter(Q(title__icontains=q) | Q(company__icontains=q) | Q(description__icontains=q))
    page = Paginator(jobs.only("id", "title", "company", "description", "skills", "source", "created_at"),
                     20).get_page(request.GET.get("page"))
    return render(request, "matching/job_list.html", {"form": form, "page": page, "q": q})


def job_detail(request, pk):
    job = get_object_or_404(Job, pk=pk)
    k, category = get_k(request), request.GET.get("category", "")
    engine = get_engine()
    ctx = {"job": job, "k": k, "category": category, "categories": categories(),
           "warning": model_warning(job, engine), "results": [], "error": None}
    try:
        ctx["results"] = rank_candidates(job.vector, job.skills, k=k, category=category)
    except ValueError as exc:
        ctx["error"] = str(exc)
    if is_htmx(request):
        return render(request, "matching/partials/shortlist.html", ctx)
    return render(request, "matching/job_detail.html", ctx)


# ---------------------------------------------------------------------------- candidates
def candidate_list(request):
    form = CandidateUploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        cand = create_candidate(name=d["name"], category=d["category"].strip(), cv_text=d["text"],
                                cv_file=d.get("cv_file") or "", source="upload")
        messages.success(request, "CV saved and embedded. Here are the jobs it matches best.")
        return redirect(cand)
    q, category = request.GET.get("q", "").strip(), request.GET.get("category", "")
    cands = Candidate.objects.all()
    if q:
        cands = cands.filter(Q(name__icontains=q) | Q(category__icontains=q) | Q(cv_text__icontains=q))
    if category:
        cands = cands.filter(category=category)
    page = Paginator(cands.only("id", "name", "category", "cv_text", "skills", "source", "created_at"),
                     25).get_page(request.GET.get("page"))
    ctx = {"form": form, "page": page, "q": q, "category": category, "categories": categories(),
           "show_form": request.method == "POST"}
    return render(request, "matching/candidate_list.html", ctx)


def candidate_detail(request, pk):
    cand = get_object_or_404(Candidate, pk=pk)
    k = get_k(request)
    engine = get_engine()
    ctx = {"cand": cand, "k": k, "warning": model_warning(cand, engine), "results": [], "error": None}
    try:
        ctx["results"] = rank_jobs(cand.vector, cand.skills, k=k)
    except ValueError as exc:
        ctx["error"] = str(exc)
    if is_htmx(request):
        return render(request, "matching/partials/job_matches.html", ctx)
    return render(request, "matching/candidate_detail.html", ctx)


# ---------------------------------------------------------------------------- quick match
def quick_match_view(request):
    form = QuickMatchForm(request.POST or None)
    ctx = {"form": form, "categories": categories(), "results": None, "mode": "candidates", "error": None,
           "min_chars": MIN_QUERY_CHARS}
    if request.method == "POST":
        if form.is_valid():
            d = form.cleaned_data
            ctx["mode"] = d["mode"]
            try:
                results, cleaned, skills = quick_match(d["text"], d["mode"], d["k"], d.get("category"))
            except ValueError as exc:
                results, skills, ctx["error"] = [], [], str(exc)
            if results is None:
                ctx["error"] = ("Paste a longer job description." if d["mode"] == "candidates"
                                else "Paste a longer CV.")
            ctx.update(results=results or [], query_skills=skills, k=d["k"])
        else:
            ctx["error"] = "Paste some text and pick between 5 and 50 results."
        if is_htmx(request):
            return render(request, "matching/partials/quick_results.html", ctx)
    return render(request, "matching/quick_match.html", ctx)
