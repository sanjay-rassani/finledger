from __future__ import annotations

from django.apps import AppConfig


class PaymentsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.payments"
    label = "payments"

    def ready(self) -> None:
        # Register outbox event handlers (recurrence scheduling).
        from apps.payments import handlers  # noqa: F401
