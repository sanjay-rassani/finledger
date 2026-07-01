from __future__ import annotations

from typing import Any

from django.contrib import admin
from django.http import HttpRequest

from apps.audit.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """Read-only tamper-evident log (Req §7.4)."""

    list_display = (
        "sequence",
        "action",
        "entity_type",
        "entity_id",
        "actor",
        "created_at",
    )
    list_filter = ("entity_type", "action")
    search_fields = ("entity_id", "action")

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False
