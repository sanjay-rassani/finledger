"""Tests for the cursor pagination codec (Req §8.2)."""

from __future__ import annotations

import pytest
from rest_framework.exceptions import ValidationError

from apps.common.api.pagination import decode_cursor, encode_cursor


def test_cursor_roundtrip() -> None:
    payload = {"id": "abc-123", "created_at": "2026-01-01T00:00:00+00:00"}
    assert decode_cursor(encode_cursor(payload)) == payload


def test_decode_rejects_garbage() -> None:
    with pytest.raises(ValidationError):
        decode_cursor("!!!not-base64!!!")


def test_decode_rejects_missing_fields() -> None:
    bad = encode_cursor({"id": "x"})  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        decode_cursor(bad)
