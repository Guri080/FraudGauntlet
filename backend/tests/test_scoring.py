"""Fixture-driven tests for the scoring engine — one per demo fraud case."""

from __future__ import annotations

from app.rules import attach_rule
from app.schemas import (
    AuthenticityScore,
    BarcodeResult,
    Checks,
    ComplianceResult,
    CrossDocResult,
    ExtractedId,
    FaceMatchResult,
    FieldMatch,
    IdVerificationResult,
    PageDiscrepancy,
    TamperingResult,
    Verdict,
)
from app.scoring import _SOFT_FLAG_PENALTY, score


def _clean_checks() -> Checks:
    return Checks(
        face_match=FaceMatchResult(passed=True, confidence=0.94, similarity=0.91, threshold=0.7),
        id_verification=IdVerificationResult(
            passed=True,
            confidence=0.92,
            extracted=ExtractedId(first_name="JANE", last_name="DOE"),
            barcode=BarcodeResult(decoded=True, first_name="JANE", last_name="DOE"),
            authenticity=AuthenticityScore(overall_score=0.94),
            flags=[],
        ),
        cross_doc=CrossDocResult(
            passed=True,
            confidence=1.0,
            fields=[
                FieldMatch(
                    field="first_name",
                    id_value="JANE",
                    doc_value="Jane",
                    match=True,
                    confidence=1.0,
                ),
            ],
        ),
        tampering=TamperingResult(
            passed=True, confidence=0.95, ela_score=0.15, edge_seam_score=0.12
        ),
        compliance=ComplianceResult(passed=True, confidence=1.0, expiration_ok=True, state_ok=True),
    )


def test_clean_pass_returns_pass() -> None:
    out = score(_clean_checks())
    assert out.verdict is Verdict.PASS
    assert out.trust_score >= 0.90
    assert out.reasons == []


def test_photo_swap_returns_fail() -> None:
    checks = _clean_checks().model_copy(
        update={
            "tampering": TamperingResult(
                passed=False,
                confidence=0.35,
                ela_score=0.82,
                edge_seam_score=0.71,
                flags=[attach_rule("PHOTO_SWAP_SUSPECTED")],
            )
        }
    )
    out = score(checks)
    assert out.verdict is Verdict.FAIL
    assert "PHOTO_SWAP_SUSPECTED" in out.reasons


def test_barcode_desync_returns_fail() -> None:
    checks = _clean_checks()
    checks = checks.model_copy(
        update={
            "id_verification": IdVerificationResult(
                passed=False,
                confidence=0.5,
                extracted=checks.id_verification.extracted,
                barcode=checks.id_verification.barcode,
                authenticity=checks.id_verification.authenticity,
                flags=[attach_rule("BARCODE_DESYNC")],
            )
        }
    )
    out = score(checks)
    assert out.verdict is Verdict.FAIL
    assert "BARCODE_DESYNC" in out.reasons


def test_multi_page_inconsistency_returns_fail() -> None:
    checks = _clean_checks()
    checks = checks.model_copy(
        update={
            "cross_doc": CrossDocResult(
                passed=False,
                confidence=0.5,
                fields=checks.cross_doc.fields if checks.cross_doc else [],
                multi_page_consistent=False,
                pages_analyzed=2,
                page_discrepancies=[
                    PageDiscrepancy(page=2, field="last_name", expected="Stovall", found="Stovali")
                ],
                flags=[attach_rule("MULTI_PAGE_INCONSISTENCY")],
            )
        }
    )
    out = score(checks)
    assert out.verdict is Verdict.FAIL
    assert "MULTI_PAGE_INCONSISTENCY" in out.reasons


def test_expired_id_returns_fail() -> None:
    checks = _clean_checks()
    checks = checks.model_copy(
        update={
            "compliance": ComplianceResult(
                passed=False,
                confidence=0.75,
                expiration_ok=False,
                state_ok=True,
                days_to_expiration=-3,
                flags=[attach_rule("EXPIRED", days=3)],
            )
        }
    )
    out = score(checks)
    assert out.verdict is Verdict.FAIL
    assert "EXPIRED" in out.reasons


def test_missing_cross_doc_does_not_penalize() -> None:
    checks = _clean_checks().model_copy(update={"cross_doc": None})
    out = score(checks)
    assert out.verdict is Verdict.PASS
    assert out.trust_score >= 0.90


def test_soft_warn_alone_yields_review() -> None:
    checks = _clean_checks()
    checks = checks.model_copy(
        update={
            "compliance": ComplianceResult(
                passed=True,
                confidence=0.9,
                expiration_ok=True,
                state_ok=True,
                days_to_expiration=12,
                flags=[attach_rule("EXPIRING_SOON", days=12)],
            )
        }
    )
    out = score(checks)
    assert out.verdict is Verdict.REVIEW
    assert "EXPIRING_SOON" in out.reasons


def test_soft_flag_penalty_visibly_moves_trust_score() -> None:
    """Each SOFT_WARN flag drops the score by `_SOFT_FLAG_PENALTY` after the
    weighted sum, so REVIEW verdicts communicate their uncertainty numerically."""
    clean = _clean_checks()
    clean_score = score(clean).trust_score

    soft_flag = attach_rule("EXPIRING_SOON", days=12)
    one_soft = clean.model_copy(
        update={
            "compliance": ComplianceResult(
                passed=True,
                confidence=1.0,
                expiration_ok=True,
                state_ok=True,
                days_to_expiration=12,
                flags=[soft_flag],
            )
        }
    )
    one_soft_score = score(one_soft).trust_score

    # Exactly one SOFT_WARN → trust_score drops by one penalty (±0.001 for FP).
    assert abs((clean_score - one_soft_score) - _SOFT_FLAG_PENALTY) < 0.001


def test_stacked_soft_flags_compound_penalty() -> None:
    clean = _clean_checks()
    clean_score = score(clean).trust_score
    two_softs = clean.model_copy(
        update={
            "compliance": ComplianceResult(
                passed=True,
                confidence=1.0,
                expiration_ok=True,
                state_ok=True,
                flags=[attach_rule("EXPIRING_SOON", days=12), attach_rule("OUT_OF_STATE_ID_TX")],
            )
        }
    )
    two_score = score(two_softs).trust_score
    assert abs((clean_score - two_score) - 2 * _SOFT_FLAG_PENALTY) < 0.001


def test_reasons_deduplicate_and_respect_hard_first() -> None:
    checks = _clean_checks()
    dup = attach_rule("PHOTO_SWAP_SUSPECTED")
    checks = checks.model_copy(
        update={
            "tampering": TamperingResult(
                passed=False, confidence=0.3, ela_score=0.9, edge_seam_score=0.8, flags=[dup]
            ),
            "id_verification": IdVerificationResult(
                passed=False,
                confidence=0.5,
                extracted=checks.id_verification.extracted,
                barcode=checks.id_verification.barcode,
                authenticity=checks.id_verification.authenticity,
                flags=[dup, attach_rule("BARCODE_DESYNC")],
            ),
        }
    )
    out = score(checks)
    # hard flags first, de-duplicated
    assert out.reasons[0] in {"PHOTO_SWAP_SUSPECTED", "BARCODE_DESYNC"}
    assert len(set(out.reasons)) == len(out.reasons)
