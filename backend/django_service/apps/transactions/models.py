"""Transactions & categories (Req §7.6 Transaction/Category, §7.3 status)."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.common.fields import CurrencyField, MoneyAmountField
from apps.common.models import TimestampedModel, UUIDModel

MAX_CATEGORY_DEPTH = 1  # depth 0 = root, depth 1 = sub-category (max 2 levels)


class Category(UUIDModel, TimestampedModel):
    name = models.CharField(max_length=128)
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="children",
    )
    depth = models.PositiveSmallIntegerField(default=0)
    system_category = models.BooleanField(default=False)

    class Meta:
        db_table = "transactions_category"
        verbose_name_plural = "categories"
        indexes = [models.Index(fields=["parent"], name="category_parent_idx")]

    def __str__(self) -> str:
        return self.name

    def clean(self) -> None:
        # Enforce max depth at the application layer; a DB trigger backs this up.
        if self.parent is not None and self.parent.parent_id is not None:
            raise ValidationError(
                {"parent": "Category nesting cannot exceed 2 levels."}
            )

    def save(self, *args: Any, **kwargs: Any) -> None:
        parent = self.parent
        self.depth = 0 if parent is None else parent.depth + 1
        if self.depth > MAX_CATEGORY_DEPTH:
            raise ValidationError("Category nesting too deep (max depth 2 levels).")
        super().save(*args, **kwargs)


class Transaction(UUIDModel, TimestampedModel):
    class Type(models.TextChoices):
        INCOME = "income", "Income"
        EXPENSE = "expense", "Expense"
        TRANSFER = "transfer", "Transfer"
        FEE = "fee", "Fee"

    class Status(models.TextChoices):
        # State machine (Req §7.3): pending -> posted | failed | reversed
        PENDING = "pending", "Pending"
        POSTED = "posted", "Posted"
        FAILED = "failed", "Failed"
        REVERSED = "reversed", "Reversed"

    STATUS_TRANSITIONS: dict[str, set[str]] = {
        Status.PENDING: {Status.POSTED, Status.FAILED},
        Status.POSTED: {Status.REVERSED},
        Status.FAILED: set(),
        Status.REVERSED: set(),
    }

    class Reconciliation(models.TextChoices):
        UNRECONCILED = "unreconciled", "Unreconciled"
        RECONCILED = "reconciled", "Reconciled"

    account = models.ForeignKey(
        "accounts.Account", on_delete=models.PROTECT, related_name="transactions"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="transactions"
    )
    amount = MoneyAmountField()
    currency = CurrencyField()
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
    )
    merchant_name = models.CharField(max_length=255, blank=True)
    description = models.CharField(max_length=512, blank=True)
    transaction_type = models.CharField(max_length=16, choices=Type.choices)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PENDING
    )
    reconciliation_status = models.CharField(
        max_length=16,
        choices=Reconciliation.choices,
        default=Reconciliation.UNRECONCILED,
    )
    occurred_at = models.DateTimeField()
    posted_at = models.DateTimeField(null=True, blank=True)
    # {source, import_id, raw_description, geo:{lat,lng}, merchant_category_code}
    metadata = models.JSONField(default=dict, blank=True)
    # Stable hash for duplicate detection (Req §3.3).
    dedupe_hash = models.CharField(max_length=64, blank=True, db_index=True)

    class Meta:
        db_table = "transactions_transaction"
        indexes = [
            models.Index(fields=["user", "-created_at"], name="txn_user_created_idx"),
            models.Index(
                fields=["account", "-occurred_at"], name="txn_acct_occurred_idx"
            ),
            models.Index(fields=["status"], name="txn_status_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.transaction_type} {self.amount} {self.currency}"
