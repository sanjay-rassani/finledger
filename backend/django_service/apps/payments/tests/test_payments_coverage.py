"""Additional payment tests to exercise validation, tasks & edge paths (≥90%)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from apps.accounts import services as account_services
from apps.common.exceptions import (
    DomainValidationError,
    InsufficientFunds,
    OptimisticLockError,
)
from apps.common.money import Money
from apps.ledger import services as ledger_services
from apps.ledger.models import LedgerEntry
from apps.payments import services
from apps.payments.models import Payment
from apps.payments.tasks import process_payment, process_scheduled_payments
from tests.factories import AccountFactory

pytestmark = pytest.mark.django_db


def _fund(account, amount: str) -> None:
    ledger_services.post_entry(
        account=account,
        entry_type=LedgerEntry.EntryType.CREDIT,
        amount=Money.of(amount, account.currency),
        occurred_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


def _create(source, amount="10.00", **kwargs) -> Payment:
    return services.create_payment(
        user=source.user,
        source_account=source,
        amount=Money.of(amount, source.currency),
        payment_method=Payment.Method.CARD,
        idempotency_key=str(uuid.uuid4()),
        **kwargs,
    )


def test_create_rejects_foreign_source_account() -> None:
    source = AccountFactory()
    other = AccountFactory()  # different user
    with pytest.raises(DomainValidationError):
        services.create_payment(
            user=other.user,
            source_account=source,
            amount=Money.of("5.00", source.currency),
            payment_method=Payment.Method.CARD,
            idempotency_key=str(uuid.uuid4()),
        )


def test_create_rejects_currency_mismatch() -> None:
    source = AccountFactory(currency="USD")
    with pytest.raises(DomainValidationError):
        services.create_payment(
            user=source.user,
            source_account=source,
            amount=Money.of("5.00", "EUR"),
            payment_method=Payment.Method.CARD,
            idempotency_key=str(uuid.uuid4()),
        )


def test_create_rejects_inactive_account() -> None:
    source = AccountFactory()
    account_services.freeze_account(source)
    source.refresh_from_db()
    with pytest.raises(DomainValidationError):
        _create(source)


def test_create_rejects_cross_currency_transfer() -> None:
    source = AccountFactory(currency="USD")
    destination = AccountFactory(currency="EUR")
    with pytest.raises(DomainValidationError):
        services.create_payment(
            user=source.user,
            source_account=source,
            amount=Money.of("5.00", "USD"),
            payment_method=Payment.Method.INTERNAL_TRANSFER,
            idempotency_key=str(uuid.uuid4()),
            destination_account=destination,
        )


def test_execute_on_terminal_payment_is_noop() -> None:
    source = AccountFactory()
    payment = _create(source)
    services.cancel_payment(payment)
    # Cancelled is terminal; executing returns without error.
    result = services.execute_payment(payment.id)
    assert result.status == Payment.Status.CANCELLED


def test_process_payment_task_completed_and_insufficient() -> None:
    funded = AccountFactory()
    _fund(funded, "100.00")
    ok = _create(funded, amount="40.00")
    assert process_payment(str(ok.id)) == Payment.Status.COMPLETED

    broke = AccountFactory()
    fail = _create(broke, amount="40.00")
    assert process_payment(str(fail.id)) == "failed:insufficient_funds"


def test_execute_payment_raises_insufficient() -> None:
    source = AccountFactory()
    payment = _create(source, amount="40.00")
    with pytest.raises(InsufficientFunds):
        services.execute_payment(payment.id)


def test_process_scheduled_payments_enqueues_due() -> None:
    source = AccountFactory()
    _fund(source, "100.00")
    past = datetime.now(UTC) - timedelta(minutes=5)
    _create(source, amount="10.00", scheduled_for=past)

    count = process_scheduled_payments()
    assert count == 1


def test_cancel_payment_optimistic_lock() -> None:
    source = AccountFactory()
    payment = _create(source)
    with pytest.raises(OptimisticLockError):
        services.cancel_payment(payment, expected_version=999)


def test_recurring_payment_schedules_next_occurrence() -> None:
    from apps.outbox.tasks import poll_outbox

    source = AccountFactory()
    _fund(source, "1000.00")
    first = _create(
        source,
        amount="25.00",
        metadata={"recurrence": {"every_days": 30}},
    )
    services.execute_payment(first.id)
    poll_outbox()  # dispatch payment.completed -> schedule_next_recurrence

    # A new pending payment with a deterministic recurrence key now exists.
    nxt = Payment.objects.filter(
        idempotency_key=f"{first.id}:recur:1", status=Payment.Status.PENDING
    ).first()
    assert nxt is not None
    assert nxt.scheduled_for is not None
    assert nxt.metadata["recurrence_seq"] == 1


def test_recurring_handler_ignores_non_recurring() -> None:
    from apps.payments.handlers import schedule_next_recurrence

    source = AccountFactory()
    _fund(source, "100.00")
    payment = _create(source, amount="10.00")
    services.execute_payment(payment.id)

    event = OutboxEventStub(aggregate_id=str(payment.id))
    schedule_next_recurrence(event)  # no recurrence metadata -> no-op
    assert Payment.objects.filter(source_account=source).count() == 1


class OutboxEventStub:
    def __init__(self, aggregate_id: str) -> None:
        self.aggregate_id = aggregate_id
