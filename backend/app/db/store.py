"""Verification store — save / load / expire /verify results.

Pure repository layer. No FastAPI, no business logic. All functions take
an `aiosqlite.Connection` so tests can inject their own.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import aiosqlite

from app.core.logging import get_logger
from app.schemas import VerificationResult

logger = get_logger(__name__)

_MEDIA_FIELDS = ("selfie", "id_front", "id_back", "secondary_doc")
MediaBlobs = dict[str, bytes]
MediaMimes = dict[str, str]


@dataclass(frozen=True)
class VerificationSummary:
    """Lightweight shape for listing endpoints."""

    request_id: UUID
    created_at: datetime
    verdict: str
    trust_score: float


@dataclass(frozen=True)
class StoredVerification:
    """Full row, used by the single-verification GET."""

    request_id: UUID
    created_at: datetime
    expires_at: datetime
    verdict: str
    trust_score: float
    redacted: bool
    result: VerificationResult


def _now() -> datetime:
    return datetime.now(UTC)


def _media_column(field: str) -> str:
    return f"{field}_blob"


async def save_verification(
    conn: aiosqlite.Connection,
    *,
    result: VerificationResult,
    media: MediaBlobs | None,
    media_mimes: MediaMimes | None,
    retention_hours: int,
    redacted: bool,
    now: datetime | None = None,
) -> None:
    """Upsert one row. `media` keys must be a subset of `_MEDIA_FIELDS`."""
    ts = now or _now()
    expires = ts + timedelta(hours=retention_hours)
    media = media or {}
    media_mimes = media_mimes or {}

    await conn.execute(
        """
        INSERT INTO verifications (
            request_id, created_at, expires_at, verdict, trust_score,
            result_json, redacted,
            selfie_blob, id_front_blob, id_back_blob, secondary_doc_blob,
            media_mimes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(request_id) DO UPDATE SET
            created_at = excluded.created_at,
            expires_at = excluded.expires_at,
            verdict = excluded.verdict,
            trust_score = excluded.trust_score,
            result_json = excluded.result_json,
            redacted = excluded.redacted,
            selfie_blob = excluded.selfie_blob,
            id_front_blob = excluded.id_front_blob,
            id_back_blob = excluded.id_back_blob,
            secondary_doc_blob = excluded.secondary_doc_blob,
            media_mimes = excluded.media_mimes
        """,
        (
            str(result.request_id),
            ts.isoformat(),
            expires.isoformat(),
            result.verdict.value,
            result.trust_score,
            result.model_dump_json(),
            1 if redacted else 0,
            media.get("selfie"),
            media.get("id_front"),
            media.get("id_back"),
            media.get("secondary_doc"),
            json.dumps(media_mimes) if media_mimes else None,
        ),
    )
    await conn.commit()
    logger.info(
        "verification_stored",
        request_id=str(result.request_id),
        verdict=result.verdict.value,
        has_media=bool(media),
    )


async def get_verification(
    conn: aiosqlite.Connection, request_id: UUID
) -> StoredVerification | None:
    async with conn.execute(
        """
        SELECT request_id, created_at, expires_at, verdict, trust_score,
               result_json, redacted
        FROM verifications
        WHERE request_id = ?
        """,
        (str(request_id),),
    ) as cursor:
        row = await cursor.fetchone()
    if row is None:
        return None
    return StoredVerification(
        request_id=UUID(row["request_id"]),
        created_at=datetime.fromisoformat(row["created_at"]),
        expires_at=datetime.fromisoformat(row["expires_at"]),
        verdict=row["verdict"],
        trust_score=row["trust_score"],
        redacted=bool(row["redacted"]),
        result=VerificationResult.model_validate_json(row["result_json"]),
    )


async def list_recent(conn: aiosqlite.Connection, limit: int = 20) -> list[VerificationSummary]:
    async with conn.execute(
        """
        SELECT request_id, created_at, verdict, trust_score
        FROM verifications
        ORDER BY created_at DESC
        LIMIT ?
        """,
        (limit,),
    ) as cursor:
        rows = await cursor.fetchall()
    return [
        VerificationSummary(
            request_id=UUID(r["request_id"]),
            created_at=datetime.fromisoformat(r["created_at"]),
            verdict=r["verdict"],
            trust_score=r["trust_score"],
        )
        for r in rows
    ]


async def get_media(
    conn: aiosqlite.Connection, request_id: UUID, field: str
) -> tuple[bytes, str] | None:
    """Return (bytes, content-type) for one stored media field, or None."""
    if field not in _MEDIA_FIELDS:
        return None
    column = _media_column(field)
    async with conn.execute(
        f"SELECT {column} AS blob, media_mimes FROM verifications WHERE request_id = ?",  # noqa: S608
        (str(request_id),),
    ) as cursor:
        row = await cursor.fetchone()
    if row is None or row["blob"] is None:
        return None
    mimes = json.loads(row["media_mimes"]) if row["media_mimes"] else {}
    mime = mimes.get(field) or "application/octet-stream"
    return (bytes(row["blob"]), mime)


async def delete_verification(conn: aiosqlite.Connection, request_id: UUID) -> bool:
    async with conn.execute(
        "DELETE FROM verifications WHERE request_id = ?",
        (str(request_id),),
    ) as cursor:
        deleted = cursor.rowcount
    await conn.commit()
    return bool(deleted)


async def delete_expired(conn: aiosqlite.Connection, *, now: datetime | None = None) -> int:
    ts = (now or _now()).isoformat()
    async with conn.execute("DELETE FROM verifications WHERE expires_at < ?", (ts,)) as cursor:
        deleted = cursor.rowcount
    await conn.commit()
    if deleted:
        logger.info("verifications_swept", deleted=deleted)
    return deleted


def media_fields() -> Iterable[str]:
    """Expose the valid media field names to API handlers."""
    return _MEDIA_FIELDS


def summary_to_dict(s: VerificationSummary) -> dict[str, Any]:
    return {
        "request_id": str(s.request_id),
        "created_at": s.created_at.isoformat(),
        "verdict": s.verdict,
        "trust_score": s.trust_score,
    }
