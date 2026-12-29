from __future__ import annotations

from fastapi import FastAPI

import logging

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging_middleware import RequestLoggingMiddleware

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)


def create_application() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Beginner-friendly, production-structured Library Management System "
            "REST API built with FastAPI and PostgreSQL."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
    )

    register_exception_handlers(application)
    application.add_middleware(RequestLoggingMiddleware)
    application.include_router(api_router, prefix=settings.api_v1_prefix)
    return application


app = create_application()
