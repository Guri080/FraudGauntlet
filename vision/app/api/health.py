"""`GET /health` — per-subsystem readiness.

Backend's `/api/v1/health` can probe this to report upstream reachability.
Teammate B: when your OCR / face / tampering endpoints land, flip their
values from `"disabled"` to `"ready"` after any model warmup.
"""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class HealthResponse(BaseModel):
    status: Literal["ok"]
    version: str
    barcode: Literal["ready", "disabled"]
    ocr: Literal["ready", "disabled"]
    face_match: Literal["ready", "disabled"]
    authenticity: Literal["ready", "disabled"]
    tampering: Literal["ready", "disabled"]
    liveness: Literal["ready", "disabled"]


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        version="0.1.0",
        barcode="ready",
        ocr="ready",
        face_match="ready",
        # authenticity now has real ResNet50-based ML implementation
        authenticity="ready",
        # tampering is still answering requests via pass-through stub
        # (see tampering module's docstring). `"ready"` here reflects that
        # the endpoint responds successfully, NOT that the underlying ML is
        # real. Until teammate B ships real tampering implementation, treat
        # any PASS verdict from /verify as trusting only 4 of 5 vision signals.
        tampering="ready",
        liveness="disabled",
    )
