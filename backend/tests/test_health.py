"""Tests for GET /api/v1/health."""

from __future__ import annotations

import uuid

from httpx import AsyncClient


async def test_health_returns_ok(async_client: AsyncClient) -> None:
    resp = await async_client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body == {"status": "ok", "version": "0.1.0", "env": "dev"}

    rid = resp.headers.get("x-request-id")
    assert rid is not None
    # Generated ids are valid UUIDs.
    uuid.UUID(rid)


async def test_health_echoes_incoming_request_id(async_client: AsyncClient) -> None:
    rid = "test-request-id-abc-123"
    resp = await async_client.get("/api/v1/health", headers={"X-Request-ID": rid})
    assert resp.status_code == 200
    assert resp.headers.get("x-request-id") == rid
