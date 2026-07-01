"""Payment domain services (Req §5 flow, §7.3 state machine, §8.5 idempotency)."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime

from django.db import IntegrityError
from django.db import transaction as db_transaction
from django.utils import timezone

from apps.accounts.models import Account
from apps.common.exceptions import (
    DomainValidationError,
    IdempotencyConflict,
    InsufficientFunds,
    OptimisticLockError,
)
from apps.common.money import Money
from apps.common.state_machine import assert_transition
from apps.ledger import services as ledger_services
from apps.ledger.models import LedgerEntry
from apps.outbox.services import record_event
from apps.payments.models import Payment
from apps.users.models import User

logger = logging.getLogger(__name__)


def _payload(payment: Payment) -> dict:
    return {
        "payment_id": str(payment.id),
        "user_id": str(payment.user_id),
        "source_account_id": str(payment.source_account_id),
        "destination_account_id": (
            str(payment.destination_account_id)
            if payment.destination_account_id
            else None
        ),
        "amount": str(payment.amount),
        "currency": payment.currency,
        "status": payment.status,
    }


@db_transaction.atomic
def create_payment(
    *,
    user: User,
    source_account: Account,
    amount: Money,
    payment_method: str,
    idempotency_key: str,
    destination_account: Account | None = None,
    scheduled_for: datetime | None = None,
    metadata: dict | None = None,
) -> Payment:
    """Create a pending payment and its outbox event in one transaction (§5)."""
    if source_account.user_id != user.id:
        raise DomainValidationError(
            "Source account does not belong to you.", status=403
        )
    if source_account.currency != amount.currency:
        raise DomainValidationError(
            "Payment currency must match the source account currency.", status=422
        )
    if not source_account.is_active:
        raise DomainValidationError(
            f"Source account is {source_account.status}; cannot create payment.",
            status=409,
        )
    if (
        destination_account is not None
        and destination_account.currency != amount.currency
    ):
        raise DomainValidationError(
            "Cross-currency transfers require FX (Phase 2).", status=422
        )

    try:
        payment = Payment.objects.create(
            user=user,
            source_account=source_account,
            destination_account=destination_account,
            amount=amount.amount,
            currency=amount.currency,
            payment_method=payment_method,
            status=Payment.Status.PENDING,
            idempotency_key=idempotency_key,
            scheduled_for=scheduled_for,
            metadata=metadata or {},
        )
    except IntegrityError as exc:
        raise IdempotencyConflict(
            "A payment with this idempotency key already exists."
        ) from exc

    record_event(
        aggregate_type="payment",
        aggregate_id=payment.id,
        event_type="payment.created",
        payload=_payload(payment),
    )
    return payment


def _transition(payment: Payment, target: str) -> None:
    assert_transition(
        Payment.STATUS_TRANSITIONS, payment.status, target, entity="Payment"
    )
    payment.status = target
    payment.version += 1


def execute_payment(payment_id: str | uuid.UUID) -> Payment:
    """Process a pending payment: funds check, ledger postings, completion (§5).

    Idempotent: re-running a completed/failed payment is a no-op. The PROCESSING
    transition, the failure path, and the success path each commit in their own
    transaction so that a raised :class:`InsufficientFunds` does not roll back
    the recorded failure state/event.
    """
    # 1) Claim the payment (lock + transition PENDING -> PROCESSING).
    with db_transaction.atomic():
        payment = Payment.objects.select_for_update().get(pk=payment_id)
        if payment.status in Payment.TERMINAL_STATUSES:
            return payment
        if payment.status != Payment.Status.PENDING:
            return payment
        _transition(payment, Payment.Status.PROCESSING)
        payment.save(update_fields=["status", "version", "updated_at"])

    amount = Money(payment.amount, payment.currency)
    balance = ledger_services.get_balance(payment.source_account, use_cache=False)

    # 2a) Insufficient funds -> commit FAILED + event, then raise.
    if balance < amount:
        with db_transaction.atomic():
            payment.status = Payment.Status.FAILED
            payment.version += 1
            payment.failure_reason = "Insufficient funds."
            payment.save(
                update_fields=["status", "version", "failure_reason", "updated_at"]
            )
            record_event(
                aggregate_type="payment",
                aggregate_id=payment.id,
                event_type="payment.failed",
                payload={**_payload(payment), "reason": "insufficient_funds"},
            )
        raise InsufficientFunds(
            "Insufficient funds in source account.",
            extra={"available": str(balance.amount), "required": str(amount.amount)},
        )

    # 2b) Post ledger entries and complete.
    with db_transaction.atomic():
        now = timezone.now()
        ledger_services.post_entry(
            account=payment.source_account,
            entry_type=LedgerEntry.EntryType.DEBIT,
            amount=amount,
            occurred_at=now,
            payment=payment,
        )
        destination = payment.destination_account
        if destination is not None:
            ledger_services.post_entry(
                account=destination,
                entry_type=LedgerEntry.EntryType.CREDIT,
                amount=amount,
                occurred_at=now,
                payment=payment,
            )
        _transition(payment, Payment.Status.COMPLETED)
        payment.save(update_fields=["status", "version", "updated_at"])
        record_event(
            aggregate_type="payment",
            aggregate_id=payment.id,
            event_type="payment.completed",
            payload=_payload(payment),
        )
    return payment


@db_transaction.atomic
def cancel_payment(payment: Payment, *, expected_version: int | None = None) -> Payment:
    locked = Payment.objects.select_for_update().get(pk=payment.pk)
    if expected_version is not None and locked.version != expected_version:
        raise OptimisticLockError(
            "Payment was modified concurrently; reload and retry.",
            extra={
                "expected_version": expected_version,
                "actual_version": locked.version,
            },
        )
    _transition(locked, Payment.Status.CANCELLED)
    locked.save(update_fields=["status", "version", "updated_at"])
    record_event(
        aggregate_type="payment",
        aggregate_id=locked.id,
        event_type="payment.cancelled",
        payload=_payload(locked),
    )
    return locked
