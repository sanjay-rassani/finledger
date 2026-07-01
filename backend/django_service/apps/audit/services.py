"""Audit-log services: append (chained) + verify (Req §7.4)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from django.db import connection, transaction

from apps.audit.models import GENESIS_HASH, AuditLog

# Stable advisory-lock key so concurrent appends serialise on the chain head.
_AUDIT_LOCK_KEY = 0x4155_4449  # "AUDI"


def _compute_hash(prev_hash: str, payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(f"{prev_hash}{canonical}".encode()).hexdigest()


def _payload(
    *,
    action: str,
    entity_type: str,
    entity_id: str,
    actor_id: str | None,
    before: dict | None,
    after: dict | None,
    context: dict,
) -> dict:
    return {
        "action": action,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "actor_id": actor_id,
        "before": before,
        "after": after,
        "context": context,
    }


@transaction.atomic
def append_audit(
    *,
    action: str,
    entity_type: str,
    entity_id: str,
    actor_id: str | None = None,
    before: dict | None = None,
    after: dict | None = None,
    context: dict | None = None,
) -> AuditLog:
    """Append a chained audit record. Serialised via a Postgres advisory lock."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(%s)", [_AUDIT_LOCK_KEY])

    last = AuditLog.objects.order_by("-sequence").first()
    prev_hash = last.hash if last else GENESIS_HASH
    sequence = (last.sequence + 1) if last else 1

    payload = _payload(
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        actor_id=actor_id,
        before=before,
        after=after,
        context=context or {},
    )
    digest = _compute_hash(prev_hash, payload)

    return AuditLog.objects.create(
        sequence=sequence,
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        before_state=before,
        after_state=after,
        context=context or {},
        prev_hash=prev_hash,
        hash=digest,
    )


@dataclass(frozen=True)
class ChainVerification:
    valid: bool
    checked: int
    broken_sequence: int | None = None


def verify_chain() -> ChainVerification:
    """Recompute the chain and report the first broken link, if any."""
    prev_hash = GENESIS_HASH
    checked = 0
    for entry in AuditLog.objects.order_by("sequence").iterator():
        payload = _payload(
            action=entry.action,
            entity_type=entry.entity_type,
            entity_id=entry.entity_id,
            actor_id=str(entry.actor_id) if entry.actor_id else None,
            before=entry.before_state,
            after=entry.after_state,
            context=entry.context,
        )
        expected = _compute_hash(prev_hash, payload)
        if entry.prev_hash != prev_hash or entry.hash != expected:
            return ChainVerification(
                valid=False, checked=checked, broken_sequence=entry.sequence
            )
        prev_hash = entry.hash
        checked += 1
    return ChainVerification(valid=True, checked=checked)
