"""Tamper-evident audit log (Req §7.4, §9 audit).

Each row is chained to its predecessor via ``hash = SHA256(prev_hash || payload)``.
Rows are insert-only (a DB trigger blocks UPDATE/DELETE; RLS hardening in Phase
3). Any mutation of historical rows breaks the chain and is detectable via
:func:`apps.audit.services.verify_chain`.
"""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.db import models

from apps.common.models import UUIDModel

GENESIS_HASH = "0" * 64


class AuditLogError(Exception):
    """Raised on illegal audit-log operations (mutation attempts)."""


class AuditLog(UUIDModel):
    # Monotonic ordering of the chain (assigned under an advisory lock).
    sequence = models.BigIntegerField(unique=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="audit_entries",
    )
    action = models.CharField(max_length=128)
    entity_type = models.CharField(max_length=64)
    entity_id = models.CharField(max_length=64)
    before_state = models.JSONField(null=True, blank=True)
    after_state = models.JSONField(null=True, blank=True)
    # {ip, user_agent, trace_id, ...}
    context = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    prev_hash = models.CharField(max_length=64)
    hash = models.CharField(max_length=64, unique=True)

    class Meta:
        db_table = "audit_auditlog"
        indexes = [
            models.Index(fields=["entity_type", "entity_id"], name="audit_entity_idx"),
            models.Index(fields=["-created_at"], name="audit_created_idx"),
        ]

    def __str__(self) -> str:
        return f"#{self.sequence} {self.action} {self.entity_type}:{self.entity_id}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        if not self._state.adding:
            raise AuditLogError("Audit log rows are immutable (insert-only).")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> Any:
        raise AuditLogError("Audit log rows cannot be deleted.")
