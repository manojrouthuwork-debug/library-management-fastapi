from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models import User
from app.schemas.borrow import BorrowIssueRequest, BorrowRecordResponse
from app.schemas.common import PaginatedResponse
from app.services import borrow_service

router = APIRouter(
    prefix="/borrow",
    tags=["Borrow & Return"],
    dependencies=[Depends(get_current_user)],
)


@router.post(
    "/issue",
    response_model=BorrowRecordResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Issue a book copy to a member",
)
def issue_book(
    payload: BorrowIssueRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BorrowRecordResponse:
    """Issue one available copy; stock and ledger update in one transaction."""
    return borrow_service.issue_book(db, payload, current_user.id)


@router.post(
    "/return/{record_id}",
    response_model=BorrowRecordResponse,
    summary="Return a borrowed book",
)
def return_book(
    record_id: int,
    db: Session = Depends(get_db),
) -> BorrowRecordResponse:
    """Mark a borrow record returned and restore inventory."""
    return borrow_service.return_book(db, record_id)


@router.get(
    "/records",
    response_model=PaginatedResponse[BorrowRecordResponse],
    summary="List borrow records",
)
def list_borrow_records(
    member_id: Optional[int] = Query(default=None, gt=0),
    book_id: Optional[int] = Query(default=None, gt=0),
    status: Optional[str] = Query(
        default=None,
        description="Filter by BORROWED, RETURNED, or derived OVERDUE",
    ),
    overdue_only: Optional[bool] = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[BorrowRecordResponse]:
    """List borrow ledger rows with optional filters."""
    return borrow_service.list_borrow_records(
        db,
        member_id=member_id,
        book_id=book_id,
        status=status,
        overdue_only=overdue_only,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/records/{record_id}",
    response_model=BorrowRecordResponse,
    summary="Get borrow record details",
)
def get_borrow_record(
    record_id: int,
    db: Session = Depends(get_db),
) -> BorrowRecordResponse:
    """Retrieve one borrow record by id."""
    return borrow_service.get_borrow_record(db, record_id)