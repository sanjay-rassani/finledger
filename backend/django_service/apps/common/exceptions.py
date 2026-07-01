"""Domain exceptions (Req §7.3, §8.1).

These are raised by the service layer and rendered as RFC 7807 problem+json by
the DRF exception handler in ``apps.common.api.errors``. Each carries a stable
machine-readable ``code``, a human ``title``, and an HTTP ``status``.
"""

from __future__ import annotations

from typing import Any


class DomainError(Exception):
    """Base class for all domain-level errors."""

    code: str = "domain_error"
    title: str = "Domain Error"
    status: int = 400

    def __init__(
        self,
        detail: str | None = None,
        *,
        code: str | None = None,
        title: str | None = None,
        status: int | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        self.detail = detail or self.title
        if code is not None:
            self.code = code
        if title is not None:
            self.title = title
        if status is not None:
            self.status = status
        self.extra = extra or {}
        super().__init__(self.detail)


class InvalidStateTransition(DomainError):
    code = "invalid_state_transition"
    title = "Invalid State Transition"
    status = 409


class InsufficientFunds(DomainError):
    code = "insufficient_funds"
    title = "Insufficient Funds"
    status = 402


class CurrencyMismatch(DomainError):
    code = "currency_mismatch"
    title = "Currency Mismatch"
    status = 422


class OptimisticLockError(DomainError):
    code = "conflict"
    title = "Conflict"
    status = 409


class IdempotencyConflict(DomainError):
    code = "idempotency_conflict"
    title = "Idempotency Conflict"
    status = 409


class DomainValidationError(DomainError):
    code = "validation_error"
    title = "Validation Error"
    status = 422


class ResourceNotFound(DomainError):
    code = "not_found"
    title = "Not Found"
    status = 404
