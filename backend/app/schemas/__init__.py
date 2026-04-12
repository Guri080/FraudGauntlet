"""Public schema surface. Every type here is part of the locked contract."""

from __future__ import annotations

from app.schemas._common import Flag, RuleCitation, Verdict
from app.schemas.compliance import ComplianceContext, ComplianceResult
from app.schemas.cross_doc import CrossDocResult, FieldMatch, PageDiscrepancy
from app.schemas.face import FaceMatchResult
from app.schemas.id_doc import (
    AuthenticityScore,
    BarcodeResult,
    ExtractedId,
    IdVerificationResult,
)
from app.schemas.tampering import TamperingResult
from app.schemas.verification import Checks, RetakeHint, VerificationResult

__all__ = [
    "AuthenticityScore",
    "BarcodeResult",
    "Checks",
    "ComplianceContext",
    "ComplianceResult",
    "CrossDocResult",
    "ExtractedId",
    "FaceMatchResult",
    "FieldMatch",
    "Flag",
    "IdVerificationResult",
    "PageDiscrepancy",
    "RetakeHint",
    "RuleCitation",
    "TamperingResult",
    "Verdict",
    "VerificationResult",
]
