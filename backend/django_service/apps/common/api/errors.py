"""RFC 7807 problem+json error handling for REST (Req §8.1)."""

from __future__ import annotations

import logging
import uuid
from typing import Any

from django.core.exceptions import PermissionDenied
from django.http import Http404
from rest_framework import exceptions as drf_exceptions
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from apps.common.exceptions import DomainError

logger = logging.getLogger(__name__)

PROBLEM_BASE_URI = "https://finledger.io/errors/"
PROBLEM_CONTENT_TYPE = "application/problem+json"


def _trace_id(context: dict[str, Any] | None) -> str:
    request = (context or {}).get("request")
    if request is not None:
        incoming = request.META.get("HTTP_X_TRACE_ID")
        if incoming:
            return str(incoming)
    return uuid.uuid4().hex


def _problem(
    *,
    code: str,
    title: str,
    status: int,
    detail: str,
    instance: str,
    trace_id: str,
    extra: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> Response:
    body: dict[str, Any] = {
        "type": f"{PROBLEM_BASE_URI}{code}",
        "title": title,
        "status": status,
        "detail": detail,
        "instance": instance,
        "trace_id": trace_id,
    }
    if extra:
        body.update(extra)
    response = Response(body, status=status, content_type=PROBLEM_CONTENT_TYPE)
    response["X-Trace-Id"] = trace_id
    for key, value in (headers or {}).items():
        response[key] = value
    return response


def exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """DRF exception handler returning RFC 7807 problem details."""
    request = context.get("request")
    instance = getattr(request, "path", "")
    trace_id = _trace_id(context)

    # 1) Domain errors raised by the service layer.
    if isinstance(exc, DomainError):
        return _problem(
            code=exc.code,
            title=exc.title,
            status=exc.status,
            detail=exc.detail,
            instance=instance,
            trace_id=trace_id,
            extra=exc.extra or None,
        )

    # 2) Normalise Django exceptions DRF would otherwise pass through.
    if isinstance(exc, Http404):
        exc = drf_exceptions.NotFound()
    elif isinstance(exc, PermissionDenied):
        exc = drf_exceptions.PermissionDenied()

    # 3) Let DRF build its standard response, then reshape to problem+json.
    drf_response = drf_exception_handler(exc, context)
    if drf_response is None:
        # Unhandled exception -> 500 (do not leak internals).
        logger.exception("Unhandled exception", extra={"trace_id": trace_id})
        return _problem(
            code="internal_error",
            title="Internal Server Error",
            status=500,
            detail="An unexpected error occurred.",
            instance=instance,
            trace_id=trace_id,
        )

    status = drf_response.status_code
    extra: dict[str, Any] = {}
    headers: dict[str, str] = {}
    detail_data = drf_response.data

    # Preserve rate-limit headers (Req §8.4).
    wait = getattr(exc, "wait", None)
    if isinstance(exc, drf_exceptions.Throttled) and wait is not None:
        retry_after = str(int(wait))
        headers["Retry-After"] = retry_after
        headers["X-RateLimit-Reset"] = retry_after

    if isinstance(exc, drf_exceptions.ValidationError):
        code, title = "validation_error", "Validation Error"
        detail = "One or more fields failed validation."
        extra["errors"] = detail_data
    else:
        code = getattr(exc, "default_code", "error") or "error"
        title = getattr(exc, "default_detail", "Error")
        if isinstance(detail_data, dict) and "detail" in detail_data:
            detail = str(detail_data["detail"])
        else:
            detail = str(detail_data)

    return _problem(
        code=code,
        title=str(title),
        status=status,
        detail=detail,
        instance=instance,
        trace_id=trace_id,
        extra=extra or None,
        headers=headers or None,
    )
