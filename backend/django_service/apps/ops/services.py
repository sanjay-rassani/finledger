"""Approval-workflow services (Req §3.9)."""

from __future__ import annotations

from django.utils import timezone

from apps.audit.services import append_audit
from apps.common.state_machine import assert_transition
from apps.ops.models import ApprovalRequest
from apps.users.models import User


def create_request(
    *,
    request_type: str,
    target_type: str,
    target_id: str,
    reason: str = "",
    payload: dict | None = None,
    requested_by: User | None = None,
) -> ApprovalRequest:
    return ApprovalRequest.objects.create(
        request_type=request_type,
        target_type=target_type,
        target_id=target_id,
        reason=reason,
        payload=payload or {},
        requested_by=requested_by,
    )


def _decide(
    request: ApprovalRequest, target: str, decided_by: User | None, note: str
) -> ApprovalRequest:
    assert_transition(
        ApprovalRequest.STATUS_TRANSITIONS,
        request.status,
        target,
        entity="ApprovalRequest",
    )
    before = request.status
    request.status = target
    request.decided_by = decided_by
    request.decided_at = timezone.now()
    request.decision_note = note
    request.save(
        update_fields=[
            "status",
            "decided_by",
            "decided_at",
            "decision_note",
            "updated_at",
        ]
    )
    append_audit(
        action=f"approval.{target}",
        entity_type="approval_request",
        entity_id=str(request.id),
        actor_id=str(decided_by.id) if decided_by else None,
        before={"status": before},
        after={"status": target, "note": note},
    )
    return request


def approve(
    request: ApprovalRequest, *, decided_by: User | None = None, note: str = ""
) -> ApprovalRequest:
    return _decide(request, ApprovalRequest.Status.APPROVED, decided_by, note)


def reject(
    request: ApprovalRequest, *, decided_by: User | None = None, note: str = ""
) -> ApprovalRequest:
    return _decide(request, ApprovalRequest.Status.REJECTED, decided_by, note)
