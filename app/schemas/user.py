from __future__ import annotations

import re
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class UserCreate(BaseModel):
    """ADMIN-only payload to create a staff user."""

    username: str = Field(..., min_length=3, max_length=100, examples=["priya_lib"])
    email: str = Field(..., max_length=255, examples=["priya@college.edu"])
    password: str = Field(..., min_length=8, max_length=128, examples=["StrongPassword123"])
    role: Literal["ADMIN", "LIBRARIAN"] = Field(..., examples=["LIBRARIAN"])

    @field_validator("username")
    @classmethod
    def strip_username(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Username cannot be blank.")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not EMAIL_REGEX.match(cleaned):
            raise ValueError("Invalid email address.")
        return cleaned


class UserStatusUpdate(BaseModel):
    """Activate or deactivate a staff user."""

    is_active: bool


class UserResponse(BaseModel):
    """Staff user returned by the API (never includes password_hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    role: str
    is_active: bool
    created_at: datetime