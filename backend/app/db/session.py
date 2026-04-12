"""SQLite connection management + schema init.

Single aiosqlite connection per-process, owned by the FastAPI lifespan.
Schema is idempotent (`CREATE TABLE IF NOT EXISTS`) so restarts are safe.
"""

from __future__ import annotations

import re
from pathlib import Path

import aiosqlite

from app.core.logging import get_logger

logger = get_logger(__name__)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS verifications (
    request_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    verdict TEXT NOT NULL,
    trust_score REAL NOT NULL,
    result_json TEXT NOT NULL,
    redacted INTEGER NOT NULL DEFAULT 0,
    selfie_blob BLOB,
    id_front_blob BLOB,
    id_back_blob BLOB,
    secondary_doc_blob BLOB,
    media_mimes TEXT
);

CREATE INDEX IF NOT EXISTS ix_verifications_expires
    ON verifications(expires_at);

CREATE INDEX IF NOT EXISTS ix_verifications_created
    ON verifications(created_at DESC);
"""

_SCHEME_RE = re.compile(r"^[a-zA-Z0-9_+]+:///?")


def resolve_sqlite_path(url_or_path: str) -> str:
    """Turn a SQLAlchemy-style `sqlite+aiosqlite:///./dev.db` into a file path.

    Also accepts plain paths like `./dev.db` or `/tmp/x.db`.
    """
    if url_or_path.startswith(":memory:"):
        return ":memory:"
    stripped = _SCHEME_RE.sub("", url_or_path)
    # After scheme strip we may have `./dev.db`, `/tmp/x.db`, or `dev.db`.
    return stripped or url_or_path


async def connect(url_or_path: str) -> aiosqlite.Connection:
    """Open an aiosqlite connection and ensure the schema is in place."""
    path = resolve_sqlite_path(url_or_path)
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = await aiosqlite.connect(path)
    conn.row_factory = aiosqlite.Row
    await conn.executescript(_SCHEMA)
    await conn.commit()
    logger.info("db_ready", path=path)
    return conn
