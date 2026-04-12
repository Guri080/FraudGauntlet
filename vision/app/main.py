"""Vision service — FastAPI entrypoint.

Ships with `/health` and `/barcode/decode` as the first real endpoints.
Teammate B: add your routers (`ocr`, `face_match`, `authenticity`,
`tampering`, `liveness`) by importing them here and calling
`app.include_router(your_router)` — same pattern as `barcode.router`.

Intentionally internal-only. No CORS. Backend is the sole caller on
`VISION_BASE_URL` (default `http://localhost:9000`).
"""

from __future__ import annotations

import logging

from fastapi import FastAPI

from app.api import barcode, face_match, health, ocr
from app.config import get_settings

_settings = get_settings()
logging.basicConfig(
    level=getattr(logging, _settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("app.main")


def create_app() -> FastAPI:
    app = FastAPI(title="Fraud Gauntlet Vision", version="0.1.0")
    app.include_router(health.router, tags=["health"])
    app.include_router(barcode.router, tags=["barcode"])
    app.include_router(face_match.router, tags=["face-match"])
    app.include_router(ocr.router, tags=["ocr"])
    logger.info("vision_started env=%s port=%s", _settings.app_env, _settings.bind_port)
    return app


app = create_app()
