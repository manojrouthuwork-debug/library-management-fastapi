"""Idempotent seed script for local development.

Usage:
    .venv/bin/python -m scripts.seed --admin
    .venv/bin/python -m scripts.seed --staff
    .venv/bin/python -m scripts.seed --demo
"""

from __future__ import annotations

import argparse

from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import Book, Category, Member, User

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


def seed_admin_user() -> None:
    """Bootstrap initial ADMIN from environment variables (FR-08.4, DEC-023)."""
    settings = get_settings()
    db = SessionLocal()
    try:
        existing = db.scalar(select(User).where(User.username == settings.admin_username))
        if existing is None:
            db.add(
                User(
                    username=settings.admin_username,
                    email=settings.admin_email,
                    password_hash=hash_password(settings.admin_password),
                    role="ADMIN",
                    is_active=True,
                )
            )
            db.commit()
            print(f"Admin user '{settings.admin_username}' created.")
        elif existing.password_hash == PHASE5_PLACEHOLDER_PASSWORD_HASH:
            existing.password_hash = hash_password(settings.admin_password)
            db.commit()
            print(f"Admin user '{settings.admin_username}' password hash upgraded.")
        else:
            print(f"Admin user '{settings.admin_username}' already exists.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def seed_demo_librarian() -> None:
    """Create or upgrade demo LIBRARIAN for local Swagger walkthroughs."""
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
                    password_hash=hash_password(settings.seed_staff_password),
                    role="LIBRARIAN",
                    is_active=True,
                )
            )
            db.commit()
            print(f"Librarian '{settings.seed_staff_username}' created for demos.")
        elif existing.password_hash == PHASE5_PLACEHOLDER_PASSWORD_HASH:
            existing.password_hash = hash_password(settings.seed_staff_password)
            db.commit()
            print(f"Librarian '{settings.seed_staff_username}' password hash upgraded.")
        else:
            print(f"Librarian '{settings.seed_staff_username}' already exists.")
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
        print("Demo catalog/member seed completed successfully.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed Library Management System data.")
    parser.add_argument(
        "--admin",
        action="store_true",
        help="Create bootstrap ADMIN user from .env (ADMIN_USERNAME, ADMIN_PASSWORD, ...).",
    )
    parser.add_argument(
        "--staff",
        action="store_true",
        help="Create demo LIBRARIAN user (SEED_STAFF_* settings).",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Seed admin + demo librarian + sample categories/books/members.",
    )
    args = parser.parse_args()

    if args.demo:
        seed_admin_user()
        seed_demo_librarian()
        seed_demo_data()
    elif args.admin:
        seed_admin_user()
    elif args.staff:
        seed_demo_librarian()
    else:
        print(
            "Nothing to seed. Pass --admin, --staff, or --demo "
            "(see scripts/seed.py and docs/07_decisions_log.md DEC-023)."
        )


if __name__ == "__main__":
    main()