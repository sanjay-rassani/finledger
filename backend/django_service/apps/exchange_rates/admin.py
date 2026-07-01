from __future__ import annotations

from django.contrib import admin

from apps.exchange_rates.models import ExchangeRate


@admin.register(ExchangeRate)
class ExchangeRateAdmin(admin.ModelAdmin):
    list_display = ("base_currency", "quote_currency", "rate", "source", "fetched_at")
    list_filter = ("source", "base_currency", "quote_currency")
    readonly_fields = ("created_at",)
