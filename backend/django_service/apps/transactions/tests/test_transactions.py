"""Transaction service + endpoint tests (Req §3.3, §7.3, §7.6)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from django.core.exceptions import ValidationError
from rest_framework.test import APIClient

from apps.common.exceptions import InvalidStateTransition
from apps.common.money import Money
from apps.ledger import services as ledger_services
from apps.transactions import services
from apps.transactions.models import Category, Transaction
from tests.factories import AccountFactory, UserFactory

pytestmark = pytest.mark.django_db

OCCURRED = datetime(2026, 1, 15, 12, 0, tzinfo=UTC)


def _txn(account, user, amount="20.00", merchant="Acme", ttype="expense"):  # type: ignore[no-untyped-def]
    return services.create_transaction(
        account=account,
        user=user,
        amount=Money.of(amount, account.currency),
        transaction_type=ttype,
        occurred_at=OCCURRED,
        merchant_name=merchant,
    )


def test_duplicate_detection_flags_metadata() -> None:
    account = AccountFactory()
    _txn(account, account.user)
    dup = _txn(account, account.user)
    assert dup.metadata.get("possible_duplicate") is True


def test_auto_categorization() -> None:
    account = AccountFactory()
    txn = _txn(account, account.user, merchant="UBER trip 123")
    assert txn.category is not None
    assert txn.category.name == "Transport"


def test_post_transaction_writes_ledger_and_updates_balance() -> None:
    account = AccountFactory()
    income = _txn(account, account.user, amount="100.00", ttype="income")
    services.post_transaction(income)

    assert income.status == Transaction.Status.POSTED
    assert income.posted_at is not None
    assert ledger_services.compute_balance(account) == Money.of("100.00", "USD")


def test_invalid_status_transition_rejected() -> None:
    account = AccountFactory()
    txn = _txn(account, account.user)
    services.transition_status(txn, Transaction.Status.FAILED)
    with pytest.raises(InvalidStateTransition):
        services.post_transaction(txn)  # failed -> posted is illegal


def test_category_depth_enforced_in_model() -> None:
    root = Category.objects.create(name="Root")
    child = Category.objects.create(name="Child", parent=root)
    grandchild = Category(name="Grandchild", parent=child)
    with pytest.raises(ValidationError):
        grandchild.full_clean()


def test_csv_import_counts_rows_and_duplicates() -> None:
    account = AccountFactory(currency="USD")
    csv_text = (
        "occurred_at,amount,currency,merchant_name,description,transaction_type\n"
        "2026-01-01T00:00:00,12.50,USD,Coffee,latte,expense\n"
        "2026-01-01T00:00:00,12.50,USD,Coffee,latte,expense\n"
        "bad-date,abc,USD,Broken,row,expense\n"
    )
    result = services.import_transactions_from_csv(
        account=account, user=account.user, csv_text=csv_text
    )
    assert result.created == 2
    assert result.duplicates == 1
    assert len(result.errors) == 1


# --- endpoint tests --------------------------------------------------------


@pytest.fixture
def client_user():  # type: ignore[no-untyped-def]
    user = UserFactory()
    client = APIClient()
    client.force_authenticate(user=user)
    return client, user


def test_create_and_search_transactions(client_user) -> None:  # type: ignore[no-untyped-def]
    client, user = client_user
    account = AccountFactory(user=user)
    payload = {
        "account": str(account.id),
        "amount": "42.00",
        "currency": "USD",
        "transaction_type": "expense",
        "occurred_at": OCCURRED.isoformat(),
        "merchant_name": "Whole Foods Market",
    }
    created = client.post("/api/v1/transactions/", payload, format="json")
    assert created.status_code == 201

    found = client.get("/api/v1/transactions/?q=whole")
    assert found.status_code == 200
    assert len(found.json()["data"]) == 1

    none = client.get("/api/v1/transactions/?q=zzznotfound")
    assert len(none.json()["data"]) == 0


def test_create_rejects_foreign_account(client_user) -> None:  # type: ignore[no-untyped-def]
    client, _ = client_user
    other_account = AccountFactory()
    payload = {
        "account": str(other_account.id),
        "amount": "1.00",
        "currency": "USD",
        "transaction_type": "expense",
        "occurred_at": OCCURRED.isoformat(),
    }
    resp = client.post("/api/v1/transactions/", payload, format="json")
    assert resp.status_code == 400


def test_import_endpoint(client_user) -> None:  # type: ignore[no-untyped-def]
    client, user = client_user
    account = AccountFactory(user=user)
    csv_text = (
        "occurred_at,amount,currency,merchant_name,description,transaction_type\n"
        "2026-02-01T00:00:00,9.99,USD,Spotify,music,expense\n"
    )
    resp = client.post(
        "/api/v1/transactions/import/",
        {"account": str(account.id), "csv": csv_text},
        format="json",
    )
    assert resp.status_code == 202
    assert resp.json()["created"] == 1
