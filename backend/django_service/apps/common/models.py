"""Shared abstract base models.

These encode cross-cutting data-architecture invariants from the requirements
so every bounded context inherits them consistently:

* UUID primary keys (Req §7.6 — all tables use ``UUID PK``).
* UTC ``TIMESTAMPTZ`` created/updated timestamps (Req §7.5).
* Optimistic-locking ``version`` column (Req §7.6, §9).
* Soft delete via ``deleted_at`` with a default manager that hides deleted rows
  (Req §7.8 — applies to ``User`` and ``Account`` only; financial records are
  never soft-deleted).
"""

from __future__ import annotations

import uuid
from typing import TypeVar

from django.db import models
from django.utils import timezone

_M = TypeVar("_M", bound=models.Model)


class UUIDModel(models.Model):
    """Base model with a UUID primary key."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class TimestampedModel(models.Model):
    """Adds UTC created/updated timestamps."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class VersionedModel(models.Model):
    """Adds an integer version column for optimistic locking (Req §9).

    The service layer is responsible for incrementing ``version`` inside the
    same transaction and rejecting stale writes; this just provides the column.
    """

    version = models.IntegerField(default=0)

    class Meta:
        abstract = True


class SoftDeleteQuerySet(models.QuerySet[_M]):
    def alive(self) -> SoftDeleteQuerySet[_M]:
        return self.filter(deleted_at__isnull=True)

    def dead(self) -> SoftDeleteQuerySet[_M]:
        return self.filter(deleted_at__isnull=False)


class SoftDeleteManager(models.Manager[_M]):
    """Default manager that excludes soft-deleted rows (Req §7.8)."""

    def get_queryset(self) -> SoftDeleteQuerySet[_M]:
        return SoftDeleteQuerySet(self.model, using=self._db).filter(
            deleted_at__isnull=True
        )


class SoftDeleteModel(models.Model):
    """Adds a ``deleted_at`` column and soft-delete semantics."""

    deleted_at = models.DateTimeField(null=True, blank=True, default=None)

    objects = SoftDeleteManager()
    all_objects = models.Manager()

    class Meta:
        abstract = True

    def soft_delete(self) -> None:
        self.deleted_at = timezone.now()
        self.save(update_fields=["deleted_at"])

    def restore(self) -> None:
        self.deleted_at = None
        self.save(update_fields=["deleted_at"])


class BaseModel(UUIDModel, TimestampedModel):
    """Convenience base: UUID PK + timestamps."""

    class Meta:
        abstract = True
