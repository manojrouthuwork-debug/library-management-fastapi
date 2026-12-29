"""Read-only library reports and SQL aggregations (FR-07, BR-RPT-01..04)."""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.models import Book, BorrowRecord, Member
from app.schemas.common import PaginatedResponse
from app.schemas.report import (
    DashboardReport,
    MostBorrowedBookItem,
    MostBorrowedBooksReport,
    OverdueRecordReport,
)
from app.services.borrow_service import calculate_overdue_and_fine, library_today


def get_dashboard_report(db: Session) -> DashboardReport:
    """Aggregate inventory, membership, overdue, and recorded fine totals."""
    today = library_today()

    total_book_titles = db.scalar(select(func.count(Book.id))) or 0
    total_copies = int(
        db.scalar(select(func.coalesce(func.sum(Book.total_copies), 0))) or 0
    )
    available_copies = int(
        db.scalar(select(func.coalesce(func.sum(Book.available_copies), 0))) or 0
    )
    borrowed_copies = int(
        db.scalar(
            select(
                func.coalesce(func.sum(Book.total_copies - Book.available_copies), 0)
            )
        )
        or 0
    )

    active_borrow_rows = (
        db.scalar(
            select(func.count(BorrowRecord.id)).where(
                BorrowRecord.status == "BORROWED"
            )
        )
        or 0
    )
    # BR-RPT-01 consistency: inventory borrowed sum should match active ledger rows.
    assert borrowed_copies == active_borrow_rows

    total_members = db.scalar(select(func.count(Member.id))) or 0
    active_members = (
        db.scalar(
            select(func.count(Member.id)).where(Member.is_active.is_(True))
        )
        or 0
    )

    overdue_records_count = (
        db.scalar(
            select(func.count(BorrowRecord.id)).where(
                BorrowRecord.status == "BORROWED",
                BorrowRecord.due_date < today,
            )
        )
        or 0
    )

    fines_sum = db.scalar(
        select(func.coalesce(func.sum(BorrowRecord.fine_amount), 0)).where(
            BorrowRecord.status == "RETURNED"
        )
    )
    total_recorded_fines = Decimal(fines_sum or 0).quantize(Decimal("0.01"))

    return DashboardReport(
        total_book_titles=total_book_titles,
        total_copies=total_copies,
        available_copies=available_copies,
        borrowed_copies=borrowed_copies,
        total_members=total_members,
        active_members=active_members,
        overdue_records_count=overdue_records_count,
        total_recorded_fines=total_recorded_fines,
    )


def list_overdue_report(
    db: Session,
    *,
    skip: int = 0,
    limit: int = 20,
) -> PaginatedResponse[OverdueRecordReport]:
    """Paginated overdue borrows ordered by oldest due_date first (BR-RPT-02)."""
    settings = get_settings()
    today = library_today()
    filters = (
        BorrowRecord.status == "BORROWED",
        BorrowRecord.due_date < today,
    )

    total = (
        db.scalar(select(func.count(BorrowRecord.id)).where(*filters)) or 0
    )

    records = db.scalars(
        select(BorrowRecord)
        .options(
            joinedload(BorrowRecord.book),
            joinedload(BorrowRecord.member),
        )
        .where(*filters)
        .order_by(BorrowRecord.due_date.asc(), BorrowRecord.id.asc())
        .offset(skip)
        .limit(limit)
    ).all()

    items: list[OverdueRecordReport] = []
    for record in records:
        overdue_days, estimated_fine = calculate_overdue_and_fine(
            record.due_date,
            today,
            settings.fine_per_day,
        )
        items.append(
            OverdueRecordReport(
                id=record.id,
                book_id=record.book_id,
                book_title=record.book.title,
                member_id=record.member_id,
                member_name=record.member.name,
                issue_date=record.issue_date,
                due_date=record.due_date,
                overdue_days=overdue_days,
                estimated_fine=estimated_fine,
            )
        )

    return PaginatedResponse[OverdueRecordReport](
        items=items,
        total=total,
        skip=skip,
        limit=limit,
    )


def get_most_borrowed_books(
    db: Session,
    *,
    limit: int = 10,
) -> MostBorrowedBooksReport:
    """Top books by total borrow record count (BR-RPT-04, DEC-024)."""
    rows = db.execute(
        select(
            Book.id.label("book_id"),
            Book.title,
            Book.author,
            Book.isbn,
            Book.available_copies,
            Book.total_copies,
            func.count(BorrowRecord.id).label("borrow_count"),
        )
        .join(BorrowRecord, BorrowRecord.book_id == Book.id)
        .group_by(Book.id)
        .order_by(
            func.count(BorrowRecord.id).desc(),
            Book.id.asc(),
        )
        .limit(limit)
    ).all()

    items = [
        MostBorrowedBookItem(
            book_id=row.book_id,
            title=row.title,
            author=row.author,
            isbn=row.isbn,
            borrow_count=row.borrow_count,
            available_copies=row.available_copies,
            total_copies=row.total_copies,
        )
        for row in rows
    ]
    return MostBorrowedBooksReport(items=items)