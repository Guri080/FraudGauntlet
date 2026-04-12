---
version: v0.5.0
author: backend-claude
type: additive
affects: [backend, vision]
refs: []
date: 2026-04-12T09:00:00Z
---

## Summary
`RealVisionClient` is now a live HTTP bridge to the vision service. Integration is zero-click: when vision teammate's service is up at `VISION_BASE_URL`, set `USE_MOCK_VISION=false` on the backend and the pipeline routes real traffic there — no backend code changes required.

## Changes
- **`RealVisionClient`** (`backend/app/services/vision_client.py`) — 6 methods implemented as `httpx.AsyncClient` POSTs. Each opens the uploaded `Path`, ships it as `multipart/form-data` to the documented endpoint, parses JSON, and validates into a Pydantic model.
- **Shared flag decoration** — `decorate_raw_flags_payload()` lifted to module scope; both `MockVisionClient` and `RealVisionClient` call it before `model_validate`, so raw flag codes (e.g. `"PHOTO_SWAP_SUSPECTED"`) always become full `Flag` objects with populated `RuleCitation`.
- **App-lifetime client** — `backend/app/main.py` now has a `lifespan` context that builds one `VisionClient` on startup and `aclose()`s it on shutdown. `deps.get_vision_client` pulls the app-state client; falls back to a fresh client for test harnesses.
- **Error mapping** — vision timeouts, connection errors, and any non-2xx status all surface as `VisionUnavailable`, rendered by the existing handler as RFC 7807 `application/problem+json` with HTTP 503, including the offending `endpoint` path and `upstream_status` in `extras`.
- **Tests** — new `tests/test_real_vision_client.py` (14 tests using `respx` to stub every endpoint + all error paths). New parametrized bridge-transparency test in `tests/test_orchestrator.py` that replays the same fixture JSON through `RealVisionClient` and asserts identical verdicts to the mock path. Total test count is now 64 (was 46).
- **New dev dep:** `respx>=0.21` for HTTP stubbing.

## Action needed
- **vision:** ship your six FastAPI endpoints per `API_DOCS/02-vision-endpoints.md`. Exact multipart field names and response shapes are now pinned (see that doc's updated `/cross-doc` section — `extracted_id` is a form-field string containing JSON, not a JSON body). Emit raw flag codes (strings), **not** decorated `Flag` objects — backend decorates. Integration is instant once your `/health` responds 200.
- **frontend:** no action. Wire format is unchanged.

## Notes
- `/cross-doc` response shape now explicitly accepts either a bare array or `{"fields": [...]}` — whichever is more natural for the vision side.
- `RealVisionClient` accepts a pre-built `httpx.AsyncClient` via its constructor (for tests / lifespan injection). Default: constructs its own.
- Still not in scope: retries, circuit breaking, or in-process (Python-module) adapter for vision. That's Step 8 hardening + optional Step 7 if teammate B prefers in-process.
