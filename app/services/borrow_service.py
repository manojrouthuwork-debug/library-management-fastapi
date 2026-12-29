"""Book issue, return, fines, and borrow record queries."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Optional
from zoneinfo import ZoneInfo

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings, get_settings
from app.core.exceptions import BadRequestError, NotFoundError
from app.models import Book, BorrowRecord, Member, User
from app.schemas.borrow import BorrowIssueRequest, BorrowRecordResponse
from app.schemas.common import PaginatedResponse


def library_today(settings: Optional[Settings] = None) -> date:
    """Current calendar date in the configured library timezone (DEC-018)."""
    cfg = settings or get_settings()
    now = datetime.now(ZoneInfo(cfg.library_timezone))
    return now.date()


def calculate_overdue_and_fine(
    due_date: date,
    reference_date: date,
    fine_per_day: Decimal,
) -> tuple[int, Decimal]:
    """Pure fine math (BR-FIN-01..04) — easy to unit-test without a database."""
    overdue_days = max(0, (reference_date - due_date).days)
    fine_amount = (Decimal(overdue_days) * fine_per_day).quantize(Decimal("0.01"))
    return overdue_days, fine_amount


def _derive_display_fields(
    record: BorrowRecord,
    reference_date: date,
) -> tuple[str, int, bool]:
    """Map stored status + dates to display_status, overdue_days, is_overdue."""
    if record.status == "RETURNED":
        ref = record.return_date or reference_date
        overdue_days, _ = calculate_overdue_and_fine(
            record.due_date,
            ref,
            Decimal("0"),
        )
        return "RETURNED", overdue_days, False

    overdue_days, _ = calculate_overdue_and_fine(
        record.due_date,
        reference_date,
        Decimal("0"),
    )
    if overdue_days > 0:
        return "OVERDUE", overdue_days, True
    return "BORROWED", 0, False


def _to_borrow_response(
    record: BorrowRecord,
    reference_date: Optional[date] = None,
) -> BorrowRecordResponse:
    ref = reference_date or library_today()
    display_status, overdue_days, is_overdue = _derive_display_fields(record, ref)
    return BorrowRecordResponse(
        id=record.id,
        book_id=record.book_id,
        book_title=record.book.title,
        member_id=record.member_id,
        member_name=record.member.name,
        issued_by=record.issued_by,
        issued_by_username=record.issuer.username,
        issue_date=record.issue_date,
        due_date=record.due_date,
        return_date=record.return_date,
        fine_amount=record.fine_amount,
        status=record.status,
        display_status=display_status,
        overdue_days=overdue_days,
        is_overdue=is_overdue,
    )


def _borrow_detail_query():
    return select(BorrowRecord).options(
        joinedload(BorrowRecord.book),
        joinedload(BorrowRecord.member),
        joinedload(BorrowRecord.issuer),
    )


def _apply_borrow_list_filters(
    filters: list,
    *,
    member_id: Optional[int] = None,
    book_id: Optional[int] = None,
    status: Optional[str] = None,
    overdue_only: Optional[bool] = None,
    today: date,
) -> None:
    if member_id is not None:
        filters.append(BorrowRecord.member_id == member_id)
    if book_id is not None:
        filters.append(BorrowRecord.book_id == book_id)
    if status == "OVERDUE":
        filters.append(
            and_(BorrowRecord.status == "BORROWED", BorrowRecord.due_date < today)
        )
    elif status is not None:
        filters.append(BorrowRecord.status == status)
    if overdue_only:
        filters.append(
            and_(BorrowRecord.status == "BORROWED", BorrowRecord.due_date < today)
        )


def issue_book(
    db: Session,
    payload: BorrowIssueRequest,
    issued_by: int,
) -> BorrowRecordResponse:
    """Issue one copy atomically with row lock on the book (BR-ISS-01..08)."""
    settings = get_settings()
    today = library_today(settings)

    member = db.get(Member, payload.member_id)
    if member is None:
        raise NotFoundError(
            error_code="MEMBER_NOT_FOUND",
            message=f"Member with id {payload.member_id} was not found.",
            details={"member_id": payload.member_id},
        )
    if not member.is_active:
        raise BadRequestError(
            error_code="MEMBER_INACTIVE",
            message="Cannot issue books to an inactive member.",
            details={"member_id": payload.member_id},
        )

    active_count = (
        db.scalar(
            select(func.count(BorrowRecord.id)).where(
                BorrowRecord.member_id == payload.member_id,
                BorrowRecord.status == "BORROWED",
            )
        )
        or 0
    )
    if active_count >= settings.max_borrows_per_member:
        raise BadRequestError(
            error_code="MAX_BORROWS_EXCEEDED",
            message=(
                f"Member already has the maximum of {settings.max_borrows_per_member} "
                "active borrowed books."
            ),
            details={
                "member_id": payload.member_id,
                "active_borrow_count": active_count,
                "max_borrows_per_member": settings.max_borrows_per_member,
            },
        )

    duplicate = db.scalar(
        select(BorrowRecord.id).where(
            BorrowRecord.member_id == payload.member_id,
            BorrowRecord.book_id == payload.book_id,
            BorrowRecord.status == "BORROWED",
        )
    )
    if duplicate is not None:
        raise BadRequestError(
            error_code="DUPLICATE_ACTIVE_BORROW",
            message="Member already has an active borrow for this book.",
            details={
                "member_id": payload.member_id,
                "book_id": payload.book_id,
                "existing_record_id": duplicate,
            },
        )

    book = db.scalar(
        select(Book).where(Book.id == payload.book_id).with_for_update()
    )
    if book is None:
        raise NotFoundError(
            error_code="BOOK_NOT_FOUND",
            message=f"Book with id {payload.book_id} was not found.",
            details={"book_id": payload.book_id},
        )
    if book.available_copies < 1:
        raise BadRequestError(
            error_code="BOOK_UNAVAILABLE",
            message="No copies of this book are currently available.",
            details={"book_id": payload.book_id, "available_copies": book.available_copies},
        )

    issuer = db.get(User, issued_by)
    if issuer is None:
        raise NotFoundError(
            error_code="SEED_STAFF_USER_MISSING",
            message="Issuing staff user was not found.",
            details={"issued_by": issued_by},
        )

    due_date = today + timedelta(days=settings.borrow_duration_days)
    record = BorrowRecord(
        book_id=book.id,
        member_id=member.id,
        issued_by=issued_by,
        issue_date=today,
        due_date=due_date,
        return_date=None,
        fine_amount=Decimal("0.00"),
        status="BORROWED",
    )
    book.available_copies -= 1
    db.add(record)
    db.commit()
    db.refresh(record)

    loaded = db.scalar(_borrow_detail_query().where(BorrowRecord.id == record.id))
    assert loaded is not None
    return _to_borrow_response(loaded, today)


def return_book(db: Session, record_id: int) -> BorrowRecordResponse:
    """Return one borrow record atomically (BR-RET-01..05)."""
    settings = get_settings()
    today = library_today(settings)

    record = db.scalar(
        select(BorrowRecord)
        .where(BorrowRecord.id == record_id)
        .with_for_update()
    )
    if record is None:
        raise NotFoundError(
            error_code="BORROW_RECORD_NOT_FOUND",
            message=f"Borrow record with id {record_id} was not found.",
            details={"record_id": record_id},
        )
    if record.status == "RETURNED":
        raise BadRequestError(
            error_code="ALREADY_RETURNED",
            message="This book has already been returned.",
            details={"record_id": record_id},
        )

    book = db.scalar(select(Book).where(Book.id == record.book_id).with_for_update())
    if book is None:
        raise NotFoundError(
            error_code="BOOK_NOT_FOUND",
            message=f"Book with id {record.book_id} was not found.",
            details={"book_id": record.book_id},
        )

    _, fine_amount = calculate_overdue_and_fine(
        record.due_date,
        today,
        settings.fine_per_day,
    )
    record.return_date = today
    record.fine_amount = fine_amount
    record.status = "RETURNED"
    book.available_copies += 1

    db.commit()

    loaded = db.scalar(_borrow_detail_query().where(BorrowRecord.id == record.id))
    assert loaded is not None
    return _to_borrow_response(loaded, today)


def list_borrow_records(
    db: Session,
    *,
    member_id: Optional[int] = None,
    book_id: Optional[int] = None,
    status: Optional[str] = None,
    overdue_only: Optional[bool] = None,
    skip: int = 0,
    limit: int = 20,
) -> PaginatedResponse[BorrowRecordResponse]:
    """List borrow records with optional filters and pagination."""
    today = library_today()
    filters: list = []
    _apply_borrow_list_filters(
        filters,
        member_id=member_id,
        book_id=book_id,
        status=status,
        overdue_only=overdue_only,
        today=today,
    )

    total = db.scalar(select(func.count(BorrowRecord.id)).where(*filters)) or 0
    records = db.scalars(
        _borrow_detail_query()
        .where(*filters)
        .order_by(BorrowRecord.id.desc())
        .offset(skip)
        .limit(limit)
    ).all()

    return PaginatedResponse[BorrowRecordResponse](
        items=[_to_borrow_response(r, today) for r in records],
        total=total,
        skip=skip,
        limit=limit,
    )


def get_borrow_record(db: Session, record_id: int) -> BorrowRecordResponse:
    """Fetch a single borrow record by id."""
    record = db.scalar(_borrow_detail_query().where(BorrowRecord.id == record_id))
    if record is None:
        raise NotFoundError(
            error_code="BORROW_RECORD_NOT_FOUND",
            message=f"Borrow record with id {record_id} was not found.",
            details={"record_id": record_id},
        )
    return _to_borrow_response(record, library_today())


def list_member_borrows(
    db: Session,
    member_id: int,
    *,
    status: Optional[str] = None,
    overdue_only: Optional[bool] = None,
    skip: int = 0,
    limit: int = 20,
) -> PaginatedResponse[BorrowRecordResponse]:
    """Borrow history for one member (FR-04.7)."""
    member = db.get(Member, member_id)
    if member is None:
        raise NotFoundError(
            error_code="MEMBER_NOT_FOUND",
            message=f"Member with id {member_id} was not found.",
            details={"member_id": member_id},
        )
    return list_borrow_records(
        db,
        member_id=member_id,
        status=status,
        overdue_only=overdue_only,
        skip=skip,
        limit=limit,
    )