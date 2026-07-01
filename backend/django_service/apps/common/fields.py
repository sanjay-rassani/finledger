"""Reusable model fields enforcing data-architecture invariants (Req §7.1)."""

from __future__ import annotations

from typing import Any

from django.db import models

from apps.common.currencies import DEFAULT_CURRENCY, validate_currency

# NUMERIC(19,4) per Req §7.1 / ADR 002.
MONEY_MAX_DIGITS = 19
MONEY_DECIMAL_PLACES = 4


class MoneyAmountField(models.DecimalField):
    """A ``NUMERIC(19,4)`` decimal field for monetary amounts.

    Using a dedicated field keeps every money column consistent and makes it
    trivial to grep for / lint money usage. Never use ``FloatField`` for money.
    """

    def __init__(self, **kwargs: Any) -> None:
        kwargs.setdefault("max_digits", MONEY_MAX_DIGITS)
        kwargs.setdefault("decimal_places", MONEY_DECIMAL_PLACES)
        super().__init__(**kwargs)

    def deconstruct(self) -> Any:
        name, path, args, kwargs = super().deconstruct()
        # Keep migrations stable / explicit.
        kwargs["max_digits"] = self.max_digits
        kwargs["decimal_places"] = self.decimal_places
        return name, path, args, kwargs


class CurrencyField(models.CharField):
    """ISO 4217 currency code (CHAR(3), validated)."""

    def __init__(self, **kwargs: Any) -> None:
        kwargs.setdefault("max_length", 3)
        kwargs.setdefault("default", DEFAULT_CURRENCY)
        kwargs.setdefault("validators", [validate_currency])
        super().__init__(**kwargs)
