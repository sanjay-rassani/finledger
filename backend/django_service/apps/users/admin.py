"""Django Admin registration for the User model (basic oversight, Req §3.7)."""

from __future__ import annotations

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from apps.users.models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):  # type: ignore[type-arg]
    ordering = ("email",)
    list_display = ("email", "full_name", "status", "mfa_enabled", "is_staff")
    list_filter = ("status", "mfa_enabled", "is_staff", "is_superuser")
    search_fields = ("email", "full_name", "phone_number")
    readonly_fields = ("id", "created_at", "updated_at", "last_login", "version")

    fieldsets = (
        (None, {"fields": ("id", "email", "password")}),
        (
            "Profile",
            {
                "fields": (
                    "full_name",
                    "phone_number",
                    "timezone",
                    "display_currency",
                )
            },
        ),
        ("Status", {"fields": ("status", "mfa_enabled", "is_active")}),
        (
            "Permissions",
            {
                "fields": (
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Audit", {"fields": ("version", "last_login", "created_at", "updated_at")}),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "password1", "password2"),
            },
        ),
    )
