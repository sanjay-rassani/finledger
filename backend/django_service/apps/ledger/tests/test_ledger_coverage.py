"""Additional ledger tests for cache/reconciliation paths (≥90%)."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from django.core.cache import cache

from apps.common.exceptions import CurrencyMismatch
from apps.common.money import Money
from apps.ledger import services
from apps.ledger.models import LedgerEntry
from apps.ledger.tasks import reconcile_all_accounts
from tests.factories import AccountFactory

pytestmark = pytest.mark.django_db


def _credit(account, amount: str) -> None:
    services.post_entry(
        account=account,
        entry_type=LedgerEntry.EntryType.CREDIT,
        amount=Money.of(amount, account.currency),
        occurred_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


def test_get_balance_uses_cache_on_second_read() -> None:
    account = AccountFactory()
    _credit(account, "50.00")
    first = services.get_balance(account)  # computes + caches
    assert first == Money.of("50.00", account.currency)
    # Cached value is returned without recomputation.
    assert cache.get(services.balance_cache_key(account.id)) is not None
    assert services.get_balance(account) == first


def test_post_entry_rejects_non_positive_amount() -> None:
    account = AccountFactory()
    with pytest.raises(CurrencyMismatch):
        services.post_entry(
            account=account,
            entry_type=LedgerEntry.EntryType.CREDIT,
            amount=Money.of("0.00", account.currency),
            occurred_at=datetime(2026, 1, 1, tzinfo=UTC),
        )


def test_reconcile_detects_and_repairs_drift() -> None:
    account = AccountFactory()
    _credit(account, "100.00")
    # Poison the cache with a wrong value.
    cache.set(services.balance_cache_key(account.id), "999.0000", 30)

    result = services.reconcile_account(account)
    assert result.matched is False
    assert result.computed == Decimal("100.0000")
    # Cache was refreshed to the authoritative value.
    assert cache.get(services.balance_cache_key(account.id)) == "100.0000"


def test_reconcile_all_accounts_counts_mismatches() -> None:
    account = AccountFactory()
    _credit(account, "10.00")
    cache.set(services.balance_cache_key(account.id), "1.0000", 30)

    assert reconcile_all_accounts() >= 1
