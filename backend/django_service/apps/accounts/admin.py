"""Account admin oversight with freeze/unfreeze actions (Req §3.9, §8.8)."""

from __future__ import annotations

from django.contrib import admin, messages
from django.db.models import QuerySet
from django.http import HttpRequest

from apps.accounts import services
from apps.accounts.models import Account
from apps.common.exceptions import DomainError


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "account_type", "currency", "status", "created_at")
    list_filter = ("status", "account_type", "currency")
    search_fields = ("id", "user__email")
    readonly_fields = ("created_at", "updated_at", "version")
    actions = ("freeze_selected", "unfreeze_selected")

    @admin.action(description="Freeze selected accounts")
    def freeze_selected(
        self, request: HttpRequest, queryset: QuerySet[Account]
    ) -> None:
        self._apply(request, queryset, freeze=True)

    @admin.action(description="Unfreeze selected accounts")
    def unfreeze_selected(
        self, request: HttpRequest, queryset: QuerySet[Account]
    ) -> None:
        self._apply(request, queryset, freeze=False)

    def _apply(
        self, request: HttpRequest, queryset: QuerySet[Account], *, freeze: bool
    ) -> None:
        done = 0
        for account in queryset:
            try:
                if freeze:
                    services.freeze_account(account)
                else:
                    services.unfreeze_account(account)
                done += 1
            except DomainError as exc:
                self.message_user(request, str(exc), level=messages.ERROR)
        verb = "frozen" if freeze else "unfrozen"
        self.message_user(request, f"{done} account(s) {verb}.")
