from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["System"])


class HealthResponse(BaseModel):
    """Health check response schema (database check wired in Phase 2)."""

    status: str
    database: str


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check",
    description="Verify that the FastAPI server is running. Database connectivity check is added in Phase 2.",
)
def health_check() -> HealthResponse:
    """Return basic service health status."""
    return HealthResponse(status="ok", database="not_configured")

