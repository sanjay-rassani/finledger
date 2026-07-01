"""Exchange-rate tests (Req §3.6)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.common.money import Money
from apps.exchange_rates import services
from apps.exchange_rates.models import ExchangeRate
from apps.exchange_rates.providers import StaticRateProvider
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db


def test_static_provider_derives_cross_rates() -> None:
    provider = StaticRateProvider()
    rates = provider.get_rates("EUR", ["USD", "GBP"])
    # USD per EUR = (1 / 0.92) ~ 1.087
    assert rates["USD"] == Decimal("1") / Decimal("0.92")


def test_refresh_persists_rates() -> None:
    count = services.refresh_rates(base="USD", symbols=["EUR", "GBP", "USD"])
    assert count == 2  # USD->USD skipped
    assert ExchangeRate.objects.filter(
        base_currency="USD", quote_currency="EUR"
    ).exists()


def test_get_latest_rate_returns_most_recent() -> None:
    services.refresh_rates(base="USD", symbols=["EUR"])
    rate = services.get_latest_rate("USD", "EUR")
    assert rate is not None
    assert rate.quote_currency == "EUR"


def test_convert_uses_stored_rate_and_reports_identity() -> None:
    services.refresh_rates(base="USD", symbols=["EUR"])
    result = services.convert(Money.of("100.00", "USD"), "EUR")
    assert result.money.currency == "EUR"
    assert result.rate_id is not None
    assert result.money == Money.of("92.00", "EUR")


def test_convert_same_currency_is_identity() -> None:
    result = services.convert(Money.of("50.00", "USD"), "USD")
    assert result.money == Money.of("50.00", "USD")
    assert result.rate == Decimal("1")


def test_latest_endpoint() -> None:
    services.refresh_rates(base="USD", symbols=["EUR"])
    client = APIClient()
    client.force_authenticate(user=UserFactory())
    resp = client.get("/api/v1/exchange-rates/latest/?base=USD&quote=EUR")
    assert resp.status_code == 200
    assert resp.json()["quote_currency"] == "EUR"

    missing = client.get("/api/v1/exchange-rates/latest/?base=USD&quote=JPY")
    assert missing.status_code == 404
