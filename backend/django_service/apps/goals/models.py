"""Savings goals (Req §3.7 goals, §7.3 goal status)."""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.common.fields import CurrencyField, MoneyAmountField
from apps.common.models import TimestampedModel, UUIDModel, VersionedModel


class Goal(UUIDModel, TimestampedModel, VersionedModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        ACHIEVED = "achieved", "Achieved"
        ABANDONED = "abandoned", "Abandoned"

    STATUS_TRANSITIONS: dict[str, set[str]] = {
        Status.ACTIVE: {Status.ACHIEVED, Status.ABANDONED},
        Status.ACHIEVED: set(),
        Status.ABANDONED: set(),
    }

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="goals"
    )
    name = models.CharField(max_length=128)
    target_amount = MoneyAmountField()
    current_amount = MoneyAmountField(default=0)
    currency = CurrencyField()
    target_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.ACTIVE
    )

    class Meta:
        db_table = "goals_goal"
        indexes = [
            models.Index(fields=["user", "-created_at"], name="goal_user_created_idx"),
        ]

    def __str__(self) -> str:
        return (
            f"{self.name} ({self.current_amount}/{self.target_amount} {self.currency})"
        )
