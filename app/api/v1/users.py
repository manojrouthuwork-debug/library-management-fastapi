from __future__ import annotations

from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_admin
from app.models import User
from app.schemas.common import PaginatedResponse
from app.schemas.user import UserCreate, UserResponse, UserStatusUpdate
from app.services import user_service

router = APIRouter(
    prefix="/users",
    tags=["Users"],
    dependencies=[Depends(require_admin)],
)


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a staff user (ADMIN only)",
)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
) -> UserResponse:
    """Create a new ADMIN or LIBRARIAN account."""
    return user_service.create_user(db, payload)


@router.get(
    "",
    response_model=PaginatedResponse[UserResponse],
    summary="List staff users (ADMIN only)",
)
def list_users(
    role: Optional[Literal["ADMIN", "LIBRARIAN"]] = Query(default=None),
    is_active: Optional[bool] = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[UserResponse]:
    """List application users with optional filters."""
    return user_service.list_users(
        db,
        role=role,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )


@router.patch(
    "/{user_id}/status",
    response_model=UserResponse,
    summary="Activate or deactivate a user (ADMIN only)",
)
def update_user_status(
    user_id: int,
    payload: UserStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """Change a user's active flag; cannot deactivate yourself."""
    return user_service.update_user_status(
        db,
        user_id,
        payload,
        acting_user_id=current_user.id,
    )