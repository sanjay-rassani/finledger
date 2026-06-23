"""Database-backed tests for the custom User model (Req §7.6, §7.8)."""

from __future__ import annotations

import uuid

import pytest

from apps.users.models import User

pytestmark = pytest.mark.django_db


def test_create_user_hashes_password() -> None:
    # The configured hasher (Argon2id) is asserted in the no-DB foundation test;
    # the test settings swap in a fast hasher, so here we verify the password is
    # hashed (not stored in clear) and round-trips.
    raw = "s3cret-pass!"
    user = User.objects.create_user(email="a@finledger.local", password=raw)
    assert user.password != raw
    assert user.check_password(raw)
    assert isinstance(user.id, uuid.UUID)


def test_new_user_defaults() -> None:
    user = User.objects.create_user(email="b@finledger.local", password="s3cret-pass!")
    assert user.status == User.Status.PENDING_VERIFICATION
    assert user.timezone == "UTC"
    assert user.display_currency == "USD"
    assert user.mfa_enabled is False
    assert user.version == 0
    assert user.deleted_at is None


def test_create_superuser_is_active_staff() -> None:
    admin = User.objects.create_superuser(
        email="root@finledger.local", password="s3cret-pass!"
    )
    assert admin.is_staff is True
    assert admin.is_superuser is True
    assert admin.status == User.Status.ACTIVE


def test_email_is_required() -> None:
    with pytest.raises(ValueError):
        User.objects.create_user(email="", password="x")


def test_soft_deleted_user_hidden_from_default_manager() -> None:
    user = User.objects.create_user(email="c@finledger.local", password="s3cret-pass!")
    from django.utils import timezone

    user.deleted_at = timezone.now()
    user.save(update_fields=["deleted_at"])

    assert not User.objects.filter(pk=user.pk).exists()
    assert User.all_objects.filter(pk=user.pk).exists()
