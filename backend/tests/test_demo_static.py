"""Sanity check: the `/demo/` static mount is reachable and serves HTML."""

from __future__ import annotations

from httpx import AsyncClient


async def test_demo_index_served(async_client: AsyncClient) -> None:
    resp = await async_client.get("/demo/")
    assert resp.status_code == 200
    ct = resp.headers.get("content-type", "")
    assert "html" in ct.lower()
    assert "Fraud Gauntlet" in resp.text
