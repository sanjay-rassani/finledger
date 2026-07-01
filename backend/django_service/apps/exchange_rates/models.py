"""Exchange rates (Req §7.6 ExchangeRate, §3.6 multi-currency)."""

from __future__ import annotations

from django.db import models

from apps.common.fields import CurrencyField
from apps.common.models import UUIDModel


class ExchangeRate(UUIDModel):
    base_currency = CurrencyField()
    quote_currency = CurrencyField()
    # FX rates need more precision than money; quote per 1 unit of base.
    rate = models.DecimalField(max_digits=24, decimal_places=12)
    source = models.CharField(max_length=64)
    fetched_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "exchange_rates_exchangerate"
        constraints = [
            models.UniqueConstraint(
                fields=["base_currency", "quote_currency", "fetched_at", "source"],
                name="uq_rate_pair_time_source",
            )
        ]
        indexes = [
            models.Index(
                fields=["base_currency", "quote_currency", "-fetched_at"],
                name="rate_pair_latest_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.base_currency}/{self.quote_currency}={self.rate} ({self.source})"
