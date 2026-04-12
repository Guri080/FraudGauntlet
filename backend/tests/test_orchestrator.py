"""End-to-end tests for `POST /api/v1/verify`.

Parametrized fraud-case suite runs against both `MockVisionClient` (default)
and `RealVisionClient` (respx-stubbed) to prove the HTTP bridge is
byte-for-byte transparent — same fixtures in, same verdict out.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import httpx
import pytest
import respx
from httpx import AsyncClient

from app.config import get_settings
from app.services.vision_client import RealVisionClient

FraudFixture = Callable[[str], tuple[bytes, bytes, bytes]]

_FIXTURES_DIR = Path(__file__).parent / "fixtures" / "vision"


@pytest.mark.parametrize(
    ("scenario", "expected_verdict", "required_reason"),
    [
        ("clean_pass", "PASS", None),
        ("photo_swap", "FAIL", "PHOTO_SWAP_SUSPECTED"),
        ("barcode_desync", "FAIL", "BARCODE_DESYNC"),
        ("multi_page_inconsistency", "FAIL", "MULTI_PAGE_INCONSISTENCY"),
        ("expired_id", "FAIL", "EXPIRED"),
    ],
)
async def test_verify_all_fraud_cases(
    async_client: AsyncClient,
    pillow_image_fixture: FraudFixture,
    scenario: str,
    expected_verdict: str,
    required_reason: str | None,
) -> None:
    selfie, id_front, id_back = pillow_image_fixture(scenario)
    files = {
        "selfie": ("selfie.jpg", selfie, "image/jpeg"),
        "id_front": (f"{scenario}_front.jpg", id_front, "image/jpeg"),
        "id_back": (f"{scenario}_back.jpg", id_back, "image/jpeg"),
    }
    # multi_page_inconsistency + clean_pass/expired/etc. all exercise cross_doc
    # when we provide a secondary_doc. Include one for the multi-page case so
    # page_discrepancies actually populates.
    if scenario == "multi_page_inconsistency":
        files["secondary_doc"] = ("doc.jpg", id_front, "image/jpeg")

    resp = await async_client.post("/api/v1/verify", files=files)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["verdict"] == expected_verdict
    if required_reason:
        assert required_reason in body["reasons"], body["reasons"]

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
