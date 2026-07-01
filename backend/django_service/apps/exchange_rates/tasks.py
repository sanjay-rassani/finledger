"""Exchange-rate refresh job (Req §3.6, scheduled via Celery beat)."""

from __future__ import annotations

from celery import shared_task


@shared_task(name="apps.exchange_rates.tasks.refresh_exchange_rates")
def refresh_exchange_rates() -> int:
    from apps.exchange_rates.services import refresh_rates

    return refresh_rates()
