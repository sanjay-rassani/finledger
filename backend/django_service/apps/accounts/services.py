"""Account domain services (Req §7.3 state machine, §9 optimistic locking)."""

from __future__ import annotations

from django.db import transaction

from apps.accounts.models import Account
from apps.common.exceptions import OptimisticLockError
from apps.common.state_machine import assert_transition
from apps.users.models import User


def create_account(
    *,
    user: User,
    account_type: str,
    currency: str,
    external_provider_id: str | None = None,
) -> Account:
    return Account.objects.create(
        user=user,
        account_type=account_type,
        currency=currency,
        external_provider_id=external_provider_id,
    )


@transaction.atomic
def transition_status(
    account: Account,
    target: str,
    *,
    expected_version: int | None = None,
) -> Account:
    """Move an account to ``target`` status with optimistic-lock protection.

    Invalid transitions raise ``InvalidStateTransition`` and are not persisted.
    A version mismatch raises ``OptimisticLockError`` (409).
    """
    locked = Account.objects.select_for_update().get(pk=account.pk)

    if expected_version is not None and locked.version != expected_version:
        raise OptimisticLockError(
            "Account was modified concurrently; reload and retry.",
            extra={
                "expected_version": expected_version,
                "actual_version": locked.version,
            },
        )

    assert_transition(
        Account.STATUS_TRANSITIONS, locked.status, target, entity="Account"
    )
    locked.status = target
    locked.version += 1
    locked.save(update_fields=["status", "version", "updated_at"])
    return locked


def freeze_account(account: Account, **kwargs: int) -> Account:
    return transition_status(account, Account.Status.FROZEN, **kwargs)


def unfreeze_account(account: Account, **kwargs: int) -> Account:
    return transition_status(account, Account.Status.ACTIVE, **kwargs)


def close_account(account: Account, **kwargs: int) -> Account:
    return transition_status(account, Account.Status.CLOSED, **kwargs)


def soft_delete_account(account: Account) -> None:
    account.soft_delete()
