"""Authentication business logic."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import UnauthorizedError
from app.core.security import (
    INVALID_CREDENTIALS_MESSAGE,
    create_access_token,
    verify_password,
)
from app.models import User
from app.schemas.auth import LoginResponse
from app.schemas.user import UserResponse


def authenticate_user(db: Session, username: str, password: str) -> User:
    """Validate credentials; generic errors for wrong user/password (BR-AUTH-05)."""
    cleaned_username = username.strip()
    user = db.scalar(select(User).where(User.username == cleaned_username))
    if user is None or not verify_password(password, user.password_hash):
        raise UnauthorizedError(
            error_code="INVALID_CREDENTIALS",
            message=INVALID_CREDENTIALS_MESSAGE,
            details=None,
        )
    if not user.is_active:
        raise UnauthorizedError(
            error_code="USER_INACTIVE",
            message="User account is inactive.",
            details={"user_id": user.id},
        )
    return user


def login(db: Session, username: str, password: str) -> LoginResponse:
    """Authenticate and return JWT plus public user profile."""
    user = authenticate_user(db, username, password)
    token = create_access_token(user_id=user.id, role=user.role)
    return LoginResponse(
        access_token=token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


def issue_token(db: Session, username: str, password: str) -> str:
    """Authenticate and return only the access token (Swagger OAuth2 form)."""
    user = authenticate_user(db, username, password)
    return create_access_token(user_id=user.id, role=user.role)