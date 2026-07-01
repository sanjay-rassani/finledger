"""Notification triggers driven by the outbox (Req §3.8 event triggers)."""

from __future__ import annotations

from apps.notifications.services import notify
from apps.outbox.models import OutboxEvent
from apps.outbox.services import handler
from apps.users.models import User


def _user(event: OutboxEvent) -> User | None:
    user_id = (event.payload or {}).get("user_id")
    if not user_id:
        return None
    return User.objects.filter(pk=user_id).first()


@handler("payment.completed")
def notify_payment_completed(event: OutboxEvent) -> None:
    user = _user(event)
    if user is None:
        return
    payload = event.payload
    notify(
        user=user,
        notification_type="payment.completed",
        title="Payment completed",
        body=f"Your payment of {payload['amount']} {payload['currency']} completed.",
        metadata={"payment_id": payload.get("payment_id")},
    )


@handler("payment.failed")
def notify_payment_failed(event: OutboxEvent) -> None:
    user = _user(event)
    if user is None:
        return
    payload = event.payload
    notify(
        user=user,
        notification_type="payment.failed",
        title="Payment failed",
        body=f"Your payment of {payload['amount']} {payload['currency']} failed.",
        metadata={"payment_id": payload.get("payment_id")},
    )
