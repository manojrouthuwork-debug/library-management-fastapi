from __future__ import annotations

from typing import Optional

from sqlalchemy import and_, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models import BorrowRecord, Member
from app.schemas.common import PaginatedResponse
from app.schemas.member import (
    MemberCreate,
    MemberResponse,
    MemberStatusUpdate,
    MemberUpdate,
)


def _to_member_response(member: Member, active_borrow_count: int = 0) -> MemberResponse:
    return MemberResponse(
        id=member.id,
        name=member.name,
        email=member.email,
        phone=member.phone,
        is_active=member.is_active,
        active_borrow_count=active_borrow_count,
        created_at=member.created_at,
    )


def create_member(db: Session, payload: MemberCreate) -> MemberResponse:
    """Register a new member; enforce email uniqueness when provided (BR-MEM-03)."""
    if payload.email is not None:
        existing = db.scalar(
            select(Member).where(func.lower(Member.email) == payload.email.lower())
        )
        if existing is not None:
            raise ConflictError(
                error_code="MEMBER_EMAIL_EXISTS",
                message=f"A member with email '{payload.email}' already exists.",
                details={"email": payload.email},
            )

    member = Member(
        name=payload.name,
        email=payload.email,
        phone=payload.phone,
        is_active=True,
    )
    db.add(member)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            error_code="MEMBER_EMAIL_EXISTS",
            message=f"A member with email '{payload.email}' already exists.",
            details={"email": payload.email},
        ) from exc

    db.refresh(member)
    return _to_member_response(member, active_borrow_count=0)


def list_members(
    db: Session,
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    skip: int = 0,
    limit: int = 20,
) -> PaginatedResponse[MemberResponse]:
    """List members with search, active-status filter, and pagination."""
    filters = []
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                Member.name.ilike(pattern),
                Member.email.ilike(pattern),
                Member.phone.ilike(pattern),
            )
        )
    if is_active is not None:
        filters.append(Member.is_active == is_active)

    total = db.scalar(select(func.count(Member.id)).where(*filters)) or 0

    rows = db.execute(
        select(Member, func.count(BorrowRecord.id).label("active_borrow_count"))
        .outerjoin(
            BorrowRecord,
            and_(
                BorrowRecord.member_id == Member.id,
                BorrowRecord.status == "BORROWED",
            ),
        )
        .where(*filters)
        .group_by(Member.id)
        .order_by(Member.id.asc())
        .offset(skip)
        .limit(limit)
    ).all()

    items = [
        _to_member_response(member, active_borrow_count=active_count)
        for member, active_count in rows
    ]
    return PaginatedResponse[MemberResponse](
        items=items,
        total=total,
        skip=skip,
        limit=limit,
    )


def get_member(db: Session, member_id: int) -> MemberResponse:
    """Retrieve a single member by ID with active borrow count."""
    row = db.execute(
        select(Member, func.count(BorrowRecord.id).label("active_borrow_count"))
        .outerjoin(
            BorrowRecord,
            and_(
                BorrowRecord.member_id == Member.id,
                BorrowRecord.status == "BORROWED",
            ),
        )
        .where(Member.id == member_id)
        .group_by(Member.id)
    ).first()

    if row is None:
        raise NotFoundError(
            error_code="MEMBER_NOT_FOUND",
            message=f"Member with id {member_id} was not found.",
            details={"member_id": member_id},
        )

    member, active_count = row
    return _to_member_response(member, active_borrow_count=active_count)


def update_member(db: Session, member_id: int, payload: MemberUpdate) -> MemberResponse:
    """Update a member's details while preserving email uniqueness."""
    member = db.get(Member, member_id)
    if member is None:
        raise NotFoundError(
            error_code="MEMBER_NOT_FOUND",
            message=f"Member with id {member_id} was not found.",
            details={"member_id": member_id},
        )

    if payload.email is not None:
        duplicate = db.scalar(
            select(Member).where(
                func.lower(Member.email) == payload.email.lower(),
                Member.id != member_id,
            )
        )
        if duplicate is not None:
            raise ConflictError(
                error_code="MEMBER_EMAIL_EXISTS",
                message=f"A member with email '{payload.email}' already exists.",
                details={"email": payload.email},
            )

    member.name = payload.name
    member.email = payload.email
    member.phone = payload.phone
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            error_code="MEMBER_EMAIL_EXISTS",
            message=f"A member with email '{payload.email}' already exists.",
            details={"email": payload.email},
        ) from exc

    db.refresh(member)
    active_count = (
        db.scalar(
            select(func.count(BorrowRecord.id)).where(
                BorrowRecord.member_id == member_id,
                BorrowRecord.status == "BORROWED",
            )
        )
        or 0
    )
    return _to_member_response(member, active_borrow_count=active_count)


def update_member_status(
    db: Session,
    member_id: int,
    payload: MemberStatusUpdate,
) -> MemberResponse:
    """Activate or deactivate a member; block deactivation if active borrows exist (BR-MEM-02)."""
    member = db.get(Member, member_id)
    if member is None:
        raise NotFoundError(
            error_code="MEMBER_NOT_FOUND",
            message=f"Member with id {member_id} was not found.",
            details={"member_id": member_id},
        )

    active_count = (
        db.scalar(
            select(func.count(BorrowRecord.id)).where(
                BorrowRecord.member_id == member_id,
                BorrowRecord.status == "BORROWED",
            )
        )
        or 0
    )

    if not payload.is_active and active_count > 0:
        raise BadRequestError(
            error_code="MEMBER_HAS_ACTIVE_BORROWS",
            message="Cannot deactivate a member who currently has active borrowed books.",
            details={"member_id": member_id, "active_borrow_count": active_count},
        )

    member.is_active = payload.is_active
    db.commit()
    db.refresh(member)
    return _to_member_response(member, active_borrow_count=active_count)

