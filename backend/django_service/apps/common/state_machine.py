"""Generic finite-state-machine transition enforcement (Req §7.3).

State transitions are validated at the service layer. An invalid transition
raises :class:`InvalidStateTransition` and is never persisted.
"""

from __future__ import annotations

from collections.abc import Mapping
from collections.abc import Set as AbstractSet

from apps.common.exceptions import InvalidStateTransition


def can_transition(
    transitions: Mapping[str, AbstractSet[str]],
    current: str,
    target: str,
) -> bool:
    return target in transitions.get(current, set())


def assert_transition(
    transitions: Mapping[str, AbstractSet[str]],
    current: str,
    target: str,
    *,
    entity: str = "entity",
) -> None:
    """Raise :class:`InvalidStateTransition` if ``current -> target`` is illegal.

    A no-op self transition (``current == target``) is rejected as well, since
    callers should not attempt redundant writes.
    """
    if not can_transition(transitions, current, target):
        raise InvalidStateTransition(
            f"{entity} cannot transition from '{current}' to '{target}'.",
            extra={"from": current, "to": target, "entity": entity},
        )
