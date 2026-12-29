from __future__ import annotations

from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    """Standard pagination envelope for all list endpoints."""

    items: list[T]
    total: int
    skip: int
    limit: int


class ErrorResponse(BaseModel):
    """Standardized JSON error response schema."""

    error_code: str
    message: str
    details: Optional[Any] = None

