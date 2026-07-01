"""Transaction & category REST endpoints (Req §8.7, §3.3)."""

from __future__ import annotations

from typing import Any, cast

from django.db.models import Q
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer
from rest_framework.throttling import BaseThrottle

from apps.common.api.throttling import ReadRateThrottle, WriteRateThrottle
from apps.common.money import Money
from apps.transactions import services
from apps.transactions.api.serializers import (
    CategorySerializer,
    CSVImportSerializer,
    TransactionCreateSerializer,
    TransactionSerializer,
    TransactionUpdateSerializer,
)
from apps.transactions.models import Category, Transaction
from apps.users.models import User


class TransactionViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    def get_queryset(self) -> Any:
        user = cast(User, self.request.user)
        qs = Transaction.objects.filter(user=user).select_related("account", "category")
        params = self.request.query_params

        if account_id := params.get("account"):
            qs = qs.filter(account_id=account_id)
        if status_ := params.get("status"):
            qs = qs.filter(status=status_)
        if type_ := params.get("type"):
            qs = qs.filter(transaction_type=type_)
        if category_id := params.get("category"):
            qs = qs.filter(category_id=category_id)
        if date_from := params.get("date_from"):
            qs = qs.filter(occurred_at__gte=date_from)
        if date_to := params.get("date_to"):
            qs = qs.filter(occurred_at__lte=date_to)
        if q := params.get("q"):
            # Trigram-accelerated substring search (Req §3.3 pg_trgm).
            qs = qs.filter(Q(merchant_name__icontains=q) | Q(description__icontains=q))
        return qs.order_by("-created_at", "-id")

    def get_serializer_class(self) -> type[BaseSerializer]:
        if self.action == "create":
            return TransactionCreateSerializer
        return TransactionSerializer

    def get_throttles(self) -> list[BaseThrottle]:
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [ReadRateThrottle()]
        return [WriteRateThrottle()]

    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        serializer = TransactionCreateSerializer(
            data=request.data, context=self.get_serializer_context()
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        txn = services.create_transaction(
            account=data["account"],
            user=cast(User, request.user),
            amount=Money(data["amount"], data["currency"]),
            transaction_type=data["transaction_type"],
            occurred_at=data["occurred_at"],
            merchant_name=data.get("merchant_name", ""),
            description=data.get("description", ""),
            category=data.get("category"),
        )
        return Response(TransactionSerializer(txn).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        txn = self.get_object()
        serializer = TransactionUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        for field_name, value in serializer.validated_data.items():
            setattr(txn, field_name, value)
        txn.save()
        return Response(TransactionSerializer(txn).data)

    @action(detail=True, methods=["post"])
    def post_to_ledger(self, request: Request, pk: str | None = None) -> Response:
        txn = self.get_object()
        txn = services.post_transaction(txn)
        return Response(TransactionSerializer(txn).data)

    @action(detail=False, methods=["post"], url_path="import")
    def import_csv(self, request: Request) -> Response:
        serializer = CSVImportSerializer(
            data=request.data, context=self.get_serializer_context()
        )
        serializer.is_valid(raise_exception=True)
        account = serializer.validated_data["account"]
        user = cast(User, request.user)
        if account.user_id != user.id:
            return Response(status=status.HTTP_404_NOT_FOUND)
        result = services.import_transactions_from_csv(
            account=account, user=user, csv_text=serializer.validated_data["csv"]
        )
        return Response(
            {
                "created": result.created,
                "duplicates": result.duplicates,
                "errors": result.errors,
            },
            status=status.HTTP_202_ACCEPTED,
        )


class CategoryViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = CategorySerializer
    queryset = Category.objects.all().order_by("name")

    def get_throttles(self) -> list[BaseThrottle]:
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [ReadRateThrottle()]
        return [WriteRateThrottle()]
