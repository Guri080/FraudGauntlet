"""End-to-end tests for `POST /api/v1/verify`.

Parametrized fraud-case suite runs against both `MockVisionClient` (default)
and `RealVisionClient` (respx-stubbed) to prove the HTTP bridge is
byte-for-byte transparent — same fixtures in, same verdict out.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import date
from pathlib import Path

import httpx
import pytest
import respx
from httpx import AsyncClient

from app.config import get_settings
from app.schemas import (
    AuthenticityScore,
    BarcodeResult,
    ComplianceContext,
    ExtractedId,
    FaceMatchResult,
    FieldMatch,
    TamperingResult,
)
from app.services.orchestrator import run_verification
from app.services.vision_client import RealVisionClient

FraudFixture = Callable[[str], tuple[bytes, bytes, bytes]]

_FIXTURES_DIR = Path(__file__).parent / "fixtures" / "vision"


@pytest.mark.parametrize(
    ("scenario", "expected_verdict", "required_reason", "score_range", "extra_form"),
    [
        # PASS
        ("clean_pass", "PASS", None, (0.90, 1.0), None),
        # REVIEW band (new in v0.5.1)
        ("expiring_soon", "REVIEW", "EXPIRING_SOON", (0.85, 0.95), None),
        (
            "out_of_state",
            "REVIEW",
            "OUT_OF_STATE_ID_TX",
            (0.85, 0.95),
            {"transaction_state": "TX"},
        ),
        ("partial_name", "REVIEW", "NAME_PARTIAL_MATCH", (0.80, 0.92), None),
        ("low_face_confidence", "REVIEW", "FACE_PARTIAL_MATCH", (0.80, 0.92), None),
        ("soft_authenticity", "REVIEW", "FONT_INCONSISTENCY", (0.70, 0.88), None),
        # FAIL (hard flag short-circuits regardless of score)
        ("photo_swap", "FAIL", "PHOTO_SWAP_SUSPECTED", (0.0, 0.95), None),
        ("barcode_desync", "FAIL", "BARCODE_DESYNC", (0.0, 0.95), None),
        ("multi_page_inconsistency", "FAIL", "MULTI_PAGE_INCONSISTENCY", (0.0, 0.95), None),
        ("expired_id", "FAIL", "EXPIRED", (0.0, 0.95), None),
    ],
)
async def test_verify_all_fraud_cases(
    async_client: AsyncClient,
    pillow_image_fixture: FraudFixture,
    scenario: str,
    expected_verdict: str,
    required_reason: str | None,
    score_range: tuple[float, float],
    extra_form: dict[str, str] | None,
) -> None:
    selfie, id_front, id_back = pillow_image_fixture(scenario)
    files = {
        "selfie": ("selfie.jpg", selfie, "image/jpeg"),
        "id_front": (f"{scenario}_front.jpg", id_front, "image/jpeg"),
        "id_back": (f"{scenario}_back.jpg", id_back, "image/jpeg"),
    }
    # Scenarios that need a secondary_doc to exercise cross_doc.
    if scenario in ("multi_page_inconsistency", "partial_name"):
        files["secondary_doc"] = ("doc.jpg", id_front, "image/jpeg")

    resp = await async_client.post("/api/v1/verify", files=files, data=extra_form or {})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["verdict"] == expected_verdict, body
    if required_reason:
        assert required_reason in body["reasons"], body["reasons"]

    low, high = score_range
    assert low <= body["trust_score"] <= high, (
        f"{scenario}: trust_score={body['trust_score']:.3f} outside [{low}, {high}]"
    )

    # Every flag in any response has a populated citation.
    def _walk_flags(obj: object) -> list[dict[str, object]]:
        found: list[dict[str, object]] = []
        if isinstance(obj, dict):
            if "code" in obj and "severity" in obj and "rule" in obj:
                found.append(obj)
            for v in obj.values():
                found.extend(_walk_flags(v))
        elif isinstance(obj, list):
            for v in obj:
                found.extend(_walk_flags(v))
        return found

    for flag in _walk_flags(body):
        rule = flag["rule"]
        assert isinstance(rule, dict)
        assert rule.get("description"), f"flag {flag['code']} missing description"


async def test_verify_emits_x_request_id(
    async_client: AsyncClient, pillow_image_fixture: FraudFixture
) -> None:
    selfie, id_front, id_back = pillow_image_fixture("clean_pass")
    resp = await async_client.post(
        "/api/v1/verify",
        files={
            "selfie": ("selfie.jpg", selfie, "image/jpeg"),
            "id_front": ("clean_pass_front.jpg", id_front, "image/jpeg"),
            "id_back": ("clean_pass_back.jpg", id_back, "image/jpeg"),
        },
    )
    assert resp.status_code == 200
    assert resp.headers.get("x-request-id")


async def test_verify_rejects_bad_content_type(
    async_client: AsyncClient,
) -> None:
    resp = await async_client.post(
        "/api/v1/verify",
        files={
            "selfie": ("x.txt", b"not an image", "text/plain"),
            "id_front": ("y.txt", b"not an image", "text/plain"),
            "id_back": ("z.txt", b"not an image", "text/plain"),
        },
    )
    assert resp.status_code == 422
    body = resp.json()
    assert body.get("title") == "Validation Failed"


async def test_verify_missing_required_file(async_client: AsyncClient) -> None:
    resp = await async_client.post("/api/v1/verify", files={})
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# retake_required: when vision reports a photo-quality issue (e.g. the
# back-of-ID barcode is unreadable), orchestrator surfaces a structured
# RetakeHint at the top of VerificationResult so the frontend can prompt
# the user to retake that specific file.
# ---------------------------------------------------------------------------


async def test_retake_required_empty_when_everything_decodes(
    async_client: AsyncClient, pillow_image_fixture: FraudFixture
) -> None:
    selfie, id_front, id_back = pillow_image_fixture("clean_pass")
    resp = await async_client.post(
        "/api/v1/verify",
        files={
            "selfie": ("selfie.jpg", selfie, "image/jpeg"),
            "id_front": ("clean_pass_front.jpg", id_front, "image/jpeg"),
            "id_back": ("clean_pass_back.jpg", id_back, "image/jpeg"),
        },
    )
    assert resp.status_code == 200
    assert resp.json()["retake_required"] == []


async def test_retake_required_populated_when_barcode_undecodable(
    tmp_path: Path,
) -> None:
    """End-to-end: vision returns BARCODE_UNDECODABLE → orchestrator emits a
    RetakeHint targeting `id_back` with an actionable user message."""
    from app.rules import attach_rule

    extracted = ExtractedId(first_name="JANE", last_name="DOE")
    barcode = BarcodeResult(decoded=False, flags=[attach_rule("BARCODE_UNDECODABLE")])
    vision = _StubVisionClient(extracted=extracted, barcode=barcode)
    selfie, id_front, id_back = _stub_paths(tmp_path)

    result = await run_verification(
        selfie=selfie,
        id_front=id_front,
        id_back=id_back,
        secondary_doc=None,
        context=ComplianceContext(),
        vision=vision,
    )

    assert len(result.retake_required) == 1
    hint = result.retake_required[0]
    assert hint.field == "id_back"
    assert hint.code == "BARCODE_UNDECODABLE"
    assert hint.message  # non-empty user-facing text
    assert "retake" in hint.hint.lower() or "photo" in hint.hint.lower()


async def test_retake_required_deduplicated_by_field(tmp_path: Path) -> None:
    """If the same retake-worthy flag shows up multiple times, frontend sees
    one hint per field, not duplicates."""
    from app.rules import attach_rule

    extracted = ExtractedId(first_name="JANE", last_name="DOE")
    # Two BARCODE_UNDECODABLE flags should still produce exactly one hint.
    barcode = BarcodeResult(
        decoded=False,
        flags=[attach_rule("BARCODE_UNDECODABLE"), attach_rule("BARCODE_UNDECODABLE")],
    )
    vision = _StubVisionClient(extracted=extracted, barcode=barcode)
    selfie, id_front, id_back = _stub_paths(tmp_path)

    result = await run_verification(
        selfie=selfie,
        id_front=id_front,
        id_back=id_back,
        secondary_doc=None,
        context=ComplianceContext(),
        vision=vision,
    )
    assert len(result.retake_required) == 1


# ---------------------------------------------------------------------------
# BARCODE_DESYNC: expanded-field coverage. Drives run_verification directly
# with a stub VisionClient so each test controls exactly which fields differ.
# ---------------------------------------------------------------------------


class _StubVisionClient:
    """Returns canned responses for each method — used to isolate the barcode
    desync logic from the rest of the pipeline."""

    def __init__(self, *, extracted: ExtractedId, barcode: BarcodeResult) -> None:
        self._extracted = extracted
        self._barcode = barcode

    async def face_match(self, selfie: Path, id_front: Path) -> FaceMatchResult:
        return FaceMatchResult(passed=True, confidence=0.9, similarity=0.88, threshold=0.7)

    async def extract_id(self, id_front: Path) -> ExtractedId:
        return self._extracted

    async def decode_barcode(self, id_back: Path) -> BarcodeResult:
        return self._barcode

    async def authenticity(self, id_front: Path, id_back: Path) -> AuthenticityScore:
        return AuthenticityScore(overall_score=0.9)

    async def tampering(self, id_front: Path) -> TamperingResult:
        return TamperingResult(passed=True, confidence=0.9, ela_score=0.1, edge_seam_score=0.1)

    async def cross_doc(self, extracted: ExtractedId, doc: Path) -> list[FieldMatch]:
        return []

    async def aclose(self) -> None:
        return None


def _stub_paths(tmp_path: Path) -> tuple[Path, Path, Path]:
    selfie = tmp_path / "selfie.jpg"
    id_front = tmp_path / "id_front.jpg"
    id_back = tmp_path / "id_back.jpg"
    for p in (selfie, id_front, id_back):
        p.write_bytes(b"stub")
    return selfie, id_front, id_back


@pytest.mark.parametrize(
    ("extracted_overrides", "barcode_overrides", "expected_mismatched"),
    [
        # DOB-only mismatch
        (
            {"dob": date(1990, 1, 1)},
            {"dob": date(1991, 1, 1)},
            {"dob"},
        ),
        # id_number-only mismatch
        (
            {"id_number": "D12345678"},
            {"id_number": "D99999999"},
            {"id_number"},
        ),
        # Multiple fields mismatch
        (
            {"first_name": "JANE", "dob": date(1990, 1, 1), "expiration": date(2029, 1, 1)},
            {"first_name": "JOHN", "dob": date(1991, 1, 1), "expiration": date(2027, 1, 1)},
            {"first_name", "dob", "expiration"},
        ),
    ],
)
async def test_barcode_desync_detects_each_field(
    tmp_path: Path,
    extracted_overrides: dict[str, object],
    barcode_overrides: dict[str, object],
    expected_mismatched: set[str],
) -> None:
    base: dict[str, object] = {
        "first_name": "JANE",
        "last_name": "DOE",
        "dob": date(1990, 1, 1),
        "id_number": "D12345678",
        "expiration": date(2029, 1, 1),
        "issuing_state": "TX",
    }
    extracted = ExtractedId(**{**base, **extracted_overrides})  # type: ignore[arg-type]
    barcode_base: dict[str, object] = {**base, "decoded": True}
    barcode = BarcodeResult(**{**barcode_base, **barcode_overrides})  # type: ignore[arg-type]

    vision = _StubVisionClient(extracted=extracted, barcode=barcode)
    selfie, id_front, id_back = _stub_paths(tmp_path)

    result = await run_verification(
        selfie=selfie,
        id_front=id_front,
        id_back=id_back,
        secondary_doc=None,
        context=ComplianceContext(),
        vision=vision,
    )

    desync_flags = [f for f in result.checks.id_verification.flags if f.code == "BARCODE_DESYNC"]
    assert len(desync_flags) == 1, "expected exactly one BARCODE_DESYNC"
    desc = desync_flags[0].rule.description
    for field in expected_mismatched:
        assert field in desc, f"expected '{field}' in description, got: {desc!r}"


async def test_barcode_desync_skips_missing_fields(tmp_path: Path) -> None:
    """Missing on either side (OCR miss or barcode-not-encoded) is NOT a mismatch."""
    extracted = ExtractedId(last_name="DOE", id_number=None)  # OCR missed id_number
    barcode = BarcodeResult(decoded=True, last_name="DOE", id_number="D12345678")
    vision = _StubVisionClient(extracted=extracted, barcode=barcode)
    selfie, id_front, id_back = _stub_paths(tmp_path)

    result = await run_verification(
        selfie=selfie,
        id_front=id_front,
        id_back=id_back,
        secondary_doc=None,
        context=ComplianceContext(),
        vision=vision,
    )
    desync_flags = [f for f in result.checks.id_verification.flags if f.code == "BARCODE_DESYNC"]
    assert desync_flags == [], "no mismatch should fire when OCR missed a field"


# ---------------------------------------------------------------------------
# Bridge transparency: feed the SAME fixture JSON to RealVisionClient via
# respx stubs and assert the pipeline emits the SAME verdict/reasons as the
# mock path. Proves `USE_MOCK_VISION=false` is a drop-in when vision ships.
# ---------------------------------------------------------------------------


_VISION_BASE = "http://vision-under-test"


def _fixture(scenario: str) -> dict[str, object]:
    return json.loads((_FIXTURES_DIR / f"{scenario}.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    ("scenario", "expected_verdict", "required_reason"),
    [
        ("clean_pass", "PASS", None),
        ("photo_swap", "FAIL", "PHOTO_SWAP_SUSPECTED"),
        ("expired_id", "FAIL", "EXPIRED"),
    ],
)
@respx.mock
async def test_real_vision_bridge_matches_mock(
    monkeypatch: pytest.MonkeyPatch,
    async_client: AsyncClient,
    pillow_image_fixture: FraudFixture,
    scenario: str,
    expected_verdict: str,
    required_reason: str | None,
) -> None:
    # Stub every vision endpoint with the same JSON the mock serves.
    data = _fixture(scenario)
    respx.post(f"{_VISION_BASE}/face-match").mock(
        return_value=httpx.Response(200, json=data["face_match"])
    )
    respx.post(f"{_VISION_BASE}/ocr/id").mock(
        return_value=httpx.Response(200, json=data["extract_id"])
    )
    respx.post(f"{_VISION_BASE}/barcode/decode").mock(
        return_value=httpx.Response(200, json=data["decode_barcode"])
    )
    respx.post(f"{_VISION_BASE}/authenticity").mock(
        return_value=httpx.Response(200, json=data["authenticity"])
    )
    respx.post(f"{_VISION_BASE}/tampering").mock(
        return_value=httpx.Response(200, json=data["tampering"])
    )

    # Flip to "real" mode pointed at the respx-stubbed URL.
    monkeypatch.setenv("USE_MOCK_VISION", "false")
    monkeypatch.setenv("VISION_BASE_URL", _VISION_BASE)
    get_settings.cache_clear()
    async_client._transport.app.state.vision_client = RealVisionClient(get_settings())

    try:
        selfie, id_front, id_back = pillow_image_fixture(scenario)
        resp = await async_client.post(
            "/api/v1/verify",
            files={
                "selfie": ("selfie.jpg", selfie, "image/jpeg"),
                "id_front": (f"{scenario}_front.jpg", id_front, "image/jpeg"),
                "id_back": (f"{scenario}_back.jpg", id_back, "image/jpeg"),
            },
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["verdict"] == expected_verdict
        if required_reason:
            assert required_reason in body["reasons"], body["reasons"]
    finally:
        # Restore mock client so other tests aren't affected.
        from app.services.vision_client import MockVisionClient

        async_client._transport.app.state.vision_client = MockVisionClient()
