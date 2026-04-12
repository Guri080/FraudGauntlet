"""FastAPI entrypoint: middleware, exception handlers, router wiring."""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path

import structlog
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.v1 import router as v1_router
from app.config import get_settings
from app.core.errors import install_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.services.vision_client import VisionClient, build_vision_client

_DEMO_DIR = Path(__file__).resolve().parent / "demo"

_settings = get_settings()
configure_logging(_settings.log_level)
logger = get_logger("app.main")


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Build a shared VisionClient at startup; close it on shutdown.

    Keeps a single `httpx.AsyncClient` connection pool warm for
    `RealVisionClient`, and gives the mock client a consistent lifetime.
    `deps.get_vision_client` picks this up off `app.state`.
    """
    client: VisionClient = build_vision_client(_settings)
    app.state.vision_client = client
    logger.info("vision_client_ready", mock=_settings.use_mock_vision)
    try:
        yield
    finally:
        await client.aclose()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Fraud Gauntlet API",
        version="0.1.0",
        lifespan=_lifespan,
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

    # Temporary mock UI — remove once the Next.js frontend is consuming /api/v1.
    # See backend/app/demo/README.md.
    if _DEMO_DIR.is_dir():
        app.mount("/demo", StaticFiles(directory=_DEMO_DIR, html=True), name="demo")

    logger.info("startup", env=_settings.app_env, port=_settings.bind_port)
    return app


app = create_app()
