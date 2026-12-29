from __future__ import annotations

from datetime import date
from decimal import Decimal

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.schemas.book import normalize_isbn
from app.services.borrow_service import calculate_overdue_and_fine


def test_calculate_overdue_and_fine_cases() -> None:
    due = date(2026, 1, 10)
    rate = Decimal("5.00")

    days, fine = calculate_overdue_and_fine(due, date(2026, 1, 8), rate)
    assert days == 0
    assert fine == Decimal("0.00")

    days, fine = calculate_overdue_and_fine(due, date(2026, 1, 10), rate)
    assert days == 0
    assert fine == Decimal("0.00")

    days, fine = calculate_overdue_and_fine(due, date(2026, 1, 11), rate)
    assert days == 1
    assert fine == Decimal("5.00")

    days, fine = calculate_overdue_and_fine(due, date(2026, 1, 13), rate)
    assert days == 3
    assert fine == Decimal("15.00")
    assert isinstance(fine, Decimal)


def test_normalize_isbn_strips_hyphens_and_spaces() -> None:
    assert normalize_isbn("978-1-4493-5573-9") == "9781449355739"


def test_password_hash_and_verify() -> None:
    hashed = hash_password("SecretPass123!")
    assert hashed != "SecretPass123!"
    assert verify_password("SecretPass123!", hashed)
    assert not verify_password("wrong", hashed)


def test_jwt_round_trip() -> None:
    token = create_access_token(user_id=42, role="ADMIN")
    claims = decode_access_token(token)
    assert claims["sub"] == "42"
    assert claims["role"] == "ADMIN"