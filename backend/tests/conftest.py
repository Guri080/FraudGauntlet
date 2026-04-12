"""Shared pytest fixtures."""

from __future__ import annotations

import io
import os

# Force an in-memory DB for tests BEFORE importing the app. Each test's
# `async_client` enters a fresh LifespanManager, which opens a new :memory:
# connection — giving us free test isolation.
os.environ.setdefault("DATABASE_URL", ":memory:")

from collections.abc import AsyncIterator, Callable  # noqa: E402

import pytest  # noqa: E402
import pytest_asyncio  # noqa: E402
from asgi_lifespan import LifespanManager  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from PIL import Image  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def _clear_settings_cache() -> None:
    """Ensure each test sees fresh settings if env vars are monkeypatched."""
    get_settings.cache_clear()


@pytest_asyncio.fixture
async def async_client() -> AsyncIterator[AsyncClient]:
    async with LifespanManager(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client


def _make_jpeg(color: tuple[int, int, int]) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color).save(buf, format="JPEG")
    return buf.getvalue()


@pytest.fixture
def pillow_image_fixture() -> Callable[[str], tuple[bytes, bytes, bytes]]:
    """Return a factory producing (selfie, id_front, id_back) bytes for a scenario.

    The caller is responsible for posting these with the right multipart
    *filename* so MockVisionClient's substring matcher picks up the scenario.
    """

    def _build(scenario: str) -> tuple[bytes, bytes, bytes]:
        # Colour is just something deterministic per scenario; nothing reads pixels.
        rgb_seed = hash(scenario) & 0xFFFFFF
        colour = (rgb_seed >> 16 & 0xFF, rgb_seed >> 8 & 0xFF, rgb_seed & 0xFF)
        return _make_jpeg(colour), _make_jpeg(colour), _make_jpeg(colour)

    return _build
