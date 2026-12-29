from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.user import UserResponse


class LoginRequest(BaseModel):
    """JSON login body for POST /auth/login."""

    username: str = Field(..., min_length=1, max_length=100, examples=["admin"])
    password: str = Field(..., min_length=1, max_length=128)


class TokenResponse(BaseModel):
    """OAuth2-style token response (POST /auth/token)."""

    access_token: str
    token_type: str = "bearer"


class LoginResponse(BaseModel):
    """JSON login response including user profile."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse