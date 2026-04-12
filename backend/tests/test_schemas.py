"""Smoke tests for the locked schema contract."""

from __future__ import annotations

from datetime import UTC, date, datetime
from uuid import uuid4

from app.schemas import (
    AuthenticityScore,
    BarcodeResult,
    Checks,
    ComplianceResult,
    CrossDocResult,
    ExtractedId,
    FaceMatchResult,
    FieldMatch,
    Flag,
    IdVerificationResult,
    PageDiscrepancy,
    RuleCitation,
    TamperingResult,
    Verdict,
    VerificationResult,
)


def _mk_flag(code: str = "EXPIRED") -> Flag:
    return Flag(
        code=code,
        severity="HARD_FAIL",
        rule=RuleCitation(
            authority="NIST SP 800-63-3",
            section="§5.2.1",
            description="Identity document expired.",
            refs=["MISMO v3.6"],
        ),
    )


def test_verdict_values() -> None:
    assert Verdict.PASS.value == "PASS"
    assert Verdict.REVIEW.value == "REVIEW"
    assert Verdict.FAIL.value == "FAIL"


def test_flag_requires_citation() -> None:
    flag = _mk_flag()
    assert flag.rule.authority == "NIST SP 800-63-3"
    assert flag.severity in ("HARD_FAIL", "SOFT_WARN")


def test_extracted_id_all_optional() -> None:
    """An empty ExtractedId should be legal — OCR may miss everything."""
    extracted = ExtractedId()
    assert extracted.first_name is None
    assert extracted.model_dump(mode="json")["first_name"] is None


def test_full_verification_result_roundtrips() -> None:
    flag = _mk_flag()
    checks = Checks(
        face_match=FaceMatchResult(passed=True, confidence=0.91, similarity=0.88, threshold=0.7),
        id_verification=IdVerificationResult(
            passed=False,
            confidence=0.4,
            extracted=ExtractedId(
                first_name="JANE",
                last_name="DOE",
                dob=date(1990, 4, 12),
                expiration=date(2026, 4, 8),
                issuing_state="TX",
            ),
            barcode=BarcodeResult(decoded=True, first_name="JANE", last_name="DOE"),
            authenticity=AuthenticityScore(overall_score=0.72),
            flags=[flag],
        ),
        cross_doc=CrossDocResult(
            passed=False,
            confidence=0.6,
            fields=[
                FieldMatch(
                    field="first_name",
                    id_value="JANE",
                    doc_value="Jane",
                    match=True,
                    confidence=0.95,
                )
            ],
            multi_page_consistent=False,
            pages_analyzed=2,
            page_discrepancies=[
                PageDiscrepancy(
                    page=2,
                    field="last_name",
                    expected="Stovall",
                    found="Stovali",
                )
            ],
        ),
        tampering=TamperingResult(passed=True, confidence=0.8, ela_score=0.3, edge_seam_score=0.2),
        compliance=ComplianceResult(
            passed=False,
            confidence=0.5,
            expiration_ok=False,
            state_ok=True,
            days_to_expiration=-3,
            flags=[flag],
        ),
    )
    result = VerificationResult(
        request_id=uuid4(),
        timestamp=datetime.now(UTC),
        verdict=Verdict.FAIL,
        trust_score=0.35,
        reasons=["EXPIRED"],
        checks=checks,
    )

    # Round-trip through JSON to prove the wire format is stable.
    payload = result.model_dump(mode="json")
    rebuilt = VerificationResult.model_validate(payload)
    assert rebuilt.verdict is Verdict.FAIL
    assert rebuilt.reasons == ["EXPIRED"]
    assert rebuilt.checks.id_verification.flags[0].code == "EXPIRED"
    assert rebuilt.checks.compliance.days_to_expiration == -3
    assert rebuilt.checks.cross_doc is not None
    assert rebuilt.checks.cross_doc.pages_analyzed == 2
    assert rebuilt.checks.cross_doc.page_discrepancies[0].page == 2
    assert rebuilt.checks.cross_doc.page_discrepancies[0].found == "Stovali"


def test_trust_score_bounds_enforced() -> None:
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        VerificationResult(
            request_id=uuid4(),
            timestamp=datetime.now(UTC),
            verdict=Verdict.PASS,
            trust_score=1.5,  # out of [0, 1]
            reasons=[],
            checks=Checks(
                face_match=FaceMatchResult(
                    passed=True, confidence=0.9, similarity=0.9, threshold=0.7
                ),
                id_verification=IdVerificationResult(
                    passed=True,
                    confidence=0.9,
                    extracted=ExtractedId(),
                    barcode=BarcodeResult(decoded=True),
                    authenticity=AuthenticityScore(overall_score=0.9),
                ),
                tampering=TamperingResult(
                    passed=True, confidence=0.9, ela_score=0.1, edge_seam_score=0.1
                ),
                compliance=ComplianceResult(
                    passed=True, confidence=0.9, expiration_ok=True, state_ok=True
                ),
            ),
        )
