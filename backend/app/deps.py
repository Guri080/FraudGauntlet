"""FastAPI dependency-injection wiring."""

from __future__ import annotations

from typing import Annotated, cast

import structlog
from fastapi import Depends, Request

from app.config import Settings, get_settings
from app.core.logging import get_logger
from app.services.vision_client import VisionClient, build_vision_client

SettingsDep = Annotated[Settings, Depends(get_settings)]


def _request_logger(request: Request) -> structlog.stdlib.BoundLogger:
    """Return a logger bound to the current request's id (if set)."""
    request_id = getattr(request.state, "request_id", None)
    logger = get_logger("app")
    if request_id is not None:
        return logger.bind(request_id=request_id)
    return logger


LoggerDep = Annotated[structlog.stdlib.BoundLogger, Depends(_request_logger)]


def get_vision_client(request: Request, settings: SettingsDep) -> VisionClient:
    """Return the app-wide VisionClient (built in lifespan), or fall back to a
    fresh one for test harnesses that don't run the lifespan context."""
    client = getattr(request.app.state, "vision_client", None)
    if client is None:
        client = build_vision_client(settings)
    return cast(VisionClient, client)


VisionClientDep = Annotated[VisionClient, Depends(get_vision_client)]
