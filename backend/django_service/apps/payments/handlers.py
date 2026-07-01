"""Outbox event handlers for payments (Req §5 idempotent handlers).

Recurring payments are implemented by reacting to ``payment.completed`` and
scheduling the next occurrence with a *deterministic* idempotency key, so
at-least-once delivery cannot create duplicates.
"""

from __future__ import annotations

import logging
from datetime import timedelta

from apps.common.exceptions import IdempotencyConflict
from apps.common.money import Money
from apps.outbox.models import OutboxEvent
from apps.outbox.services import handler
from apps.payments.models import Payment

logger = logging.getLogger(__name__)


@handler("payment.completed")
def schedule_next_recurrence(event: OutboxEvent) -> None:
    from apps.payments.services import create_payment

    payment = Payment.objects.select_related("source_account").get(
        pk=event.aggregate_id
    )
    recurrence = payment.metadata.get("recurrence") if payment.metadata else None
    if not recurrence:
        return

    every_days = int(recurrence.get("every_days", 0))
    if every_days <= 0:
        return

    seq = int(payment.metadata.get("recurrence_seq", 0)) + 1
    base = payment.scheduled_for or payment.created_at
    next_for = base + timedelta(days=every_days)
    next_metadata = {**payment.metadata, "recurrence_seq": seq}

    try:
        create_payment(
            user=payment.user,
            source_account=payment.source_account,
            destination_account=payment.destination_account,
            amount=Money(payment.amount, payment.currency),
            payment_method=payment.payment_method,
            idempotency_key=f"{payment.id}:recur:{seq}",
            scheduled_for=next_for,
            metadata=next_metadata,
        )
    except IdempotencyConflict:
        # Next occurrence already scheduled by a prior (re)delivery — fine.
        logger.info(
            "Recurrence already scheduled", extra={"payment_id": str(payment.id)}
        )
