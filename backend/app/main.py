"""FastAPI entrypoint: middleware, exception handlers, router wiring."""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager, suppress
from pathlib import Path

import structlog
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.v1 import router as v1_router
from app.config import get_settings
from app.core.errors import install_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.db.session import connect as db_connect
from app.db.store import delete_expired
from app.services.jobs import JobStore
from app.services.vision_client import VisionClient, build_vision_client

_DEMO_DIR = Path(__file__).resolve().parent / "demo"

_settings = get_settings()
configure_logging(_settings.log_level)
logger = get_logger("app.main")


async def _sweep_loop(app: FastAPI, interval: int) -> None:
    """Periodically delete expired verification rows. Cancelled on shutdown."""
    while True:
        try:
            await asyncio.sleep(interval)
            db = getattr(app.state, "db", None)
            if db is not None:
                await delete_expired(db)
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.warning("sweep_failed", error=str(exc))


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Build shared clients + DB at startup; close on shutdown."""
    client: VisionClient = build_vision_client(_settings)
    app.state.vision_client = client
    app.state.job_store = JobStore()
    logger.info("vision_client_ready", mock=_settings.use_mock_vision)

    # SQLite store (only if persistence is enabled).
    app.state.db = None
    app.state.sweeper = None
    if _settings.store_verifications:
        app.state.db = await db_connect(_settings.database_url)
        app.state.sweeper = asyncio.create_task(
            _sweep_loop(app, _settings.verification_sweep_interval_seconds)
        )

    try:
        yield
    finally:
        if app.state.sweeper is not None:
            app.state.sweeper.cancel()
            with suppress(asyncio.CancelledError):
                await app.state.sweeper
        if app.state.db is not None:
            await app.state.db.close()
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
