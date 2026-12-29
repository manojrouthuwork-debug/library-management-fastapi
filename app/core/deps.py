"""FastAPI dependencies shared across routers."""

from __future__ import annotations

from typing import Callable, Optional

import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token, token_user_id
from app.models import User

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/token",
    auto_error=False,
)


def get_current_user(
    token: Optional[str] = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate JWT and re-load the active user from PostgreSQL (BR-AUTH-02)."""
    if not token:
        raise UnauthorizedError(
            error_code="NOT_AUTHENTICATED",
            message="Authentication required. Provide a valid Bearer token.",
            details=None,
        )

    try:
        claims = decode_access_token(token)
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError(
            error_code="TOKEN_EXPIRED",
            message="Access token has expired.",
            details=None,
        ) from exc
    except jwt.PyJWTError as exc:
        raise UnauthorizedError(
            error_code="INVALID_TOKEN",
            message="Access token is invalid.",
            details=None,
        ) from exc

    user_id = token_user_id(claims)
    if user_id is None:
        raise UnauthorizedError(
            error_code="INVALID_TOKEN",
            message="Access token is invalid.",
            details=None,
        )

    user = db.get(User, user_id)
    if user is None:
        raise UnauthorizedError(
            error_code="INVALID_TOKEN",
            message="Access token is invalid.",
            details=None,
        )
    if not user.is_active:
        raise UnauthorizedError(
            error_code="USER_INACTIVE",
            message="User account is inactive.",
            details={"user_id": user.id},
        )
    return user


def require_roles(*allowed_roles: str) -> Callable[..., User]:
    """Require the current user to have one of the given roles (BR-AUTH-03)."""

    def _role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise ForbiddenError(
                error_code="INSUFFICIENT_PERMISSIONS",
                message="You do not have permission to perform this action.",
                details={"required_roles": list(allowed_roles), "role": current_user.role},
            )
        return current_user

    return _role_checker


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Shortcut dependency for ADMIN-only routes."""
    if current_user.role != "ADMIN":
        raise ForbiddenError(
            error_code="INSUFFICIENT_PERMISSIONS",
            message="You do not have permission to perform this action.",
            details={"required_roles": ["ADMIN"], "role": current_user.role},
        )
    return current_user