from __future__ import annotations

from django.contrib import admin

from apps.budgets.models import Budget


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "amount", "currency", "period", "status")
    list_filter = ("status", "period", "currency")
    search_fields = ("name", "user__email")
    readonly_fields = ("created_at", "updated_at", "version", "alert_level_sent")
