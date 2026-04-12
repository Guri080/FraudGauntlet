"""Tampering detection schemas (ELA, edge-seam, photo-swap)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas._common import Flag


class TamperingResult(BaseModel):
    """Output of `VisionClient.tampering(id_front)`.

    Vision emits raw signals; backend decorates them with rule flags.
    """

    passed: bool
    confidence: float = Field(ge=0.0, le=1.0)
    ela_score: float = Field(ge=0.0, le=1.0, description="Error Level Analysis score.")
    edge_seam_score: float = Field(ge=0.0, le=1.0)
    photo_region_bbox: list[int] | None = Field(
        default=None,
        description="[x, y, w, h] of the suspected photo region, if detected.",
    )
    flags: list[Flag] = Field(default_factory=list)
