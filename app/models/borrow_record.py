from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.book import Book
    from app.models.member import Member
    from app.models.user import User


class BorrowRecord(Base):
    """Ledger entry tracking a single book issue and its eventual return."""

    __tablename__ = "borrow_records"
    __table_args__ = (
        CheckConstraint("due_date >= issue_date", name="due_date_after_issue"),
        CheckConstraint(
            "return_date IS NULL OR return_date >= issue_date",
            name="return_date_after_issue",
        ),
        CheckConstraint("fine_amount >= 0", name="fine_amount_non_negative"),
        CheckConstraint("status IN ('BORROWED', 'RETURNED')", name="valid_status"),
        CheckConstraint(
            "(status = 'BORROWED' AND return_date IS NULL) "
            "OR (status = 'RETURNED' AND return_date IS NOT NULL)",
            name="status_matches_return_date",
        ),
        Index("ix_borrow_records_member_id", "member_id"),
        Index("ix_borrow_records_book_id", "book_id"),
        Index("ix_borrow_records_status", "status"),
        Index("ix_borrow_records_status_due_date", "status", "due_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="RESTRICT"),
        nullable=False,
    )
    member_id: Mapped[int] = mapped_column(
        ForeignKey("members.id", ondelete="RESTRICT"),
        nullable=False,
    )
    issued_by: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    issue_date: Mapped[date] = mapped_column(Date, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    return_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    fine_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        server_default="0.00",
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="BORROWED")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    book: Mapped[Book] = relationship(back_populates="borrow_records")
    member: Mapped[Member] = relationship(back_populates="borrow_records")
    issuer: Mapped[User] = relationship(back_populates="issued_records")

