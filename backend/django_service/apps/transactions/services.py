"""Transaction domain services (Req §3.3, §7.3, §7.6)."""

from __future__ import annotations

import csv
import hashlib
import io
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation

from django.db import transaction as db_transaction
from django.utils import timezone

from apps.accounts.models import Account
from apps.common.money import Money
from apps.common.state_machine import assert_transition
from apps.ledger import services as ledger_services
from apps.ledger.models import LedgerEntry
from apps.transactions.models import Category, Transaction
from apps.users.models import User

# Minimal rule-based auto-categorization (full pipeline is Phase 2).
# merchant keyword (lowercased substring) -> category name.
DEFAULT_CATEGORY_RULES: dict[str, str] = {
    "uber": "Transport",
    "lyft": "Transport",
    "starbucks": "Food & Drink",
    "whole foods": "Groceries",
    "amazon": "Shopping",
    "netflix": "Subscriptions",
    "spotify": "Subscriptions",
}


def compute_dedupe_hash(
    *,
    account_id: object,
    amount: Decimal,
    currency: str,
    occurred_at: datetime,
    merchant_name: str,
) -> str:
    raw = "|".join(
        [
            str(account_id),
            f"{amount:.4f}",
            currency.upper(),
            occurred_at.date().isoformat(),
            merchant_name.strip().lower(),
        ]
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def auto_categorize(merchant_name: str) -> Category | None:
    name = merchant_name.lower()
    for keyword, category_name in DEFAULT_CATEGORY_RULES.items():
        if keyword in name:
            category, _ = Category.objects.get_or_create(
                name=category_name, defaults={"depth": 0}
            )
            return category
    return None


def create_transaction(
    *,
    account: Account,
    user: User,
    amount: Money,
    transaction_type: str,
    occurred_at: datetime,
    merchant_name: str = "",
    description: str = "",
    category: Category | None = None,
    metadata: dict | None = None,
    status: str = Transaction.Status.PENDING,
    autocategorize: bool = True,
) -> Transaction:
    dedupe_hash = compute_dedupe_hash(
        account_id=account.id,
        amount=amount.amount,
        currency=amount.currency,
        occurred_at=occurred_at,
        merchant_name=merchant_name,
    )
    is_duplicate = Transaction.objects.filter(
        account=account, dedupe_hash=dedupe_hash
    ).exists()

    if category is None and autocategorize and merchant_name:
        category = auto_categorize(merchant_name)

    meta = dict(metadata or {})
    if is_duplicate:
        meta["possible_duplicate"] = True

    return Transaction.objects.create(
        account=account,
        user=user,
        amount=amount.amount,
        currency=amount.currency,
        category=category,
        merchant_name=merchant_name,
        description=description,
        transaction_type=transaction_type,
        status=status,
        occurred_at=occurred_at,
        metadata=meta,
        dedupe_hash=dedupe_hash,
    )


def _entry_type_for(txn: Transaction) -> str:
    if txn.transaction_type == Transaction.Type.INCOME:
        return LedgerEntry.EntryType.CREDIT
    return LedgerEntry.EntryType.DEBIT


@db_transaction.atomic
def post_transaction(txn: Transaction) -> Transaction:
    """Transition a transaction to ``posted`` and write its ledger entry."""
    assert_transition(
        Transaction.STATUS_TRANSITIONS,
        txn.status,
        Transaction.Status.POSTED,
        entity="Transaction",
    )
    ledger_services.post_entry(
        account=txn.account,
        entry_type=_entry_type_for(txn),
        amount=Money(abs(txn.amount), txn.currency),
        occurred_at=txn.occurred_at,
        transaction=txn,
    )
    txn.status = Transaction.Status.POSTED
    txn.posted_at = timezone.now()
    txn.save(update_fields=["status", "posted_at", "updated_at"])
    return txn


def transition_status(txn: Transaction, target: str) -> Transaction:
    assert_transition(
        Transaction.STATUS_TRANSITIONS, txn.status, target, entity="Transaction"
    )
    txn.status = target
    txn.save(update_fields=["status", "updated_at"])
    return txn


@dataclass
class ImportResult:
    created: int = 0
    duplicates: int = 0
    errors: list[str] = field(default_factory=list)


def import_transactions_from_csv(
    *, account: Account, user: User, csv_text: str
) -> ImportResult:
    """Parse a CSV of transactions and create them (Req §3.3 CSV import).

    Expected columns: ``occurred_at, amount, currency, merchant_name,
    description, transaction_type``. Posted asynchronously via Celery in 1.6;
    this is the pure logic invoked by the task.
    """
    result = ImportResult()
    reader = csv.DictReader(io.StringIO(csv_text))
    for i, row in enumerate(reader, start=1):
        try:
            occurred_at = datetime.fromisoformat(row["occurred_at"])
            if timezone.is_naive(occurred_at):
                occurred_at = timezone.make_aware(occurred_at, UTC)
            amount = Money.of(
                Decimal(row["amount"]), row.get("currency", account.currency)
            )
            txn = create_transaction(
                account=account,
                user=user,
                amount=amount,
                transaction_type=row.get("transaction_type", Transaction.Type.EXPENSE),
                occurred_at=occurred_at,
                merchant_name=row.get("merchant_name", ""),
                description=row.get("description", ""),
                metadata={"source": "csv_import"},
            )
            if txn.metadata.get("possible_duplicate"):
                result.duplicates += 1
            result.created += 1
        except (KeyError, ValueError, InvalidOperation) as exc:
            result.errors.append(f"row {i}: {exc}")
    return result
