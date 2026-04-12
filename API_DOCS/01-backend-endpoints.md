# Backend endpoints — what the frontend calls

All routes under `http://localhost:8000/api/v1`. All responses `application/json`. All errors `application/problem+json` (RFC 7807). Every response carries `X-Request-ID`.

---

## `GET /health`

**Purpose.** Liveness probe. Frontend uses it to detect "backend is reachable." (Also probes vision reachability once Step 4 lands.)

**Input.** None.

**Response** — `200 OK`:
```json
{ "status": "ok", "version": "0.1.0", "env": "dev" }
```

**Status** · ✅ implemented.

---

## `POST /verify` — master verification

**Purpose.** Run the full pipeline: face match + ID authenticity + barcode sync + tampering + optional cross-doc + compliance → composite verdict. This is the one the frontend shows on the result page.

**Input** — `multipart/form-data`:

| Field | Type | Required | Notes |
|---|---|---|---|
| `selfie` | image/jpeg\|png | ✅ | webcam capture of the user's face |
| `id_front` | image/jpeg\|png | ✅ | front of the government ID |
| `id_back` | image/jpeg\|png | ✅ | back of the ID (barcode side) |
| `secondary_doc` | image or pdf | ❌ | loan doc, Form 1003, deed, etc. Triggers cross-doc step if present. |

Max upload: 8 MB per file (env `MAX_UPLOAD_MB`).

**Compliance context** — optional form fields (all `null` by default):

| Field | Type | Triggers |
|---|---|---|
| `transaction_state` | `string (2-letter)` | `OUT_OF_STATE_ID_TX` / `OUT_OF_STATE_ID_FL` when issuing state differs |
| `notary_commission_state` | `string (2-letter)` | reserved for future notary-state checks |
| `notary_commission_expires` | `date` | `EXPIRED_NOTARY_COMMISSION` if in the past |

**Response** — `200 OK` — [`VerificationResult`](./03-schemas.md#verificationresult).

**Errors.**
- `422` `ValidationFailed` — missing required file, wrong content-type, file > 8 MB.
- `503` `VisionUnavailable` — vision service unreachable and `USE_MOCK_VISION=false`.

**Status** · ✅ implemented (v0.4.0).

---

## `POST /verify/face` — selfie vs. ID photo only

**Purpose.** Frontend pre-flight. Show the user whether their selfie matches the ID photo *before* they commit to the full pipeline. Cheap, fast, ~1s.

**Input** — `multipart/form-data`:

| Field | Type | Required |
|---|---|---|
| `selfie` | image | ✅ |
| `id_front` | image | ✅ |

**Response** — `200 OK` — [`FaceMatchResult`](./03-schemas.md#facematchresult).

**Errors.** `422`, `503` as above.

**Status** · ⏳ Step 5.

---

## `POST /verify/id` — ID-only verification

**Purpose.** L1 + L2 only. Extracts fields, checks authenticity, syncs front/back barcode. Useful when the frontend wants to preview extracted fields for the user to confirm before hitting `/verify`.

**Input** — `multipart/form-data`:

| Field | Type | Required |
|---|---|---|
| `id_front` | image | ✅ |
| `id_back` | image | ✅ |

**Response** — `200 OK` — [`IdVerificationResult`](./03-schemas.md#idverificationresult).

**Status** · ⏳ Step 5.

---

## `POST /verify/cross-doc` — ID vs. secondary doc

**Purpose.** L3 only. Given an already-extracted ID and a secondary document, emit per-field match/mismatch with rule citations. Multi-page PDFs checked for internal consistency (the *Salone v. Stovall* case).

**Input** — `multipart/form-data`:

| Field | Type | Required | Notes |
|---|---|---|---|
| `extracted_id` | JSON (stringified) | ✅ | A valid [`ExtractedId`](./03-schemas.md#extractedid). |
| `secondary_doc` | image or pdf | ✅ | |

**Response** — `200 OK` — [`CrossDocResult`](./03-schemas.md#crossdocresult).

**Status** · ⏳ Step 5.
