from __future__ import annotations

import re
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class MemberBase(BaseModel):
    """Shared validation for member create/update payloads."""

    name: str = Field(..., min_length=1, max_length=150, examples=["Aarav Sharma"])
    email: Optional[str] = Field(
        default=None,
        max_length=255,
        examples=["aarav@college.edu"],
    )
    phone: Optional[str] = Field(
        default=None,
        max_length=20,
        examples=["9876543210"],
    )

    @field_validator("name")
    @classmethod
    def strip_non_empty_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Member name cannot be blank.")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_optional_email(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip().lower()
        if not cleaned:
            return None
        if not EMAIL_REGEX.match(cleaned):
            raise ValueError("Invalid email address format.")
        return cleaned

    @field_validator("phone")
    @classmethod
    def strip_optional_phone(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class MemberCreate(MemberBase):
    """Payload to register a new library member."""


class MemberUpdate(MemberBase):
    """Payload to update an existing library member."""


class MemberStatusUpdate(BaseModel):
    """Payload to activate or deactivate a library member."""

    is_active: bool = Field(..., examples=[False])


class MemberResponse(BaseModel):
    """Member representation returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: Optional[str]
    phone: Optional[str]
    is_active: bool
    active_borrow_count: int = 0
    created_at: datetime

