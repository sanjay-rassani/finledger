"""Exchange-rate provider interface (Req §3.6, §10 pluggable providers).

The provider abstraction lets us swap the MVP static provider for a real market
data feed (e.g. ECB, openexchangerates) without touching the service layer.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import Decimal


class RateProvider(ABC):
    name: str

    @abstractmethod
    def get_rates(self, base: str, symbols: list[str]) -> dict[str, Decimal]:
        """Return ``{symbol: rate}`` giving the quote-per-1-unit-of-base."""


class StaticRateProvider(RateProvider):
    """Deterministic provider for local/dev/test (no network).

    Rates are expressed relative to USD; cross rates are derived.
    """

    name = "static"

    _USD_RATES: dict[str, Decimal] = {
        "USD": Decimal("1"),
        "EUR": Decimal("0.92"),
        "GBP": Decimal("0.79"),
        "JPY": Decimal("156.0"),
        "PKR": Decimal("278.5"),
        "INR": Decimal("83.4"),
        "CAD": Decimal("1.36"),
        "AUD": Decimal("1.51"),
    }

    def get_rates(self, base: str, symbols: list[str]) -> dict[str, Decimal]:
        base = base.upper()
        base_per_usd = self._USD_RATES.get(base)
        if base_per_usd is None:
            raise ValueError(f"No static rate for base {base!r}")
        rates: dict[str, Decimal] = {}
        for symbol in symbols:
            quote = self._USD_RATES.get(symbol.upper())
            if quote is None:
                continue
            # rate(base->quote) = (quote per USD) / (base per USD)
            rates[symbol.upper()] = quote / base_per_usd
        return rates


def get_default_provider() -> RateProvider:
    return StaticRateProvider()
