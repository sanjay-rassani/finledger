"""Notification services (Req §3.8)."""

from __future__ import annotations

import logging

from django.utils import timezone

from apps.notifications.models import Notification
from apps.notifications.providers import channel_for
from apps.users.models import User

logger = logging.getLogger(__name__)


def notify(
    *,
    user: User,
    notification_type: str,
    title: str,
    body: str = "",
    channels: list[str] | None = None,
    metadata: dict | None = None,
) -> list[Notification]:
    """Create and deliver a notification across one or more channels."""
    channels = channels or [Notification.Channel.IN_APP]
    created: list[Notification] = []
    for channel in channels:
        notification = Notification.objects.create(
            user=user,
            notification_type=notification_type,
            channel=channel,
            title=title,
            body=body,
            metadata=metadata or {},
        )
        try:
            channel_for(channel).send(notification)
        except Exception as exc:  # noqa: BLE001 - one channel failing must not abort
            notification.status = Notification.Status.FAILED
            notification.metadata = {**notification.metadata, "error": str(exc)}
            notification.save(update_fields=["status", "metadata"])
            logger.warning(
                "Notification delivery failed",
                extra={"id": str(notification.id), "channel": channel},
            )
        else:
            notification.status = Notification.Status.SENT
            notification.sent_at = timezone.now()
            notification.save(update_fields=["status", "sent_at"])
        created.append(notification)
    return created


def mark_read(notification: Notification) -> Notification:
    if notification.status != Notification.Status.READ:
        notification.status = Notification.Status.READ
        notification.read_at = timezone.now()
        notification.save(update_fields=["status", "read_at"])
    return notification


def mark_all_read(user: User) -> int:
    now = timezone.now()
    return (
        Notification.objects.filter(user=user)
        .exclude(status=Notification.Status.READ)
        .update(status=Notification.Status.READ, read_at=now)
    )
