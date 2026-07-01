"""Payments & transfers (Req §7.6 Payment, §7.3 Payment status, §5 flow)."""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.common.fields import CurrencyField, MoneyAmountField
from apps.common.models import (
    SoftDeleteModel,
    TimestampedModel,
    UUIDModel,
    VersionedModel,
)


class Payment(UUIDModel, TimestampedModel, VersionedModel, SoftDeleteModel):
    class Method(models.TextChoices):
        INTERNAL_TRANSFER = "internal_transfer", "Internal Transfer"
        CARD = "card", "Card"
        BANK_TRANSFER = "bank_transfer", "Bank Transfer"
        WALLET = "wallet", "Wallet"

    class Status(models.TextChoices):
        # State machine (Req §7.3):
        # created -> pending -> processing -> completed | failed
        # pending -> cancelled ; processing -> failed ; completed -> reversed
        CREATED = "created", "Created"
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"
        REVERSED = "reversed", "Reversed"

    STATUS_TRANSITIONS: dict[str, set[str]] = {
        Status.CREATED: {Status.PENDING, Status.CANCELLED},
        Status.PENDING: {Status.PROCESSING, Status.CANCELLED},
        Status.PROCESSING: {Status.COMPLETED, Status.FAILED},
        Status.COMPLETED: {Status.REVERSED},
        Status.FAILED: set(),
        Status.CANCELLED: set(),
        Status.REVERSED: set(),
    }

    TERMINAL_STATUSES = {
        Status.COMPLETED,
        Status.FAILED,
        Status.CANCELLED,
        Status.REVERSED,
    }

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="payments"
    )
    source_account = models.ForeignKey(
        "accounts.Account",
        on_delete=models.PROTECT,
        related_name="outgoing_payments",
    )
    destination_account = models.ForeignKey(
        "accounts.Account",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="incoming_payments",
    )
    amount = MoneyAmountField()
    currency = CurrencyField()
    payment_method = models.CharField(max_length=32, choices=Method.choices)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.CREATED
    )
    # DB-level dedup backing the HTTP Idempotency-Key (Req §8.5).
    idempotency_key = models.CharField(max_length=64, unique=True)
    external_reference = models.CharField(max_length=255, blank=True)
    failure_reason = models.TextField(blank=True)
    scheduled_for = models.DateTimeField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "payments_payment"
        indexes = [
            models.Index(
                fields=["user", "-created_at"], name="payment_user_created_idx"
            ),
            models.Index(fields=["status"], name="payment_status_idx"),
            models.Index(fields=["scheduled_for"], name="payment_scheduled_idx"),
        ]

    def __str__(self) -> str:
        return f"Payment {self.amount} {self.currency} [{self.status}]"

    @property
    def is_transfer(self) -> bool:
        return self.destination_account_id is not None
