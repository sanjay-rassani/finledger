"""Notification delivery channels (Req §3.8, §10 pluggable providers)."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod

from django.core.mail import send_mail

from apps.notifications.models import Notification

logger = logging.getLogger(__name__)


class NotificationChannel(ABC):
    @abstractmethod
    def send(self, notification: Notification) -> None:
        """Deliver the notification; raise on hard failure."""


class InAppChannel(NotificationChannel):
    """In-app notifications are persisted only; delivery is the DB write."""

    def send(self, notification: Notification) -> None:
        logger.debug("In-app notification stored", extra={"id": str(notification.id)})


class EmailChannel(NotificationChannel):
    """Email via Django's configured backend (console in dev, SMTP in prod)."""

    def send(self, notification: Notification) -> None:
        send_mail(
            subject=notification.title,
            message=notification.body,
            from_email=None,  # uses DEFAULT_FROM_EMAIL
            recipient_list=[notification.user.email],
            fail_silently=False,
        )


def channel_for(channel: str) -> NotificationChannel:
    channels: dict[str, NotificationChannel] = {
        Notification.Channel.IN_APP.value: InAppChannel(),
        Notification.Channel.EMAIL.value: EmailChannel(),
    }
    return channels[channel]
