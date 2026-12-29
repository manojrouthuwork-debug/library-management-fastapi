from __future__ import annotations

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, field_serializer


class DashboardReport(BaseModel):
    """Library-wide inventory and activity summary (FR-07.1)."""

    total_book_titles: int
    total_copies: int
    available_copies: int
    borrowed_copies: int
    total_members: int
    active_members: int
    overdue_records_count: int
    total_recorded_fines: Decimal

    @field_serializer("total_recorded_fines")
    @classmethod
    def serialize_total_fines(cls, value: Decimal) -> str:
        return f"{value:.2f}"


class OverdueRecordReport(BaseModel):
    """Single active overdue borrow for GET /reports/overdue (FR-07.2)."""

    id: int
    book_id: int
    book_title: str
    member_id: int
    member_name: str
    issue_date: date
    due_date: date
    overdue_days: int
    estimated_fine: Decimal

    @field_serializer("estimated_fine")
    @classmethod
    def serialize_estimated_fine(cls, value: Decimal) -> str:
        return f"{value:.2f}"


class MostBorrowedBookItem(BaseModel):
    """Ranked book row for GET /reports/most-borrowed (FR-07.3)."""

    book_id: int
    title: str
    author: str
    isbn: str
    borrow_count: int
    available_copies: int
    total_copies: int


class MostBorrowedBooksReport(BaseModel):
    """Top-N most borrowed books."""

    items: list[MostBorrowedBookItem] = Field(default_factory=list)