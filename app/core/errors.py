"""Error body {code, message, details} for every failure (DoD-03, SRS section 6).

A 422 names every bad field in details.fields. A 500 never carries a stack
trace or any internal detail.
"""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.i18n import message

logger = logging.getLogger("app.errors")

# Body locations FastAPI puts first in an error's loc; they are reported separately.
_LOCATIONS = {"body", "query", "path", "header", "cookie"}

_HTTP_CODES = {401: "AUTH_REQUIRED", 403: "FORBIDDEN", 404: "NOT_FOUND", 405: "NOT_FOUND"}


class AppError(Exception):
    """A failure the client can act on; raised by services and dependencies."""

    def __init__(
        self,
        code: str,
        status: int,
        details: dict[str, Any] | None = None,
        values: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(code)
        self.code = code
        self.status = status
        self.details = details or {}
        self.values = values or {}


def request_language(request: Request) -> str:
    """Language for messages: set to the driver's language on mobile routes, else English."""
    return getattr(request.state, "language", "en")


def error_body(code: str, language: str, details: dict[str, Any] | None = None,
               **values: Any) -> dict[str, Any]:
    return {"code": code, "message": message(code, language, **values), "details": details or {}}


def validation_fields(errors: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Turn Pydantic errors into [{field, location, reason}] without echoing input values."""
    fields = []
    for error in errors:
        loc = [str(part) for part in error.get("loc", ())]
        location = loc[0] if loc and loc[0] in _LOCATIONS else "body"
        path = loc[1:] if loc and loc[0] in _LOCATIONS else loc
        fields.append({
            "field": ".".join(path) or location,
            "location": location,
            "reason": str(error.get("msg", "Invalid value")),
        })
    return fields


class ErrorBody(BaseModel):
    code: str
    message: str
    details: dict[str, Any]


# One example body per status for the OpenAPI document (SRS-DOC-01).
_EXAMPLE_VALUES = {"field": "plate_number", "status": "completed", "target": "started"}
_EXAMPLE_CODES = {
    400: ("IDEMPOTENCY_KEY_REQUIRED", {}),
    401: ("AUTH_REQUIRED", {}),
    403: ("FORBIDDEN", {}),
    404: ("NOT_FOUND", {}),
    409: ("DUPLICATE", {}),
    422: ("VALIDATION_ERROR", {"fields": [
        {"field": "licence_expiry", "location": "body", "reason": "Field required"}]}),
    500: ("INTERNAL_ERROR", {}),
}


def error_responses(*statuses: int, examples: dict[int, tuple[str, dict[str, Any]]] | None = None
                    ) -> dict[int | str, dict[str, Any]]:
    """OpenAPI 'responses' entries with an example error body for each status."""
    chosen = _EXAMPLE_CODES | (examples or {})
    responses: dict[int | str, dict[str, Any]] = {}
    for status in statuses:
        code, details = chosen[status]
        responses[status] = {
            "model": ErrorBody,
            "description": message(code, "en"),
            "content": {"application/json": {
                "example": error_body(code, "en", details, **_EXAMPLE_VALUES)}},
        }
    return responses


async def _app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    body = error_body(exc.code, request_language(request), exc.details, **exc.values)
    return JSONResponse(status_code=exc.status, content=body)


async def _validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    details = {"fields": validation_fields(list(exc.errors()))}
    body = error_body("VALIDATION_ERROR", request_language(request), details)
    return JSONResponse(status_code=422, content=body)


async def _http_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    code = _HTTP_CODES.get(exc.status_code, "INTERNAL_ERROR" if exc.status_code >= 500
                           else "VALIDATION_ERROR")
    body = error_body(code, request_language(request))
    return JSONResponse(status_code=exc.status_code, content=body, headers=exc.headers)


async def _unexpected_handler(request: Request, exc: Exception) -> JSONResponse:
    # Only the exception type is logged: its text may hold personal data (SRS-LOG-01).
    logger.error("Unexpected error %s on %s %s", type(exc).__name__, request.method,
                 request.url.path)
    return JSONResponse(status_code=500, content=error_body("INTERNAL_ERROR",
                                                            request_language(request)))


def install_error_handlers(app: FastAPI) -> None:
    """Register the handlers so every error has the same body."""
    app.add_exception_handler(AppError, _app_error_handler)
    app.add_exception_handler(RequestValidationError, _validation_handler)
    app.add_exception_handler(StarletteHTTPException, _http_handler)
    app.add_exception_handler(Exception, _unexpected_handler)
