"""Notifications (Req §3.8 alerts, §7.6 Notification)."""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.common.models import UUIDModel


class Notification(UUIDModel):
    class Channel(models.TextChoices):
        IN_APP = "in_app", "In-app"
        EMAIL = "email", "Email"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SENT = "sent", "Sent"
        READ = "read", "Read"
        FAILED = "failed", "Failed"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    notification_type = models.CharField(max_length=64)
    channel = models.CharField(max_length=16, choices=Channel.choices)
    title = models.CharField(max_length=255)
    body = models.TextField(blank=True)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PENDING
    )
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "notifications_notification"
        indexes = [
            models.Index(
                fields=["user", "status", "-created_at"],
                name="notif_user_status_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.notification_type} -> {self.user_id} [{self.channel}]"
