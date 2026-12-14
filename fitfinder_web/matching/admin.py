from django.contrib import admin

from .models import Application, Candidate, Job
from .services import prepare


class EmbeddedAdmin(admin.ModelAdmin):
    readonly_fields = ("skills", "embedding_model", "embedding_size", "source", "created_at", "updated_at")

    @admin.display(description="Embedding")
    def embedding_size(self, obj):
        v = obj.vector
        return f"{v.shape[0]} float32 values" if v is not None else "-"

    def save_model(self, request, obj, form, change):
        # Re-clean and re-embed when the text changes in the admin, so stored vectors always match the text.
        if not change or self.text_field in form.changed_data or obj.embedding is None:
            prepare(obj, self.text_field)
        super().save_model(request, obj, form, change)


@admin.register(Candidate)
class CandidateAdmin(EmbeddedAdmin):
    text_field = "cv_text"
    list_display = ("name", "category", "source", "embedding_model", "created_at")
    list_filter = ("category", "source", "embedding_model")
    search_fields = ("name", "category", "cv_text")


@admin.register(Job)
class JobAdmin(EmbeddedAdmin):
    text_field = "description"
    list_display = ("title", "company", "category", "is_active", "owner", "source", "created_at")
    list_filter = ("is_active", "category", "source", "embedding_model")
    search_fields = ("title", "company", "description")


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("candidate", "job", "status", "origin", "updated_at")
    list_filter = ("status", "origin")
    search_fields = ("candidate__name", "job__title", "job__company")
    raw_id_fields = ("job", "candidate")
