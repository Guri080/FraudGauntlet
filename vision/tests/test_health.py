"""Sanity check for GET /health."""

from __future__ import annotations

from httpx import AsyncClient


async def test_health_ok(async_client: AsyncClient) -> None:
    resp = await async_client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["barcode"] == "ready"
    # Other subsystems are disabled until teammate B ships them.
    assert body["ocr"] == "disabled"
    assert body["face_match"] == "disabled"
