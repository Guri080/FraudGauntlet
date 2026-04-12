"""Pydantic response for `POST /face-match`.

Mirrors `backend/app/schemas/verification.py::FaceMatchResult` exactly. If you
change a field here, change it there too — backend validates the
response shape on receipt and silently drops extras.

Flags are **raw code strings**, not decorated objects. Backend decorates
via `attach_rule()` on receipt (see backend CLAUDE.md §7).
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class FaceMatchResult(BaseModel):
    passed: bool = Field(description="similarity ≥ threshold")
    confidence: float = Field(description="scoring confidence [0, 1]", ge=0.0, le=1.0)
    similarity: float = Field(description="raw embedding similarity [0, 1]", ge=0.0, le=1.0)
    threshold: float = Field(description="threshold used to decide passed", ge=0.0, le=1.0)
    flags: list[str] = Field(default_factory=list, description="raw flag codes only")