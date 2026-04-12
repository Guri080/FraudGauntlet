"""Top-level verification result — the shape returned by `POST /verify`.

Primitives (`Verdict`, `RuleCitation`, `Flag`) are defined in
`_common.py` and re-exported here so the public import path matches
the CLAUDE.md §6 contract: `from app.schemas.verification import Flag`.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal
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
    "RetakeHint",
    "RuleCitation",
    "Verdict",
    "VerificationResult",
]


# Which upload fields a retake can target. Matches the form field names on
# `POST /verify`, so the frontend can map directly back to its `<input>`.
RetakeField = Literal["selfie", "id_front", "id_back", "secondary_doc"]


class RetakeHint(BaseModel):
    """Structured ask: "please have the user retake this specific file".

    Emitted by the orchestrator when a pipeline signal indicates the
    input image is unusable (vs. the person being rejected). Frontend
    should surface the `message` to the user verbatim and highlight
    the input identified by `field`. If `retake_required` is non-empty,
    treat the verification as incomplete — `verdict` / `trust_score`
    are still meaningful for the checks that did succeed, but at least
    one input needs a better photo before the user can proceed.
    """

    field: RetakeField = Field(
        description="Which upload to retake. Matches POST /verify form field names."
    )
    code: str = Field(
        description="The flag code that triggered the retake (e.g. BARCODE_UNDECODABLE)."
    )
    message: str = Field(description="User-facing explanation of what went wrong.")
    hint: str = Field(description="Actionable advice for getting a better photo.")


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
    retake_required: list[RetakeHint] = Field(
        default_factory=list,
        description=(
            "When non-empty, at least one input photo couldn't be processed reliably "
            "(e.g. barcode unreadable). Frontend should prompt the user to retake the "
            "files listed before treating the verdict as final. Added in v0.7.0."
        ),
    )
