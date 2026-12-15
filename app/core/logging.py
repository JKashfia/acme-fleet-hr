"""Request logging without personal data (SRS-LOG-01, NFR "logs").

Each request is logged with method, path template, status, duration, user id
and company id only. Bodies, query strings, headers, tokens, names, emails,
phone numbers and letter text are never logged.
"""

import logging
import time
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response

from app.core.config import get_settings

logger = logging.getLogger("app.requests")


def configure_logging() -> None:
    """Set the log level from LOG_LEVEL."""
    logging.basicConfig(
        level=get_settings().log_level.upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def _path_template(request: Request) -> str:
    """The route pattern, e.g. /api/v1/drivers/{driver_id}, never the filled-in path."""
    route = request.scope.get("route")
    return getattr(route, "path", "unmatched")


def install_request_logging(app: FastAPI) -> None:
    @app.middleware("http")
    async def log_request(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        started = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            logger.info(
                "method=%s path=%s status=%s duration_ms=%.1f user_id=%s company_id=%s",
                request.method,
                _path_template(request),
                status,
                (time.perf_counter() - started) * 1000,
                getattr(request.state, "user_id", None),
                getattr(request.state, "company_id", None),
            )
