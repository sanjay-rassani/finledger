"""Account REST endpoints (Req §8.7 Accounts).

``POST /api/v1/accounts`` requires an ``Idempotency-Key`` (Req §8.5).
"""

from __future__ import annotations

from typing import Any, cast

from rest_framework import mixins, status, viewsets
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer
from rest_framework.throttling import BaseThrottle

from apps.accounts import services
from apps.accounts.api.serializers import (
    AccountCreateSerializer,
    AccountSerializer,
    AccountUpdateSerializer,
)
from apps.accounts.models import Account
from apps.common.api.idempotency import IdempotencyMixin
from apps.common.api.throttling import ReadRateThrottle, WriteRateThrottle
from apps.users.models import User


class AccountViewSet(
    IdempotencyMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    idempotency_required = True  # POST /accounts requires Idempotency-Key

    def get_queryset(self) -> Any:
        user = cast(User, self.request.user)
        return Account.objects.filter(user=user).order_by("-created_at", "-id")

    def get_serializer_class(self) -> type[BaseSerializer]:
        if self.action == "create":
            return AccountCreateSerializer
        return AccountSerializer

    def get_throttles(self) -> list[BaseThrottle]:
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [ReadRateThrottle()]
        return [WriteRateThrottle()]

    def perform_create(self, serializer: BaseSerializer) -> None:
        user = cast(User, self.request.user)
        serializer.instance = services.create_account(
            user=user, **serializer.validated_data
        )

    def partial_update(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        account = self.get_object()
        serializer = AccountUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        new_status = data.get("status")
        if new_status and new_status != account.status:
            account = services.transition_status(
                account, new_status, expected_version=data.get("version")
            )

        if "external_provider_id" in data:
            account.external_provider_id = data["external_provider_id"]
            account.save(update_fields=["external_provider_id", "updated_at"])

        return Response(
            AccountSerializer(account, context=self.get_serializer_context()).data
        )

    def destroy(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        services.soft_delete_account(self.get_object())
        return Response(status=status.HTTP_204_NO_CONTENT)
