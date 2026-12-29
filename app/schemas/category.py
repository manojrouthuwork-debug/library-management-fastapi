from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CategoryBase(BaseModel):
    """Shared validation for category create/update payloads."""

    name: str = Field(..., min_length=1, max_length=100, examples=["Computer Science"])
    description: Optional[str] = Field(
        default=None,
        max_length=1000,
        examples=["Programming, algorithms, databases, and systems"],
    )

    @field_validator("name")
    @classmethod
    def strip_non_empty_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Category name cannot be blank.")
        return cleaned

    @field_validator("description")
    @classmethod
    def strip_optional_description(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class CategoryCreate(CategoryBase):
    """Payload to create a category."""


class CategoryUpdate(CategoryBase):
    """Payload to update a category."""


class CategoryResponse(BaseModel):
    """Category representation returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str]
    book_count: int = 0
    created_at: datetime

