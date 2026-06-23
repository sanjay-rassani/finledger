"""``make seed`` entry point.

Phase 0 only needs an idempotent seed that creates a baseline admin user so the
local stack (`make up && make migrate && make seed`) comes up cleanly. The full
demo dataset — 3 users, 5 accounts each, 200 transactions per account, budgets,
goals, portfolios, notifications, audit entries (Req §12 Local Development) — is
built with ``factory_boy`` in Phase 1 (Checkpoint 1.14) and plugged in here.
"""

from __future__ import annotations

import os
from typing import Any

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction


class Command(BaseCommand):
    help = "Seed the database with baseline demo data (idempotent)."

    @transaction.atomic
    def handle(self, *args: Any, **options: Any) -> None:
        user_model = get_user_model()

        admin_email = os.environ.get("SEED_ADMIN_EMAIL", "admin@finledger.local")
        admin_password = os.environ.get("SEED_ADMIN_PASSWORD", "ChangeMe!12345")

        admin, created = user_model.all_objects.get_or_create(
            email=admin_email,
            defaults={
                "full_name": "FinLedger Admin",
                "is_staff": True,
                "is_superuser": True,
                "status": user_model.Status.ACTIVE,
            },
        )
        if created:
            admin.set_password(admin_password)
            admin.save(update_fields=["password"])
            self.stdout.write(self.style.SUCCESS(f"Created admin user: {admin_email}"))
        else:
            self.stdout.write(f"Admin user already exists: {admin_email}")

        self.stdout.write(
            self.style.SUCCESS(
                "Seed complete (Phase 0 baseline). Full demo dataset arrives in "
                "Phase 1."
            )
        )
