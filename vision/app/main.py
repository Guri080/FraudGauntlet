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
from pathlib import Path

# Load vision/.env BEFORE importing anything that reads os.environ at
# import time (ocr_engine reads ANTHROPIC_API_KEY at module load).
# uvicorn doesn't auto-load .env — without this, Claude structuring
# falls back to regex and you get `NOT` as a first name.
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from fastapi import FastAPI  # noqa: E402

from app.api import authenticity, barcode, face_match, health, ocr, tampering  # noqa: E402
from app.config import get_settings  # noqa: E402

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
    # ⚠️ TEMPORARY STUBS — authenticity + tampering always return pass-through
    # responses. They exist so `backend/scripts/scan.py` can run the full
    # /verify pipeline end-to-end without 503-ing on missing endpoints.
    # Teammate B: replace the bodies of these two files with real ML, then
    # delete this warning block. See each file's module docstring for full
    # replacement instructions. PHOTO_SWAP_SUSPECTED — our demo's
    # highest-leverage fraud signal — WILL NOT FIRE until the tampering stub
    # is replaced.
    app.include_router(authenticity.router, tags=["authenticity"])  # ⚠️ STUB
    app.include_router(tampering.router, tags=["tampering"])  # ⚠️ STUB
    logger.info("vision_started env=%s port=%s", _settings.app_env, _settings.bind_port)
    return app


app = create_app()
