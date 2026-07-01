"""Global pytest fixtures."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from django.core.cache import cache


@pytest.fixture(autouse=True)
def _clear_cache() -> Iterator[None]:
    """Isolate tests that share Redis/locmem state (throttles, idempotency,
    balance cache, password-reset tokens)."""
    cache.clear()
    yield
    cache.clear()
