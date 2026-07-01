"""User identity services (Req §7.3 status SM, §9 MFA, password reset)."""

from __future__ import annotations

import secrets
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.core.cache import cache

from apps.common import totp
from apps.common.currencies import is_valid_currency
from apps.common.exceptions import DomainValidationError
from apps.common.state_machine import assert_transition
from apps.users.models import User

PASSWORD_RESET_TTL_SECONDS = 60 * 60  # 1 hour


def _validate_timezone(tz: str) -> None:
    try:
        ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise DomainValidationError(f"Unknown timezone: {tz!r}", status=422) from exc


def _validate_currency(code: str) -> None:
    if not is_valid_currency(code):
        raise DomainValidationError(f"Unsupported currency: {code!r}", status=422)


def register_user(
    *,
    email: str,
    password: str,
    full_name: str = "",
    timezone: str = "UTC",
    display_currency: str = "USD",
) -> User:
    _validate_timezone(timezone)
    _validate_currency(display_currency)
    if User.all_objects.filter(email__iexact=email).exists():
        raise DomainValidationError("Email already registered.", status=409)
    return User.objects.create_user(
        email=email,
        password=password,
        full_name=full_name,
        timezone=timezone,
        display_currency=display_currency.upper(),
        status=User.Status.PENDING_VERIFICATION,
    )


def transition_user_status(user: User, target: str) -> User:
    assert_transition(User.STATUS_TRANSITIONS, user.status, target, entity="User")
    user.status = target
    user.version += 1
    user.save(update_fields=["status", "version", "updated_at"])
    return user


def activate_user(user: User) -> User:
    return transition_user_status(user, User.Status.ACTIVE)


def update_profile(
    user: User,
    *,
    full_name: str | None = None,
    phone_number: str | None = None,
    timezone: str | None = None,
    display_currency: str | None = None,
) -> User:
    fields: list[str] = []
    if timezone is not None:
        _validate_timezone(timezone)
        user.timezone = timezone
        fields.append("timezone")
    if display_currency is not None:
        _validate_currency(display_currency)
        user.display_currency = display_currency.upper()
        fields.append("display_currency")
    if full_name is not None:
        user.full_name = full_name
        fields.append("full_name")
    if phone_number is not None:
        user.phone_number = phone_number
        fields.append("phone_number")
    if fields:
        user.save(update_fields=[*fields, "updated_at"])
    return user


# -- MFA (TOTP) -------------------------------------------------------------


def begin_mfa_enrollment(user: User) -> str:
    """Generate a TOTP secret and return the provisioning URI (QR payload)."""
    secret = totp.generate_secret()
    user.mfa_secret = secret
    user.save(update_fields=["mfa_secret", "updated_at"])
    return totp.provisioning_uri(secret, user.email)


def confirm_mfa(user: User, code: str) -> User:
    if not user.mfa_secret:
        raise DomainValidationError("MFA enrollment not started.", status=409)
    if not totp.verify(user.mfa_secret, code):
        raise DomainValidationError("Invalid MFA code.", status=401)
    user.mfa_enabled = True
    user.save(update_fields=["mfa_enabled", "updated_at"])
    return user


def disable_mfa(user: User, code: str) -> User:
    if not totp.verify(user.mfa_secret, code):
        raise DomainValidationError("Invalid MFA code.", status=401)
    user.mfa_enabled = False
    user.mfa_secret = ""
    user.save(update_fields=["mfa_enabled", "mfa_secret", "updated_at"])
    return user


def verify_mfa_code(user: User, code: str) -> bool:
    return totp.verify(user.mfa_secret, code)


# -- Password reset ---------------------------------------------------------


def request_password_reset(email: str) -> str | None:
    """Issue a reset token (stored in Redis). Returns the token (for delivery).

    Always behaves the same whether or not the email exists, to avoid user
    enumeration; the caller does not reveal the result.
    """
    user = User.objects.filter(email__iexact=email).first()
    if user is None:
        return None
    token = secrets.token_urlsafe(32)
    cache.set(f"pwreset:{token}", str(user.id), PASSWORD_RESET_TTL_SECONDS)
    return token


def confirm_password_reset(token: str, new_password: str) -> None:
    user_id = cache.get(f"pwreset:{token}")
    if not user_id:
        raise DomainValidationError("Invalid or expired reset token.", status=400)
    user = User.objects.filter(pk=user_id).first()
    if user is None:
        raise DomainValidationError("Invalid or expired reset token.", status=400)
    user.set_password(new_password)
    user.save(update_fields=["password", "updated_at"])
    cache.delete(f"pwreset:{token}")
