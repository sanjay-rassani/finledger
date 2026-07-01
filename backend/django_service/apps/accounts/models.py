"""Account model (Req §7.6 Account, §7.3 Account status).

No stored ``balance`` column — balance is derived from ``LedgerEntry`` rows
(Req §7.2, ADR 004). Soft-deletable, optimistic-locked.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.common.fields import CurrencyField
from apps.common.models import (
    SoftDeleteModel,
    TimestampedModel,
    UUIDModel,
    VersionedModel,
)


class Account(UUIDModel, TimestampedModel, VersionedModel, SoftDeleteModel):
    class AccountType(models.TextChoices):
        CHECKING = "checking", "Checking"
        SAVINGS = "savings", "Savings"
        INVESTMENT = "investment", "Investment"
        WALLET = "wallet", "Wallet"

    class Status(models.TextChoices):
        # State machine (Req §7.3): active -> frozen | closed
        ACTIVE = "active", "Active"
        FROZEN = "frozen", "Frozen"
        CLOSED = "closed", "Closed"

    #: Allowed forward transitions, enforced at the service layer.
    STATUS_TRANSITIONS: dict[str, set[str]] = {
        Status.ACTIVE: {Status.FROZEN, Status.CLOSED},
        Status.FROZEN: {Status.ACTIVE, Status.CLOSED},
        Status.CLOSED: set(),
    }

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="accounts",
    )
    # Organization wiring lands in Phase 3 (multi-tenant); nullable for now.
    organization_id = models.UUIDField(null=True, blank=True)
    account_type = models.CharField(max_length=16, choices=AccountType.choices)
    currency = CurrencyField()
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.ACTIVE
    )
    # Nullable to distinguish "no external provider" from an empty string
    # (matches §7.6 schema: external_provider_id VARCHAR NULL).
    external_provider_id = models.CharField(  # noqa: DJ001
        max_length=255, null=True, blank=True
    )

    class Meta:
        db_table = "accounts_account"
        indexes = [
            models.Index(
                fields=["user", "-created_at"], name="account_user_created_idx"
            ),
            models.Index(fields=["status"], name="account_status_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.account_type} {self.currency} ({self.id})"

    @property
    def is_active(self) -> bool:
        return self.status == self.Status.ACTIVE
