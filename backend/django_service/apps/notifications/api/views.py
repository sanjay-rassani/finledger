"""Notification endpoints (Req §3.8, §8.7)."""

from __future__ import annotations

from typing import Any, cast

from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import BaseThrottle

from apps.common.api.throttling import ReadRateThrottle, WriteRateThrottle
from apps.notifications import services
from apps.notifications.models import Notification
from apps.users.models import User


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            "id",
            "notification_type",
            "channel",
            "title",
            "body",
            "status",
            "metadata",
            "created_at",
            "read_at",
        ]
        read_only_fields = fields


class NotificationViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    serializer_class = NotificationSerializer

    def get_queryset(self) -> Any:
        user = cast(User, self.request.user)
        qs = Notification.objects.filter(user=user)
        if self.request.query_params.get("unread") in {"1", "true", "yes"}:
            qs = qs.exclude(status=Notification.Status.READ)
        return qs.order_by("-created_at", "-id")

    def get_throttles(self) -> list[BaseThrottle]:
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [ReadRateThrottle()]
        return [WriteRateThrottle()]

    @action(detail=True, methods=["post"])
    def read(self, request: Request, pk: str | None = None) -> Response:
        notification = services.mark_read(self.get_object())
        return Response(NotificationSerializer(notification).data)

    @action(detail=False, methods=["post"], url_path="read-all")
    def read_all(self, request: Request) -> Response:
        count = services.mark_all_read(cast(User, request.user))
        return Response({"marked_read": count})

    @action(detail=False, methods=["get"], url_path="unread-count")
    def unread_count(self, request: Request) -> Response:
        user = cast(User, request.user)
        count = (
            Notification.objects.filter(user=user)
            .exclude(status=Notification.Status.READ)
            .count()
        )
        return Response({"unread": count})
