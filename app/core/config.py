from __future__ import annotations

from decimal import Decimal
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "Library Management System API"
    app_version: str = "0.1.0"
    api_v1_prefix: str = "/api/v1"
    debug: bool = False

    # Database
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/library_db"
    test_database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/library_test_db"

    # Business rules (DEC-003, DEC-004, DEC-018)
    borrow_duration_days: int = 14
    fine_per_day: Decimal = Decimal("5.00")
    library_timezone: str = "Asia/Kolkata"
    max_borrows_per_member: int = 5

    # Phase 5 bootstrap staff (DEC-022; replaced by JWT current_user in Phase 6)
    seed_staff_username: str = "librarian"
    seed_staff_email: str = "librarian@college.edu"
    seed_staff_password: str = "ChangeMeLib123!"

    # Security / JWT (Phase 6)
    jwt_secret_key: str = "change-me-in-env"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Admin seed defaults (Phase 6)
    admin_username: str = "admin"
    admin_email: str = "admin@college.edu"
    admin_password: str = "ChangeMe123!"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance so .env is parsed once per process."""
    return Settings()

