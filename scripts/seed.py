"""Idempotent seed script for local development.

Usage:
    .venv/bin/python -m scripts.seed --staff
    .venv/bin/python -m scripts.seed --demo
"""

from __future__ import annotations

import argparse

from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models import Book, Category, Member, User

# Placeholder until Phase 6 wires real password hashing (DEC-022).
PHASE5_PLACEHOLDER_PASSWORD_HASH = "phase5-not-for-login"

DEMO_CATEGORIES = [
    ("Computer Science", "Programming, algorithms, databases, and systems"),
    ("Fiction", "Classic and contemporary fiction"),
    ("Mathematics", "Calculus, linear algebra, probability, and discrete math"),
    ("History", "World history and civilizations"),
    ("Science", "Physics, chemistry, biology, and astronomy"),
]

DEMO_BOOKS = [
    ("Python Programming", "Mark Lutz", "9781449355739", "Computer Science", 5),
    ("Designing Data-Intensive Applications", "Martin Kleppmann", "9781449373320", "Computer Science", 3),
    ("Clean Code", "Robert C. Martin", "9780132350884", "Computer Science", 4),
    ("Introduction to Algorithms", "Thomas H. Cormen", "9780262046305", "Computer Science", 2),
    ("1984", "George Orwell", "9780451524935", "Fiction", 4),
    ("To Kill a Mockingbird", "Harper Lee", "9780061120084", "Fiction", 3),
    ("Linear Algebra Done Right", "Sheldon Axler", "9783031410253", "Mathematics", 2),
    ("A Brief History of Time", "Stephen Hawking", "9780553380163", "Science", 3),
]

DEMO_MEMBERS = [
    ("Aarav Sharma", "aarav@college.edu", "9876543210", True),
    ("Diya Patel", "diya@college.edu", "9876543211", True),
    ("Rohan Verma", "rohan@college.edu", "9876543212", True),
    ("Meera Nair", None, "9876543213", False),
]


def seed_staff_user() -> None:
    """Create bootstrap LIBRARIAN for borrow_records.issued_by (DEC-022)."""
    settings = get_settings()
    db = SessionLocal()
    try:
        existing = db.scalar(
            select(User).where(User.username == settings.seed_staff_username)
        )
        if existing is None:
            db.add(
                User(
                    username=settings.seed_staff_username,
                    email=settings.seed_staff_email,
                    password_hash=PHASE5_PLACEHOLDER_PASSWORD_HASH,
                    role="LIBRARIAN",
                    is_active=True,
                )
            )
            db.commit()
            print(
                f"Staff user '{settings.seed_staff_username}' created for Phase 5 issuing."
            )
        else:
            print(f"Staff user '{settings.seed_staff_username}' already exists.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def seed_demo_data() -> None:
    """Insert sample categories, books, and members if they do not already exist."""
    db = SessionLocal()
    try:
        category_map: dict[str, Category] = {}
        for name, description in DEMO_CATEGORIES:
            existing = db.scalar(select(Category).where(Category.name == name))
            if existing is None:
                existing = Category(name=name, description=description)
                db.add(existing)
                db.flush()
            category_map[name] = existing

        for title, author, isbn, category_name, total_copies in DEMO_BOOKS:
            existing_book = db.scalar(select(Book).where(Book.isbn == isbn))
            if existing_book is None:
                db.add(
                    Book(
                        title=title,
                        author=author,
                        isbn=isbn,
                        category_id=category_map[category_name].id,
                        total_copies=total_copies,
                        available_copies=total_copies,
                    )
                )

        for name, email, phone, is_active in DEMO_MEMBERS:
            if email is not None:
                existing_member = db.scalar(select(Member).where(Member.email == email))
            else:
                existing_member = db.scalar(select(Member).where(Member.name == name))
            if existing_member is None:
                db.add(
                    Member(
                        name=name,
                        email=email,
                        phone=phone,
                        is_active=is_active,
                    )
                )

        db.commit()
        print("Demo seed completed successfully.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed Library Management System data.")
    parser.add_argument(
        "--staff",
        action="store_true",
        help="Create bootstrap librarian user for Phase 5 borrow issuing (DEC-022).",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Insert sample categories, books, and members; also ensures staff user exists.",
    )
    args = parser.parse_args()

    if args.demo:
        seed_staff_user()
        seed_demo_data()
    elif args.staff:
        seed_staff_user()
    else:
        print(
            "Nothing to seed. Pass --staff for bootstrap librarian, "
            "or --demo for staff + sample catalog/members."
        )


if __name__ == "__main__":
    main()