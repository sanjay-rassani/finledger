"""Payment service + endpoint tests (Req §5, §7.3, §8.5)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from rest_framework.test import APIClient

from apps.common.exceptions import (
    IdempotencyConflict,
    InsufficientFunds,
    InvalidStateTransition,
    OptimisticLockError,
)
from apps.common.money import Money
from apps.ledger import services as ledger_services
from apps.ledger.models import LedgerEntry
from apps.outbox.models import OutboxEvent
from apps.payments import services
from apps.payments.models import Payment
from tests.factories import AccountFactory, UserFactory

pytestmark = pytest.mark.django_db


def _fund(account, amount="100.00") -> None:  # type: ignore[no-untyped-def]
    ledger_services.post_entry(
        account=account,
        entry_type=LedgerEntry.EntryType.CREDIT,
        amount=Money.of(amount, account.currency),
        occurred_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


def _create(source, *, destination=None, amount="30.00", key=None):  # type: ignore[no-untyped-def]
    return services.create_payment(
        user=source.user,
        source_account=source,
        destination_account=destination,
        amount=Money.of(amount, source.currency),
        payment_method=Payment.Method.INTERNAL_TRANSFER,
        idempotency_key=key or str(uuid.uuid4()),
    )


def test_create_payment_writes_outbox_event() -> None:
    source = AccountFactory()
    payment = _create(source)
    assert payment.status == Payment.Status.PENDING
    assert OutboxEvent.objects.filter(
        aggregate_id=payment.id, event_type="payment.created"
    ).exists()


def test_execute_payment_posts_ledger_and_completes() -> None:
    source = AccountFactory()
    _fund(source, "100.00")
    payment = _create(source, amount="30.00")

    executed = services.execute_payment(payment.id)
    assert executed.status == Payment.Status.COMPLETED
    assert ledger_services.compute_balance(source) == Money.of("70.00", "USD")
    assert OutboxEvent.objects.filter(
        aggregate_id=payment.id, event_type="payment.completed"
    ).exists()


def test_execute_payment_insufficient_funds_fails() -> None:
    source = AccountFactory()  # unfunded
    payment = _create(source, amount="30.00")

    with pytest.raises(InsufficientFunds):
        services.execute_payment(payment.id)

    payment.refresh_from_db()
    assert payment.status == Payment.Status.FAILED
    assert OutboxEvent.objects.filter(
        aggregate_id=payment.id, event_type="payment.failed"
    ).exists()


def test_execute_is_idempotent() -> None:
    source = AccountFactory()
    _fund(source, "100.00")
    payment = _create(source, amount="30.00")
    services.execute_payment(payment.id)
    # Re-running does not double-post.
    services.execute_payment(payment.id)
    assert ledger_services.compute_balance(source) == Money.of("70.00", "USD")


def test_duplicate_idempotency_key_conflicts() -> None:
    source = AccountFactory()
    key = str(uuid.uuid4())
    _create(source, key=key)
    with pytest.raises(IdempotencyConflict):
        _create(source, key=key)


def test_transfer_moves_funds_between_accounts() -> None:
    user = UserFactory()
    source = AccountFactory(user=user)
    destination = AccountFactory(user=user)
    _fund(source, "100.00")

    payment = _create(source, destination=destination, amount="40.00")
    services.execute_payment(payment.id)

    assert ledger_services.compute_balance(source) == Money.of("60.00", "USD")
    assert ledger_services.compute_balance(destination) == Money.of("40.00", "USD")


def test_cancel_pending_payment() -> None:
    source = AccountFactory()
    payment = _create(source)
    cancelled = services.cancel_payment(payment)
    assert cancelled.status == Payment.Status.CANCELLED


def test_cannot_cancel_completed_payment() -> None:
    source = AccountFactory()
    _fund(source, "100.00")
    payment = _create(source, amount="30.00")
    services.execute_payment(payment.id)
    payment.refresh_from_db()
    with pytest.raises(InvalidStateTransition):
        services.cancel_payment(payment)


def test_optimistic_lock_conflict_on_cancel() -> None:
    source = AccountFactory()
    payment = _create(source)
    with pytest.raises(OptimisticLockError):
        services.cancel_payment(payment, expected_version=999)


# --- endpoint tests --------------------------------------------------------


@pytest.fixture
def client_user():  # type: ignore[no-untyped-def]
    user = UserFactory()
    client = APIClient()
    client.force_authenticate(user=user)
    return client, user


def test_payment_requires_idempotency_key(client_user) -> None:  # type: ignore[no-untyped-def]
    client, user = client_user
    source = AccountFactory(user=user)
    resp = client.post(
        "/api/v1/payments/",
        {
            "source_account": str(source.id),
            "amount": "10.00",
            "currency": "USD",
            "payment_method": "card",
        },
        format="json",
    )
    assert resp.status_code == 400
    assert resp.json()["type"].endswith("/idempotency_key_required")


def test_create_payment_executes_via_celery_eager(client_user) -> None:  # type: ignore[no-untyped-def]
    client, user = client_user
    source = AccountFactory(user=user)
    _fund(source, "100.00")
    resp = client.post(
        "/api/v1/payments/",
        {
            "source_account": str(source.id),
            "amount": "25.00",
            "currency": "USD",
            "payment_method": "card",
        },
        format="json",
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )
    assert resp.status_code == 201
    payment_id = resp.json()["id"]
    # CELERY_TASK_ALWAYS_EAGER -> execution ran inline; balance reflects debit.
    detail = client.get(f"/api/v1/payments/{payment_id}/")
    assert detail.json()["status"] == "completed"
    assert ledger_services.compute_balance(source) == Money.of("75.00", "USD")


def test_transfer_requires_destination(client_user) -> None:  # type: ignore[no-untyped-def]
    client, user = client_user
    source = AccountFactory(user=user)
    resp = client.post(
        "/api/v1/transfers/",
        {
            "source_account": str(source.id),
            "amount": "10.00",
            "currency": "USD",
            "payment_method": "internal_transfer",
        },
        format="json",
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )
    assert resp.status_code == 400
