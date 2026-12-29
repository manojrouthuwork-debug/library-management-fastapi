from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.member import (
    MemberCreate,
    MemberResponse,
    MemberStatusUpdate,
    MemberUpdate,
)
from app.services import member_service

router = APIRouter(prefix="/members", tags=["Members"])


@router.post(
    "",
    response_model=MemberResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a library member",
)
def create_member(
    payload: MemberCreate,
    db: Session = Depends(get_db),
) -> MemberResponse:
    """Register a new student or patron as a library member."""
    return member_service.create_member(db, payload)


@router.get(
    "",
    response_model=PaginatedResponse[MemberResponse],
    summary="List and search members",
)
def list_members(
    search: Optional[str] = Query(
        default=None,
        description="Search by member name, email, or phone",
    ),
    is_active: Optional[bool] = Query(default=None, description="Filter by active status"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[MemberResponse]:
    """List library members with optional search and active-status filter."""
    return member_service.list_members(
        db,
        search=search,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{member_id}",
    response_model=MemberResponse,
    summary="Get member details",
)
def get_member(
    member_id: int,
    db: Session = Depends(get_db),
) -> MemberResponse:
    """Retrieve a single member by ID."""
    return member_service.get_member(db, member_id)


@router.put(
    "/{member_id}",
    response_model=MemberResponse,
    summary="Update member details",
)
def update_member(
    member_id: int,
    payload: MemberUpdate,
    db: Session = Depends(get_db),
) -> MemberResponse:
    """Update a member's name, email, or phone."""
    return member_service.update_member(db, member_id, payload)


@router.patch(
    "/{member_id}/status",
    response_model=MemberResponse,
    summary="Activate or deactivate a member",
)
def update_member_status(
    member_id: int,
    payload: MemberStatusUpdate,
    db: Session = Depends(get_db),
) -> MemberResponse:
    """Activate or deactivate a library member."""
    return member_service.update_member_status(db, member_id, payload)

