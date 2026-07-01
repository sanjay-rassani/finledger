"""Audit hash-chain tests (Req §7.4)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from django.db import InternalError, ProgrammingError, connection, transaction
from rest_framework.test import APIClient

from apps.audit.models import GENESIS_HASH, AuditLog, AuditLogError
from apps.audit.services import append_audit, verify_chain
from apps.common.money import Money
from apps.ledger import services as ledger_services
from apps.ledger.models import LedgerEntry
from apps.outbox.tasks import poll_outbox
from apps.payments import services as payment_services
from apps.payments.models import Payment
from tests.factories import AccountFactory, UserFactory

pytestmark = pytest.mark.django_db


def _append(action: str = "test.action") -> AuditLog:
    return append_audit(
        action=action,
        entity_type="thing",
        entity_id=str(uuid.uuid4()),
        after={"k": "v"},
    )


def test_chain_links_and_verifies() -> None:
    first = _append("a")
    second = _append("b")
    assert first.prev_hash == GENESIS_HASH
    assert second.prev_hash == first.hash

    result = verify_chain()
    assert result.valid is True
    assert result.checked == 2


def test_verify_detects_forged_row() -> None:
    _append("a")
    last = _append("b")
    # Insert a forged row directly (insert is allowed; UPDATE/DELETE are not).
    AuditLog.objects.create(
        sequence=last.sequence + 1,
        action="tampered",
        entity_type="thing",
        entity_id="x",
        context={},
        prev_hash=last.hash,
        hash="deadbeef" * 8,
    )
    result = verify_chain()
    assert result.valid is False
    assert result.broken_sequence == last.sequence + 1


def test_model_guard_blocks_update() -> None:
    entry = _append()
    entry.action = "changed"
    with pytest.raises(AuditLogError):
        entry.save()
    with pytest.raises(AuditLogError):
        entry.delete()


def test_db_trigger_blocks_raw_update() -> None:
    _append()
    with (
        pytest.raises((InternalError, ProgrammingError)),
        transaction.atomic(),
        connection.cursor() as cursor,
    ):
        cursor.execute("UPDATE audit_auditlog SET action = 'hax'")


def test_payment_events_are_audited() -> None:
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
        amount=Money.of("30.00", source.currency),
        payment_method=Payment.Method.CARD,
        idempotency_key=str(uuid.uuid4()),
    )
    payment_services.execute_payment(payment.id)

    poll_outbox()

    actions = set(
        AuditLog.objects.filter(entity_id=str(payment.id)).values_list(
            "action", flat=True
        )
    )
    assert {"payment.created", "payment.completed"} <= actions
    assert verify_chain().valid is True


def test_audit_endpoint_admin_only() -> None:
    _append("a")
    member = UserFactory()
    admin = UserFactory(is_staff=True)

    member_client = APIClient()
    member_client.force_authenticate(user=member)
    assert member_client.get("/api/v1/audit/").status_code == 403

    admin_client = APIClient()
    admin_client.force_authenticate(user=admin)
    listing = admin_client.get("/api/v1/audit/")
    assert listing.status_code == 200
    assert len(listing.json()["data"]) >= 1

    verify = admin_client.get("/api/v1/audit/verify/")
    assert verify.status_code == 200
    assert verify.json()["valid"] is True
