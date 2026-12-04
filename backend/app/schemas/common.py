"""Reusable schema primitives."""
from __future__ import annotations

import math
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: str | None = None


class MessageResponse(BaseModel):
    detail: str


class Paginated(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int


def paginate(items: list[Any], page: int, page_size: int) -> dict:
    total = len(items)
    pages = max(1, math.ceil(total / page_size)) if page_size else 1
    start = (page - 1) * page_size
    end = start + page_size
    return {
        "items": items[start:end],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": pages,
    }


class HealthCheck(BaseModel):
    status: str
    version: str
    environment: str
