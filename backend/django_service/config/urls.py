"""Root URL configuration.

Full REST routes land in Phase 1. Phase 0 wires the admin and a liveness probe
so the service is runnable and CI/health checks have something to hit.
"""

from __future__ import annotations

from django.contrib import admin
from django.http import HttpRequest, JsonResponse
from django.urls import include, path


def healthz(_request: HttpRequest) -> JsonResponse:
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz", healthz, name="healthz"),
    path("api/v1/", include("config.api_v1")),
]
