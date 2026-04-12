# Fraud Gauntlet API — Shipped Reference (v0.6.0)

Everything a developer integrating against the Fraud Gauntlet backend needs to know.

- **Base URL (local dev):** `http://localhost:8000/api/v1`
- **Content type:** `application/json` on success, `application/problem+json` (RFC 7807) on error.
- **Authentication:** none (hackathon MVP — single-origin, localhost trust).
- **All responses include:** `X-Request-ID` header (UUID, generated if none sent).
- **CORS:** controlled by `CORS_ORIGINS` env var. Default `http://localhost:3000` (Next.js dev).

Sections:
1. [Endpoints](#endpoints)
2. [Schemas (wire format)](#schemas-wire-format)
3. [Error format](#error-format)
4. [Environment variables](#environment-variables)
5. [Running locally](#running-locally)
6. [Testing against the backend](#testing-against-the-backend)
7. [Architecture at a glance](#architecture-at-a-glance)

---

## Endpoints

### `GET /api/v1/health`

**Purpose.** Liveness probe.

**Request.** No body, no query params.

**Response — 200 OK**
```json
{ "status": "ok", "version": "0.1.0", "env": "dev" }
```

**Use for:** Kubernetes / Docker health checks, frontend "backend is reachable" banner, CI smoke tests.

---

### `POST /api/v1/verify`

**Purpose.** Run the full fraud-check pipeline on a selfie + both sides of a government ID (and optionally a secondary document). Returns a fully populated `VerificationResult` with verdict, trust score, per-check breakdown, and every `Flag` decorated with its regulatory citation.

**Request.** `multipart/form-data`.

| Field | Type | Required | Constraints |
|---|---|---|---|
| `selfie` | file | ✅ | `image/jpeg`, `image/png`, `image/webp`; ≤ `MAX_UPLOAD_MB` (default 8 MB) |
| `id_front` | file | ✅ | same as above |
| `id_back` | file | ✅ | same as above |
| `secondary_doc` | file | — | also accepts `application/pdf`. Triggers cross-doc step. |
| `transaction_state` | string | — | 2-letter state code, e.g. `TX`. Drives `OUT_OF_STATE_ID_TX`/`_FL`. |
| `notary_commission_state` | string | — | 2-letter state code. |
| `notary_commission_expires` | date | — | ISO `YYYY-MM-DD`. If past today → `EXPIRED_NOTARY_COMMISSION`. |

**Filename convention (mock mode only).** When `USE_MOCK_VISION=true`, the backend picks a fixture scenario by substring-matching the `id_front` filename:

| `id_front.name` contains | Scenario returned |
|---|---|
| `photo_swap` | photo-swap tampering → FAIL |
| `barcode_desync` | OCR/barcode mismatch → FAIL |
| `multi_page_inconsistency` | Salone v. Stovall drift → FAIL (needs `secondary_doc`) |
| `expired_id` | expired ID → FAIL |
| `expiring_soon` | expires in 12 days → REVIEW |
| `out_of_state` | CA ID + TX transaction → REVIEW (needs `transaction_state=TX`) |
| `partial_name` | Jen vs Jennifer → REVIEW (needs `secondary_doc`) |
| `low_face_confidence` | similarity 0.72 → REVIEW |
| `soft_authenticity` | stacked font/security soft flags → REVIEW |
| (anything else) | clean pass → PASS |

**Response — 200 OK** — [`VerificationResult`](#verificationresult) (see schemas below).

**Errors.**
- `422 ValidationFailed` — missing required file, unsupported content-type, file > `MAX_UPLOAD_MB`.
- `503 VisionUnavailable` — vision service unreachable (only when `USE_MOCK_VISION=false`). Body includes `endpoint` + `upstream_status` in `extras`.

**Example request:**
```bash
curl -F selfie=@samples/me.jpg \
     -F id_front=@samples/photo_swap_front.jpg \
     -F id_back=@samples/photo_swap_back.jpg \
     -F transaction_state=TX \
     http://localhost:8000/api/v1/verify | jq
```

**Example response (abbreviated):**
```json
{
  "request_id": "71602a3a-...",
  "timestamp": "2026-04-12T12:42:00Z",
  "verdict": "FAIL",
  "trust_score": 0.77,
  "reasons": ["PHOTO_SWAP_SUSPECTED"],
  "checks": {
    "face_match": { "passed": true, "confidence": 0.82, "similarity": 0.76, "threshold": 0.7, "flags": [] },
    "id_verification": { "passed": true, "confidence": 0.71, "extracted": {...}, "barcode": {...}, "flags": [] },
    "cross_doc": null,
    "tampering": {
      "passed": false, "confidence": 0.35, "ela_score": 0.82, "edge_seam_score": 0.71,
      "photo_region_bbox": [120, 80, 340, 340],
      "flags": [{
        "code": "PHOTO_SWAP_SUSPECTED",
        "severity": "HARD_FAIL",
        "rule": {
          "authority": "NIST SP 800-63A",
          "section": "§5.2.4 Document Tampering",
          "description": "Photo region shows signs of replacement (ELA + edge-seam both elevated).",
          "refs": ["ISO/IEC 30107-3"]
        }
      }]
    },
    "compliance": { "passed": true, "confidence": 1.0, "expiration_ok": true, "state_ok": true, "days_to_expiration": 1095, "flags": [] }
  }
}
```

---

### `GET /api/v1/verifications`

**Purpose.** List recent verifications for a "recent cases" sidebar or demo replay picker.

**Query params.**
- `limit` — int, 1–100, default 20.

**Response — 200 OK**
```json
{
  "items": [
    {
      "request_id": "71602a3a-...",
      "created_at": "2026-04-12T12:42:00Z",
      "verdict": "FAIL",
      "trust_score": 0.77
    }
  ],
  "count": 1
}
```

**Errors.** `503` if `STORE_VERIFICATIONS=false`.

---

### `GET /api/v1/verifications/{request_id}`

**Purpose.** Full `VerificationResult` replay for a past case. Powers the "show that again" demo flow.

**Important.** If `REDACT_STORED_PII=true` (default), `id_number` in the stored result is masked to `***{last4}`. Other fields are kept intact. The live `/verify` response is never redacted — this redaction applies only to the DB copy.

**Response — 200 OK** — [`VerificationResult`](#verificationresult).

**Errors.** `404` if not found or expired, `503` if store disabled.

---

### `GET /api/v1/verifications/{request_id}/media/{field}`

**Purpose.** Serve back the original uploaded bytes (for frontend to re-render a past case's images).

**Path params.** `field` ∈ `selfie | id_front | id_back | secondary_doc`.

**Response — 200 OK** — raw bytes with the original `Content-Type` (`image/jpeg`, `image/png`, `application/pdf`, etc.).

**Errors.** `400` bad field name, `404` not stored (e.g. `STORE_MEDIA=false`, or `secondary_doc` wasn't uploaded), `503` if store disabled.

---

### `DELETE /api/v1/verifications/{request_id}`

**Purpose.** Erase a stored verification + its media. For compliance / GDPR-style right-to-deletion.

**Response — 204 No Content** on success.

**Errors.** `404` if nothing to delete, `503` if store disabled.

---

### `GET /demo/`

**Purpose.** Temporary vanilla-HTML UI for exercising `/verify` without the Next.js frontend. Served as static files. Delete when the real frontend ships.

Not part of the programmatic API — humans only.

---

## Schemas (wire format)

All JSON. Dates are ISO `YYYY-MM-DD`. Datetimes are ISO 8601 UTC. UUIDs are canonical hex strings. Confidences are `float ∈ [0, 1]`.

### Verdict

```ts
type Verdict = "PASS" | "REVIEW" | "FAIL"
```

| Value | Meaning |
|---|---|
| `PASS` | `trust_score ≥ 0.80` AND no flags |
| `REVIEW` | `0.50 ≤ trust_score < 0.80`, or any soft flag (regardless of score) |
| `FAIL` | `trust_score < 0.50`, or any hard flag (regardless of score) |

### Flag

Every `Flag` in any response carries its regulatory citation.

```ts
interface Flag {
  code: string                          // e.g. "PHOTO_SWAP_SUSPECTED"
  severity: "HARD_FAIL" | "SOFT_WARN"
  rule: RuleCitation
}

interface RuleCitation {
  authority: string | null              // e.g. "NIST SP 800-63A"
  section: string | null                // e.g. "§5.2.4"
  description: string                   // human-readable, may include rendered placeholders
  refs: string[]                        // secondary references
}
```

Hard flags short-circuit verdict to `FAIL`. Soft flags pull it to `REVIEW`.

### ExtractedId

```ts
interface ExtractedId {
  first_name?: string | null
  last_name?: string | null
  middle_name?: string | null
  dob?: string | null                   // ISO date
  id_number?: string | null             // redacted to "***last4" in stored results
  expiration?: string | null            // ISO date
  issue_date?: string | null            // ISO date
  address?: string | null
  license_class?: string | null
  issuing_state?: string | null         // 2-letter
}
```

### FaceMatchResult

```ts
interface FaceMatchResult {
  passed: boolean
  confidence: number                    // 0..1
  similarity: number                    // 0..1
  threshold: number
  flags: Flag[]
}
```

### BarcodeResult

```ts
interface BarcodeResult {
  decoded: boolean
  first_name?: string | null
  last_name?: string | null
  middle_name?: string | null
  dob?: string | null
  id_number?: string | null
  expiration?: string | null
  issuing_state?: string | null
  flags: Flag[]
}
```

### AuthenticityScore

```ts
interface AuthenticityScore {
  overall_score: number                 // 0..1, higher = more likely genuine
  flags: Flag[]
}
```

### IdVerificationResult

```ts
interface IdVerificationResult {
  passed: boolean
  confidence: number
  extracted: ExtractedId
  barcode: BarcodeResult
  authenticity: AuthenticityScore
  flags: Flag[]
}
```

### TamperingResult

```ts
interface TamperingResult {
  passed: boolean
  confidence: number
  ela_score: number                     // Error-level analysis
  edge_seam_score: number
  photo_region_bbox: [number, number, number, number] | null  // [x, y, w, h]
  flags: Flag[]
}
```

### FieldMatch

One entry per compared field (first_name, last_name, dob, address).

```ts
interface FieldMatch {
  field: string
  id_value: string | null
  doc_value: string | null
  match: boolean
  confidence: number
  flag: Flag | null
}
```

### PageDiscrepancy

```ts
interface PageDiscrepancy {
  page: number                          // 1-indexed
  field: string
  expected: string
  found: string
}
```

### CrossDocResult

```ts
interface CrossDocResult {
  passed: boolean
  confidence: number
  fields: FieldMatch[]
  multi_page_consistent: boolean
  pages_analyzed: number                // default 1
  page_discrepancies: PageDiscrepancy[] // empty when consistent
  flags: Flag[]
}
```

### ComplianceContext (request input)

```ts
interface ComplianceContext {
  transaction_state: string | null      // 2-letter
  notary_commission_state: string | null
  notary_commission_expires: string | null // ISO date
}
```

### ComplianceResult

```ts
interface ComplianceResult {
  passed: boolean
  confidence: number
  expiration_ok: boolean
  state_ok: boolean
  id_type_ok: boolean
  notary_commission_ok: boolean
  days_to_expiration: number | null     // signed: negative = expired N days ago
  flags: Flag[]
}
```

### Checks

```ts
interface Checks {
  face_match: FaceMatchResult
  id_verification: IdVerificationResult
  cross_doc: CrossDocResult | null       // null when no secondary_doc uploaded
  tampering: TamperingResult
  compliance: ComplianceResult
}
```

### RetakeHint (v0.7.0)

Populated on `VerificationResult.retake_required` when an input photo is
unusable. Frontend should check this before showing a final verdict.

```ts
interface RetakeHint {
  field: "selfie" | "id_front" | "id_back" | "secondary_doc"
  code: string                          // e.g. "BARCODE_UNDECODABLE"
  message: string                       // user-facing: "Barcode couldn't be read."
  hint: string                          // "Retake the back photo with good lighting…"
}
```

### VerificationResult

```ts
interface VerificationResult {
  request_id: string                    // UUID
  timestamp: string                     // ISO datetime UTC
  verdict: Verdict
  trust_score: number                   // 0..1
  reasons: string[]                     // flag codes that drove the verdict
  checks: Checks
  retake_required: RetakeHint[]         // v0.7.0 — non-empty = prompt retake
}
```

### VerificationSummaryResponse / VerificationListResponse

Returned by `GET /verifications`.

```ts
interface VerificationSummaryResponse {
  request_id: string
  created_at: string
  verdict: string
  trust_score: number
}

interface VerificationListResponse {
  items: VerificationSummaryResponse[]
  count: number
}
```

---

## Error format

Every error response is RFC 7807 `application/problem+json`:

```json
{
  "type": "about:blank",
  "title": "Validation Failed",
  "status": 422,
  "detail": "selfie: file exceeds max size of 8388608 bytes",
  "instance": "/api/v1/verify",
  "request_id": "uuid",
  "field": "selfie",
  "max_bytes": 8388608
}
```

| Status | Type | When |
|---|---|---|
| `422` | `ValidationFailed` | Bad multipart, oversized file, wrong content-type, missing required field. |
| `503` | `VisionUnavailable` | Vision service unreachable, timed out, or returned non-2xx. Includes `extras.endpoint` + `extras.upstream_status`. |
| `503` | (generic) | Verification store disabled (`STORE_VERIFICATIONS=false`) and you hit `/verifications/*`. |
| `404` | (generic) | Unknown `request_id`, expired row, or missing media field. |
| `400` | (generic) | Invalid media field name. |
| `500` | `Internal Server Error` | Anything unhandled. Body is a generic problem — details in server logs. |

All responses carry `X-Request-ID` header for cross-service correlation.

---

## Environment variables

Place in `backend/.env`. See `backend/.env.example` for the full list.

### Core

| Variable | Default | Purpose |
|---|---|---|
| `APP_ENV` | `dev` | Shown in `/health`. |
| `LOG_LEVEL` | `INFO` | structlog / stdlib log threshold. |
| `BIND_HOST` | `0.0.0.0` | — |
| `BIND_PORT` | `8000` | — |
| `CORS_ORIGINS` | `http://localhost:3000` | Comma-separated allowed origins. |
| `MAX_UPLOAD_MB` | `8` | Per-file cap for `/verify`. |
| `PII_HASH_SALT` | `change-me` | Reserved for future HMAC-based PII hashing. |

### Vision wiring

| Variable | Default | Purpose |
|---|---|---|
| `VISION_BASE_URL` | `http://localhost:9000` | Where the backend reaches vision. |
| `USE_MOCK_VISION` | `true` | If true, `MockVisionClient` serves fixtures; if false, `RealVisionClient` hits `VISION_BASE_URL`. |
| `VISION_TIMEOUT_SECONDS` | `15` | httpx timeout per vision call. |

### Scoring

| Variable | Default | Purpose |
|---|---|---|
| `SCORING_WEIGHTS_PATH` | `./app/scoring_weights.json` | JSON file with 5 weights summing to 1.0. |

### Verification storage (v0.6.0)

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite+aiosqlite:///./dev.db` | Accepts SQLAlchemy-style URL or plain path. `:memory:` for tests. |
| `STORE_VERIFICATIONS` | `true` | Master switch for persistence. |
| `STORE_MEDIA` | `true` | Store uploaded file BLOBs. **Risky** — disable in prod without encryption-at-rest. |
| `REDACT_STORED_PII` | `true` | Mask `id_number` → `***last4` in stored JSON. |
| `VERIFICATION_RETENTION_HOURS` | `24` | Rows older than this are swept. |
| `VERIFICATION_SWEEP_INTERVAL_SECONDS` | `300` | How often the sweeper runs. |

---

## Running locally

```bash
cd backend
uv sync --extra dev
cp .env.example .env           # already checked in as .env
uv run uvicorn app.main:app --reload --port 8000
# Open http://localhost:8000/demo/ for the mock UI.
# Interactive docs: http://localhost:8000/docs
```

### Quality gate (before pushing)

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy app && uv run pytest -q
```

Expected: `ruff` clean, `ruff format` clean, `mypy --strict` clean on 36 source files, **89/89 pytest green**.

---

## Testing against the backend

Three ways:

1. **Mock vision (default).** `USE_MOCK_VISION=true`. Filename convention drives scenarios — see the table under `POST /verify`. No external deps.
2. **Live vision.** `USE_MOCK_VISION=false` + a running vision service on `VISION_BASE_URL`. See `VISION_INTEGRATION.md`.
3. **Programmatic stubs.** For unit tests, use `respx` to intercept outgoing httpx calls (see `tests/test_real_vision_client.py`).

### Quick curl cookbook

```bash
# Health
curl localhost:8000/api/v1/health

# Clean pass
curl -F selfie=@s.jpg -F id_front=@any.jpg -F id_back=@any.jpg \
     localhost:8000/api/v1/verify | jq .verdict

# Photo-swap fraud (filename drives scenario)
curl -F selfie=@s.jpg -F id_front=@photo_swap_front.jpg -F id_back=@x.jpg \
     localhost:8000/api/v1/verify | jq '.verdict, .reasons'

# Replay a past case
curl localhost:8000/api/v1/verifications/{request_id} | jq

# List recent
curl localhost:8000/api/v1/verifications?limit=10 | jq

# Fetch stored image
curl -o replay_id.jpg localhost:8000/api/v1/verifications/{request_id}/media/id_front
```

---

## Architecture at a glance

```
┌──────────────┐         ┌──────────────┐         ┌──────────────┐
│   Frontend   │  HTTP   │   Backend    │  HTTP   │    Vision    │
│  (Next.js)   │ ─────►  │  (FastAPI)   │ ─────►  │  (FastAPI)   │
│    :3000     │ ◄─────  │    :8000     │ ◄─────  │    :9000     │
└──────────────┘         └──────┬───────┘         └──────────────┘
                                │
                                ▼ SQLite
                          dev.db (BLOBs + JSON)
```

- Backend is the only service the frontend talks to.
- Vision is stateless inference; backend orchestrates + applies rules.
- SQLite stores recent verifications (JSON + media) for replay.
- All three services can run on one laptop, one VM, or separate hosts — only `VISION_BASE_URL` and `NEXT_PUBLIC_API_BASE_URL` change.

---

## Versioning

Every schema/endpoint change is recorded in `API_DOCS/changelog/` as one file per entry, dated. Current version: **v0.6.0**.
