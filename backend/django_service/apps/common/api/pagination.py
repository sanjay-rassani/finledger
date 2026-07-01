"""Cursor-based pagination (Req §8.2).

Keyset pagination over ``(created_at DESC, id DESC)`` using an opaque base64
cursor encoding ``{"id": <uuid>, "created_at": <iso8601>}``. Stable under
inserts and avoids expensive OFFSET scans.
"""

from __future__ import annotations

import base64
import binascii
import json
from typing import Any

from django.db.models import Q, QuerySet
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import BasePagination
from rest_framework.request import Request
from rest_framework.response import Response

DEFAULT_PAGE_SIZE = 25
MAX_PAGE_SIZE = 100


def encode_cursor(payload: dict[str, str]) -> str:
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii")


def decode_cursor(cursor: str) -> dict[str, str]:
    try:
        raw = base64.urlsafe_b64decode(cursor.encode("ascii"))
        data = json.loads(raw)
    except (binascii.Error, ValueError, UnicodeDecodeError) as exc:
        raise ValidationError({"cursor": "Invalid cursor."}) from exc
    if not isinstance(data, dict) or "id" not in data or "created_at" not in data:
        raise ValidationError({"cursor": "Malformed cursor."})
    return data


class CursorPagination(BasePagination):
    page_size_query_param = "page_size"
    cursor_query_param = "cursor"
    count_query_param = "include_count"

    def __init__(self) -> None:
        self.has_next = False
        self.next_cursor: str | None = None
        self.total_count: int | None = None

    def _page_size(self, request: Request) -> int:
        raw = request.query_params.get(self.page_size_query_param)
        if raw is None:
            return DEFAULT_PAGE_SIZE
        try:
            size = int(raw)
        except (TypeError, ValueError) as exc:
            raise ValidationError(
                {self.page_size_query_param: "Must be an integer."}
            ) from exc
        if size < 1:
            raise ValidationError({self.page_size_query_param: "Must be >= 1."})
        return min(size, MAX_PAGE_SIZE)

    def paginate_queryset(
        self, queryset: QuerySet[Any], request: Request, view: Any = None
    ) -> list[Any]:
        page_size = self._page_size(request)
        queryset = queryset.order_by("-created_at", "-id")

        if request.query_params.get(self.count_query_param) in {"1", "true", "yes"}:
            self.total_count = queryset.count()

        cursor = request.query_params.get(self.cursor_query_param)
        if cursor:
            data = decode_cursor(cursor)
            created_at, obj_id = data["created_at"], data["id"]
            # For DESC ordering, the next page is strictly "older".
            queryset = queryset.filter(
                Q(created_at__lt=created_at) | Q(created_at=created_at, id__lt=obj_id)
            )

        window = list(queryset[: page_size + 1])
        self.has_next = len(window) > page_size
        page = window[:page_size]

        if self.has_next and page:
            last = page[-1]
            self.next_cursor = encode_cursor(
                {"id": str(last.id), "created_at": last.created_at.isoformat()}
            )
        return page

    def get_paginated_response(self, data: Any) -> Response:
        return Response(
            {
                "data": data,
                "pagination": {
                    "next_cursor": self.next_cursor,
                    "has_next": self.has_next,
                    "total_count": self.total_count,
                },
            }
        )
