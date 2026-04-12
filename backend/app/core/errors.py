"""Domain exceptions + RFC 7807 problem+json handlers.

Services raise `DomainError` subclasses. Handlers live here and are
installed on the FastAPI app in `app/main.py`.
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.logging import get_logger

logger = get_logger(__name__)

PROBLEM_CONTENT_TYPE = "application/problem+json"
_DEFAULT_TYPE = "about:blank"


class DomainError(Exception):
    """Base class for all backend domain exceptions."""

    status_code: int = 500
    title: str = "Internal Server Error"
    type_: str = _DEFAULT_TYPE

    def __init__(
        self,
        detail: str,
        *,
        extras: dict[str, Any] | None = None,
        status_code: int | None = None,
        title: str | None = None,
        type_: str | None = None,
    ) -> None:
        super().__init__(detail)
        self.detail = detail
        self.extras = extras or {}
        if status_code is not None:
            self.status_code = status_code
        if title is not None:
            self.title = title
        if type_ is not None:
            self.type_ = type_


class ValidationFailed(DomainError):
    status_code = 422
    title = "Validation Failed"


class VisionUnavailable(DomainError):
    status_code = 503
    title = "Vision Service Unavailable"


def _problem_response(
    *,
    status: int,
    title: str,
    detail: str,
    request: Request,
    type_: str = _DEFAULT_TYPE,
    extras: dict[str, Any] | None = None,
) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None)
    body: dict[str, Any] = {
        "type": type_,
        "title": title,
        "status": status,
        "detail": detail,
        "instance": str(request.url.path),
    }
    if request_id is not None:
        body["request_id"] = request_id
    if extras:
        body.update(extras)
    return JSONResponse(status_code=status, content=body, media_type=PROBLEM_CONTENT_TYPE)


def install_exception_handlers(app: FastAPI) -> None:
    """Register RFC 7807 handlers for domain, validation, and unexpected errors."""

    @app.exception_handler(DomainError)
    async def _handle_domain_error(request: Request, exc: DomainError) -> JSONResponse:
        logger.warning(
            "domain_error",
            code=exc.__class__.__name__,
            status=exc.status_code,
            detail=exc.detail,
        )
        return _problem_response(
            status=exc.status_code,
            title=exc.title,
            detail=exc.detail,
            type_=exc.type_,
            extras=exc.extras,
            request=request,
        )

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return _problem_response(
            status=422,
            title="Validation Failed",
            detail="Request validation failed.",
            extras={"errors": exc.errors()},
            request=request,
        )

    @app.exception_handler(Exception)
    async def _handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_exception", error=str(exc))
        return _problem_response(
            status=500,
            title="Internal Server Error",
            detail="An unexpected error occurred.",
            request=request,
        )
