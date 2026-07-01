"""Idempotency-Key handling for write endpoints (Req §8.5).

The cached response is keyed by ``idempotency:{key}`` in Redis with a 24h TTL.
Replays return the stored response with ``Idempotency-Replayed: true``. Reusing
a key with a different request payload is a conflict (409).
"""

from __future__ import annotations

import hashlib
import json
import uuid
from typing import Any, cast

from django.core.cache import cache
from rest_framework.request import Request
from rest_framework.response import Response

from apps.common.exceptions import DomainValidationError, IdempotencyConflict

IDEMPOTENCY_HEADER = "Idempotency-Key"
IDEMPOTENCY_TTL_SECONDS = 24 * 60 * 60


def _is_uuid4(value: str) -> bool:
    try:
        return uuid.UUID(value).version == 4
    except (ValueError, AttributeError, TypeError):
        return False


def _fingerprint(request: Request) -> str:
    try:
        body = json.dumps(request.data, sort_keys=True, default=str)
    except (TypeError, ValueError):
        body = ""
    raw = f"{request.method}:{request.path}:{body}".encode()
    return hashlib.sha256(raw).hexdigest()


class IdempotencyMixin:
    """Mixin for ``CreateModelMixin``-style views.

    Set ``idempotency_required = True`` to make the header mandatory (returns 400
    when missing, per §8.5 for ``/payments``, ``/accounts``, ``/transfers``).
    """

    idempotency_required: bool = False

    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        key = request.headers.get(IDEMPOTENCY_HEADER)

        if not key:
            if self.idempotency_required:
                raise DomainValidationError(
                    f"{IDEMPOTENCY_HEADER} header is required for this endpoint.",
                    code="idempotency_key_required",
                    status=400,
                )
            return cast(Response, super().create(request, *args, **kwargs))  # type: ignore[misc]

        if not _is_uuid4(key):
            raise DomainValidationError(
                f"{IDEMPOTENCY_HEADER} must be a UUID v4.",
                code="invalid_idempotency_key",
                status=400,
            )

        cache_key = f"idempotency:{key}"
        fingerprint = _fingerprint(request)
        cached = cache.get(cache_key)
        if cached is not None:
            if cached.get("fingerprint") != fingerprint:
                raise IdempotencyConflict(
                    f"{IDEMPOTENCY_HEADER} already used with a different payload."
                )
            replay = Response(cached["body"], status=cached["status"])
            replay["Idempotency-Replayed"] = "true"
            return replay

        response = cast(Response, super().create(request, *args, **kwargs))  # type: ignore[misc]
        if 200 <= response.status_code < 300:
            cache.set(
                cache_key,
                {
                    "status": response.status_code,
                    "body": response.data,
                    "fingerprint": fingerprint,
                },
                timeout=IDEMPOTENCY_TTL_SECONDS,
            )
        return response
