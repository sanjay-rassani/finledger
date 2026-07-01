"""Exchange-rate services: refresh, lookup, convert (Req §3.6)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from django.utils import timezone

from apps.common.exceptions import DomainValidationError
from apps.common.money import Money
from apps.exchange_rates.models import ExchangeRate
from apps.exchange_rates.providers import RateProvider, get_default_provider

DEFAULT_BASE = "USD"
DEFAULT_SYMBOLS = ["USD", "EUR", "GBP", "JPY", "PKR", "INR", "CAD", "AUD"]


def refresh_rates(
    *,
    base: str = DEFAULT_BASE,
    symbols: list[str] | None = None,
    provider: RateProvider | None = None,
) -> int:
    """Fetch and persist the latest rates. Returns the number stored."""
    provider = provider or get_default_provider()
    symbols = symbols or DEFAULT_SYMBOLS
    fetched_at = timezone.now()
    rates = provider.get_rates(base, symbols)

    created = 0
    for quote, rate in rates.items():
        if quote == base:
            continue
        ExchangeRate.objects.create(
            base_currency=base,
            quote_currency=quote,
            rate=rate,
            source=provider.name,
            fetched_at=fetched_at,
        )
        created += 1
    return created


def get_latest_rate(base: str, quote: str) -> ExchangeRate | None:
    base, quote = base.upper(), quote.upper()
    return (
        ExchangeRate.objects.filter(base_currency=base, quote_currency=quote)
        .order_by("-fetched_at")
        .first()
    )


@dataclass(frozen=True)
class ConversionResult:
    money: Money
    rate: Decimal
    rate_id: str | None


def convert(amount: Money, target_currency: str) -> ConversionResult:
    """Convert ``amount`` to ``target_currency`` using the latest stored rate.

    The rate identity is returned so callers can record *which* rate was used
    (Req §3.6 audit the rate applied).
    """
    target = target_currency.upper()
    if amount.currency == target:
        return ConversionResult(money=amount, rate=Decimal("1"), rate_id=None)

    rate_row = get_latest_rate(amount.currency, target)
    if rate_row is None:
        raise DomainValidationError(
            f"No exchange rate available for {amount.currency}->{target}.",
            status=422,
        )
    converted = amount.convert_to(target, rate_row.rate)
    return ConversionResult(
        money=converted, rate=rate_row.rate, rate_id=str(rate_row.id)
    )
