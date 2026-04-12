"""`GET /api/v1/health` — liveness probe."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app.deps import SettingsDep

router = APIRouter()


class HealthResponse(BaseModel):
    status: Literal["ok"]
    version: str
    env: str


@router.get("/health", response_model=HealthResponse)
async def health(settings: SettingsDep) -> HealthResponse:
    # TODO(step-4): probe vision reachability once VisionClient exists.
    return HealthResponse(status="ok", version="0.1.0", env=settings.app_env)
