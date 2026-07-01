"""TOTP unit tests (Req §9 MFA)."""

from __future__ import annotations

from apps.common import totp


def test_generated_code_verifies() -> None:
    secret = totp.generate_secret()
    code = totp.totp_now(secret)
    assert totp.verify(secret, code)


def test_wrong_code_rejected() -> None:
    secret = totp.generate_secret()
    assert not totp.verify(secret, "000000")


def test_clock_drift_within_window() -> None:
    secret = totp.generate_secret()
    at = 1_000_000.0
    prev_step = totp.totp_now(secret, at=at - totp.PERIOD)
    assert totp.verify(secret, prev_step, at=at, window=1)


def test_provisioning_uri_format() -> None:
    uri = totp.provisioning_uri("ABC123", "user@finledger.local")
    assert uri.startswith("otpauth://totp/")
    assert "secret=ABC123" in uri
