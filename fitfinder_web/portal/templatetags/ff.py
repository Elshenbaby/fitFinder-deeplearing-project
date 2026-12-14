"""Template helpers. Scores are always the raw cosine similarity; visual lengths are the score clipped to [0, 1]."""
from django import template

register = template.Library()

RING_R = 26
RING_C = 2 * 3.141592653589793 * RING_R


def _clip(score):
    try:
        return max(0.0, min(1.0, float(score)))
    except (TypeError, ValueError):
        return 0.0


@register.filter
def bar_width(score):
    return f"{_clip(score) * 100:.1f}"


@register.filter
def ring_offset(score):
    """stroke-dashoffset for the score ring (circumference × (1 − score))."""
    return f"{RING_C * (1 - _clip(score)):.2f}"


@register.simple_tag
def ring_circumference():
    return f"{RING_C:.2f}"


@register.filter
def score3(score):
    try:
        return f"{float(score):.3f}"
    except (TypeError, ValueError):
        return "–"


@register.filter
def salary(job):
    lo, hi = job.salary_min, job.salary_max
    k = lambda v: f"${v / 1000:.0f}k"
    if lo and hi:
        return f"{k(lo)}–{k(hi)}"
    if lo:
        return f"from {k(lo)}"
    if hi:
        return f"up to {k(hi)}"
    return ""


@register.filter
def initials(user):
    name = (user.get_full_name() or user.get_username() or "?").strip()
    parts = name.split()
    return "".join(p[0] for p in parts[:2]).upper() if parts else "?"


ACRONYMS = {"HR", "BPO", "IT", "PR", "UI", "UX", "QA"}


@register.filter
def humancat(category):
    """INFORMATION-TECHNOLOGY -> Information Technology, keeping acronyms (HR, BPO) upper-case."""
    words = (category or "").replace("-", " ").split()
    return " ".join(w if w.upper() in ACRONYMS else w.title() for w in words)


@register.filter
def get(d, key):
    try:
        return d.get(key)
    except AttributeError:
        return None


@register.filter
def pct_of(value, total):
    try:
        return f"{(float(value) / float(total)) * 100:.1f}" if float(total) else "0"
    except (TypeError, ValueError):
        return "0"
