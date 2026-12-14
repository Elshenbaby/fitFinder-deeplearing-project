from .engine import engine_loaded, expected_model, get_engine


def fitfinder(request):
    """Model badge for the header. Does not force the model to load (warm-up or the first search does that)."""
    if engine_loaded():
        e = get_engine()
        return {"ff_model_label": e.label, "ff_device": e.device, "ff_finetuned": e.is_finetuned}
    _, is_ft = expected_model()
    return {"ff_model_label": ("fine-tuned model (M3)" if is_ft else "pretrained model (M2)") + ", loading...",
            "ff_device": None, "ff_finetuned": is_ft}
