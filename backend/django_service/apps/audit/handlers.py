"""Audit handlers driven by the outbox (Req §7.4).

Payment lifecycle events are persisted to the tamper-evident audit chain. These
run in the outbox relay, so audit writes are decoupled from the request path.
"""

from __future__ import annotations

from apps.audit.services import append_audit
from apps.outbox.models import OutboxEvent
from apps.outbox.services import handler

_PAYMENT_EVENTS = (
    "payment.created",
    "payment.completed",
    "payment.failed",
    "payment.cancelled",
)


def _audit_payment(event: OutboxEvent) -> None:
    payload = event.payload or {}
    append_audit(
        action=event.event_type,
        entity_type="payment",
        entity_id=str(event.aggregate_id),
        actor_id=payload.get("user_id"),
        after=payload,
        context={"source": "outbox", "event_id": str(event.id)},
    )


for _event_type in _PAYMENT_EVENTS:
    handler(_event_type)(_audit_payment)
