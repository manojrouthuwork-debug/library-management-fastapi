from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.schemas.common import PaginatedResponse
from app.schemas.report import (
    DashboardReport,
    MostBorrowedBooksReport,
    OverdueRecordReport,
)
from app.services import report_service

router = APIRouter(
    prefix="/reports",
    tags=["Reports"],
    dependencies=[Depends(get_current_user)],
)


@router.get(
    "/dashboard",
    response_model=DashboardReport,
    summary="Library dashboard summary",
)
def dashboard_report(db: Session = Depends(get_db)) -> DashboardReport:
    """Aggregate counts for books, members, overdue rows, and recorded fines."""
    return report_service.get_dashboard_report(db)


@router.get(
    "/overdue",
    response_model=PaginatedResponse[OverdueRecordReport],
    summary="Overdue borrowed books",
)
def overdue_report(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[OverdueRecordReport]:
    """Active borrows past due_date, oldest first."""
    return report_service.list_overdue_report(db, skip=skip, limit=limit)


@router.get(
    "/most-borrowed",
    response_model=MostBorrowedBooksReport,
    summary="Most borrowed books",
)
def most_borrowed_report(
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
) -> MostBorrowedBooksReport:
    """Books ranked by total borrow record count."""
    return report_service.get_most_borrowed_books(db, limit=limit)