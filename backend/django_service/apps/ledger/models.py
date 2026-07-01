"""Append-only ledger (Req §7.2, §7.6 LedgerEntry, ADR 004).

A ``LedgerEntry`` is written for every balance-changing event. Rows are
insert-only: updates are rejected at the model layer (and will be enforced with
a DB trigger/RLS in hardening). The ``transaction``/``payment`` foreign keys are
added additively in Checkpoints 1.4 / 1.5.
"""

from __future__ import annotations

from typing import Any

from django.core.validators import MinValueValidator
from django.db import models

from apps.common.fields import CurrencyField, MoneyAmountField
from apps.common.models import UUIDModel


class LedgerEntryError(Exception):
    """Raised on illegal ledger operations (e.g. attempting to mutate a row)."""


class LedgerEntry(UUIDModel):
    class EntryType(models.TextChoices):
        CREDIT = "credit", "Credit"
        DEBIT = "debit", "Debit"

    account = models.ForeignKey(
        "accounts.Account",
        on_delete=models.PROTECT,
        related_name="ledger_entries",
    )
    transaction = models.ForeignKey(
        "transactions.Transaction",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="ledger_entries",
    )
    payment = models.ForeignKey(
        "payments.Payment",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="ledger_entries",
    )
    entry_type = models.CharField(max_length=8, choices=EntryType.choices)
    # Always positive; direction is conveyed by entry_type (Req §7.6).
    amount = MoneyAmountField(validators=[MinValueValidator(0)])
    currency = CurrencyField()
    occurred_at = models.DateTimeField()
    # Insert-only; no updated_at by design (Req §7.6).
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ledger_ledgerentry"
        indexes = [
            models.Index(
                fields=["account", "-occurred_at"],
                name="ledger_acct_occurred_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.entry_type} {self.amount} {self.currency}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        # Enforce insert-only semantics (Req §7.2 append-only log).
        if not self._state.adding:
            raise LedgerEntryError("LedgerEntry rows are immutable (insert-only).")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> Any:
        raise LedgerEntryError("LedgerEntry rows cannot be deleted.")
