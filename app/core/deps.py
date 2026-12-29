"""FastAPI dependencies shared across routers."""

from __future__ import annotations

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models import User


def get_current_issuer_id(db: Session = Depends(get_db)) -> int:
    """Resolve the staff user id used for borrow_records.issued_by.

    TODO(Phase 6): replace with ``current_user.id`` from JWT via ``get_current_user``.
    """
    settings = get_settings()
    user = db.scalar(select(User).where(User.username == settings.seed_staff_username))
    if user is None:
        raise NotFoundError(
            error_code="SEED_STAFF_USER_MISSING",
            message=(
                "Bootstrap staff user for issuing books was not found. "
                "Run: python -m scripts.seed --staff"
            ),
            details={"expected_username": settings.seed_staff_username},
        )
    return user.id