"""Outbox poller task (Req §5 relay)."""

from __future__ import annotations

from celery import shared_task
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.outbox.models import OutboxEvent
from apps.outbox.services import process_event


@shared_task(name="apps.outbox.tasks.poll_outbox")
def poll_outbox(limit: int = 100) -> int:
    """Relay pending outbox events. Returns the number processed.

    Uses ``SELECT ... FOR UPDATE SKIP LOCKED`` so concurrent workers never
    process the same row twice.
    """
    now = timezone.now()
    candidate_ids = list(
        OutboxEvent.objects.filter(status=OutboxEvent.Status.PENDING)
        .filter(Q(next_retry_at__isnull=True) | Q(next_retry_at__lte=now))
        .order_by("created_at")
        .values_list("id", flat=True)[:limit]
    )

    processed = 0
    for event_id in candidate_ids:
        with transaction.atomic():
            event = (
                OutboxEvent.objects.select_for_update(skip_locked=True)
                .filter(id=event_id, status=OutboxEvent.Status.PENDING)
                .first()
            )
            if event is None:
                continue
            process_event(event)
            processed += 1
    return processed
