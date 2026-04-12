"""FastAPI dependency-injection wiring."""

from __future__ import annotations

from typing import Annotated

import structlog
from fastapi import Depends, Request

from app.config import Settings, get_settings
from app.core.logging import get_logger

SettingsDep = Annotated[Settings, Depends(get_settings)]


def _request_logger(request: Request) -> structlog.stdlib.BoundLogger:
    """Return a logger bound to the current request's id (if set)."""
    request_id = getattr(request.state, "request_id", None)
    logger = get_logger("app")
    if request_id is not None:
        return logger.bind(request_id=request_id)
    return logger


LoggerDep = Annotated[structlog.stdlib.BoundLogger, Depends(_request_logger)]

# TODO(step-4): VisionClient DI lands here alongside MockVisionClient toggling.
