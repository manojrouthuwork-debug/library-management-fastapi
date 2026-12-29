"""Pytest fixtures: isolated PostgreSQL test DB (DEC-026)."""

from __future__ import annotations

import os
from collections.abc import Generator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models import User


def _ensure_test_database(test_database_url: str) -> None:
    url = make_url(test_database_url)
    if url.database is None:
        raise RuntimeError("TEST_DATABASE_URL must include a database name.")
    admin_url = url.set(database="postgres")
    engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    try:
        with engine.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": url.database},
            ).scalar()
            if not exists:
                conn.execute(text(f'CREATE DATABASE "{url.database}"'))
    finally:
        engine.dispose()


def _run_migrations(database_url: str) -> None:
    """Alembic env.py reads DATABASE_URL from get_settings(), not alembic.ini."""
    previous = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = database_url
    get_settings.cache_clear()
    try:
        command.upgrade(Config("alembic.ini"), "head")
    finally:
        if previous is not None:
            os.environ["DATABASE_URL"] = previous
        else:
            os.environ.pop("DATABASE_URL", None)
        get_settings.cache_clear()


def _truncate_all_tables(engine) -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE TABLE borrow_records, books, categories, members, users "
                "RESTART IDENTITY CASCADE"
            )
        )


@pytest.fixture(scope="session")
def test_engine():
    settings = get_settings()
    if settings.test_database_url == settings.database_url:
        pytest.fail(
            "Refusing to run tests: TEST_DATABASE_URL must differ from DATABASE_URL."
        )
    _ensure_test_database(settings.test_database_url)
    _run_migrations(settings.test_database_url)
    engine = create_engine(settings.test_database_url, pool_pre_ping=True)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(test_engine) -> Generator[Session, None, None]:
    session_factory = sessionmaker(
        bind=test_engine,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        _truncate_all_tables(test_engine)


@pytest.fixture
def seed_staff(db_session: Session) -> dict[str, User]:
    admin = User(
        username="admin",
        email="admin@test.edu",
        password_hash=hash_password("AdminPass123!"),
        role="ADMIN",
        is_active=True,
    )
    librarian = User(
        username="librarian",
        email="librarian@test.edu",
        password_hash=hash_password("LibPass123!"),
        role="LIBRARIAN",
        is_active=True,
    )
    db_session.add_all([admin, librarian])
    db_session.commit()
    db_session.refresh(admin)
    db_session.refresh(librarian)
    return {"admin": admin, "librarian": librarian}


@pytest.fixture
def admin_headers(seed_staff: dict[str, User]) -> dict[str, str]:
    token = create_access_token(
        user_id=seed_staff["admin"].id,
        role=seed_staff["admin"].role,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def librarian_headers(seed_staff: dict[str, User]) -> dict[str, str]:
    token = create_access_token(
        user_id=seed_staff["librarian"].id,
        role=seed_staff["librarian"].role,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def client(db_session: Session, seed_staff: dict[str, User]) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()