from matching.engine import engine_loaded, expected_model, get_engine

from .auth import home_url, role_of


def portal(request):
    if engine_loaded():
        e = get_engine()
        model = {"label": "Fine-tuned MiniLM" if e.is_finetuned else "Pretrained MiniLM",
                 "finetuned": e.is_finetuned, "device": e.device}
    else:
        _, is_ft = expected_model()
        model = {"label": "Fine-tuned MiniLM" if is_ft else "Pretrained MiniLM", "finetuned": is_ft, "device": None}
    user = request.user
    return {
        "ff_model": model,
        "ff_role": role_of(user),
        "ff_home": home_url(user) if user.is_authenticated else None,
    }
