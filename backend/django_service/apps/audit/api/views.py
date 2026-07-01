"""Audit-log admin endpoints (Req §7.4, §8.8 admin)."""

from __future__ import annotations

from typing import Any

from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAdminUser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import BaseThrottle

from apps.audit.models import AuditLog
from apps.audit.services import verify_chain
from apps.common.api.throttling import AdminRateThrottle


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = [
            "id",
            "sequence",
            "actor",
            "action",
            "entity_type",
            "entity_id",
            "before_state",
            "after_state",
            "context",
            "prev_hash",
            "hash",
            "created_at",
        ]
        read_only_fields = fields


class AuditViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """Read-only audit access for administrators."""

    permission_classes = [IsAdminUser]
    serializer_class = AuditLogSerializer

    def get_queryset(self) -> Any:
        qs = AuditLog.objects.all()
        params = self.request.query_params
        if entity_type := params.get("entity_type"):
            qs = qs.filter(entity_type=entity_type)
        if entity_id := params.get("entity_id"):
            qs = qs.filter(entity_id=entity_id)
        return qs.order_by("-created_at", "-id")

    def get_throttles(self) -> list[BaseThrottle]:
        return [AdminRateThrottle()]

    @action(detail=False, methods=["get"])
    def verify(self, request: Request) -> Response:
        result = verify_chain()
        return Response(
            {
                "valid": result.valid,
                "checked": result.checked,
                "broken_sequence": result.broken_sequence,
            }
        )
