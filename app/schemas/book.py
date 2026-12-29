from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


def normalize_isbn(raw_isbn: str) -> str:
    """Normalize ISBN by stripping spaces/hyphens and uppercasing 'X' (DEC-016)."""
    cleaned = raw_isbn.replace("-", "").replace(" ", "").strip().upper()
    if len(cleaned) < 10 or len(cleaned) > 20:
        raise ValueError("ISBN must be between 10 and 20 characters after removing hyphens/spaces.")
    return cleaned


class BookBase(BaseModel):
    """Shared validation for book create/update payloads."""

    title: str = Field(..., min_length=1, max_length=255, examples=["Python Programming"])
    author: str = Field(..., min_length=1, max_length=255, examples=["Mark Lutz"])
    isbn: str = Field(..., min_length=10, max_length=20, examples=["978-1-4493-5573-9"])
    category_id: int = Field(..., gt=0, examples=[1])
    total_copies: int = Field(..., ge=0, examples=[5])

    @field_validator("title", "author")
    @classmethod
    def strip_non_empty_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @field_validator("isbn")
    @classmethod
    def validate_and_normalize_isbn(cls, value: str) -> str:
        return normalize_isbn(value)


class BookCreate(BookBase):
    """Payload to add a new book."""


class BookUpdate(BookBase):
    """Payload to update an existing book."""


class BookResponse(BaseModel):
    """Book representation returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    author: str
    isbn: str
    category_id: int
    category_name: str
    total_copies: int
    available_copies: int
    borrowed_copies: int
    created_at: datetime

