from __future__ import annotations

from django.contrib import admin

from apps.outbox.models import OutboxEvent


@admin.register(OutboxEvent)
class OutboxEventAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "aggregate_type",
        "event_type",
        "status",
        "retry_count",
        "created_at",
    )
    list_filter = ("status", "event_type", "aggregate_type")
    search_fields = ("aggregate_id", "event_type")
    readonly_fields = ("created_at",)
