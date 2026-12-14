from matching.models import Candidate, Job

K_MIN, K_MAX = 5, 50


def is_htmx(request):
    return request.headers.get("HX-Request") == "true"


def clamp_k(value, default=10):
    try:
        return max(K_MIN, min(K_MAX, int(value)))
    except (TypeError, ValueError):
        return default


def categories():
    cv = set(Candidate.objects.exclude(category="").values_list("category", flat=True).distinct())
    jobs = set(Job.objects.exclude(category="").values_list("category", flat=True).distinct())
    return sorted(cv | jobs)
