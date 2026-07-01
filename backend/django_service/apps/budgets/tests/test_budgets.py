"""Budget tests (Req §3.7, §3.8)."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.budgets import services
from apps.budgets.models import Budget
from apps.common.money import Money
from apps.notifications.models import Notification
from apps.transactions import services as txn_services
from apps.transactions.models import Category, Transaction
from tests.factories import AccountFactory

pytestmark = pytest.mark.django_db


def _budget(account, category=None, amount="100.00") -> Budget:
    return Budget.objects.create(
        user=account.user,
        name="Food",
        category=category,
        amount=Decimal(amount),
        currency=account.currency,
        period=Budget.Period.MONTHLY,
        period_start=date(2026, 1, 1),
        period_end=date(2026, 1, 31),
    )


def _post_expense(account, category, amount: str) -> None:
    txn = txn_services.create_transaction(
        account=account,
        user=account.user,
        amount=Money.of(amount, account.currency),
        transaction_type=Transaction.Type.EXPENSE,
        occurred_at=datetime(2026, 1, 15, tzinfo=UTC),
        category=category,
        autocategorize=False,
    )
    txn_services.post_transaction(txn)


def test_spent_is_derived_from_posted_expenses() -> None:
    account = AccountFactory()
    category = Category.objects.create(name="Groceries")
    budget = _budget(account, category)
    _post_expense(account, category, "30.00")
    _post_expense(account, category, "12.50")

    assert services.spent(budget) == Money.of("42.50", account.currency)


def test_status_reports_exceeded() -> None:
    account = AccountFactory()
    category = Category.objects.create(name="Groceries")
    budget = _budget(account, category, amount="40.00")
    _post_expense(account, category, "50.00")

    st = services.status(budget)
    assert st.exceeded is True
    assert st.remaining == Decimal("-10.0000")


def test_check_alerts_fires_once_per_level() -> None:
    account = AccountFactory()
    category = Category.objects.create(name="Groceries")
    budget = _budget(account, category, amount="100.00")
    _post_expense(account, category, "85.00")  # 85% >= 80% threshold

    assert services.check_alerts(budget) == 1
    assert services.check_alerts(budget) is None  # no repeat at same level
    assert (
        Notification.objects.filter(
            user=account.user, notification_type="budget.alert"
        ).count()
        == 1
    )

    _post_expense(account, category, "30.00")  # now exceeded
    assert services.check_alerts(budget) == 2


def test_budget_api_create_and_status() -> None:
    account = AccountFactory()
    client = APIClient()
    client.force_authenticate(user=account.user)

    resp = client.post(
        "/api/v1/budgets/",
        {
            "name": "Travel",
            "amount": "200.00",
            "currency": account.currency,
            "period": "monthly",
            "period_start": "2026-01-01",
            "period_end": "2026-01-31",
        },
        format="json",
    )
    assert resp.status_code == 201, resp.content
    budget_id = resp.json()["id"]

    status_resp = client.get(f"/api/v1/budgets/{budget_id}/status/")
    assert status_resp.status_code == 200
    assert status_resp.json()["exceeded"] is False
