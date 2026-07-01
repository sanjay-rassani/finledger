"""Notification tests (Req §3.8)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from django.core import mail
from rest_framework.test import APIClient

from apps.common.money import Money
from apps.ledger import services as ledger_services
from apps.ledger.models import LedgerEntry
from apps.notifications import services
from apps.notifications.models import Notification
from apps.outbox.tasks import poll_outbox
from apps.payments import services as payment_services
from apps.payments.models import Payment
from tests.factories import AccountFactory, UserFactory

pytestmark = pytest.mark.django_db


def test_notify_in_app_marks_sent() -> None:
    user = UserFactory()
    [notification] = services.notify(
        user=user, notification_type="test", title="Hello", body="World"
    )
    assert notification.status == Notification.Status.SENT
    assert notification.channel == Notification.Channel.IN_APP


def test_notify_email_sends_message() -> None:
    user = UserFactory()
    services.notify(
        user=user,
        notification_type="test",
        title="Subject",
        body="Body",
        channels=[Notification.Channel.EMAIL],
    )
    assert len(mail.outbox) == 1
    assert mail.outbox[0].subject == "Subject"
    assert user.email in mail.outbox[0].to


def test_mark_read_and_unread_count() -> None:
    user = UserFactory()
    services.notify(user=user, notification_type="t", title="a")
    services.notify(user=user, notification_type="t", title="b")

    client = APIClient()
    client.force_authenticate(user=user)
    assert client.get("/api/v1/notifications/unread-count/").json()["unread"] == 2

    client.post("/api/v1/notifications/read-all/")
    assert client.get("/api/v1/notifications/unread-count/").json()["unread"] == 0


def test_payment_completion_triggers_notification() -> None:
    source = AccountFactory()
    ledger_services.post_entry(
        account=source,
        entry_type=LedgerEntry.EntryType.CREDIT,
        amount=Money.of("100.00", source.currency),
        occurred_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    payment = payment_services.create_payment(
        user=source.user,
        source_account=source,
        amount=Money.of("10.00", source.currency),
        payment_method=Payment.Method.CARD,
        idempotency_key=str(uuid.uuid4()),
    )
    payment_services.execute_payment(payment.id)
    poll_outbox()

    assert Notification.objects.filter(
        user=source.user, notification_type="payment.completed"
    ).exists()


def test_notifications_are_user_scoped() -> None:
    user = UserFactory()
    other = UserFactory()
    services.notify(user=other, notification_type="t", title="not yours")

    client = APIClient()
    client.force_authenticate(user=user)
    assert client.get("/api/v1/notifications/").json()["data"] == []
