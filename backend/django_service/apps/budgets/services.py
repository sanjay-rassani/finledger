"""Budget services: derived spend + threshold alerts (Req §3.7, §3.8)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from django.db.models import Q, Sum

from apps.budgets.models import Budget
from apps.common.money import Money
from apps.notifications import services as notification_services
from apps.transactions.models import Transaction


def spent(budget: Budget) -> Money:
    """Derived spend: posted expenses in the period (and sub-categories)."""
    qs = Transaction.objects.filter(
        user=budget.user,
        transaction_type=Transaction.Type.EXPENSE,
        status=Transaction.Status.POSTED,
        occurred_at__date__gte=budget.period_start,
        occurred_at__date__lte=budget.period_end,
    )
    if budget.category_id is not None:
        qs = qs.filter(
            Q(category_id=budget.category_id)
            | Q(category__parent_id=budget.category_id)
        )
    total = qs.aggregate(total=Sum("amount"))["total"] or Decimal("0")
    return Money(abs(total), budget.currency)


@dataclass(frozen=True)
class BudgetStatus:
    spent: Decimal
    limit: Decimal
    remaining: Decimal
    percent: Decimal
    exceeded: bool


def status(budget: Budget) -> BudgetStatus:
    used = spent(budget).amount
    limit = budget.amount
    remaining = limit - used
    percent = (used / limit) if limit > 0 else Decimal("0")
    return BudgetStatus(
        spent=used,
        limit=limit,
        remaining=remaining,
        percent=percent.quantize(Decimal("0.0001")),
        exceeded=used > limit,
    )


def check_alerts(budget: Budget) -> int | None:
    """Emit a notification when crossing the threshold / limit.

    Returns the new alert level fired (1 = threshold, 2 = exceeded), or None.
    Idempotent: only fires when the level increases.
    """
    st = status(budget)
    level = 0
    if st.exceeded:
        level = 2
    elif st.percent >= Decimal(budget.alert_threshold):
        level = 1

    if level <= budget.alert_level_sent:
        return None

    if level == 2:
        title = f"Budget '{budget.name}' exceeded"
        body = f"You've spent {st.spent} of {st.limit} {budget.currency}."
    else:
        title = f"Budget '{budget.name}' at {int(st.percent * 100)}%"
        body = f"You've used {st.spent} of {st.limit} {budget.currency}."

    notification_services.notify(
        user=budget.user,
        notification_type="budget.alert",
        title=title,
        body=body,
        metadata={"budget_id": str(budget.id), "level": level},
    )
    budget.alert_level_sent = level
    budget.save(update_fields=["alert_level_sent", "updated_at"])
    return level
