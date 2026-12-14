from django import template

register = template.Library()


@register.filter
def bar_width(score):
    """Width of the score bar in percent: the cosine similarity itself, clipped to [0, 1]. No rescaling."""
    try:
        return f"{max(0.0, min(1.0, float(score))) * 100:.1f}"
    except (TypeError, ValueError):
        return "0"
