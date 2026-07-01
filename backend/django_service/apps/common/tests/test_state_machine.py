"""Tests for the generic state-machine helper (Req §7.3)."""

from __future__ import annotations

import pytest

from apps.common.exceptions import InvalidStateTransition
from apps.common.state_machine import assert_transition, can_transition

TRANSITIONS = {
    "created": {"pending"},
    "pending": {"completed", "failed"},
    "completed": set(),
    "failed": {"reversed"},
    "reversed": set(),
}


def test_can_transition() -> None:
    assert can_transition(TRANSITIONS, "created", "pending")
    assert not can_transition(TRANSITIONS, "created", "completed")
    assert not can_transition(TRANSITIONS, "completed", "pending")


def test_assert_transition_allows_valid() -> None:
    assert_transition(TRANSITIONS, "pending", "completed", entity="Payment")


def test_assert_transition_rejects_invalid() -> None:
    with pytest.raises(InvalidStateTransition) as exc:
        assert_transition(TRANSITIONS, "completed", "pending", entity="Payment")
    assert exc.value.status == 409
    assert exc.value.extra["from"] == "completed"
    assert exc.value.extra["to"] == "pending"


def test_self_transition_rejected() -> None:
    with pytest.raises(InvalidStateTransition):
        assert_transition(TRANSITIONS, "pending", "pending")
