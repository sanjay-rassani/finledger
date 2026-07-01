"""Unit + property tests for the Money value object (Req §7.1, §12)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from apps.common.money import CurrencyMismatchError, Money


def test_amount_quantized_to_four_places() -> None:
    m = Money.of("10.123456", "USD")
    assert m.amount == Decimal("10.1235")
    assert m.amount.as_tuple().exponent == -4


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        # Banker's rounding (ROUND_HALF_EVEN) at the 4th decimal place.
        ("2.50005", "2.5000"),  # 5 with even preceding digit -> down
        ("2.50015", "2.5002"),  # 5 with odd preceding digit -> up
        ("2.50025", "2.5002"),  # 5 with even preceding digit -> down
    ],
)
def test_bankers_rounding(raw: str, expected: str) -> None:
    assert Money.of(raw, "USD").amount == Decimal(expected)


def test_addition_and_subtraction() -> None:
    assert Money.of("10.00", "USD") + Money.of("5.25", "USD") == Money.of(
        "15.25", "USD"
    )
    assert Money.of("10.00", "USD") - Money.of("5.25", "USD") == Money.of("4.75", "USD")


def test_currency_mismatch_raises() -> None:
    with pytest.raises(CurrencyMismatchError):
        Money.of("1", "USD") + Money.of("1", "EUR")
    with pytest.raises(CurrencyMismatchError):
        _ = Money.of("1", "USD") < Money.of("1", "EUR")


def test_invalid_currency_raises() -> None:
    with pytest.raises(ValueError):
        Money.of("1", "ZZZ")


def test_multiply_and_negate() -> None:
    assert Money.of("2.00", "USD") * 3 == Money.of("6.00", "USD")
    assert (-Money.of("2.00", "USD")).amount == Decimal("-2.0000")
    assert Money.of("-2.00", "USD").abs() == Money.of("2.00", "USD")


def test_predicates() -> None:
    assert Money.zero("USD").is_zero
    assert Money.of("1", "USD").is_positive
    assert Money.of("-1", "USD").is_negative


def test_convert_to() -> None:
    usd = Money.of("100.00", "USD")
    eur = usd.convert_to("EUR", Decimal("0.9"))
    assert eur == Money.of("90.00", "EUR")


def test_display_rounding_uses_currency_minor_units() -> None:
    assert str(Money.of("10.1235", "USD")) == "10.12 USD"
    assert str(Money.of("10.6", "JPY")) == "11 JPY"  # JPY has 0 minor units


@given(
    amount=st.decimals(
        min_value=Decimal("-1e12"),
        max_value=Decimal("1e12"),
        allow_nan=False,
        allow_infinity=False,
    )
)
def test_money_is_always_quantized(amount: Decimal) -> None:
    m = Money(amount, "USD")
    assert m.amount.as_tuple().exponent == -4


@given(
    a=st.integers(min_value=-(10**8), max_value=10**8),
    b=st.integers(min_value=-(10**8), max_value=10**8),
)
def test_addition_is_commutative(a: int, b: int) -> None:
    ma, mb = Money.of(a, "USD"), Money.of(b, "USD")
    assert ma + mb == mb + ma
