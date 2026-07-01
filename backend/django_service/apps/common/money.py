"""The ``Money`` value object (Req §7.1, ADR 002).

Money is an immutable (amount, currency) pair. Amounts are ``decimal.Decimal``
quantised to the storage scale (4 dp, matching ``NUMERIC(19,4)``) using
``ROUND_HALF_EVEN`` (banker's rounding). ``float`` is never used.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation

from apps.common.currencies import is_valid_currency, minor_units

# Storage scale for NUMERIC(19,4).
STORAGE_EXPONENT = Decimal("0.0001")

Numeric = int | str | Decimal


class CurrencyMismatchError(ValueError):
    """Raised when an operation mixes two different currencies."""


@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str

    def __post_init__(self) -> None:
        currency = self.currency.upper()
        if not is_valid_currency(currency):
            raise ValueError(f"Unsupported currency: {self.currency!r}")
        try:
            amount = Decimal(self.amount).quantize(
                STORAGE_EXPONENT, rounding=ROUND_HALF_EVEN
            )
        except (InvalidOperation, TypeError) as exc:
            raise ValueError(f"Invalid money amount: {self.amount!r}") from exc
        # Bypass frozen to normalise.
        object.__setattr__(self, "amount", amount)
        object.__setattr__(self, "currency", currency)

    # -- constructors -------------------------------------------------------
    @classmethod
    def zero(cls, currency: str) -> Money:
        return cls(Decimal("0"), currency)

    @classmethod
    def of(cls, amount: Numeric, currency: str) -> Money:
        return cls(Decimal(amount), currency)

    # -- invariants ---------------------------------------------------------
    def _check_currency(self, other: Money) -> None:
        if self.currency != other.currency:
            raise CurrencyMismatchError(
                f"Cannot operate on {self.currency} and {other.currency}"
            )

    # -- arithmetic ---------------------------------------------------------
    def __add__(self, other: Money) -> Money:
        self._check_currency(other)
        return Money(self.amount + other.amount, self.currency)

    def __sub__(self, other: Money) -> Money:
        self._check_currency(other)
        return Money(self.amount - other.amount, self.currency)

    def __mul__(self, factor: Numeric) -> Money:
        return Money(self.amount * Decimal(factor), self.currency)

    def __neg__(self) -> Money:
        return Money(-self.amount, self.currency)

    def abs(self) -> Money:
        return Money(abs(self.amount), self.currency)

    # -- comparisons --------------------------------------------------------
    def __lt__(self, other: Money) -> bool:
        self._check_currency(other)
        return self.amount < other.amount

    def __le__(self, other: Money) -> bool:
        self._check_currency(other)
        return self.amount <= other.amount

    def __gt__(self, other: Money) -> bool:
        self._check_currency(other)
        return self.amount > other.amount

    def __ge__(self, other: Money) -> bool:
        self._check_currency(other)
        return self.amount >= other.amount

    # -- predicates ---------------------------------------------------------
    @property
    def is_zero(self) -> bool:
        return self.amount == 0

    @property
    def is_positive(self) -> bool:
        return self.amount > 0

    @property
    def is_negative(self) -> bool:
        return self.amount < 0

    # -- conversion / display ----------------------------------------------
    def convert_to(self, currency: str, rate: Numeric) -> Money:
        """Convert to ``currency`` using ``rate`` (quote per unit of base)."""
        return Money(self.amount * Decimal(rate), currency)

    def rounded_for_display(self) -> Decimal:
        exponent = Decimal(10) ** -minor_units(self.currency)
        return self.amount.quantize(exponent, rounding=ROUND_HALF_EVEN)

    def __str__(self) -> str:
        return f"{self.rounded_for_display()} {self.currency}"
