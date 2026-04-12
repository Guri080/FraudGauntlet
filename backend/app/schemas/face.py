"""Face-match result (selfie vs. ID photo)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas._common import Flag


class FaceMatchResult(BaseModel):
    """Output of `VisionClient.face_match(selfie, id_front)`."""

    passed: bool
    confidence: float = Field(ge=0.0, le=1.0)
    similarity: float = Field(ge=0.0, le=1.0, description="Raw embedding similarity.")
    threshold: float = Field(ge=0.0, le=1.0, description="Threshold used to decide pass.")
    flags: list[Flag] = Field(default_factory=list)
