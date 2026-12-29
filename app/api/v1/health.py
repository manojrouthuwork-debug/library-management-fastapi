from __future__ import annotations

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db

router = APIRouter(tags=["System"])


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str
    database: str


@router.get(
    "/health",
    response_model=HealthResponse,
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": HealthResponse,
            "description": "Database unreachable",
        }
    },
    summary="Health check",
    description="Verify that the FastAPI server is running and can reach PostgreSQL.",
)
def health_check(db: Session = Depends(get_db)) -> HealthResponse | JSONResponse:
    """Return API and PostgreSQL connectivity status."""
    try:
        db.execute(text("SELECT 1"))
        return HealthResponse(status="ok", database="connected")
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "degraded", "database": "unreachable"},
        )
