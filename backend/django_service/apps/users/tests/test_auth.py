"""Auth & identity endpoint/service tests (Req §8.6, §9, §7.3)."""

from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from apps.common import totp
from apps.common.exceptions import DomainValidationError, InvalidStateTransition
from apps.users import services
from apps.users.models import User

pytestmark = pytest.mark.django_db

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
ME_URL = "/api/v1/auth/me"
PASSWORD = "Sup3r-Secret-Pass!"


def _register(client: APIClient, email: str = "alice@finledger.local") -> dict:
    resp = client.post(
        REGISTER_URL,
        {"email": email, "password": PASSWORD, "full_name": "Alice"},
        format="json",
    )
    assert resp.status_code == 201, resp.content
    return resp.json()


def test_register_creates_active_user_with_hashed_password() -> None:
    client = APIClient()
    data = _register(client)
    user = User.objects.get(id=data["id"])
    assert user.status == User.Status.ACTIVE
    assert user.password != PASSWORD
    assert user.check_password(PASSWORD)


def test_login_starts_session_and_me_returns_profile() -> None:
    client = APIClient()
    _register(client)
    login = client.post(
        LOGIN_URL,
        {"email": "alice@finledger.local", "password": PASSWORD},
        format="json",
    )
    assert login.status_code == 200
    me = client.get(ME_URL)
    assert me.status_code == 200
    assert me.json()["email"] == "alice@finledger.local"


def test_login_with_bad_password_rejected() -> None:
    client = APIClient()
    _register(client)
    resp = client.post(
        LOGIN_URL,
        {"email": "alice@finledger.local", "password": "wrong"},
        format="json",
    )
    assert resp.status_code == 401


def test_profile_update_validates_currency_and_timezone() -> None:
    client = APIClient()
    _register(client)
    client.post(
        LOGIN_URL,
        {"email": "alice@finledger.local", "password": PASSWORD},
        format="json",
    )

    ok = client.patch(
        ME_URL, {"display_currency": "eur", "timezone": "Asia/Karachi"}, format="json"
    )
    assert ok.status_code == 200
    assert ok.json()["display_currency"] == "EUR"

    bad = client.patch(ME_URL, {"display_currency": "ZZZ"}, format="json")
    assert bad.status_code == 422


def test_mfa_enrollment_and_login_challenge() -> None:
    user = services.register_user(email="bob@finledger.local", password=PASSWORD)
    services.activate_user(user)
    uri = services.begin_mfa_enrollment(user)
    assert uri.startswith("otpauth://")
    user.refresh_from_db()
    services.confirm_mfa(user, totp.totp_now(user.mfa_secret))
    user.refresh_from_db()
    assert user.mfa_enabled

    client = APIClient()
    # Login without code is rejected once MFA is enabled.
    no_code = client.post(
        LOGIN_URL, {"email": "bob@finledger.local", "password": PASSWORD}, format="json"
    )
    assert no_code.status_code == 401

    with_code = client.post(
        LOGIN_URL,
        {
            "email": "bob@finledger.local",
            "password": PASSWORD,
            "mfa_code": totp.totp_now(user.mfa_secret),
        },
        format="json",
    )
    assert with_code.status_code == 200


def test_jwt_obtain_and_refresh() -> None:
    services.activate_user(
        services.register_user(email="carol@finledger.local", password=PASSWORD)
    )
    client = APIClient()
    obtain = client.post(
        "/api/v1/auth/token",
        {"email": "carol@finledger.local", "password": PASSWORD},
        format="json",
    )
    assert obtain.status_code == 200
    tokens = obtain.json()
    assert tokens["token_type"] == "Bearer"

    refreshed = client.post(
        "/api/v1/auth/token/refresh", {"refresh": tokens["refresh"]}, format="json"
    )
    assert refreshed.status_code == 200
    assert "access" in refreshed.json()


def test_password_reset_flow() -> None:
    services.activate_user(
        services.register_user(email="dave@finledger.local", password=PASSWORD)
    )
    token = services.request_password_reset("dave@finledger.local")
    assert token is not None

    new_password = "An0ther-Strong-Pass!"
    services.confirm_password_reset(token, new_password)

    user = User.objects.get(email="dave@finledger.local")
    assert user.check_password(new_password)


def test_password_reset_unknown_email_returns_none() -> None:
    assert services.request_password_reset("nobody@finledger.local") is None


def test_status_state_machine_rejects_illegal_transition() -> None:
    user = services.register_user(email="eve@finledger.local", password=PASSWORD)
    services.activate_user(user)
    services.transition_user_status(user, User.Status.DELETED)
    with pytest.raises(InvalidStateTransition):
        services.transition_user_status(user, User.Status.ACTIVE)


def test_duplicate_email_rejected() -> None:
    services.register_user(email="frank@finledger.local", password=PASSWORD)
    with pytest.raises(DomainValidationError):
        services.register_user(email="frank@finledger.local", password=PASSWORD)
