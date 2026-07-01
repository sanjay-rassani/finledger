"""Transactional outbox (Req §5 reliable event publishing, §7.6 OutboxEvent).

Domain writes and the corresponding event are committed in the same DB
transaction. A poller relays ``pending`` events to handlers with retries and a
dead-letter terminal state.
"""

from __future__ import annotations

from django.db import models

from apps.common.models import UUIDModel

MAX_RETRIES = 5


class OutboxEvent(UUIDModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        PUBLISHED = "published", "Published"
        FAILED = "failed", "Failed"
        DEAD_LETTER = "dead_letter", "Dead Letter"

    aggregate_type = models.CharField(max_length=64)
    aggregate_id = models.UUIDField()
    event_type = models.CharField(max_length=128)
    payload = models.JSONField(default=dict)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PENDING
    )
    retry_count = models.PositiveSmallIntegerField(default=0)
    error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    next_retry_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "outbox_outboxevent"
        indexes = [
            models.Index(
                fields=["status", "created_at"], name="outbox_status_created_idx"
            ),
            models.Index(
                fields=["aggregate_type", "aggregate_id"],
                name="outbox_aggregate_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.event_type} [{self.status}]"
