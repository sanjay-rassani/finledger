"""Exchange-rate endpoints (Req §3.6, §8.7)."""

from __future__ import annotations

from typing import Any

from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import BaseThrottle

from apps.common.api.throttling import ReadRateThrottle
from apps.common.currencies import is_valid_currency
from apps.exchange_rates.models import ExchangeRate
from apps.exchange_rates.services import get_latest_rate


class ExchangeRateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExchangeRate
        fields = [
            "id",
            "base_currency",
            "quote_currency",
            "rate",
            "source",
            "fetched_at",
        ]
        read_only_fields = fields


class ExchangeRateViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = ExchangeRateSerializer

    def get_queryset(self) -> Any:
        qs = ExchangeRate.objects.all()
        params = self.request.query_params
        if base := params.get("base"):
            qs = qs.filter(base_currency=base.upper())
        if quote := params.get("quote"):
            qs = qs.filter(quote_currency=quote.upper())
        return qs.order_by("-created_at", "-id")

    def get_throttles(self) -> list[BaseThrottle]:
        return [ReadRateThrottle()]

    @action(detail=False, methods=["get"])
    def latest(self, request: Request) -> Response:
        base = request.query_params.get("base", "")
        quote = request.query_params.get("quote", "")
        if not is_valid_currency(base) or not is_valid_currency(quote):
            return Response(
                {"detail": "Valid 'base' and 'quote' query params are required."},
                status=400,
            )
        rate = get_latest_rate(base, quote)
        if rate is None:
            return Response({"detail": "No rate available."}, status=404)
        return Response(ExchangeRateSerializer(rate).data)
