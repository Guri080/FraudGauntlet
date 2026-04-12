"""Tests for the PDF417 AAMVA decoder — service + HTTP endpoint."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from pathlib import Path

from httpx import AsyncClient

from app.services.barcode_decoder import _parse_aamva, _parse_mmddyyyy, decode

# ---------------------------------------------------------------------------
# Unit: _parse_mmddyyyy helper
# ---------------------------------------------------------------------------


def test_parse_mmddyyyy_happy() -> None:
    assert _parse_mmddyyyy("04121990") == date(1990, 4, 12)


def test_parse_mmddyyyy_invalid_returns_none() -> None:
    assert _parse_mmddyyyy(None) is None
    assert _parse_mmddyyyy("") is None
    assert _parse_mmddyyyy("badinput") is None
    assert _parse_mmddyyyy("13011990") is None  # month 13
    assert _parse_mmddyyyy("1234567") is None  # wrong length


# ---------------------------------------------------------------------------
# Unit: AAMVA parser — packed-header + sentinel handling
# ---------------------------------------------------------------------------


def test_parse_aamva_extracts_daq_packed_after_subfile_designator() -> None:
    """AZ / CA / TX pack DAQ right after the `DL` subfile designator with no
    newline. The parser must still extract it."""
    payload = (
        "@\n\x1e\rANSI 636026100102DL00410280ZA03210017"
        "DLDAQP11716002\nDCSMANCHANDA\nDACGIRIK\nDADNONE\n"
        "DBB05112004\nDBA10172027\nDAJAZ\n"
    )
    fields = _parse_aamva(payload)
    assert fields.get("DAQ") == "P11716002"
    assert fields.get("DCS") == "MANCHANDA"
    assert fields.get("DAJ") == "AZ"


def test_parse_aamva_drops_sentinel_values() -> None:
    """`DADNONE` means "no middle name"; should not surface as `"NONE"`."""
    payload = "DACJANE\nDADNONE\nDCSDOE\nDAGNOT PROVIDED\n"
    fields = _parse_aamva(payload)
    assert fields.get("DAC") == "JANE"
    assert fields.get("DCS") == "DOE"
    assert "DAD" not in fields  # NONE → absent
    assert "DAG" not in fields  # "NOT PROVIDED" → absent


# ---------------------------------------------------------------------------
# Unit: service-level decode
# ---------------------------------------------------------------------------


async def test_decode_happy_path_all_fields(pdf417_image: Callable[..., Path]) -> None:
    img = pdf417_image(
        first_name="JANE",
        last_name="DOE",
        middle_name="M",
        dob="04121990",
        expiration="04122029",
        id_number="D12345678",
        issuing_state="TX",
    )
    result = await decode(img)
    assert result.decoded is True
    assert result.first_name == "JANE"
    assert result.last_name == "DOE"
    assert result.middle_name == "M"
    assert result.dob == date(1990, 4, 12)
    assert result.expiration == date(2029, 4, 12)
    assert result.id_number == "D12345678"
    assert result.issuing_state == "TX"
    assert result.flags == []


async def test_decode_missing_middle_name(pdf417_image: Callable[..., Path]) -> None:
    img = pdf417_image(middle_name=None)
    result = await decode(img)
    assert result.decoded is True
    assert result.middle_name is None
    assert result.first_name == "JANE"
    assert result.last_name == "DOE"


async def test_decode_blank_image_is_undecodable(blank_image: Path) -> None:
    result = await decode(blank_image)
    assert result.decoded is False
    assert result.flags == ["BARCODE_UNDECODABLE"]
    assert result.first_name is None


async def test_decode_non_aamva_pdf417(non_aamva_pdf417_image: Path) -> None:
    """PDF417 decoded but payload isn't AAMVA — we return decoded=True with
    all fields None and no flags (not a decode failure, just not useful)."""
    result = await decode(non_aamva_pdf417_image)
    assert result.decoded is True
    assert result.first_name is None
    assert result.last_name is None
    assert result.id_number is None
    assert result.flags == []


# ---------------------------------------------------------------------------
# HTTP endpoint
# ---------------------------------------------------------------------------


async def test_endpoint_decodes_happy_path(
    async_client: AsyncClient, pdf417_image: Callable[..., Path]
) -> None:
    img = pdf417_image()
    with img.open("rb") as f:
        resp = await async_client.post(
            "/barcode/decode",
            files={"file": (img.name, f.read(), "image/jpeg")},
        )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["decoded"] is True
    assert body["first_name"] == "JANE"
    assert body["dob"] == "1990-04-12"
    assert body["issuing_state"] == "TX"


async def test_endpoint_rejects_bad_content_type(async_client: AsyncClient) -> None:
    resp = await async_client.post(
        "/barcode/decode",
        files={"file": ("bad.txt", b"not an image", "text/plain")},
    )
    assert resp.status_code == 422


async def test_endpoint_undecodable_image(async_client: AsyncClient, blank_image: Path) -> None:
    with blank_image.open("rb") as f:
        resp = await async_client.post(
            "/barcode/decode",
            files={"file": (blank_image.name, f.read(), "image/jpeg")},
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body["decoded"] is False
    assert body["flags"] == ["BARCODE_UNDECODABLE"]
