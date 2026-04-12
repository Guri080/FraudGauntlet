"""Top-level verification result — the shape returned by `POST /verify`.

Primitives (`Verdict`, `RuleCitation`, `Flag`) are defined in
`_common.py` and re-exported here so the public import path matches
the CLAUDE.md §6 contract: `from app.schemas.verification import Flag`.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas._common import Flag, RuleCitation, Verdict
from app.schemas.compliance import ComplianceResult
from app.schemas.cross_doc import CrossDocResult
from app.schemas.face import FaceMatchResult
from app.schemas.id_doc import IdVerificationResult
from app.schemas.tampering import TamperingResult

__all__ = [
    "Checks",
    "Flag",
    "RuleCitation",
    "Verdict",
    "VerificationResult",
]


class Checks(BaseModel):
    """Per-check breakdown that feeds the scoring engine."""

    face_match: FaceMatchResult
    id_verification: IdVerificationResult
    cross_doc: CrossDocResult | None = None
    tampering: TamperingResult
    compliance: ComplianceResult


class VerificationResult(BaseModel):
    """The master response for `POST /verify`. Locked per PMD §4.2."""

    request_id: UUID
    timestamp: datetime
    verdict: Verdict
    trust_score: float = Field(ge=0.0, le=1.0)
    reasons: list[str] = Field(
        default_factory=list,
        description="Flag codes that drove the verdict.",
    )
    checks: Checks
