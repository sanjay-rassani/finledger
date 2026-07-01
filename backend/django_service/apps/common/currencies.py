"""ISO 4217 currency support (Req §7.1).

A curated set of commonly used fiat and crypto currencies with their minor-unit
exponents. The application stores money as ``NUMERIC(19,4)`` regardless, but the
minor-unit metadata is used for display rounding and validation.
"""

from __future__ import annotations

from django.core.exceptions import ValidationError

# code -> number of minor-unit decimal places used for display.
CURRENCIES: dict[str, int] = {
    "USD": 2,
    "EUR": 2,
    "GBP": 2,
    "JPY": 0,
    "CHF": 2,
    "CAD": 2,
    "AUD": 2,
    "NZD": 2,
    "CNY": 2,
    "HKD": 2,
    "SGD": 2,
    "INR": 2,
    "PKR": 2,
    "AED": 2,
    "SAR": 2,
    "ZAR": 2,
    "BRL": 2,
    "MXN": 2,
    "SEK": 2,
    "NOK": 2,
    "DKK": 2,
    "PLN": 2,
    "TRY": 2,
    "KRW": 0,
    "RUB": 2,
    # Crypto (stored with up to 4 dp under NUMERIC(19,4); see §7.1 for the
    # NUMERIC(30,8) extension when higher precision is required).
    "BTC": 4,
    "ETH": 4,
    "USDT": 4,
    "USDC": 4,
}

DEFAULT_CURRENCY = "USD"


def is_valid_currency(code: str) -> bool:
    return isinstance(code, str) and code.upper() in CURRENCIES


def minor_units(code: str) -> int:
    return CURRENCIES.get(code.upper(), 2)


def validate_currency(code: str) -> None:
    """Django field validator for ISO 4217 currency codes."""
    if not is_valid_currency(code):
        raise ValidationError(
            "%(code)s is not a supported ISO 4217 currency code.",
            params={"code": code},
        )
