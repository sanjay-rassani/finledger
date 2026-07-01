"""Goal endpoints (Req §3.7, §8.7)."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any, cast

from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import BaseThrottle

from apps.common.api.throttling import ReadRateThrottle, WriteRateThrottle
from apps.common.currencies import validate_currency
from apps.common.money import Money
from apps.goals import services
from apps.goals.models import Goal
from apps.users.models import User


class GoalSerializer(serializers.ModelSerializer):
    progress = serializers.SerializerMethodField()

    class Meta:
        model = Goal
        fields = [
            "id",
            "name",
            "target_amount",
            "current_amount",
            "currency",
            "target_date",
            "status",
            "progress",
            "version",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "current_amount",
            "status",
            "progress",
            "version",
            "created_at",
            "updated_at",
        ]

    def get_progress(self, obj: Goal) -> str:
        return str(services.progress(obj))

    def validate_currency(self, value: str) -> str:
        validate_currency(value)
        return value.upper()

    def validate_target_amount(self, value: Any) -> Any:
        if value <= 0:
            raise serializers.ValidationError("Target amount must be positive.")
        return value


class GoalViewSet(viewsets.ModelViewSet):
    serializer_class = GoalSerializer

    def get_queryset(self) -> Any:
        user = cast(User, self.request.user)
        return Goal.objects.filter(user=user).order_by("-created_at", "-id")

    def get_throttles(self) -> list[BaseThrottle]:
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [ReadRateThrottle()]
        return [WriteRateThrottle()]

    def perform_create(self, serializer: Any) -> None:
        serializer.save(user=cast(User, self.request.user))

    @action(detail=True, methods=["post"])
    def contribute(self, request: Request, pk: str | None = None) -> Response:
        goal = self.get_object()
        try:
            amount = Decimal(str(request.data.get("amount")))
        except (InvalidOperation, TypeError):
            return Response({"detail": "A numeric 'amount' is required."}, status=400)
        updated = services.contribute(goal, Money(amount, goal.currency))
        return Response(GoalSerializer(updated).data)

    @action(detail=True, methods=["post"])
    def abandon(self, request: Request, pk: str | None = None) -> Response:
        goal = services.transition_status(self.get_object(), Goal.Status.ABANDONED)
        return Response(GoalSerializer(goal).data)
