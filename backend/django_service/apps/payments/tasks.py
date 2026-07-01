"""Payment async tasks (Req §5 worker, scheduled payments)."""

from __future__ import annotations

from celery import shared_task
from django.utils import timezone

from apps.common.exceptions import InsufficientFunds
from apps.payments.models import Payment


@shared_task(
    bind=True,
    name="apps.payments.tasks.process_payment",
    max_retries=3,
    default_retry_delay=5,
)
def process_payment(self, payment_id: str) -> str:  # type: ignore[no-untyped-def]
    """Execute a pending payment. Insufficient funds is a business outcome, not
    a transient error, so it is not retried."""
    from apps.payments.services import execute_payment

    try:
        payment = execute_payment(payment_id)
    except InsufficientFunds:
        return "failed:insufficient_funds"
    return str(payment.status)


@shared_task(name="apps.payments.tasks.process_scheduled_payments")
def process_scheduled_payments() -> int:
    """Enqueue execution for any due scheduled payments."""
    now = timezone.now()
    due_ids = list(
        Payment.objects.filter(
            status=Payment.Status.PENDING,
            scheduled_for__isnull=False,
            scheduled_for__lte=now,
        ).values_list("id", flat=True)
    )
    for payment_id in due_ids:
        process_payment.delay(str(payment_id))
    return len(due_ids)
