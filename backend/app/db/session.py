"""Postgres (Supabase) connection pool + schema init.

A single `asyncpg.Pool` per process, owned by the FastAPI lifespan.
Schema is idempotent (`CREATE TABLE IF NOT EXISTS`) so restarts are safe.
"""

from __future__ import annotations

import asyncpg

from app.core.logging import get_logger

logger = get_logger(__name__)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS verifications (
    request_id          UUID PRIMARY KEY,
    created_at          TIMESTAMPTZ NOT NULL,
    expires_at          TIMESTAMPTZ NOT NULL,
    verdict             TEXT NOT NULL,
    trust_score         DOUBLE PRECISION NOT NULL,
    result_json         JSONB NOT NULL,
    redacted            BOOLEAN NOT NULL DEFAULT FALSE,
    selfie_blob         BYTEA,
    id_front_blob       BYTEA,
    id_back_blob        BYTEA,
    secondary_doc_blob  BYTEA,
    media_mimes         JSONB
);

CREATE INDEX IF NOT EXISTS ix_verifications_expires
    ON verifications(expires_at);

CREATE INDEX IF NOT EXISTS ix_verifications_created
    ON verifications(created_at DESC);
"""


def _normalize_dsn(url: str) -> str:
    """Translate SQLAlchemy-style prefixes into plain libpq URLs.

    asyncpg understands `postgresql://` and `postgres://`. Strip the
    `+asyncpg` driver hint if present so either style works in `.env`.
    """
    if url.startswith("postgresql+asyncpg://"):
        return "postgresql://" + url[len("postgresql+asyncpg://") :]
    if url.startswith("postgres+asyncpg://"):
        return "postgresql://" + url[len("postgres+asyncpg://") :]
    return url


async def connect(url: str) -> asyncpg.Pool:
    """Open an asyncpg pool against Postgres/Supabase and apply the schema."""
    if not url:
        raise RuntimeError(
            "DATABASE_URL is empty. Set it to a Supabase/Postgres connection "
            "string, e.g. postgresql://postgres:<pw>@db.<project>.supabase.co:5432/postgres"
        )
    dsn = _normalize_dsn(url)
    pool = await asyncpg.create_pool(
        dsn=dsn,
        min_size=1,
        max_size=10,
        command_timeout=15.0,
    )
    if pool is None:  # pragma: no cover — asyncpg returns a Pool or raises
        raise RuntimeError("asyncpg.create_pool returned None")
    async with pool.acquire() as conn:
        await conn.execute(_SCHEMA)
    logger.info("db_ready", driver="asyncpg")
    return pool


async def close(pool: asyncpg.Pool) -> None:
    """Close the pool on shutdown."""
    await pool.close()
