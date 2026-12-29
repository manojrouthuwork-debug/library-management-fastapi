from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.borrow_record import BorrowRecord
    from app.models.category import Category


class Book(Base):
    """Library book title with copy-level inventory counts."""

    __tablename__ = "books"
    __table_args__ = (
        CheckConstraint("total_copies >= 0", name="total_copies_non_negative"),
        CheckConstraint(
            "available_copies >= 0 AND available_copies <= total_copies",
            name="available_copies_valid_range",
        ),
        Index("ix_books_title", "title"),
        Index("ix_books_author", "author"),
        Index("ix_books_category_id", "category_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    author: Mapped[str] = mapped_column(String(255), nullable=False)
    isbn: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
    )
    total_copies: Mapped[int] = mapped_column(Integer, nullable=False)
    available_copies: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    category: Mapped[Category] = relationship(back_populates="books")
    borrow_records: Mapped[list[BorrowRecord]] = relationship(back_populates="book")

