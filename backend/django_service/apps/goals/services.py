"""Goal services: contributions, derived progress, status SM (Req §3.7)."""

from __future__ import annotations

from decimal import Decimal

from django.db import transaction as db_transaction

from apps.common.exceptions import DomainValidationError
from apps.common.money import Money
from apps.common.state_machine import assert_transition
from apps.goals.models import Goal
from apps.notifications import services as notification_services


def progress(goal: Goal) -> Decimal:
    target = Decimal(goal.target_amount)
    if target <= 0:
        return Decimal("0")
    ratio = Decimal(goal.current_amount) / target
    return ratio.quantize(Decimal("0.0001"))


@db_transaction.atomic
def contribute(goal: Goal, amount: Money) -> Goal:
    if amount.currency != goal.currency:
        raise DomainValidationError(
            "Contribution currency must match the goal currency.", status=422
        )
    if not amount.is_positive:
        raise DomainValidationError("Contribution must be positive.", status=422)

    locked = Goal.objects.select_for_update().get(pk=goal.pk)
    locked.current_amount = locked.current_amount + amount.amount
    fields = ["current_amount", "updated_at"]

    if (
        locked.current_amount >= locked.target_amount
        and locked.status == Goal.Status.ACTIVE
    ):
        locked.status = Goal.Status.ACHIEVED
        locked.version += 1
        fields += ["status", "version"]
        notification_services.notify(
            user=locked.user,
            notification_type="goal.achieved",
            title=f"Goal '{locked.name}' achieved!",
            body=(
                f"You reached your target of "
                f"{locked.target_amount} {locked.currency}."
            ),
            metadata={"goal_id": str(locked.id)},
        )

    locked.save(update_fields=fields)
    return locked


def transition_status(goal: Goal, target: str) -> Goal:
    assert_transition(Goal.STATUS_TRANSITIONS, goal.status, target, entity="Goal")
    goal.status = target
    goal.version += 1
    goal.save(update_fields=["status", "version", "updated_at"])
    return goal
