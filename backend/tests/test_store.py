"""Unit tests for app/db/store.py against an in-memory SQLite."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import aiosqlite
import pytest_asyncio

from app.db.session import connect
from app.db.store import (
    delete_expired,
    delete_verification,
    get_media,
    get_verification,
    list_recent,
    save_verification,
)
from app.schemas import (
    AuthenticityScore,
    BarcodeResult,
    Checks,
    ComplianceResult,
    CrossDocResult,
    ExtractedId,
    FaceMatchResult,
    FieldMatch,
    IdVerificationResult,
    TamperingResult,
    Verdict,
    VerificationResult,
)


def _result() -> VerificationResult:
    return VerificationResult(
        request_id=uuid4(),
        timestamp=datetime.now(UTC),
        verdict=Verdict.PASS,
        trust_score=0.94,
        reasons=[],
        checks=Checks(
            face_match=FaceMatchResult(passed=True, confidence=0.9, similarity=0.9, threshold=0.7),
            id_verification=IdVerificationResult(
                passed=True,
                confidence=0.9,
                extracted=ExtractedId(first_name="JANE", id_number="D12345678"),
                barcode=BarcodeResult(decoded=True, first_name="JANE", id_number="D12345678"),
                authenticity=AuthenticityScore(overall_score=0.92),
            ),
            cross_doc=CrossDocResult(
                passed=True,
                confidence=1.0,
                fields=[
                    FieldMatch(
                        field="first_name",
                        id_value="JANE",
                        doc_value="Jane",
                        match=True,
                        confidence=1.0,
                    )
                ],
            ),
            tampering=TamperingResult(
                passed=True, confidence=0.9, ela_score=0.1, edge_seam_score=0.1
            ),
            compliance=ComplianceResult(
                passed=True, confidence=1.0, expiration_ok=True, state_ok=True
            ),
        ),
    )


@pytest_asyncio.fixture
async def db() -> AsyncIterator[aiosqlite.Connection]:
    conn = await connect(":memory:")
    try:
        yield conn
    finally:
        await conn.close()


async def test_save_and_get_roundtrip(db: aiosqlite.Connection) -> None:
    r = _result()
    await save_verification(
        db, result=r, media=None, media_mimes=None, retention_hours=1, redacted=False
    )
    stored = await get_verification(db, r.request_id)
    assert stored is not None
    assert stored.request_id == r.request_id
    assert stored.verdict == "PASS"
    assert stored.result.trust_score == 0.94
    assert stored.redacted is False


async def test_media_roundtrip(db: aiosqlite.Connection) -> None:
    r = _result()
    await save_verification(
        db,
        result=r,
        media={"selfie": b"\x01\x02", "id_front": b"\x03\x04"},
        media_mimes={"selfie": "image/jpeg", "id_front": "image/jpeg"},
        retention_hours=1,
        redacted=True,
    )
    selfie = await get_media(db, r.request_id, "selfie")
    assert selfie == (b"\x01\x02", "image/jpeg")
    id_front = await get_media(db, r.request_id, "id_front")
    assert id_front == (b"\x03\x04", "image/jpeg")
    # Not stored:
    assert await get_media(db, r.request_id, "id_back") is None
    # Invalid field:
    assert await get_media(db, r.request_id, "bogus") is None


async def test_list_recent_ordered(db: aiosqlite.Connection) -> None:
    now = datetime.now(UTC)
    for i in range(3):
        r = _result()
        await save_verification(
            db,
            result=r,
            media=None,
            media_mimes=None,
            retention_hours=1,
            redacted=False,
            now=now + timedelta(seconds=i),
        )
    rows = await list_recent(db, limit=10)
    assert len(rows) == 3
    # Most recent first.
    assert rows[0].created_at >= rows[1].created_at >= rows[2].created_at


async def test_delete_expired(db: aiosqlite.Connection) -> None:
    now = datetime.now(UTC)
    # Save one row that's already expired (retention=1h, created 2h ago).
    r_old = _result()
    await save_verification(
        db,
        result=r_old,
        media=None,
        media_mimes=None,
        retention_hours=1,
        redacted=False,
        now=now - timedelta(hours=2),
    )
    # And one fresh row.
    r_new = _result()
    await save_verification(
        db, result=r_new, media=None, media_mimes=None, retention_hours=1, redacted=False
    )

    deleted = await delete_expired(db, now=now)
    assert deleted == 1
    assert await get_verification(db, r_old.request_id) is None
    assert await get_verification(db, r_new.request_id) is not None


async def test_delete_by_id(db: aiosqlite.Connection) -> None:
    r = _result()
    await save_verification(
        db, result=r, media=None, media_mimes=None, retention_hours=1, redacted=False
    )
    assert await delete_verification(db, r.request_id) is True
    assert await get_verification(db, r.request_id) is None
    # Second delete returns False (nothing there).
    assert await delete_verification(db, r.request_id) is False


async def test_save_is_upsert(db: aiosqlite.Connection) -> None:
    """Re-saving the same request_id overwrites, not duplicates."""
    r = _result()
    await save_verification(
        db, result=r, media=None, media_mimes=None, retention_hours=1, redacted=False
    )
    updated = r.model_copy(update={"trust_score": 0.42})
    await save_verification(
        db,
        result=updated,
        media=None,
        media_mimes=None,
        retention_hours=1,
        redacted=True,
    )
    stored = await get_verification(db, r.request_id)
    assert stored is not None
    assert stored.result.trust_score == 0.42
    assert stored.redacted is True
