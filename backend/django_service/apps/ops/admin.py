"""Admin oversight for the approval workflow (Req §3.9, §8.8)."""

from __future__ import annotations

from typing import Any, cast

from django.contrib import admin, messages
from django.db.models import QuerySet
from django.http import HttpRequest

from apps.common.exceptions import DomainError
from apps.ops import services
from apps.ops.models import ApprovalRequest
from apps.users.models import User


@admin.register(ApprovalRequest)
class ApprovalRequestAdmin(admin.ModelAdmin):
    list_display = (
        "request_type",
        "target_type",
        "target_id",
        "status",
        "requested_by",
        "decided_by",
        "created_at",
    )
    list_filter = ("status", "request_type")
    search_fields = ("target_id", "request_type")
    readonly_fields = ("decided_by", "decided_at", "created_at", "updated_at")
    actions = ("approve_selected", "reject_selected")

    @admin.action(description="Approve selected requests")
    def approve_selected(
        self, request: HttpRequest, queryset: QuerySet[ApprovalRequest]
    ) -> None:
        self._decide(request, queryset, approve=True)

    @admin.action(description="Reject selected requests")
    def reject_selected(
        self, request: HttpRequest, queryset: QuerySet[ApprovalRequest]
    ) -> None:
        self._decide(request, queryset, approve=False)

    def _decide(
        self,
        request: HttpRequest,
        queryset: QuerySet[ApprovalRequest],
        *,
        approve: bool,
    ) -> None:
        actor = cast(User, request.user)
        done = 0
        for approval in queryset.filter(status=ApprovalRequest.Status.PENDING):
            try:
                if approve:
                    services.approve(approval, decided_by=actor)
                else:
                    services.reject(approval, decided_by=actor)
                done += 1
            except DomainError as exc:
                self.message_user(request, str(exc), level=messages.ERROR)
        verb = "approved" if approve else "rejected"
        self.message_user(request, f"{done} request(s) {verb}.")

    def has_add_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False
