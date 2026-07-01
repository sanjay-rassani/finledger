"""Ledger derivation, caching, reconciliation, and immutability (Req §7.2, §12)."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from django.core.cache import cache

from apps.common.exceptions import CurrencyMismatch
from apps.common.money import Money
from apps.ledger import services
from apps.ledger.models import LedgerEntry, LedgerEntryError
from tests.factories import AccountFactory

pytestmark = pytest.mark.django_db


def _post(account, entry_type, amount):  # type: ignore[no-untyped-def]
    return services.post_entry(
        account=account,
        entry_type=entry_type,
        amount=Money.of(amount, account.currency),
        occurred_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


def test_derived_balance_is_credits_minus_debits() -> None:
    account = AccountFactory()
    _post(account, LedgerEntry.EntryType.CREDIT, "100.00")
    _post(account, LedgerEntry.EntryType.CREDIT, "50.25")
    _post(account, LedgerEntry.EntryType.DEBIT, "30.25")

    assert services.compute_balance(account) == Money.of("120.00", "USD")


def test_balance_is_cached_and_invalidated_on_post() -> None:
    account = AccountFactory()
    _post(account, LedgerEntry.EntryType.CREDIT, "10.00")

    # Prime the cache.
    assert services.get_balance(account) == Money.of("10.00", "USD")
    assert cache.get(services.balance_cache_key(account.id)) == "10.0000"

    # Posting invalidates the cache; next read recomputes.
    _post(account, LedgerEntry.EntryType.CREDIT, "5.00")
    assert cache.get(services.balance_cache_key(account.id)) is None
    assert services.get_balance(account) == Money.of("15.00", "USD")


def test_post_entry_rejects_currency_mismatch() -> None:
    account = AccountFactory(currency="USD")
    with pytest.raises(CurrencyMismatch):
        services.post_entry(
            account=account,
            entry_type=LedgerEntry.EntryType.CREDIT,
            amount=Money.of("10", "EUR"),
            occurred_at=datetime(2026, 1, 1, tzinfo=UTC),
        )


def test_ledger_entries_are_immutable() -> None:
    account = AccountFactory()
    entry = _post(account, LedgerEntry.EntryType.CREDIT, "10.00")
    entry.amount = Decimal("999")
    with pytest.raises(LedgerEntryError):
        entry.save()
    with pytest.raises(LedgerEntryError):
        entry.delete()


def test_reconciliation_detects_drift() -> None:
    account = AccountFactory()
    _post(account, LedgerEntry.EntryType.CREDIT, "100.00")
    # Poison the cache with a wrong value.
    cache.set(services.balance_cache_key(account.id), "1.0000", 30)

    result = services.reconcile_account(account)
    assert result.matched is False
    assert result.computed == Decimal("100.0000")
    # Cache is corrected to the authoritative value.
    assert cache.get(services.balance_cache_key(account.id)) == "100.0000"
