"""Tests for the RFC 7807 exception handler (Req §8.1)."""

from __future__ import annotations

from rest_framework import exceptions as drf_exceptions
from rest_framework.test import APIRequestFactory

from apps.common.api.errors import exception_handler
from apps.common.exceptions import InsufficientFunds

factory = APIRequestFactory()


def _context() -> dict:
    return {"request": factory.post("/api/v1/payments")}


def test_domain_error_renders_problem_json() -> None:
    response = exception_handler(InsufficientFunds("Balance too low."), _context())
    assert response is not None
    assert response.status_code == 402
    # The header is applied at render time; check the configured content type.
    assert response.content_type == "application/problem+json"
    assert response.data["type"].endswith("/insufficient_funds")
    assert response.data["title"] == "Insufficient Funds"
    assert response.data["detail"] == "Balance too low."
    assert "trace_id" in response.data
    assert response["X-Trace-Id"] == response.data["trace_id"]


def test_validation_error_includes_field_errors() -> None:
    exc = drf_exceptions.ValidationError({"amount": ["This field is required."]})
    response = exception_handler(exc, _context())
    assert response is not None
    assert response.status_code == 400
    assert response.data["type"].endswith("/validation_error")
    assert response.data["errors"] == {"amount": ["This field is required."]}


def test_unhandled_exception_is_masked_as_500() -> None:
    response = exception_handler(RuntimeError("boom"), _context())
    assert response is not None
    assert response.status_code == 500
    assert response.data["detail"] == "An unexpected error occurred."
