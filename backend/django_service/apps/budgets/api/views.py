"""Budget endpoints (Req §3.7, §8.7)."""

from __future__ import annotations

from typing import Any, cast

from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import BaseThrottle

from apps.budgets import services
from apps.budgets.models import Budget
from apps.common.api.throttling import ReadRateThrottle, WriteRateThrottle
from apps.common.currencies import validate_currency
from apps.users.models import User


class BudgetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Budget
        fields = [
            "id",
            "name",
            "category",
            "amount",
            "currency",
            "period",
            "period_start",
            "period_end",
            "alert_threshold",
            "status",
            "version",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "status", "version", "created_at", "updated_at"]

    def validate_currency(self, value: str) -> str:
        validate_currency(value)
        return value.upper()

    def validate_amount(self, value: Any) -> Any:
        if value <= 0:
            raise serializers.ValidationError("Budget amount must be positive.")
        return value


class BudgetViewSet(viewsets.ModelViewSet):
    serializer_class = BudgetSerializer

    def get_queryset(self) -> Any:
        user = cast(User, self.request.user)
        return Budget.objects.filter(user=user).order_by("-created_at", "-id")

    def get_throttles(self) -> list[BaseThrottle]:
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [ReadRateThrottle()]
        return [WriteRateThrottle()]

    def perform_create(self, serializer: Any) -> None:
        serializer.save(user=cast(User, self.request.user))

    @action(detail=True, methods=["get"])
    def status(self, request: Request, pk: str | None = None) -> Response:
        budget = self.get_object()
        # Reading the status also evaluates alert thresholds (Req §3.8).
        services.check_alerts(budget)
        st = services.status(budget)
        return Response(
            {
                "spent": str(st.spent),
                "limit": str(st.limit),
                "remaining": str(st.remaining),
                "percent": str(st.percent),
                "exceeded": st.exceeded,
                "currency": budget.currency,
            }
        )
