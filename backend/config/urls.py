"""
Root URL configuration for Enterprise Knowledge Assistant.

Routes API endpoints to the appropriate app-level URL configurations
and serves media files during development.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def api_root(request) -> JsonResponse:
    """Health-check / API root endpoint."""
    return JsonResponse(
        {
            "service": "Enterprise Knowledge Assistant API",
            "version": "1.0.0",
            "status": "healthy",
            "endpoints": {
                "admin": "/admin/",
                "auth": "/api/auth/",
                "documents": "/api/documents/",
                "chat": "/api/chat/",
                "evaluation": "/api/evaluation/",
                "integrations": "/api/integrations/",
            },
        }
    )


urlpatterns = [
    # Health check
    path("", api_root, name="api-root"),
    # Django admin
    path("admin/", admin.site.urls),
    # API endpoints
    path("api/auth/", include("accounts.urls")),
    path("api/documents/", include("documents.urls")),
    path("api/chat/", include("chat.urls")),
    path("api/evaluation/", include("evaluation.urls")),
    path("api/integrations/", include("integrations.urls")),
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
