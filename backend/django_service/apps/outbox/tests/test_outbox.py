"""Outbox relay tests: publish, retry, dead-letter (Req §5)."""

from __future__ import annotations

import uuid

import pytest

from apps.outbox import services
from apps.outbox.models import MAX_RETRIES, OutboxEvent
from apps.outbox.services import process_event, record_event
from apps.outbox.tasks import poll_outbox

pytestmark = pytest.mark.django_db


def _event(event_type: str = "test.event") -> OutboxEvent:
    return record_event(
        aggregate_type="test",
        aggregate_id=uuid.uuid4(),
        event_type=event_type,
        payload={"hello": "world"},
    )


def test_poll_publishes_events_with_no_handlers() -> None:
    event = _event("test.unhandled")
    processed = poll_outbox()
    assert processed >= 1
    event.refresh_from_db()
    assert event.status == OutboxEvent.Status.PUBLISHED
    assert event.processed_at is not None


def test_handler_is_invoked() -> None:
    seen: list[str] = []

    @services.handler("test.handled")
    def _record(event: OutboxEvent) -> None:
        seen.append(str(event.id))

    event = _event("test.handled")
    process_event(event)
    assert seen == [str(event.id)]
    event.refresh_from_db()
    assert event.status == OutboxEvent.Status.PUBLISHED


def test_failing_handler_retries_then_dead_letters() -> None:
    @services.handler("test.boom")
    def _boom(event: OutboxEvent) -> None:
        raise RuntimeError("kaboom")

    event = _event("test.boom")
    # First failures go back to PENDING with backoff.
    process_event(event)
    event.refresh_from_db()
    assert event.status == OutboxEvent.Status.PENDING
    assert event.retry_count == 1
    assert event.next_retry_at is not None

    # Exhaust retries -> dead-letter.
    for _ in range(MAX_RETRIES):
        event.status = OutboxEvent.Status.PENDING
        event.save(update_fields=["status"])
        process_event(event)
        event.refresh_from_db()

    assert event.status == OutboxEvent.Status.DEAD_LETTER
    assert event.retry_count >= MAX_RETRIES
