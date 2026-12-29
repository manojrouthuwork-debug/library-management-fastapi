from __future__ import annotations

from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models import Book, Category
from app.schemas.category import CategoryCreate, CategoryResponse, CategoryUpdate
from app.schemas.common import PaginatedResponse


def _to_category_response(category: Category, book_count: int) -> CategoryResponse:
    return CategoryResponse(
        id=category.id,
        name=category.name,
        description=category.description,
        book_count=book_count,
        created_at=category.created_at,
    )


def create_category(db: Session, payload: CategoryCreate) -> CategoryResponse:
    """Create a new book category enforcing case-insensitive name uniqueness (BR-CAT-01)."""
    existing = db.scalar(
        select(Category).where(func.lower(Category.name) == payload.name.lower())
    )
    if existing is not None:
        raise ConflictError(
            error_code="CATEGORY_NAME_EXISTS",
            message=f"Category '{payload.name}' already exists.",
            details={"name": payload.name},
        )

    category = Category(name=payload.name, description=payload.description)
    db.add(category)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            error_code="CATEGORY_NAME_EXISTS",
            message=f"Category '{payload.name}' already exists.",
            details={"name": payload.name},
        ) from exc

    db.refresh(category)
    return _to_category_response(category, book_count=0)


def list_categories(
    db: Session,
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 20,
) -> PaginatedResponse[CategoryResponse]:
    """Return paginated categories with their book counts."""
    filters = []
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(Category.name.ilike(pattern))

    total = db.scalar(select(func.count(Category.id)).where(*filters)) or 0

    rows = db.execute(
        select(Category, func.count(Book.id).label("book_count"))
        .outerjoin(Book, Book.category_id == Category.id)
        .where(*filters)
        .group_by(Category.id)
        .order_by(Category.name.asc())
        .offset(skip)
        .limit(limit)
    ).all()

    items = [_to_category_response(category, book_count) for category, book_count in rows]
    return PaginatedResponse[CategoryResponse](
        items=items,
        total=total,
        skip=skip,
        limit=limit,
    )


def get_category(db: Session, category_id: int) -> CategoryResponse:
    """Return a single category by ID with its book count."""
    row = db.execute(
        select(Category, func.count(Book.id).label("book_count"))
        .outerjoin(Book, Book.category_id == Category.id)
        .where(Category.id == category_id)
        .group_by(Category.id)
    ).first()

    if row is None:
        raise NotFoundError(
            error_code="CATEGORY_NOT_FOUND",
            message=f"Category with id {category_id} was not found.",
            details={"category_id": category_id},
        )

    category, book_count = row
    return _to_category_response(category, book_count)


def update_category(db: Session, category_id: int, payload: CategoryUpdate) -> CategoryResponse:
    """Update a category's name and description while preserving uniqueness."""
    category = db.get(Category, category_id)
    if category is None:
        raise NotFoundError(
            error_code="CATEGORY_NOT_FOUND",
            message=f"Category with id {category_id} was not found.",
            details={"category_id": category_id},
        )

    duplicate = db.scalar(
        select(Category).where(
            func.lower(Category.name) == payload.name.lower(),
            Category.id != category_id,
        )
    )
    if duplicate is not None:
        raise ConflictError(
            error_code="CATEGORY_NAME_EXISTS",
            message=f"Category '{payload.name}' already exists.",
            details={"name": payload.name},
        )

    category.name = payload.name
    category.description = payload.description
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            error_code="CATEGORY_NAME_EXISTS",
            message=f"Category '{payload.name}' already exists.",
            details={"name": payload.name},
        ) from exc

    db.refresh(category)
    book_count = db.scalar(select(func.count(Book.id)).where(Book.category_id == category_id)) or 0
    return _to_category_response(category, book_count=book_count)


def delete_category(db: Session, category_id: int) -> None:
    """Delete a category only if no books are assigned to it (BR-CAT-02)."""
    category = db.get(Category, category_id)
    if category is None:
        raise NotFoundError(
            error_code="CATEGORY_NOT_FOUND",
            message=f"Category with id {category_id} was not found.",
            details={"category_id": category_id},
        )

    book_count = db.scalar(select(func.count(Book.id)).where(Book.category_id == category_id)) or 0
    if book_count > 0:
        raise ConflictError(
            error_code="CATEGORY_IN_USE",
            message="Cannot delete a category that still has books assigned to it.",
            details={"category_id": category_id, "book_count": book_count},
        )

    db.delete(category)
    db.commit()

