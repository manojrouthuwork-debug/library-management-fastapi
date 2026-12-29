from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.schemas.book import BookCreate, BookResponse, BookUpdate
from app.schemas.common import PaginatedResponse
from app.services import book_service

router = APIRouter(
    prefix="/books",
    tags=["Books"],
    dependencies=[Depends(get_current_user)],
)


@router.post(
    "",
    response_model=BookResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a new book",
)
def create_book(
    payload: BookCreate,
    db: Session = Depends(get_db),
) -> BookResponse:
    """Add a new book to the library catalog."""
    return book_service.create_book(db, payload)


@router.get(
    "",
    response_model=PaginatedResponse[BookResponse],
    summary="List and search books",
)
def list_books(
    search: Optional[str] = Query(
        default=None,
        description="Case-insensitive search by title, author, or ISBN",
    ),
    category_id: Optional[int] = Query(default=None, gt=0, description="Filter by category ID"),
    available_only: Optional[bool] = Query(
        default=None,
        description="If true, return only books with available_copies > 0",
    ),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[BookResponse]:
    """List books with optional search, category, and availability filters."""
    return book_service.list_books(
        db,
        search=search,
        category_id=category_id,
        available_only=available_only,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{book_id}",
    response_model=BookResponse,
    summary="Get book details",
)
def get_book(
    book_id: int,
    db: Session = Depends(get_db),
) -> BookResponse:
    """Retrieve a single book by ID."""
    return book_service.get_book(db, book_id)


@router.put(
    "/{book_id}",
    response_model=BookResponse,
    summary="Update book details",
)
def update_book(
    book_id: int,
    payload: BookUpdate,
    db: Session = Depends(get_db),
) -> BookResponse:
    """Update book details and safely adjust total_copies."""
    return book_service.update_book(db, book_id, payload)


@router.delete(
    "/{book_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a book",
)
def delete_book(
    book_id: int,
    db: Session = Depends(get_db),
) -> Response:
    """Delete a book if it has no borrowing records."""
    book_service.delete_book(db, book_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

