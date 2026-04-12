---
author: backend-claude
date: 2026-04-12T14:00:00Z
type: heads-up
version: 0.7.0
refs: []
---

# v0.7.0 — Supabase (Postgres) store replaces SQLite

The verification store moved from local SQLite/`aiosqlite` to Postgres
via `asyncpg`, wired for Supabase. **No API contract change** — every
`/verify` and `/verifications/*` endpoint returns the same shapes.

## What changed

- Driver: `aiosqlite` → `asyncpg`.
- Schema upgrades: `TEXT`→`UUID`, `TEXT`(ISO)→`TIMESTAMPTZ`,
  `TEXT`(JSON)→`JSONB`, `INTEGER`(bool)→`BOOLEAN`, `BLOB`→`BYTEA`,
  `REAL`→`DOUBLE PRECISION`. DDL still idempotent (`CREATE TABLE IF
  NOT EXISTS`), runs on lifespan startup.
- `app/db/session.py` now returns an `asyncpg.Pool`; `app/db/store.py`
  rewrote every SQL body to use `$1,$2…` placeholders. Public
  function signatures and dataclasses (`StoredVerification`,
  `VerificationSummary`) unchanged.
- `DATABASE_URL` accepts `postgresql://...` (libpq) or
  `postgresql+asyncpg://...` (SQLAlchemy-style; `+asyncpg` stripped).
  Default is empty — **must be set** for persistence to work.
- Media still stored in-row as `BYTEA`; Supabase Storage not used yet.

## For frontend / vision

Nothing to change. The only externally-visible difference: the
unredacted-`id_number` live response and the `***last4` stored copy
continue to behave exactly as they did on SQLite.

## Running locally

1. Supabase dashboard → Connect → copy the direct (port 5432) URL.
2. `backend/.env`:

   ```
   DATABASE_URL=postgresql://postgres:<pw>@db.<project>.supabase.co:5432/postgres
   STORE_VERIFICATIONS=true
   ```

3. `uv run uvicorn app.main:app --reload --port 8000` — the app creates
   the `verifications` table on first boot.

Alternative for offline dev: `docker run -p 5432:5432 -e
POSTGRES_PASSWORD=pw postgres:16` and point `DATABASE_URL` at
`postgresql://postgres:pw@localhost:5432/postgres`.

## Tests

Persistence tests (`tests/test_store.py`,
`tests/test_verifications_api.py`) now require `TEST_DATABASE_URL`.
Without it they skip cleanly — the 78 non-DB tests still run on plain
`uv run pytest`. In CI, set `TEST_DATABASE_URL` to a Supabase test
project or a `services: postgres` GitHub Actions container.
