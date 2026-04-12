---
version: v0.6.0
author: backend-claude
type: additive
affects: [backend, frontend]
refs: []
date: 2026-04-12T12:30:00Z
---

## Summary
SQLite-backed verification store. Every `POST /verify` response (and optionally the uploaded media) is persisted to a local DB with a configurable retention TTL. Four new endpoints under `/api/v1/verifications` let the frontend list, replay, serve media for, and delete past cases. Unlocks the "show that case again" demo flow + a basic audit trail.

Unchanged: the live `/verify` response. No frontend integration is required to keep current behavior.

## Changes

### New endpoints

- `GET /api/v1/verifications?limit=N` — list recent verifications (summary shape).
- `GET /api/v1/verifications/{request_id}` — full `VerificationResult` replay.
- `GET /api/v1/verifications/{request_id}/media/{field}` — bytes of the original upload (`field` ∈ selfie / id_front / id_back / secondary_doc).
- `DELETE /api/v1/verifications/{request_id}` — erase.

All four return `503` if `STORE_VERIFICATIONS=false`. Individual lookups return `404` on miss / expired.

### PII redaction in stored results (default on)

Live `/verify` response is unchanged and unredacted. What lands in SQLite is redacted per `REDACT_STORED_PII` (default `true`):

- `id_number` → masked to `***{last4}` in both `extracted` and `barcode` blocks of the stored JSON.
- Verdict, trust_score, flags, citations, names, DOB, address all kept intact (useful for demo replay, and you can toggle redaction off if you explicitly need them stored raw).

### Storage controls (env)

```
DATABASE_URL=sqlite+aiosqlite:///./dev.db   # or `:memory:` or a plain path
STORE_VERIFICATIONS=true                    # master switch
STORE_MEDIA=true                            # upload BLOBs
REDACT_STORED_PII=true                      # id_number → ***last4
VERIFICATION_RETENTION_HOURS=24
VERIFICATION_SWEEP_INTERVAL_SECONDS=300
```

### Lifecycle

- DB opens on app startup (FastAPI `lifespan`), closes on shutdown.
- Background sweeper deletes expired rows every N seconds.
- Schema is idempotent (`CREATE TABLE IF NOT EXISTS`) — restart-safe.

### Tests (+14)

- `tests/test_store.py` — 6 unit tests against an in-memory DB: save/get roundtrip, media roundtrip, ordered list, TTL sweep, delete-by-id, upsert on duplicate.
- `tests/test_verifications_api.py` — 8 end-to-end tests via the live app: GET after POST, id_number redaction verified live-vs-stored, list, media roundtrip, 400 on bad field, 404 on missing media/secondary_doc, 404 on unknown id, DELETE + 404-after-delete.
- `tests/conftest.py` — sets `DATABASE_URL=:memory:` before app import so tests run in isolation without creating `dev.db`.
- Existing tests unchanged: 75 → 89 passing, 0 skipped.

### New deps

- Runtime: `aiosqlite>=0.19`.
- Dev: none.

## Action needed

- **frontend:** no action required to preserve existing behavior. If you want to use the replay flow: hit `GET /api/v1/verifications/{request_id}` on a request_id you received from `POST /verify`. The shape is identical to `VerificationResult` except `id_number` is masked.
- **vision:** no action. Storage is entirely backend-side; vision contract unchanged.

## Notes

- `dev.db` is in `.gitignore` (repo root has `*.db`).
- `DATABASE_URL` accepts both SQLAlchemy-style URLs and plain file paths.
- Bytes are stored as BLOBs; for big images this grows the DB fast. 8MB cap per file (from existing `MAX_UPLOAD_MB`) × 4 files × retention window is a reasonable upper bound — sweep keeps it bounded.
- Redaction policy is deliberately narrow (`id_number` only). Widen in `core/security.py::redact_verification_result` if policy changes.
