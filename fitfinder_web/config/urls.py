from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.templatetags.static import static as static_url
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    # Django admin pages ask for /favicon.ico; portal pages link the icon themselves.
    path("favicon.ico", RedirectView.as_view(url=static_url("portal/favicon.svg"), permanent=True)),
    path("admin/", admin.site.urls),
    path("", include("portal.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
