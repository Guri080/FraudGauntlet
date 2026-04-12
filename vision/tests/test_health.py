"""Sanity check for GET /health."""

from __future__ import annotations

from httpx import AsyncClient


async def test_health_ok(async_client: AsyncClient) -> None:
    resp = await async_client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    # Ready subsystems (real or pass-through stub — both answer requests).
    # `authenticity` and `tampering` are currently served by ⚠️ stubs; see
    # their module docstrings. `liveness` is genuinely not implemented yet.
    assert body["barcode"] == "ready"
    assert body["ocr"] == "ready"
    assert body["face_match"] == "ready"
    assert body["authenticity"] == "ready"
    assert body["tampering"] == "ready"
    assert body["liveness"] == "disabled"
