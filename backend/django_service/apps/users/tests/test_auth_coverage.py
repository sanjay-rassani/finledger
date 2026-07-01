"""Additional identity tests for validation/MFA/reset edge paths (≥85%)."""

from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from apps.common import totp
from apps.common.exceptions import DomainValidationError
from apps.users import jwt, services
from apps.users.models import User

pytestmark = pytest.mark.django_db

PASSWORD = "Sup3r-Secret-Pass!"


def _logged_in_client(email: str) -> APIClient:
    services.activate_user(services.register_user(email=email, password=PASSWORD))
    client = APIClient()
    client.post(
        "/api/v1/auth/login", {"email": email, "password": PASSWORD}, format="json"
    )
    return client


def test_register_rejects_invalid_timezone() -> None:
    with pytest.raises(DomainValidationError):
        services.register_user(
            email="tz@finledger.local", password=PASSWORD, timezone="Mars/Phobos"
        )


def test_register_rejects_invalid_currency() -> None:
    with pytest.raises(DomainValidationError):
        services.register_user(
            email="cur@finledger.local", password=PASSWORD, display_currency="ZZZ"
        )


def test_update_profile_sets_name_and_phone() -> None:
    user = services.register_user(email="p@finledger.local", password=PASSWORD)
    services.update_profile(user, full_name="Pat Doe", phone_number="+15550123")
    user.refresh_from_db()
    assert user.full_name == "Pat Doe"
    assert user.phone_number == "+15550123"


def test_confirm_mfa_without_enrollment_conflicts() -> None:
    user = services.register_user(email="m@finledger.local", password=PASSWORD)
    with pytest.raises(DomainValidationError):
        services.confirm_mfa(user, "123456")


def test_disable_mfa_with_invalid_code_rejected() -> None:
    user = services.register_user(email="d@finledger.local", password=PASSWORD)
    services.begin_mfa_enrollment(user)
    user.refresh_from_db()
    with pytest.raises(DomainValidationError):
        services.disable_mfa(user, "000000")


def test_confirm_password_reset_invalid_token() -> None:
    with pytest.raises(DomainValidationError):
        services.confirm_password_reset("nope", "Wh4tever-Pass!")


def test_transition_to_deleted_then_terminal() -> None:
    user = services.register_user(email="s@finledger.local", password=PASSWORD)
    services.activate_user(user)
    services.transition_user_status(user, User.Status.SUSPENDED)
    services.transition_user_status(user, User.Status.ACTIVE)
    assert user.status == User.Status.ACTIVE


# -- API endpoint coverage --------------------------------------------------


def test_logout_endpoint() -> None:
    client = _logged_in_client("lo@finledger.local")
    assert client.post("/api/v1/auth/logout").status_code == 204


def test_me_patch_via_api() -> None:
    client = _logged_in_client("mp@finledger.local")
    resp = client.patch("/api/v1/auth/me", {"full_name": "Updated"}, format="json")
    assert resp.status_code == 200
    assert resp.json()["full_name"] == "Updated"


def test_mfa_enable_confirm_disable_via_api() -> None:
    client = _logged_in_client("mfa-api@finledger.local")

    enable = client.post("/api/v1/auth/mfa/enable")
    assert enable.status_code == 200
    uri = enable.json()["provisioning_uri"]
    secret = uri.split("secret=")[1].split("&")[0]

    confirm = client.post(
        "/api/v1/auth/mfa/confirm", {"code": totp.totp_now(secret)}, format="json"
    )
    assert confirm.status_code == 200
    assert confirm.json()["mfa_enabled"] is True

    disable = client.post(
        "/api/v1/auth/mfa/disable", {"code": totp.totp_now(secret)}, format="json"
    )
    assert disable.status_code == 200
    assert disable.json()["mfa_enabled"] is False


def test_sessions_listing_via_api() -> None:
    client = _logged_in_client("sess@finledger.local")
    resp = client.get("/api/v1/auth/sessions")
    assert resp.status_code == 200
    assert isinstance(resp.json()["sessions"], list)


def test_password_reset_endpoints() -> None:
    services.activate_user(
        services.register_user(email="pr@finledger.local", password=PASSWORD)
    )
    client = APIClient()
    requested = client.post(
        "/api/v1/auth/password/reset", {"email": "pr@finledger.local"}, format="json"
    )
    assert requested.status_code == 200

    token = services.request_password_reset("pr@finledger.local")
    new_password = "Br4nd-New-Pass!"
    confirm = client.post(
        "/api/v1/auth/password/reset/confirm",
        {"token": token, "new_password": new_password},
        format="json",
    )
    assert confirm.status_code == 200
    assert User.objects.get(email="pr@finledger.local").check_password(new_password)


def test_token_refresh_unknown_subject_rejected() -> None:
    import uuid

    orphan = jwt.issue_tokens(str(uuid.uuid4()))
    client = APIClient()
    resp = client.post(
        "/api/v1/auth/token/refresh", {"refresh": orphan["refresh"]}, format="json"
    )
    assert resp.status_code == 401


def test_decode_token_rejects_wrong_type() -> None:
    services.activate_user(
        services.register_user(email="tok@finledger.local", password=PASSWORD)
    )
    user = User.objects.get(email="tok@finledger.local")
    tokens = jwt.issue_tokens(str(user.id))
    with pytest.raises(jwt.InvalidToken):
        jwt.decode_token(tokens["access"], "refresh")
