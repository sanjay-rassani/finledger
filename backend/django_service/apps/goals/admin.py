from __future__ import annotations

from django.contrib import admin

from apps.goals.models import Goal


@admin.register(Goal)
class GoalAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "user",
        "current_amount",
        "target_amount",
        "currency",
        "status",
    )
    list_filter = ("status", "currency")
    search_fields = ("name", "user__email")
    readonly_fields = ("created_at", "updated_at", "version")
