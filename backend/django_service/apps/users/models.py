"""User identity model (Req §7.6 User, §7.3 User status, §7.5 timezone).

Implements the schema columns mandated in §7.6:
UUID PK, Argon2id password hash, timezone, display_currency, status,
mfa_enabled, optimistic-locking version, soft-delete, and UTC timestamps.

Argon2id is enforced globally via ``PASSWORD_HASHERS`` in settings (ADR 003).
"""

from __future__ import annotations

import uuid

from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import PermissionsMixin
from django.db import models

from apps.users.managers import UserManager


class User(AbstractBaseUser, PermissionsMixin):
    """Email-authenticated user (custom, replaces Django's default user)."""

    class Status(models.TextChoices):
        # State machine (Req §7.3):
        # pending_verification -> active -> suspended | deleted
        PENDING_VERIFICATION = "pending_verification", "Pending verification"
        ACTIVE = "active", "Active"
        SUSPENDED = "suspended", "Suspended"
        DELETED = "deleted", "Deleted"

    #: Allowed forward transitions, enforced at the service layer (Phase 1).
    STATUS_TRANSITIONS: dict[str, set[str]] = {
        Status.PENDING_VERIFICATION: {Status.ACTIVE, Status.DELETED},
        Status.ACTIVE: {Status.SUSPENDED, Status.DELETED},
        Status.SUSPENDED: {Status.ACTIVE, Status.DELETED},
        Status.DELETED: set(),
    }

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=255, blank=True)
    phone_number = models.CharField(max_length=32, blank=True)

    # IANA tz string, e.g. "Asia/Karachi" (Req §7.5).
    timezone = models.CharField(max_length=64, default="UTC")
    # ISO 4217 (Req §7.1, §7.6).
    display_currency = models.CharField(max_length=3, default="USD")

    status = models.CharField(
        max_length=32,
        choices=Status.choices,
        default=Status.PENDING_VERIFICATION,
    )
    mfa_enabled = models.BooleanField(default=False)
    # TOTP shared secret (base32); set during enrollment (Req §9 MFA).
    mfa_secret = models.CharField(max_length=64, blank=True, default="")

    # Optimistic locking (Req §7.6, §9).
    version = models.IntegerField(default=0)

    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    # Soft delete (Req §7.8).
    deleted_at = models.DateTimeField(null=True, blank=True, default=None)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()
    all_objects = models.Manager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        db_table = "users_user"
        verbose_name = "user"
        verbose_name_plural = "users"
        indexes = [
            models.Index(fields=["status"], name="user_status_idx"),
        ]

    def __str__(self) -> str:
        return self.email

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None
