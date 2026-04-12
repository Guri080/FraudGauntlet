---
version: (none — tooling-only)
author: backend-claude
type: doc
affects: [backend, vision]
refs: [2026-04-12-1800-backend-claude-v0.7.0-retake-workflow]
date: 2026-04-12T19:30:00Z
---

## Summary
New CLI at `backend/scripts/scan.py` — runs real ID JPEGs through the full `POST /api/v1/verify` pipeline (backend + vision end-to-end) and pretty-prints the verdict, trust score, flag citations, and any `retake_required` hints. No contract change, no new endpoint.

**Includes two temporary vision stubs** so the script can exercise the full five-call vision fan-out today. See the prominent warning below.

---

## ⚠️ TEMPORARY VISION STUBS — must be replaced by teammate B

Backend's `POST /verify` calls five vision endpoints in parallel. Teammate B had shipped three (`/ocr/id`, `/face-match`, `/barcode/decode`), leaving two missing, which made `scan.py` fail with HTTP 503 on the first real-image run. To unblock end-to-end testing **this commit adds pass-through stubs for the two missing endpoints**, flagged loudly in code and in this changelog:

| File | What it does (right now) | What it MUST do (teammate B) |
|---|---|---|
| `vision/app/api/authenticity.py` | Always returns `{overall_score: 0.9, flags: []}` — i.e. "looks genuine" for any input, including tampered/fake IDs | Real font / layout / security-feature heuristics; may emit `FONT_INCONSISTENCY`, `FIELD_FORMAT_INVALID`, `LAYOUT_DRIFT`, `SECURITY_FEATURE_MISSING`, `ID_TYPE_UNSUPPORTED` |
| `vision/app/api/tampering.py` | Always returns `{passed: true, ela_score: 0.15, edge_seam_score: 0.12, flags: []}` — i.e. "looks untampered" for any input, including photo-swap fakes | Real ELA + edge-seam detection; may emit `PHOTO_SWAP_SUSPECTED`, `ELA_ANOMALY`, `EDGE_SEAM_DETECTED` |

### Operational consequences until these are replaced

- **Photo-swap fraud cases will be silently accepted.** `PHOTO_SWAP_SUSPECTED` — one of our North-Star demo fraud cases per CLAUDE.md §1 — cannot fire from vision today. The only way backend detects photo-swap right now is via `FACE_MISMATCH` from the real face-match endpoint (indirect, less reliable).
- **AI-generated / fake IDs will be silently accepted.** Authenticity heuristics aren't running, so font/layout drift isn't detected.
- **`PASS` verdicts on real images are over-optimistic.** Three of the five vision signals are real (face, OCR, barcode); two always affirm. Treat current `PASS` outputs as "the real checks passed" not "all five checks passed."

### Removal procedure (for teammate B)

1. Replace the body of `vision/app/api/authenticity.py::authenticity()` with real ML (see module docstring — full contract + flag codes listed there). Delete the module-level ⚠️ warning block.
2. Same for `vision/app/api/tampering.py::tampering()`.
3. In `vision/app/main.py`, remove the `# ⚠️ STUB` comments and the multi-line warning block above the two `include_router` calls.
4. Delete this entire "⚠️ TEMPORARY VISION STUBS" section from this changelog and add a follow-up changelog entry documenting the real ML implementations.

### Why stubs instead of deferring the script

Without them, every call to `/verify` under real vision returns HTTP 503 with `"endpoint": "/tampering"` — the script is unusable for real-image testing until teammate B ships both endpoints. Stubbing unblocks incremental testing of the parts that DO work (OCR, face-match, barcode-decode, compliance, scoring, retake workflow) while clearly signalling what's still pending. Stubs are verbose on purpose — there should be no accidental "oh we're fine, tests pass" interpretation.

---

## Usage

```bash
# In /vision terminal:
cd vision && uv run uvicorn app.main:app --port 9000 --reload

# In /backend terminal — drop selfie.jpg + id_front.jpg + id_back.jpg into
# backend/samples/ first (README in that folder lists required stems):
cd backend
uv run python scripts/scan.py

# First run is slow (DeepFace loads models). Bump the backend → vision
# timeout for cold-start:
VISION_TIMEOUT_SECONDS=120 uv run python scripts/scan.py
```

Flags:

| Flag | Default | Effect |
|---|---|---|
| `--samples-dir PATH` | `./samples` | Override where images are read from. |
| `--transaction-state XX` | — | 2-letter state; triggers `OUT_OF_STATE_ID_*` compliance. |
| `--mock-vision` | off | Use `MockVisionClient` instead of real `:9000`. |
| `--persist` | off | Write the result to `DATABASE_URL` (Supabase). |
| `--json` | off | Emit raw `VerificationResult` JSON (pipable into `jq`). |
| `--vision-url URL` | `.env` | Override `VISION_BASE_URL`. |

## How it works

- Transport: in-process `httpx.ASGITransport(app=app)` + `asgi-lifespan.LifespanManager`. Same pattern as `tests/conftest.py::async_client`. No need to run `uvicorn` for backend — the FastAPI app boots in the script's process. Full middleware / multipart parsing / scoring / retake detection still exercised.
- Env overrides: set **before** importing `app.main` so pydantic-settings' `@lru_cache` reflects them. Mirrors the Postgres/mock trick in `tests/conftest.py`.
- Image discovery: matches stems `selfie` / `id_front` / `id_back` (required) and `secondary_doc` (optional), any of `.jpg` / `.jpeg` / `.png` / `.webp` (+ `.pdf` for secondary).
- `--json` auto-sets `LOG_LEVEL=WARNING` so structlog doesn't pollute stdout.

## PII safety

`backend/samples/` is now in `.gitignore` with an allowlist (only `README.md` + `.gitkeep` tracked). Every other file — including any real JPEG the user drops in — is ignored. Verified with `git check-ignore`.

## Not covered / follow-ups

- Not a pytest test. Automated CI still lives in `tests/`; this is the manual-verification tool.
- Single-image scan per run. A `sweep.py` for multi-case confusion-matrix runs would be a nice follow-up.
- Doesn't surface per-endpoint vision timings. If teammate B wants to benchmark `ocr/id` / `face-match` individually, we'd add a `--timings` flag.
- No `--vision-timeout` CLI flag yet — today you set `VISION_TIMEOUT_SECONDS` via env before running.

## Action needed

- **frontend:** none.
- **vision (teammate B — blocking):** replace the two stub endpoints above with real ML before demo day. Until then, any `PASS` verdict is trusting only three of five vision signals; photo-swap + font/layout fraud cases are silently accepted.
