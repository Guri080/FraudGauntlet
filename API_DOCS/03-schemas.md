# Schemas — the locked contract

These are the Pydantic v2 models in `backend/app/schemas/`. Frontend imports TypeScript versions of these from `frontend/src/types/api.ts` (auto-generated — see `backend/scripts/export_ts_types.py`).

Changing any schema is a breaking change. Bump [05-changelog.md](./05-changelog.md) and notify both teammates.

## Wire format conventions

- `date` → ISO 8601 `"YYYY-MM-DD"` string.
- `datetime` → ISO 8601 string, UTC, e.g. `"2026-04-11T18:32:00Z"`.
- `UUID` → canonical hex string.
- `confidence` / `*_score` → float in `[0, 1]`. Never a percent, never a string.
- All optional fields default to `null` on the wire.

---

## Verdict

Enum used in `VerificationResult.verdict`.

| Value | Meaning |
|---|---|
| `PASS` | `trust_score ≥ 0.80` and no hard flags |
| `REVIEW` | `0.50 ≤ trust_score < 0.80`, or any soft flag |
| `FAIL` | `trust_score < 0.50`, or any hard flag |

```ts
type Verdict = "PASS" | "REVIEW" | "FAIL";
```

---

## RuleCitation

The regulatory reference attached to every flag. Populated from `rules.yaml` by `attach_rule()`.

| Field | Type | Required | Notes |
|---|---|---|---|
| `authority` | `string \| null` | — | e.g. `"NIST SP 800-63-3"` |
| `section` | `string \| null` | — | e.g. `"§5.2.1"` |
| `description` | `string` | ✅ | human-readable message, may include template vars like `{days}` |
| `refs` | `string[]` | — | secondary refs (MISMO, state code, etc.) |

---

## Flag

A single fraud / compliance signal.

| Field | Type | Required |
|---|---|---|
| `code` | `string` | ✅ — see [04-flag-codes.md](./04-flag-codes.md) |
| `severity` | `"HARD_FAIL" \| "SOFT_WARN"` | ✅ |
| `rule` | `RuleCitation` | ✅ |

Vision emits raw codes; backend wraps them via `attach_rule()`.

---

## FaceMatchResult

**Produced by.** Vision `POST /face-match` · **Consumed by.** Backend orchestrator, `Checks.face_match`, and `POST /verify/face` response.

| Field | Type | Required | Notes |
|---|---|---|---|
| `passed` | `boolean` | ✅ | similarity ≥ threshold |
| `confidence` | `number [0,1]` | ✅ | scoring confidence |
| `similarity` | `number [0,1]` | ✅ | raw embedding similarity |
| `threshold` | `number [0,1]` | ✅ | threshold used (tunable) |
| `flags` | `Flag[]` | — | e.g. `FACE_MISMATCH` |

---

## ExtractedId

**Produced by.** Vision `POST /ocr/id`.

All fields optional — OCR may miss any field on a bad scan.

| Field | Type | Notes |
|---|---|---|
| `first_name` | `string \| null` | |
| `last_name` | `string \| null` | |
| `middle_name` | `string \| null` | |
| `dob` | `date \| null` | ISO date |
| `id_number` | `string \| null` | **redacted in logs** |
| `expiration` | `date \| null` | |
| `issue_date` | `date \| null` | |
| `address` | `string \| null` | single normalized string |
| `license_class` | `string \| null` | |
| `issuing_state` | `string \| null` | 2-letter code |

---

## BarcodeResult

**Produced by.** Vision `POST /barcode/decode`.

| Field | Type | Notes |
|---|---|---|
| `decoded` | `boolean` | false → decoding failed; other fields undefined |
| `first_name` / `last_name` | `string \| null` | |
| `dob` / `expiration` | `date \| null` | |
| `id_number` | `string \| null` | **redacted in logs** |
| `issuing_state` | `string \| null` | |
| `flags` | `Flag[]` | e.g. `BARCODE_UNDECODABLE` |

Backend cross-checks these against `ExtractedId`; mismatches emit `BARCODE_DESYNC`.

---

## AuthenticityScore

**Produced by.** Vision `POST /authenticity`.

| Field | Type | Notes |
|---|---|---|
| `overall_score` | `number [0,1]` | higher = more likely genuine |
| `flags` | `Flag[]` | e.g. `FONT_INCONSISTENCY` |

---

## IdVerificationResult

**Composite.** Returned by backend `POST /verify/id`.

| Field | Type |
|---|---|
| `passed` | `boolean` |
| `confidence` | `number [0,1]` |
| `extracted` | `ExtractedId` |
| `barcode` | `BarcodeResult` |
| `authenticity` | `AuthenticityScore` |
| `flags` | `Flag[]` |

---

## FieldMatch

One per compared field (first_name, dob, address, etc.).

| Field | Type | Notes |
|---|---|---|
| `field` | `string` | canonical field name |
| `id_value` | `string \| null` | |
| `doc_value` | `string \| null` | |
| `match` | `boolean` | |
| `confidence` | `number [0,1]` | e.g. rapidfuzz ratio / 100 |
| `flag` | `Flag \| null` | decorated object, **not a bare string** |

---

## PageDiscrepancy

A single field that disagrees between pages of a multi-page document. Powers the *Salone v. Stovall* visual.

| Field | Type | Notes |
|---|---|---|
| `page` | `number` (≥1) | 1-indexed page where the drift was detected |
| `field` | `string` | canonical field name (e.g. `"last_name"`, `"address"`) |
| `expected` | `string` | value from the canonical / first page |
| `found` | `string` | value found on this page |

---

## CrossDocResult

**Composite.** Returned by backend `POST /verify/cross-doc`.

| Field | Type | Notes |
|---|---|---|
| `passed` | `boolean` | |
| `confidence` | `number [0,1]` | |
| `fields` | `FieldMatch[]` | |
| `multi_page_consistent` | `boolean` | false when any `page_discrepancies[]` entry exists |
| `pages_analyzed` | `number` (≥1) | default `1` for single-image docs |
| `page_discrepancies` | `PageDiscrepancy[]` | empty when `multi_page_consistent: true` |
| `flags` | `Flag[]` | |

---

## TamperingResult

**Produced by.** Vision `POST /tampering`.

| Field | Type | Notes |
|---|---|---|
| `passed` | `boolean` | |
| `confidence` | `number [0,1]` | |
| `ela_score` | `number [0,1]` | Error Level Analysis |
| `edge_seam_score` | `number [0,1]` | |
| `photo_region_bbox` | `[x, y, w, h] \| null` | ints, suspect photo region |
| `flags` | `Flag[]` | e.g. `PHOTO_SWAP_SUSPECTED` |

---

## ComplianceContext

**Request-side input.** Sent as form fields on `POST /verify`; all optional. Absent fields just mean the corresponding rule doesn't fire.

| Field | Type | Notes |
|---|---|---|
| `transaction_state` | `string \| null` | Two-letter state code (e.g. `"TX"`) |
| `notary_commission_state` | `string \| null` | Two-letter state code |
| `notary_commission_expires` | `date \| null` | ISO date; if past today, emits `EXPIRED_NOTARY_COMMISSION` |

---

## ComplianceResult

**Composite.** Computed **in backend** — no vision call. Pure-Python rules over `ExtractedId` + request context (transaction state, notary commission).

| Field | Type | Notes |
|---|---|---|
| `passed` | `boolean` | |
| `confidence` | `number [0,1]` | |
| `expiration_ok` | `boolean` | |
| `state_ok` | `boolean` | |
| `id_type_ok` | `boolean` | |
| `notary_commission_ok` | `boolean` | |
| `days_to_expiration` | `number \| null` | signed — **negative = already expired that many days ago**; `null` when expiration is unknown |
| `flags` | `Flag[]` | |

---

## Checks

Aggregated per-check breakdown. Feeds `scoring.py`.

| Field | Type |
|---|---|
| `face_match` | `FaceMatchResult` |
| `id_verification` | `IdVerificationResult` |
| `cross_doc` | `CrossDocResult \| null` (only if `secondary_doc` was provided) |
| `tampering` | `TamperingResult` |
| `compliance` | `ComplianceResult` |

---

## RetakeHint

A structured ask — "please have the user retake this specific upload." Emitted when a pipeline signal indicates the *input image* is unusable (vs. the *person* being rejected). See `VerificationResult.retake_required`.

| Field | Type | Notes |
|---|---|---|
| `field` | `"selfie" \| "id_front" \| "id_back" \| "secondary_doc"` | Matches the `POST /verify` form-field names so frontend can map back to its `<input>` |
| `code` | `string` | Flag code that triggered the hint (e.g. `"BARCODE_UNDECODABLE"`) |
| `message` | `string` | User-facing explanation of what went wrong |
| `hint` | `string` | Actionable advice for a better photo |

Currently emitted for:

| Trigger | `field` | Typical cause |
|---|---|---|
| `BARCODE_UNDECODABLE` in any check | `id_back` | PDF417 on ID back too blurry / low-contrast / too small in frame |

Added in v0.7.0. Frontend should treat `retake_required.length > 0` as "the verification is incomplete — prompt for new photos before showing a final verdict."

---

## VerificationResult

**The master response** for `POST /verify`.

| Field | Type | Notes |
|---|---|---|
| `request_id` | `string` (UUID) | echoed in `X-Request-ID` header |
| `timestamp` | `string` (ISO datetime, UTC) | |
| `verdict` | `Verdict` | final decision |
| `trust_score` | `number [0,1]` | weighted composite |
| `reasons` | `string[]` | flag codes that drove the verdict |
| `checks` | `Checks` | per-check detail |
| `retake_required` | `RetakeHint[]` | **added v0.7.0.** Non-empty when at least one input photo was unusable. |

Example response (abbreviated):
```json
{
  "request_id": "3f2a…",
  "timestamp": "2026-04-11T22:00:00Z",
  "verdict": "FAIL",
  "trust_score": 0.32,
  "reasons": ["EXPIRED", "PHOTO_SWAP_SUSPECTED"],
  "checks": { /* FaceMatchResult, IdVerificationResult, … */ },
  "retake_required": []
}
```

Example when the barcode couldn't be decoded:
```json
{
  "request_id": "…",
  "verdict": "REVIEW",
  "trust_score": 0.85,
  "reasons": ["BARCODE_UNDECODABLE"],
  "checks": { /* face_match passed, id_verification still populated, etc. */ },
  "retake_required": [
    {
      "field": "id_back",
      "code": "BARCODE_UNDECODABLE",
      "message": "The barcode on the back of the ID couldn't be read.",
      "hint": "Retake the back-of-ID photo: card flat, even lighting, filling most of the frame, no glare across the barcode."
    }
  ]
}
```
