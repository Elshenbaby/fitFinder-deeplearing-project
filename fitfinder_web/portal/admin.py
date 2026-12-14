from django.contrib import admin

from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "company", "is_demo")
    list_filter = ("role", "is_demo")
    search_fields = ("user__username", "user__email", "company")
    raw_id_fields = ("user",)
