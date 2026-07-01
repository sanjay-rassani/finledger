"""Ledger background jobs (Req §7.2 reconciliation)."""

from __future__ import annotations

from celery import shared_task


@shared_task(name="apps.ledger.tasks.reconcile_all_accounts")
def reconcile_all_accounts() -> int:
    """Validate the cached balance of every account; return mismatch count."""
    from apps.accounts.models import Account
    from apps.ledger.services import reconcile_account

    mismatches = 0
    for account in Account.objects.all().iterator():
        if not reconcile_account(account).matched:
            mismatches += 1
    return mismatches
