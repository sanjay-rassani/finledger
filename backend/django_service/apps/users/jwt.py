"""JWT issuance for mobile/third-party API clients (ADR 003).

15-minute access tokens, 7-day refresh tokens, HS256 signed with the Django
secret key. Refresh rotation issues a brand-new pair.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from django.conf import settings

from apps.common.exceptions import DomainError

ACCESS_TTL = timedelta(minutes=15)
REFRESH_TTL = timedelta(days=7)
ALGORITHM = "HS256"


class InvalidToken(DomainError):
    code = "invalid_token"
    title = "Invalid Token"
    status = 401


def _encode(sub: str, ttl: timedelta, token_type: str) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": sub,
        "type": token_type,
        "iat": now,
        "exp": now + ttl,
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, str(settings.SECRET_KEY), algorithm=ALGORITHM)


def issue_tokens(user_id: str) -> dict[str, Any]:
    return {
        "access": _encode(user_id, ACCESS_TTL, "access"),
        "refresh": _encode(user_id, REFRESH_TTL, "refresh"),
        "token_type": "Bearer",
        "expires_in": int(ACCESS_TTL.total_seconds()),
    }


def decode_token(token: str, expected_type: str) -> dict[str, Any]:
    try:
        data = jwt.decode(token, str(settings.SECRET_KEY), algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError as exc:
        raise InvalidToken("Token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise InvalidToken("Token is invalid.") from exc
    if data.get("type") != expected_type:
        raise InvalidToken(f"Expected a {expected_type} token.")
    return data
