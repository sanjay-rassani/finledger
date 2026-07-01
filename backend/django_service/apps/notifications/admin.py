from __future__ import annotations

from django.contrib import admin

from apps.notifications.models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "notification_type",
        "channel",
        "status",
        "created_at",
    )
    list_filter = ("channel", "status", "notification_type")
    search_fields = ("user__email", "title")
    readonly_fields = ("created_at", "sent_at", "read_at")
