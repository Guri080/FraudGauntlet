"""End-to-end tests for the verification replay API.

Requires ``TEST_DATABASE_URL`` (Postgres). Without it, persistence is
disabled at the FastAPI lifespan layer (see ``tests/conftest.py``) and
these replay-oriented tests are skipped.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from uuid import uuid4

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.skipif(
    not os.environ.get("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL not set — skipping Postgres-backed replay tests",
)

FraudFixture = Callable[[str], tuple[bytes, bytes, bytes]]


async def _post_verify(async_client: AsyncClient, scenario: str, fx: FraudFixture) -> dict:
    selfie, id_front, id_back = fx(scenario)
    resp = await async_client.post(
        "/api/v1/verify",
        files={
            "selfie": ("selfie.jpg", selfie, "image/jpeg"),
            "id_front": (f"{scenario}_front.jpg", id_front, "image/jpeg"),
            "id_back": (f"{scenario}_back.jpg", id_back, "image/jpeg"),
        },
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


async def test_get_one_after_verify(
    async_client: AsyncClient, pillow_image_fixture: FraudFixture
) -> None:
    body = await _post_verify(async_client, "clean_pass", pillow_image_fixture)
    rid = body["request_id"]

    resp = await async_client.get(f"/api/v1/verifications/{rid}")
    assert resp.status_code == 200
    stored = resp.json()
    assert stored["request_id"] == rid
    assert stored["verdict"] == "PASS"


async def test_id_number_redacted_in_stored_result(
    async_client: AsyncClient, pillow_image_fixture: FraudFixture
) -> None:
    """The LIVE response keeps id_number; the STORED copy masks it."""
    live = await _post_verify(async_client, "clean_pass", pillow_image_fixture)
    rid = live["request_id"]
    live_id = live["checks"]["id_verification"]["extracted"]["id_number"]
    assert live_id == "D12345678"  # unredacted in the live response

    resp = await async_client.get(f"/api/v1/verifications/{rid}")
    stored_id = resp.json()["checks"]["id_verification"]["extracted"]["id_number"]
    assert stored_id.startswith("***")
    assert stored_id.endswith("5678")  # last 4 preserved


async def test_list_recent(async_client: AsyncClient, pillow_image_fixture: FraudFixture) -> None:
    ids: list[str] = []
    for _ in range(3):
        body = await _post_verify(async_client, "clean_pass", pillow_image_fixture)
        ids.append(body["request_id"])

    resp = await async_client.get("/api/v1/verifications?limit=3")
    assert resp.status_code == 200
    data = resp.json()
    assert data["count"] == 3
    returned_ids = [item["request_id"] for item in data["items"]]
    # Our 3 new request_ids should all be present, newest first.
    assert set(ids).issubset(set(returned_ids))


async def test_media_roundtrip(
    async_client: AsyncClient, pillow_image_fixture: FraudFixture
) -> None:
    body = await _post_verify(async_client, "photo_swap", pillow_image_fixture)
    rid = body["request_id"]

    resp = await async_client.get(f"/api/v1/verifications/{rid}/media/id_front")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("image/")
    assert resp.content  # non-empty bytes


async def test_media_bad_field_is_400(
    async_client: AsyncClient, pillow_image_fixture: FraudFixture
) -> None:
    body = await _post_verify(async_client, "clean_pass", pillow_image_fixture)
    rid = body["request_id"]
    resp = await async_client.get(f"/api/v1/verifications/{rid}/media/bogus")
    assert resp.status_code == 400


async def test_media_missing_secondary_doc_is_404(
    async_client: AsyncClient, pillow_image_fixture: FraudFixture
) -> None:
    # clean_pass above didn't upload a secondary_doc.
    body = await _post_verify(async_client, "clean_pass", pillow_image_fixture)
    rid = body["request_id"]
    resp = await async_client.get(f"/api/v1/verifications/{rid}/media/secondary_doc")
    assert resp.status_code == 404


async def test_get_unknown_id_is_404(async_client: AsyncClient) -> None:
    resp = await async_client.get(f"/api/v1/verifications/{uuid4()}")
    assert resp.status_code == 404


async def test_delete_removes_row(
    async_client: AsyncClient, pillow_image_fixture: FraudFixture
) -> None:
    body = await _post_verify(async_client, "clean_pass", pillow_image_fixture)
    rid = body["request_id"]

    d = await async_client.delete(f"/api/v1/verifications/{rid}")
    assert d.status_code == 204

    # Second delete is 404.
    d2 = await async_client.delete(f"/api/v1/verifications/{rid}")
    assert d2.status_code == 404

    # GET is 404 too.
    g = await async_client.get(f"/api/v1/verifications/{rid}")
    assert g.status_code == 404
