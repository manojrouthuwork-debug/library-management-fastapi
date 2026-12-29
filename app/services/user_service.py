"""Application user management (ADMIN only)."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.core.security import hash_password
from app.models import User
from app.schemas.common import PaginatedResponse
from app.schemas.user import UserCreate, UserResponse, UserStatusUpdate


def _to_user_response(user: User) -> UserResponse:
    return UserResponse.model_validate(user)


def create_user(db: Session, payload: UserCreate) -> UserResponse:
    """Create a new ADMIN or LIBRARIAN account."""
    existing_username = db.scalar(select(User).where(User.username == payload.username))
    if existing_username is not None:
        raise ConflictError(
            error_code="USERNAME_EXISTS",
            message=f"Username '{payload.username}' is already taken.",
            details={"username": payload.username},
        )

    existing_email = db.scalar(select(User).where(User.email == payload.email))
    if existing_email is not None:
        raise ConflictError(
            error_code="EMAIL_EXISTS",
            message=f"Email '{payload.email}' is already registered.",
            details={"email": payload.email},
        )

    user = User(
        username=payload.username,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            error_code="USER_CONFLICT",
            message="Could not create user due to a uniqueness conflict.",
            details=None,
        ) from exc
    db.refresh(user)
    return _to_user_response(user)


def list_users(
    db: Session,
    *,
    role: Optional[str] = None,
    is_active: Optional[bool] = None,
    skip: int = 0,
    limit: int = 20,
) -> PaginatedResponse[UserResponse]:
    """List staff users with optional role and active filters."""
    filters = []
    if role is not None:
        filters.append(User.role == role)
    if is_active is not None:
        filters.append(User.is_active == is_active)

    total = db.scalar(select(func.count(User.id)).where(*filters)) or 0
    users = db.scalars(
        select(User)
        .where(*filters)
        .order_by(User.id.asc())
        .offset(skip)
        .limit(limit)
    ).all()

    return PaginatedResponse[UserResponse](
        items=[_to_user_response(user) for user in users],
        total=total,
        skip=skip,
        limit=limit,
    )


def update_user_status(
    db: Session,
    user_id: int,
    payload: UserStatusUpdate,
    *,
    acting_user_id: int,
) -> UserResponse:
    """Activate or deactivate a user; block self-deactivation (BR-AUTH-04)."""
    if payload.is_active is False and user_id == acting_user_id:
        raise BadRequestError(
            error_code="CANNOT_DEACTIVATE_SELF",
            message="You cannot deactivate your own account.",
            details={"user_id": user_id},
        )

    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError(
            error_code="USER_NOT_FOUND",
            message=f"User with id {user_id} was not found.",
            details={"user_id": user_id},
        )

    user.is_active = payload.is_active
    db.commit()
    db.refresh(user)
    return _to_user_response(user)