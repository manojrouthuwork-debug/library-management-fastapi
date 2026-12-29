from __future__ import annotations

import logging
from typing import Any, Optional

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Base domain exception mapped to our standardized JSON error envelope."""

    def __init__(
        self,
        status_code: int,
        error_code: str,
        message: str,
        details: Optional[Any] = None,
    ) -> None:
        self.status_code = status_code
        self.error_code = error_code
        self.message = message
        self.details = details
        super().__init__(message)


class BadRequestError(AppError):
    """400 Bad Request for business rule violations."""

    def __init__(self, error_code: str, message: str, details: Optional[Any] = None) -> None:
        super().__init__(status.HTTP_400_BAD_REQUEST, error_code, message, details)


class UnauthorizedError(AppError):
    """401 Unauthorized for missing or invalid credentials/tokens."""

    def __init__(self, error_code: str, message: str, details: Optional[Any] = None) -> None:
        super().__init__(status.HTTP_401_UNAUTHORIZED, error_code, message, details)


class ForbiddenError(AppError):
    """403 Forbidden for insufficient role permissions."""

    def __init__(self, error_code: str, message: str, details: Optional[Any] = None) -> None:
        super().__init__(status.HTTP_403_FORBIDDEN, error_code, message, details)


class NotFoundError(AppError):
    """404 Not Found for missing resources."""

    def __init__(self, error_code: str, message: str, details: Optional[Any] = None) -> None:
        super().__init__(status.HTTP_404_NOT_FOUND, error_code, message, details)


class ConflictError(AppError):
    """409 Conflict for uniqueness violations or delete-in-use blocks."""

    def __init__(self, error_code: str, message: str, details: Optional[Any] = None) -> None:
        super().__init__(status.HTTP_409_CONFLICT, error_code, message, details)


def register_exception_handlers(app: FastAPI) -> None:
    """Register standardized JSON exception handlers on the FastAPI app."""

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error_code": exc.error_code,
                "message": exc.message,
                "details": exc.details,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error_code": "VALIDATION_ERROR",
                "message": "Request validation failed.",
                "details": jsonable_encoder(exc.errors()),
            },
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error_code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected internal error occurred.",
                "details": None,
            },
        )

