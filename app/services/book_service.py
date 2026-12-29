from __future__ import annotations

from typing import Optional

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models import Book, BorrowRecord, Category
from app.schemas.book import BookCreate, BookResponse, BookUpdate
from app.schemas.common import PaginatedResponse


def _to_book_response(book: Book) -> BookResponse:
    return BookResponse(
        id=book.id,
        title=book.title,
        author=book.author,
        isbn=book.isbn,
        category_id=book.category_id,
        category_name=book.category.name,
        total_copies=book.total_copies,
        available_copies=book.available_copies,
        borrowed_copies=book.total_copies - book.available_copies,
        created_at=book.created_at,
    )


def create_book(db: Session, payload: BookCreate) -> BookResponse:
    """Create a new book with unique ISBN and available_copies = total_copies."""
    category = db.get(Category, payload.category_id)
    if category is None:
        raise NotFoundError(
            error_code="CATEGORY_NOT_FOUND",
            message=f"Category with id {payload.category_id} was not found.",
            details={"category_id": payload.category_id},
        )

    existing_isbn = db.scalar(select(Book).where(Book.isbn == payload.isbn))
    if existing_isbn is not None:
        raise ConflictError(
            error_code="ISBN_EXISTS",
            message=f"A book with ISBN '{payload.isbn}' already exists.",
            details={"isbn": payload.isbn},
        )

    book = Book(
        title=payload.title,
        author=payload.author,
        isbn=payload.isbn,
        category_id=payload.category_id,
        total_copies=payload.total_copies,
        available_copies=payload.total_copies,
    )
    db.add(book)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            error_code="ISBN_EXISTS",
            message=f"A book with ISBN '{payload.isbn}' already exists.",
            details={"isbn": payload.isbn},
        ) from exc

    db.refresh(book)
    # Attach loaded category to avoid extra query.
    book.category = category
    return _to_book_response(book)


def list_books(
    db: Session,
    search: Optional[str] = None,
    category_id: Optional[int] = None,
    available_only: Optional[bool] = None,
    skip: int = 0,
    limit: int = 20,
) -> PaginatedResponse[BookResponse]:
    """List books with search, category, availability filters, and pagination."""
    filters = []
    if search:
        term = search.strip()
        pattern = f"%{term}%"
        normalized_term = term.replace("-", "").replace(" ", "").upper()
        filters.append(
            or_(
                Book.title.ilike(pattern),
                Book.author.ilike(pattern),
                Book.isbn.ilike(f"%{normalized_term}%"),
            )
        )
    if category_id is not None:
        filters.append(Book.category_id == category_id)
    if available_only:
        filters.append(Book.available_copies > 0)

    total = db.scalar(select(func.count(Book.id)).where(*filters)) or 0

    books = db.scalars(
        select(Book)
        .options(joinedload(Book.category))
        .where(*filters)
        .order_by(Book.id.asc())
        .offset(skip)
        .limit(limit)
    ).all()

    return PaginatedResponse[BookResponse](
        items=[_to_book_response(book) for book in books],
        total=total,
        skip=skip,
        limit=limit,
    )


def get_book(db: Session, book_id: int) -> BookResponse:
    """Retrieve a single book by ID."""
    book = db.scalar(
        select(Book).options(joinedload(Book.category)).where(Book.id == book_id)
    )
    if book is None:
        raise NotFoundError(
            error_code="BOOK_NOT_FOUND",
            message=f"Book with id {book_id} was not found.",
            details={"book_id": book_id},
        )
    return _to_book_response(book)


def update_book(db: Session, book_id: int, payload: BookUpdate) -> BookResponse:
    """Update book metadata and total_copies safely using row-level locking (BR-BOOK-04)."""
    book = db.scalar(
        select(Book).where(Book.id == book_id).with_for_update()
    )
    if book is None:
        raise NotFoundError(
            error_code="BOOK_NOT_FOUND",
            message=f"Book with id {book_id} was not found.",
            details={"book_id": book_id},
        )

    category = db.get(Category, payload.category_id)
    if category is None:
        raise NotFoundError(
            error_code="CATEGORY_NOT_FOUND",
            message=f"Category with id {payload.category_id} was not found.",
            details={"category_id": payload.category_id},
        )

    duplicate_isbn = db.scalar(
        select(Book).where(Book.isbn == payload.isbn, Book.id != book_id)
    )
    if duplicate_isbn is not None:
        raise ConflictError(
            error_code="ISBN_EXISTS",
            message=f"A book with ISBN '{payload.isbn}' already exists.",
            details={"isbn": payload.isbn},
        )

    borrowed_copies = book.total_copies - book.available_copies
    if payload.total_copies < borrowed_copies:
        raise BadRequestError(
            error_code="TOTAL_COPIES_BELOW_BORROWED",
            message=(
                f"Cannot set total_copies to {payload.total_copies} while "
                f"{borrowed_copies} copies are currently borrowed."
            ),
            details={
                "book_id": book_id,
                "requested_total_copies": payload.total_copies,
                "currently_borrowed_copies": borrowed_copies,
            },
        )

    book.title = payload.title
    book.author = payload.author
    book.isbn = payload.isbn
    book.category_id = payload.category_id
    book.total_copies = payload.total_copies
    book.available_copies = payload.total_copies - borrowed_copies

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            error_code="ISBN_EXISTS",
            message=f"A book with ISBN '{payload.isbn}' already exists.",
            details={"isbn": payload.isbn},
        ) from exc

    db.refresh(book)
    book.category = category
    return _to_book_response(book)


def delete_book(db: Session, book_id: int) -> None:
    """Delete a book only if it has no active or historical borrow records (BR-BOOK-05)."""
    book = db.get(Book, book_id)
    if book is None:
        raise NotFoundError(
            error_code="BOOK_NOT_FOUND",
            message=f"Book with id {book_id} was not found.",
            details={"book_id": book_id},
        )

    active_borrows = (
        db.scalar(
            select(func.count(BorrowRecord.id)).where(
                BorrowRecord.book_id == book_id,
                BorrowRecord.status == "BORROWED",
            )
        )
        or 0
    )
    if active_borrows > 0:
        raise ConflictError(
            error_code="BOOK_HAS_ACTIVE_BORROWS",
            message="Cannot delete a book that currently has active borrowing records.",
            details={"book_id": book_id, "active_borrow_count": active_borrows},
        )

    total_borrows = (
        db.scalar(select(func.count(BorrowRecord.id)).where(BorrowRecord.book_id == book_id)) or 0
    )
    if total_borrows > 0:
        raise ConflictError(
            error_code="BOOK_HAS_BORROW_HISTORY",
            message="Cannot delete a book with historical borrowing records.",
            details={"book_id": book_id, "borrow_history_count": total_borrows},
        )

    db.delete(book)
    db.commit()

