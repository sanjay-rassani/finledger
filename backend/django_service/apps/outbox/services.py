"""Outbox relay: handler registry + event processing (Req §5)."""

from __future__ import annotations

import logging
import uuid
from collections import defaultdict
from collections.abc import Callable
from datetime import timedelta

from django.utils import timezone

from apps.outbox.models import MAX_RETRIES, OutboxEvent

logger = logging.getLogger(__name__)

EventHandler = Callable[[OutboxEvent], None]
_HANDLERS: dict[str, list[EventHandler]] = defaultdict(list)


def handler(event_type: str) -> Callable[[EventHandler], EventHandler]:
    """Register an (idempotent) handler for ``event_type``."""

    def decorator(fn: EventHandler) -> EventHandler:
        _HANDLERS[event_type].append(fn)
        return fn

    return decorator


def record_event(
    *,
    aggregate_type: str,
    aggregate_id: str | uuid.UUID,
    event_type: str,
    payload: dict,
) -> OutboxEvent:
    """Append an outbox event. MUST be called inside the domain transaction."""
    return OutboxEvent.objects.create(
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        event_type=event_type,
        payload=payload,
    )


def _backoff(retry_count: int) -> timedelta:
    # Exponential backoff: 2s, 4s, 8s, 16s, ...
    return timedelta(seconds=2**retry_count)


def dispatch(event: OutboxEvent) -> None:
    for fn in _HANDLERS.get(event.event_type, []):
        fn(event)


def process_event(event: OutboxEvent) -> None:
    """Run handlers for an event, applying retry/dead-letter semantics."""
    event.status = OutboxEvent.Status.PROCESSING
    event.save(update_fields=["status"])

    try:
        dispatch(event)
    except Exception as exc:  # noqa: BLE001 - relay must not crash on handler error
        event.retry_count += 1
        event.error = str(exc)
        if event.retry_count >= MAX_RETRIES:
            event.status = OutboxEvent.Status.DEAD_LETTER
            logger.error(
                "Outbox event moved to dead-letter",
                extra={"event_id": str(event.id), "event_type": event.event_type},
            )
        else:
            event.status = OutboxEvent.Status.PENDING
            event.next_retry_at = timezone.now() + _backoff(event.retry_count)
        event.save(update_fields=["status", "retry_count", "error", "next_retry_at"])
    else:
        event.status = OutboxEvent.Status.PUBLISHED
        event.processed_at = timezone.now()
        event.save(update_fields=["status", "processed_at"])
