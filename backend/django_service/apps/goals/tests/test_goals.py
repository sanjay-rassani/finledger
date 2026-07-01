"""Goal tests (Req §3.7)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.common.exceptions import DomainValidationError, InvalidStateTransition
from apps.common.money import Money
from apps.goals import services
from apps.goals.models import Goal
from apps.notifications.models import Notification
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db


def _goal(user, target="1000.00") -> Goal:
    return Goal.objects.create(
        user=user,
        name="Emergency fund",
        target_amount=Decimal(target),
        currency="USD",
    )


def test_contribute_increments_and_progress() -> None:
    goal = _goal(UserFactory())
    services.contribute(goal, Money.of("250.00", "USD"))
    goal.refresh_from_db()
    assert goal.current_amount == Decimal("250.0000")
    assert services.progress(goal) == Decimal("0.2500")


def test_reaching_target_achieves_and_notifies() -> None:
    user = UserFactory()
    goal = _goal(user, target="100.00")
    services.contribute(goal, Money.of("100.00", "USD"))
    goal.refresh_from_db()
    assert goal.status == Goal.Status.ACHIEVED
    assert Notification.objects.filter(
        user=user, notification_type="goal.achieved"
    ).exists()


def test_currency_mismatch_rejected() -> None:
    goal = _goal(UserFactory())
    with pytest.raises(DomainValidationError):
        services.contribute(goal, Money.of("10.00", "EUR"))


def test_abandon_then_cannot_achieve() -> None:
    goal = _goal(UserFactory())
    services.transition_status(goal, Goal.Status.ABANDONED)
    with pytest.raises(InvalidStateTransition):
        services.transition_status(goal, Goal.Status.ACHIEVED)


def test_goal_api_create_and_contribute() -> None:
    user = UserFactory()
    client = APIClient()
    client.force_authenticate(user=user)

    created = client.post(
        "/api/v1/goals/",
        {"name": "Vacation", "target_amount": "500.00", "currency": "USD"},
        format="json",
    )
    assert created.status_code == 201, created.content
    goal_id = created.json()["id"]

    contributed = client.post(
        f"/api/v1/goals/{goal_id}/contribute/", {"amount": "500.00"}, format="json"
    )
    assert contributed.status_code == 200
    assert contributed.json()["status"] == "achieved"
