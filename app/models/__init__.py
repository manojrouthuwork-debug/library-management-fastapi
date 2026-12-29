"""SQLAlchemy ORM models package.

Import every model here so Alembic autogenerate discovers all tables.
"""

from app.models.book import Book
from app.models.borrow_record import BorrowRecord
from app.models.category import Category
from app.models.member import Member
from app.models.user import User

__all__ = [
    "Book",
    "BorrowRecord",
    "Category",
    "Member",
    "User",
]

