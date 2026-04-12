"""Scoring engine — composes per-check results into a final verdict.

Pure function. No I/O inside `score()`; weights loaded once at import
time from `settings.scoring_weights_path`.

Verdict rules (CLAUDE.md §6):
- any HARD_FAIL flag                          → FAIL
- trust_score < 0.50                          → FAIL
- trust_score < 0.80 or any SOFT_WARN flag    → REVIEW
- otherwise                                   → PASS
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

from app.config import get_settings
from app.core.errors import DomainError
from app.schemas import Checks, Flag, Verdict

_WEIGHT_KEYS = ("face_match", "id_verification", "cross_doc", "tampering", "compliance")
_MISSING_CROSS_DOC_CONFIDENCE = 1.0  # treat absent cross_doc as neutral, not penalizing
_TOP_SOFT_REASONS = 3
# Calibration: each SOFT_WARN flag drops trust_score by this much after the
# weighted sum. Tuned so a single soft lands in the high-REVIEW band (~0.90)
# and two stacked softs drop clearly below the PASS threshold.
_SOFT_FLAG_PENALTY = 0.04


class ScoringOutput(NamedTuple):
    verdict: Verdict
    trust_score: float
    reasons: list[str]


@dataclass(frozen=True)
class _Weights:
    face_match: float
    id_verification: float
    cross_doc: float
    tampering: float
    compliance: float

    def to_dict(self) -> dict[str, float]:
        return {
            "face_match": self.face_match,
            "id_verification": self.id_verification,
            "cross_doc": self.cross_doc,
            "tampering": self.tampering,
            "compliance": self.compliance,
        }


@lru_cache(maxsize=1)
def _load_weights() -> _Weights:
    settings = get_settings()
    path = Path(settings.scoring_weights_path)
    if not path.is_absolute():
        # Resolve relative to the backend project root (parent of app/).
        path = Path(__file__).resolve().parent.parent / path
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise DomainError(
            f"Scoring weights file not found: {path}",
            status_code=500,
            title="Invalid Configuration",
        ) from exc

    missing = [k for k in _WEIGHT_KEYS if k not in data]
    if missing:
        raise DomainError(
            f"Scoring weights missing keys: {missing}",
            status_code=500,
            title="Invalid Configuration",
        )
    total = sum(float(data[k]) for k in _WEIGHT_KEYS)
    if abs(total - 1.0) > 1e-6:
        raise DomainError(
            f"Scoring weights must sum to 1.0 (got {total:.4f})",
            status_code=500,
            title="Invalid Configuration",
        )
    return _Weights(**{k: float(data[k]) for k in _WEIGHT_KEYS})


def _collect_flags(checks: Checks) -> list[Flag]:
    flags: list[Flag] = []
    flags.extend(checks.face_match.flags)
    flags.extend(checks.id_verification.flags)
    flags.extend(checks.tampering.flags)
    flags.extend(checks.compliance.flags)
    if checks.cross_doc is not None:
        flags.extend(checks.cross_doc.flags)
        for fm in checks.cross_doc.fields:
            if fm.flag is not None:
                flags.append(fm.flag)
    return flags


def _confidences(checks: Checks) -> dict[str, float]:
    return {
        "face_match": checks.face_match.confidence,
        "id_verification": checks.id_verification.confidence,
        "cross_doc": (
            checks.cross_doc.confidence
            if checks.cross_doc is not None
            else _MISSING_CROSS_DOC_CONFIDENCE
        ),
        "tampering": checks.tampering.confidence,
        "compliance": checks.compliance.confidence,
    }


def score(checks: Checks) -> ScoringOutput:
    """Compose per-check results into the final verdict.

    Trust-score calibration:
    1. Weighted sum of per-check confidences (weights from scoring_weights.json).
    2. Flat penalty of `_SOFT_FLAG_PENALTY` per SOFT_WARN flag collected across
       all checks — makes soft flags visibly move the score instead of hiding
       behind low-weighted service confidences.
    3. Clamped to `[0, 1]`.

    Verdict logic is unchanged: any HARD_FAIL or score < 0.50 → FAIL; any
    SOFT_WARN or score < 0.80 → REVIEW; else PASS.
    """
    weights = _load_weights().to_dict()
    confidences = _confidences(checks)
    trust_score = sum(weights[k] * confidences[k] for k in _WEIGHT_KEYS)

    flags = _collect_flags(checks)
    hard = [f for f in flags if f.severity == "HARD_FAIL"]
    soft = [f for f in flags if f.severity == "SOFT_WARN"]

    # Soft-flag penalty after weighted sum.
    trust_score -= _SOFT_FLAG_PENALTY * len(soft)
    trust_score = max(0.0, min(1.0, trust_score))

    if hard or trust_score < 0.50:
        verdict = Verdict.FAIL
    elif trust_score < 0.80 or soft:
        verdict = Verdict.REVIEW
    else:
        verdict = Verdict.PASS

    # Reasons: all hard codes (de-duped preserving order), then up to
    # _TOP_SOFT_REASONS soft codes.
    seen: set[str] = set()
    reasons: list[str] = []
    for f in (*hard, *soft[:_TOP_SOFT_REASONS]):
        if f.code not in seen:
            seen.add(f.code)
            reasons.append(f.code)

    return ScoringOutput(verdict=verdict, trust_score=trust_score, reasons=reasons)
