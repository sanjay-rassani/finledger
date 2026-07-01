"""Budgets (Req §3.7 budgeting, §7.3 budget status).

The amount is a stored limit; *spend* is derived from posted expense
transactions in the period (no denormalised counter).
"""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.common.fields import CurrencyField, MoneyAmountField
from apps.common.models import TimestampedModel, UUIDModel, VersionedModel


class Budget(UUIDModel, TimestampedModel, VersionedModel):
    class Period(models.TextChoices):
        WEEKLY = "weekly", "Weekly"
        MONTHLY = "monthly", "Monthly"
        CUSTOM = "custom", "Custom"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        ARCHIVED = "archived", "Archived"

    STATUS_TRANSITIONS: dict[str, set[str]] = {
        Status.ACTIVE: {Status.ARCHIVED},
        Status.ARCHIVED: {Status.ACTIVE},
    }

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="budgets"
    )
    name = models.CharField(max_length=128)
    # Null category => an overall spending budget.
    category = models.ForeignKey(
        "transactions.Category",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="budgets",
    )
    amount = MoneyAmountField()
    currency = CurrencyField()
    period = models.CharField(max_length=16, choices=Period.choices)
    period_start = models.DateField()
    period_end = models.DateField()
    # Fraction (0-1) at which to alert; default 80%.
    alert_threshold = models.DecimalField(
        max_digits=4, decimal_places=3, default="0.800"
    )
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.ACTIVE
    )
    # Highest alert level already sent (0 none, 1 threshold, 2 exceeded).
    alert_level_sent = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = "budgets_budget"
        indexes = [
            models.Index(
                fields=["user", "-created_at"], name="budget_user_created_idx"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.amount} {self.currency})"
