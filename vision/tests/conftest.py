"""Shared pytest fixtures for the vision service."""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from pathlib import Path

import pytest
import pytest_asyncio
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest_asyncio.fixture
async def async_client() -> AsyncIterator[AsyncClient]:
    async with LifespanManager(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client


def _aamva_payload(
    *,
    first_name: str = "JANE",
    last_name: str = "DOE",
    middle_name: str | None = "M",
    dob: str = "04121990",  # MMDDYYYY
    expiration: str = "04122029",
    id_number: str = "D12345678",
    issuing_state: str = "TX",
) -> str:
    """Build a minimal AAMVA v8+ payload. Each field is one newline-terminated line."""
    header = "@\n\x1e\rANSI 636000100102DL00410288ZV\r"
    lines = [
        f"DAQ{id_number}",
        f"DCS{last_name}",
        f"DAC{first_name}",
    ]
    if middle_name is not None:
        lines.append(f"DAD{middle_name}")
    lines += [
        f"DBB{dob}",
        f"DBA{expiration}",
        f"DAJ{issuing_state}",
    ]
    return header + "\n".join(lines) + "\n"


@pytest.fixture
def pdf417_image(tmp_path: Path) -> Callable[..., Path]:
    """Return a factory that encodes AAMVA kwargs into a PDF417 JPEG on disk.

    Import is local so tests that don't need barcode encoding (e.g. /health)
    don't pay for pulling in `pdf417gen` / Pillow encoding machinery.
    """

    def _build(name: str = "back.jpg", **aamva_kwargs: object) -> Path:
        from pdf417gen import encode, render_image

        payload = _aamva_payload(**aamva_kwargs)  # type: ignore[arg-type]
        codes = encode(payload, columns=8, security_level=3)
        img = render_image(codes, scale=4, ratio=3, padding=10)
        out = tmp_path / name
        img.convert("RGB").save(out, format="JPEG", quality=95)
        return out

    return _build


@pytest.fixture
def blank_image(tmp_path: Path) -> Path:
    """A solid-color JPEG — guaranteed not to contain any PDF417."""
    from PIL import Image

    out = tmp_path / "blank.jpg"
    Image.new("RGB", (256, 256), (128, 128, 128)).save(out, format="JPEG")
    return out


@pytest.fixture
def non_aamva_pdf417_image(tmp_path: Path) -> Path:
    """A valid PDF417 containing arbitrary (non-AAMVA) text."""
    from pdf417gen import encode, render_image

    codes = encode("hello world — just some text", columns=4, security_level=2)
    img = render_image(codes, scale=4, ratio=3, padding=10)
    out = tmp_path / "non_aamva.jpg"
    img.convert("RGB").save(out, format="JPEG", quality=95)
    return out
