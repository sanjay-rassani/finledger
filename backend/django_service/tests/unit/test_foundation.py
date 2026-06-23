"""Phase 0 foundation tests that do not require a database."""

from __future__ import annotations

from django.conf import settings

from apps.users.models import User


def test_money_settings_are_decimal_safe() -> None:
    # ADR 002 / Req §7.1: NUMERIC(19,4) defaults, never float.
    assert settings.MONEY_MAX_DIGITS == 19
    assert settings.MONEY_DECIMAL_PLACES == 4
    assert settings.DEFAULT_DISPLAY_CURRENCY == "USD"


def test_argon2_is_preferred_password_hasher() -> None:
    # Req §7.6 / ADR 003. The test settings swap in a fast hasher, so assert
    # against the base configuration that ships to dev/prod.
    from config.settings import base

    assert base.PASSWORD_HASHERS[0].endswith("Argon2PasswordHasher")


def test_timestamps_stored_as_utc() -> None:
    # Req §7.5: system-wide UTC invariant.
    assert settings.USE_TZ is True
    assert settings.TIME_ZONE == "UTC"


def test_custom_user_model_is_wired() -> None:
    assert settings.AUTH_USER_MODEL == "users.User"


def test_user_status_state_machine_is_well_formed() -> None:
    # Req §7.3: terminal "deleted" state, no transitions out of it.
    assert User.STATUS_TRANSITIONS[User.Status.DELETED] == set()
    assert User.Status.ACTIVE in (
        User.STATUS_TRANSITIONS[User.Status.PENDING_VERIFICATION]
    )
    # Every target referenced is a valid status value.
    valid = set(User.Status.values)
    for targets in User.STATUS_TRANSITIONS.values():
        assert targets <= valid
