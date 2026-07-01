"""Seed deterministic demo data for local development (Req §12 seed data).

Idempotent: re-running updates/reuses the demo user and its data rather than
duplicating. Never run against production.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import Account
from apps.accounts.services import create_account
from apps.budgets.models import Budget
from apps.common.money import Money
from apps.exchange_rates import services as rate_services
from apps.goals.models import Goal
from apps.ledger import services as ledger_services
from apps.ledger.models import LedgerEntry
from apps.payments import services as payment_services
from apps.payments.models import Payment
from apps.transactions import services as txn_services
from apps.transactions.models import Category, Transaction
from apps.users.models import User
from apps.users.services import activate_user

DEMO_EMAIL = "demo@finledger.local"
DEMO_PASSWORD = "Demo-Pass-12345!"  # noqa: S105  # nosec B105 - local demo only


class Command(BaseCommand):
    help = "Seed deterministic demo data for local development."

    def handle(self, *args: Any, **options: Any) -> None:
        from django.conf import settings

        if not settings.DEBUG:
            raise CommandError("seed_demo refuses to run with DEBUG=False.")

        with transaction.atomic():
            user = self._user()
            checking = self._account(user, Account.AccountType.CHECKING, "USD")
            savings = self._account(user, Account.AccountType.SAVINGS, "USD")
            self._seed_ledger(checking, "5000.00")
            self._seed_ledger(savings, "12000.00")
            self._transactions(checking, user)
            self._budget(user)
            self._goal(user)
            self._payment(user, checking)
            rate_services.refresh_rates()

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded demo data. Login: {DEMO_EMAIL} / {DEMO_PASSWORD}"
            )
        )

    def _user(self) -> User:
        user = User.objects.filter(email=DEMO_EMAIL).first()
        if user is None:
            user = User.objects.create_user(
                email=DEMO_EMAIL,
                password=DEMO_PASSWORD,
                full_name="Demo User",
                display_currency="USD",
            )
            activate_user(user)
        return user

    def _account(self, user: User, account_type: str, currency: str) -> Account:
        existing = Account.objects.filter(
            user=user, account_type=account_type, currency=currency
        ).first()
        if existing:
            return existing
        return create_account(user=user, account_type=account_type, currency=currency)

    def _seed_ledger(self, account: Account, amount: str) -> None:
        if LedgerEntry.objects.filter(account=account).exists():
            return
        ledger_services.post_entry(
            account=account,
            entry_type=LedgerEntry.EntryType.CREDIT,
            amount=Money.of(amount, account.currency),
            occurred_at=datetime(2026, 1, 1, tzinfo=UTC),
        )

    def _transactions(self, account: Account, user: User) -> None:
        if Transaction.objects.filter(user=user).exists():
            return
        groceries, _ = Category.objects.get_or_create(name="Groceries")
        samples = [
            ("Whole Foods", "82.40", groceries),
            ("Shell Gas", "55.10", None),
            ("Netflix", "15.99", None),
        ]
        for merchant, amount, category in samples:
            txn = txn_services.create_transaction(
                account=account,
                user=user,
                amount=Money.of(amount, account.currency),
                transaction_type=Transaction.Type.EXPENSE,
                occurred_at=datetime(2026, 1, 10, tzinfo=UTC),
                merchant_name=merchant,
                category=category,
                autocategorize=False,
            )
            txn_services.post_transaction(txn)

    def _budget(self, user: User) -> None:
        groceries, _ = Category.objects.get_or_create(name="Groceries")
        Budget.objects.get_or_create(
            user=user,
            name="Monthly groceries",
            defaults={
                "category": groceries,
                "amount": Decimal("400.00"),
                "currency": "USD",
                "period": Budget.Period.MONTHLY,
                "period_start": datetime(2026, 1, 1, tzinfo=UTC).date(),
                "period_end": datetime(2026, 1, 31, tzinfo=UTC).date(),
            },
        )

    def _goal(self, user: User) -> None:
        Goal.objects.get_or_create(
            user=user,
            name="Emergency fund",
            defaults={
                "target_amount": Decimal("10000.00"),
                "current_amount": Decimal("2500.00"),
                "currency": "USD",
            },
        )

    def _payment(self, user: User, account: Account) -> None:
        key = f"seed:{user.id}:payment"
        if Payment.objects.filter(idempotency_key=key).exists():
            return
        payment = payment_services.create_payment(
            user=user,
            source_account=account,
            amount=Money.of("120.00", account.currency),
            payment_method=Payment.Method.CARD,
            idempotency_key=key,
        )
        payment_services.execute_payment(payment.id)
