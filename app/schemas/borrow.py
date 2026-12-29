from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_serializer


class BorrowIssueRequest(BaseModel):
    """Payload for issuing one book copy to a member."""

    book_id: int = Field(..., gt=0, examples=[1])
    member_id: int = Field(..., gt=0, examples=[1])


class BorrowRecordResponse(BaseModel):
    """Borrow ledger row with derived overdue fields for API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    book_id: int
    book_title: str
    member_id: int
    member_name: str
    issued_by: int
    issued_by_username: str
    issue_date: date
    due_date: date
    return_date: Optional[date]
    fine_amount: Decimal
    status: str
    display_status: str
    overdue_days: int
    is_overdue: bool

    @field_serializer("fine_amount")
    @classmethod
    def serialize_fine_amount(cls, value: Decimal) -> str:
        return f"{value:.2f}"