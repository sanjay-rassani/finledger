from __future__ import annotations

from typing import Any

from django.contrib import admin
from django.http import HttpRequest

from apps.ledger.models import LedgerEntry


@admin.register(LedgerEntry)
class LedgerEntryAdmin(admin.ModelAdmin):
    """Read-only: ledger entries are insert-only (Req §7.2)."""

    list_display = ("id", "account", "entry_type", "amount", "currency", "occurred_at")
    list_filter = ("entry_type", "currency")
    search_fields = ("id", "account__id")

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False
