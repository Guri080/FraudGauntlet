"""Tests for `RealVisionClient` — the plug-and-play HTTP bridge.

Uses `respx` to stub the vision HTTP endpoints so we can verify:
- the right URL, multipart fields, and body are sent
- JSON responses parse into the correct Pydantic models
- raw flag codes are decorated via `attach_rule`
- 4xx/5xx, timeouts, and connection errors all surface as `VisionUnavailable`
"""

from __future__ import annotations

import io
from pathlib import Path

import httpx
import pytest
import respx
from PIL import Image

from app.config import Settings
from app.core.errors import VisionUnavailable
from app.schemas import ExtractedId
from app.services.vision_client import RealVisionClient

_VISION_BASE = "http://vision-under-test"


@pytest.fixture
def tmp_image(tmp_path: Path) -> Path:
    """Write a tiny JPEG to disk and return its Path."""
    p = tmp_path / "sample_front.jpg"
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), (10, 20, 30)).save(buf, format="JPEG")
    p.write_bytes(buf.getvalue())
    return p


@pytest.fixture
def settings() -> Settings:
    return Settings(
        vision_base_url=_VISION_BASE,
        use_mock_vision=False,
        vision_timeout_seconds=5,
    )


@pytest.fixture
async def client(settings: Settings) -> RealVisionClient:
    c = RealVisionClient(settings)
    yield c
    await c.aclose()


# ----------------------- happy paths -----------------------


@respx.mock
async def test_face_match_happy_path(client: RealVisionClient, tmp_image: Path) -> None:
    respx.post(f"{_VISION_BASE}/face-match").mock(
        return_value=httpx.Response(
            200,
            json={
                "passed": True,
                "confidence": 0.9,
                "similarity": 0.85,
                "threshold": 0.7,
                "flags": [],
            },
        )
    )
    result = await client.face_match(selfie=tmp_image, id_front=tmp_image)
    assert result.passed is True
    assert result.similarity == 0.85


@respx.mock
async def test_extract_id_happy_path(client: RealVisionClient, tmp_image: Path) -> None:
    respx.post(f"{_VISION_BASE}/ocr/id").mock(
        return_value=httpx.Response(
            200,
            json={
                "first_name": "JANE",
                "last_name": "DOE",
                "dob": "1990-04-12",
                "issuing_state": "TX",
            },
        )
    )
    result = await client.extract_id(id_front=tmp_image)
    assert result.first_name == "JANE"
    assert result.issuing_state == "TX"


@respx.mock
async def test_decode_barcode_happy_path(client: RealVisionClient, tmp_image: Path) -> None:
    respx.post(f"{_VISION_BASE}/barcode/decode").mock(
        return_value=httpx.Response(200, json={"decoded": True, "last_name": "DOE"})
    )
    result = await client.decode_barcode(id_back=tmp_image)
    assert result.decoded is True
    assert result.last_name == "DOE"


@respx.mock
async def test_authenticity_happy_path(client: RealVisionClient, tmp_image: Path) -> None:
    respx.post(f"{_VISION_BASE}/authenticity").mock(
        return_value=httpx.Response(200, json={"overall_score": 0.88, "flags": []})
    )
    result = await client.authenticity(id_front=tmp_image, id_back=tmp_image)
    assert result.overall_score == 0.88


@respx.mock
async def test_tampering_happy_path(client: RealVisionClient, tmp_image: Path) -> None:
    respx.post(f"{_VISION_BASE}/tampering").mock(
        return_value=httpx.Response(
            200,
            json={
                "passed": True,
                "confidence": 0.9,
                "ela_score": 0.1,
                "edge_seam_score": 0.1,
                "flags": [],
            },
        )
    )
    result = await client.tampering(id_front=tmp_image)
    assert result.passed is True


@respx.mock
async def test_cross_doc_parses_array_response(client: RealVisionClient, tmp_image: Path) -> None:
    respx.post(f"{_VISION_BASE}/cross-doc").mock(
        return_value=httpx.Response(
            200,
            json=[
                {
                    "field": "first_name",
                    "id_value": "JANE",
                    "doc_value": "Jane",
                    "match": True,
                    "confidence": 0.95,
                    "flag": None,
                }
            ],
        )
    )
    extracted = ExtractedId(first_name="JANE", last_name="DOE")
    fields = await client.cross_doc(extracted=extracted, doc=tmp_image)
    assert len(fields) == 1
    assert fields[0].match is True


@respx.mock
async def test_cross_doc_parses_object_response(client: RealVisionClient, tmp_image: Path) -> None:
    """Accept both JSON-array and {"fields": [...]} shapes."""
    respx.post(f"{_VISION_BASE}/cross-doc").mock(
        return_value=httpx.Response(
            200,
            json={
                "fields": [
                    {
                        "field": "dob",
                        "id_value": "1990-04-12",
                        "doc_value": "1990-04-12",
                        "match": True,
                        "confidence": 1.0,
                        "flag": None,
                    }
                ]
            },
        )
    )
    extracted = ExtractedId(first_name="JANE")
    fields = await client.cross_doc(extracted=extracted, doc=tmp_image)
    assert len(fields) == 1
    assert fields[0].field == "dob"


# ----------------------- raw-flag decoration -----------------------


@respx.mock
async def test_raw_flag_strings_get_decorated(client: RealVisionClient, tmp_image: Path) -> None:
    """Vision emits raw codes; RealVisionClient decorates them into Flag objects."""
    respx.post(f"{_VISION_BASE}/tampering").mock(
        return_value=httpx.Response(
            200,
            json={
                "passed": False,
                "confidence": 0.3,
                "ela_score": 0.85,
                "edge_seam_score": 0.7,
                "flags": ["PHOTO_SWAP_SUSPECTED"],
            },
        )
    )
    result = await client.tampering(id_front=tmp_image)
    assert len(result.flags) == 1
    flag = result.flags[0]
    assert flag.code == "PHOTO_SWAP_SUSPECTED"
    assert flag.severity == "HARD_FAIL"
    assert flag.rule.description  # populated from rules.yaml
    assert flag.rule.authority == "NIST SP 800-63A"


# ----------------------- multipart shape -----------------------


@respx.mock
async def test_multipart_fields_match_contract(client: RealVisionClient, tmp_image: Path) -> None:
    """Assert the expected field names land in the outgoing request."""
    route = respx.post(f"{_VISION_BASE}/face-match").mock(
        return_value=httpx.Response(
            200,
            json={
                "passed": True,
                "confidence": 0.9,
                "similarity": 0.9,
                "threshold": 0.7,
                "flags": [],
            },
        )
    )
    await client.face_match(selfie=tmp_image, id_front=tmp_image)
    assert route.called
    # Grab the captured request body; it's multipart so just look for field names.
    body_text = route.calls[0].request.content.decode(errors="ignore")
    assert 'name="selfie"' in body_text
    assert 'name="id_front"' in body_text


@respx.mock
async def test_cross_doc_sends_extracted_id_as_form_field(
    client: RealVisionClient, tmp_image: Path
) -> None:
    route = respx.post(f"{_VISION_BASE}/cross-doc").mock(return_value=httpx.Response(200, json=[]))
    extracted = ExtractedId(first_name="JANE", last_name="DOE")
    await client.cross_doc(extracted=extracted, doc=tmp_image)
    body_text = route.calls[0].request.content.decode(errors="ignore")
    assert 'name="extracted_id"' in body_text
    assert "JANE" in body_text
    assert 'name="secondary_doc"' in body_text


# ----------------------- error paths -----------------------


@respx.mock
async def test_5xx_surfaces_as_vision_unavailable(
    client: RealVisionClient, tmp_image: Path
) -> None:
    respx.post(f"{_VISION_BASE}/ocr/id").mock(return_value=httpx.Response(503, text="down"))
    with pytest.raises(VisionUnavailable) as excinfo:
        await client.extract_id(id_front=tmp_image)
    assert "503" in str(excinfo.value)
    assert excinfo.value.extras.get("upstream_status") == 503
    assert excinfo.value.extras.get("endpoint") == "/ocr/id"


@respx.mock
async def test_4xx_surfaces_as_vision_unavailable(
    client: RealVisionClient, tmp_image: Path
) -> None:
    respx.post(f"{_VISION_BASE}/ocr/id").mock(return_value=httpx.Response(400, text="bad request"))
    with pytest.raises(VisionUnavailable):
        await client.extract_id(id_front=tmp_image)


@respx.mock
async def test_connection_error_surfaces_as_vision_unavailable(
    client: RealVisionClient, tmp_image: Path
) -> None:
    respx.post(f"{_VISION_BASE}/ocr/id").mock(side_effect=httpx.ConnectError("boom"))
    with pytest.raises(VisionUnavailable) as excinfo:
        await client.extract_id(id_front=tmp_image)
    assert "/ocr/id" in str(excinfo.value)


@respx.mock
async def test_timeout_surfaces_as_vision_unavailable(
    client: RealVisionClient, tmp_image: Path
) -> None:
    respx.post(f"{_VISION_BASE}/ocr/id").mock(side_effect=httpx.ReadTimeout("slow"))
    with pytest.raises(VisionUnavailable) as excinfo:
        await client.extract_id(id_front=tmp_image)
    assert "timed out" in str(excinfo.value).lower()


@respx.mock
async def test_non_json_body_surfaces_as_vision_unavailable(
    client: RealVisionClient, tmp_image: Path
) -> None:
    respx.post(f"{_VISION_BASE}/ocr/id").mock(
        return_value=httpx.Response(200, text="<html>not json</html>")
    )
    with pytest.raises(VisionUnavailable):
        await client.extract_id(id_front=tmp_image)
