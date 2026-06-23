from __future__ import annotations

from django.apps import AppConfig


class ExchangeRatesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.exchange_rates"
    label = "exchange_rates"
