"""RFC 6238 TOTP / RFC 4226 HOTP (Req §9 MFA: TOTP, ADR 003).

Implemented without third-party deps to keep the supply chain small.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote

DIGITS = 6
PERIOD = 30


def generate_secret() -> str:
    """Return a base32 TOTP secret (160 bits)."""
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def _hotp(secret_b32: str, counter: int) -> str:
    padding = "=" * (-len(secret_b32) % 8)
    key = base64.b32decode(secret_b32 + padding)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(code % (10**DIGITS)).zfill(DIGITS)


def totp_now(secret: str, at: float | None = None) -> str:
    moment = time.time() if at is None else at
    return _hotp(secret, int(moment // PERIOD))


def verify(secret: str, code: str, at: float | None = None, window: int = 1) -> bool:
    """Verify ``code``, tolerating ``window`` steps of clock drift each side."""
    if not secret or not code:
        return False
    moment = time.time() if at is None else at
    counter = int(moment // PERIOD)
    candidate = code.strip().zfill(DIGITS)
    return any(
        hmac.compare_digest(_hotp(secret, counter + delta), candidate)
        for delta in range(-window, window + 1)
    )


def provisioning_uri(secret: str, account_name: str, issuer: str = "FinLedger") -> str:
    label = quote(f"{issuer}:{account_name}")
    return (
        f"otpauth://totp/{label}?secret={secret}"
        f"&issuer={quote(issuer)}&digits={DIGITS}&period={PERIOD}"
    )
