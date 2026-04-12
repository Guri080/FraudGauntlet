"""Authenticity checking response schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AuthenticityScore(BaseModel):
    """ID authenticity analysis result."""

    overall_score: float = Field(..., ge=0.0, le=1.0, description="Overall authenticity confidence (0-1, higher = more genuine)")
    flags: list[str] = Field(default_factory=list, description="List of raw flag codes for detected issues")