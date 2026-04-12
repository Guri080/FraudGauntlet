"""FastAPI entrypoint: middleware, exception handlers, router wiring."""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable

import structlog
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import router as v1_router
from app.config import get_settings
from app.core.errors import install_exception_handlers
from app.core.logging import configure_logging, get_logger

_settings = get_settings()
configure_logging(_settings.log_level)
logger = get_logger("app.main")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Fraud Gauntlet API",
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )

    @app.middleware("http")
    async def request_id_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        incoming = request.headers.get("x-request-id")
        request_id = incoming or str(uuid.uuid4())
        request.state.request_id = request_id
        structlog.contextvars.bind_contextvars(request_id=request_id)
        try:
            response = await call_next(request)
        finally:
            structlog.contextvars.unbind_contextvars("request_id")
        response.headers["X-Request-ID"] = request_id
        return response

    install_exception_handlers(app)
    app.include_router(v1_router, prefix="/api/v1")

    logger.info("startup", env=_settings.app_env, port=_settings.bind_port)
    return app


app = create_app()
