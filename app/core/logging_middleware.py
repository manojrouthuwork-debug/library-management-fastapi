"""Basic request logging without leaking secrets (NFR-09)."""

from __future__ import annotations

import logging
import time
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger("lms.access")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log method, path, status, and duration — never Authorization headers or bodies."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start) * 1000
        logger.info(
            '%s "%s %s" %s %.1fms',
            request.client.host if request.client else "-",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response