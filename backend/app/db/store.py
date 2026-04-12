"""Verification store — save / load / expire /verify results.

Pure repository layer. No FastAPI, no business logic. All functions take
an `asyncpg.Pool` so tests can inject their own.

Storage is Postgres (Supabase). The schema is declared in
`app/db/session.py`; media is held in `BYTEA` columns and the full
`VerificationResult` is held in a `JSONB` column.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import asyncpg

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


def _rows_affected(status: str) -> int:
    """Parse asyncpg command tag like ``"DELETE 2"`` → ``2``."""
    try:
        return int(status.split()[-1])
    except (ValueError, IndexError):
        return 0


def _parse_result_json(raw: Any) -> VerificationResult:
    """asyncpg returns JSONB as a str by default; be defensive either way."""
    if isinstance(raw, str):
        return VerificationResult.model_validate_json(raw)
    return VerificationResult.model_validate(raw)


def _parse_mimes(raw: Any) -> dict[str, str]:
    if raw is None:
        return {}
    if isinstance(raw, str):
        loaded = json.loads(raw)
        return dict(loaded) if isinstance(loaded, dict) else {}
    if isinstance(raw, dict):
        return {str(k): str(v) for k, v in raw.items()}
    return {}


async def save_verification(
    pool: asyncpg.Pool,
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

    async with pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO verifications (
                request_id, created_at, expires_at, verdict, trust_score,
                result_json, redacted,
                selfie_blob, id_front_blob, id_back_blob, secondary_doc_blob,
                media_mimes
            ) VALUES (
                $1, $2, $3, $4, $5,
                $6::jsonb, $7,
                $8, $9, $10, $11,
                $12::jsonb
            )
            ON CONFLICT (request_id) DO UPDATE SET
                created_at = EXCLUDED.created_at,
                expires_at = EXCLUDED.expires_at,
                verdict = EXCLUDED.verdict,
                trust_score = EXCLUDED.trust_score,
                result_json = EXCLUDED.result_json,
                redacted = EXCLUDED.redacted,
                selfie_blob = EXCLUDED.selfie_blob,
                id_front_blob = EXCLUDED.id_front_blob,
                id_back_blob = EXCLUDED.id_back_blob,
                secondary_doc_blob = EXCLUDED.secondary_doc_blob,
                media_mimes = EXCLUDED.media_mimes
            """,
            result.request_id,
            ts,
            expires,
            result.verdict.value,
            result.trust_score,
            result.model_dump_json(),
            redacted,
            media.get("selfie"),
            media.get("id_front"),
            media.get("id_back"),
            media.get("secondary_doc"),
            json.dumps(media_mimes) if media_mimes else None,
        )
    logger.info(
        "verification_stored",
        request_id=str(result.request_id),
        verdict=result.verdict.value,
        has_media=bool(media),
    )


async def get_verification(pool: asyncpg.Pool, request_id: UUID) -> StoredVerification | None:
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT request_id, created_at, expires_at, verdict, trust_score,
                   result_json, redacted
            FROM verifications
            WHERE request_id = $1
            """,
            request_id,
        )
    if row is None:
        return None
    return StoredVerification(
        request_id=row["request_id"],
        created_at=row["created_at"],
        expires_at=row["expires_at"],
        verdict=row["verdict"],
        trust_score=row["trust_score"],
        redacted=row["redacted"],
        result=_parse_result_json(row["result_json"]),
    )


async def list_recent(pool: asyncpg.Pool, limit: int = 20) -> list[VerificationSummary]:
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT request_id, created_at, verdict, trust_score
            FROM verifications
            ORDER BY created_at DESC
            LIMIT $1
            """,
            limit,
        )
    return [
        VerificationSummary(
            request_id=r["request_id"],
            created_at=r["created_at"],
            verdict=r["verdict"],
            trust_score=r["trust_score"],
        )
        for r in rows
    ]


async def get_media(pool: asyncpg.Pool, request_id: UUID, field: str) -> tuple[bytes, str] | None:
    """Return (bytes, content-type) for one stored media field, or None."""
    if field not in _MEDIA_FIELDS:
        return None
    column = _media_column(field)
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            f"SELECT {column} AS blob, media_mimes FROM verifications WHERE request_id = $1",  # noqa: S608
            request_id,
        )
    if row is None or row["blob"] is None:
        return None
    mimes = _parse_mimes(row["media_mimes"])
    mime = mimes.get(field) or "application/octet-stream"
    return (bytes(row["blob"]), mime)


async def delete_verification(pool: asyncpg.Pool, request_id: UUID) -> bool:
    async with pool.acquire() as conn:
        status = await conn.execute(
            "DELETE FROM verifications WHERE request_id = $1",
            request_id,
        )
    return _rows_affected(status) > 0


async def delete_expired(pool: asyncpg.Pool, *, now: datetime | None = None) -> int:
    ts = now or _now()
    async with pool.acquire() as conn:
        status = await conn.execute(
            "DELETE FROM verifications WHERE expires_at < $1",
            ts,
        )
    deleted = _rows_affected(status)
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
