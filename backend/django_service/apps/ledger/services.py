"""Ledger domain services (Req §7.2, ADR 004).

Balance is *derived* by summing ledger entries; it is cached in Redis with a
short TTL to keep dashboard reads fast. A reconciliation routine validates the
cache against the computed value and flags drift.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from django.core.cache import cache
from django.db.models import Q, Sum

from apps.accounts.models import Account
from apps.common.exceptions import CurrencyMismatch
from apps.common.money import Money
from apps.ledger.models import LedgerEntry

if TYPE_CHECKING:
    from apps.payments.models import Payment
    from apps.transactions.models import Transaction

logger = logging.getLogger(__name__)

BALANCE_CACHE_TTL_SECONDS = 30


def balance_cache_key(account_id: object) -> str:
    return f"account_balance:{account_id}"


def compute_balance(account: Account) -> Money:
    """Authoritative balance = sum(credits) - sum(debits)."""
    agg = LedgerEntry.objects.filter(account=account).aggregate(
        credit=Sum("amount", filter=Q(entry_type=LedgerEntry.EntryType.CREDIT)),
        debit=Sum("amount", filter=Q(entry_type=LedgerEntry.EntryType.DEBIT)),
    )
    credit = agg["credit"] or Decimal("0")
    debit = agg["debit"] or Decimal("0")
    return Money(credit - debit, account.currency)


def get_balance(account: Account, *, use_cache: bool = True) -> Money:
    key = balance_cache_key(account.id)
    if use_cache:
        cached = cache.get(key)
        if cached is not None:
            return Money(Decimal(cached), account.currency)
    balance = compute_balance(account)
    cache.set(key, str(balance.amount), BALANCE_CACHE_TTL_SECONDS)
    return balance


def invalidate_balance(account_id: object) -> None:
    cache.delete(balance_cache_key(account_id))


def post_entry(
    *,
    account: Account,
    entry_type: str,
    amount: Money,
    occurred_at: datetime,
    transaction: Transaction | None = None,
    payment: Payment | None = None,
) -> LedgerEntry:
    """Append a ledger entry and invalidate the cached balance."""
    if amount.currency != account.currency:
        raise CurrencyMismatch(
            f"Entry currency {amount.currency} != account currency "
            f"{account.currency}."
        )
    if not amount.is_positive:
        raise CurrencyMismatch("Ledger entry amount must be positive.")

    entry = LedgerEntry.objects.create(
        account=account,
        transaction=transaction,
        payment=payment,
        entry_type=entry_type,
        amount=amount.amount,
        currency=amount.currency,
        occurred_at=occurred_at,
    )
    invalidate_balance(account.id)
    return entry


@dataclass(frozen=True)
class ReconciliationResult:
    account_id: str
    cached: Decimal | None
    computed: Decimal
    matched: bool


def reconcile_account(account: Account) -> ReconciliationResult:
    """Compare the cached balance to the computed one and alert on drift.

    Used by the background reconciliation job (wired to Celery in 1.6).
    """
    key = balance_cache_key(account.id)
    cached_raw = cache.get(key)
    cached = Decimal(cached_raw) if cached_raw is not None else None
    computed = compute_balance(account).amount

    matched = cached is None or cached == computed
    if not matched:
        logger.error(
            "Balance reconciliation mismatch",
            extra={
                "account_id": str(account.id),
                "cached": str(cached),
                "computed": str(computed),
            },
        )
        # Refresh the cache to the authoritative value.
        cache.set(key, str(computed), BALANCE_CACHE_TTL_SECONDS)
    return ReconciliationResult(
        account_id=str(account.id),
        cached=cached,
        computed=computed,
        matched=matched,
    )
