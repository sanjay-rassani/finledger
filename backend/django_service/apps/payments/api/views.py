"""Payment & transfer REST endpoints (Req §8.7, §8.5, §5)."""

from __future__ import annotations

from typing import Any, cast

from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer, ValidationError
from rest_framework.throttling import BaseThrottle

from apps.common.api.idempotency import IDEMPOTENCY_HEADER, IdempotencyMixin
from apps.common.api.throttling import PaymentRateThrottle, ReadRateThrottle
from apps.common.money import Money
from apps.payments import services
from apps.payments.api.serializers import (
    PaymentCancelSerializer,
    PaymentCreateSerializer,
    PaymentSerializer,
)
from apps.payments.models import Payment
from apps.payments.tasks import process_payment
from apps.users.models import User


class PaymentViewSet(
    IdempotencyMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    idempotency_required = True  # Req §8.5
    require_destination = False

    def get_queryset(self) -> Any:
        user = cast(User, self.request.user)
        return Payment.objects.filter(user=user).order_by("-created_at", "-id")

    def get_serializer_class(self) -> type[BaseSerializer]:
        if self.action == "create":
            return PaymentCreateSerializer
        return PaymentSerializer

    def get_throttles(self) -> list[BaseThrottle]:
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [ReadRateThrottle()]
        return [PaymentRateThrottle()]

    def perform_create(self, serializer: BaseSerializer) -> None:
        data = serializer.validated_data
        destination = data.get("destination_account")
        if self.require_destination and destination is None:
            raise ValidationError(
                {"destination_account": "Transfers require a destination account."}
            )

        key = self.request.headers[IDEMPOTENCY_HEADER]
        method = data.get("payment_method")
        if destination is not None and method is None:
            method = Payment.Method.INTERNAL_TRANSFER

        payment = services.create_payment(
            user=cast(User, self.request.user),
            source_account=data["source_account"],
            destination_account=destination,
            amount=Money(data["amount"], data["currency"]),
            payment_method=method,
            idempotency_key=key,
            scheduled_for=data.get("scheduled_for"),
            metadata=data.get("metadata"),
        )
        # Immediate payments execute now; scheduled ones run via beat (§5).
        if payment.scheduled_for is None:
            process_payment.delay(str(payment.id))
        serializer.instance = payment

    @action(detail=True, methods=["post"])
    def cancel(self, request: Request, pk: str | None = None) -> Response:
        payment = self.get_object()
        serializer = PaymentCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payment = services.cancel_payment(
            payment, expected_version=serializer.validated_data.get("version")
        )
        return Response(PaymentSerializer(payment).data)


class TransferViewSet(PaymentViewSet):
    """``/transfers`` — payments that must target a destination account."""

    require_destination = True
