"""Approval workflow tests (Req §3.9)."""

from __future__ import annotations

import pytest

from apps.audit.models import AuditLog
from apps.common.exceptions import InvalidStateTransition
from apps.ops import services
from apps.ops.models import ApprovalRequest
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db


def _request() -> ApprovalRequest:
    return services.create_request(
        request_type="payment.refund",
        target_type="payment",
        target_id="abc-123",
        reason="customer dispute",
        requested_by=UserFactory(),
    )


def test_create_request_is_pending() -> None:
    req = _request()
    assert req.status == ApprovalRequest.Status.PENDING


def test_approve_records_decision_and_audit() -> None:
    approver = UserFactory(is_staff=True)
    req = services.approve(_request(), decided_by=approver, note="ok")
    assert req.status == ApprovalRequest.Status.APPROVED
    assert req.decided_by_id == approver.id
    assert req.decided_at is not None
    assert AuditLog.objects.filter(
        action="approval.approved", entity_id=str(req.id)
    ).exists()


def test_cannot_decide_twice() -> None:
    req = services.approve(_request())
    with pytest.raises(InvalidStateTransition):
        services.reject(req)
