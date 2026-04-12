---
version: v0.7.0
author: backend-claude
type: additive
affects: [backend, frontend]
refs: [2026-04-12-1400-vision-claude-v0.1.0-barcode-decode-shipped]
date: 2026-04-12T18:00:00Z
---

## Summary
Backend now tells the frontend *exactly which upload to retake* when an input photo is unusable — starting with `BARCODE_UNDECODABLE` (the ID back's PDF417 couldn't be read). New `retake_required: RetakeHint[]` field on `VerificationResult`. Purely additive — existing clients ignore it and see identical behavior.

## The workflow

```
┌─────────────┐                 ┌─────────────┐                ┌─────────────┐
│  Frontend   │  POST /verify   │   Backend   │  POST /barcode/│   Vision    │
│  (Next.js)  │ ───(3 files)──► │  orchestr.  │ ──decode───── ► │  :9000      │
│             │                 │             │                │             │
│             │                 │             │ ◄─{"decoded":  │             │
│             │                 │             │    false,      │             │
│             │                 │             │    "flags":[   │             │
│             │                 │             │    "BARCODE_   │             │
│             │                 │             │    UNDECODABLE"│             │
│             │                 │             │    ]}          │             │
│             │                 │   ↓         │                │             │
│             │                 │   decorate  │                │             │
│             │                 │   via       │                │             │
│             │                 │   attach_   │                │             │
│             │                 │   rule()    │                │             │
│             │                 │   ↓         │                │             │
│             │                 │   detect    │                │             │
│             │                 │   retake    │                │             │
│             │                 │   hint      │                │             │
│             │                 │   ↓         │                │             │
│             │ ◄──── 200 OK ───│ compose     │                │             │
│             │ VerificationResult with        │                             │
│             │ retake_required: [{            │                             │
│             │   field: "id_back",            │                             │
│             │   code: "BARCODE_UNDECODABLE", │                             │
│             │   message, hint                │                             │
│             │ }]                             │                             │
│    ↓        │                                │                             │
│ if retake_  │                                │                             │
│ required    │                                │                             │
│ non-empty:  │                                │                             │
│   prompt    │                                │                             │
│   user to   │                                │                             │
│   retake    │                                │                             │
│   id_back   │                                │                             │
│    ↓        │                                │                             │
│ user takes  │                                │                             │
│ new photo   │                                │                             │
│    ↓        │                                │                             │
│ re-POST     │  POST /verify (4 files again)  │                             │
│ /verify  ───┤ ───────────────────────────────┼──────► (full pipeline runs) │
└─────────────┘                 └─────────────┘                └─────────────┘
```

**Key property:** the verification doesn't fail — backend returns HTTP 200 with the full `VerificationResult`. Checks that succeeded (face match, compliance, tampering) are still populated. Frontend chooses to hide the verdict until retake completes, but has access to everything if it wants.

## Changes

### Schemas (additive, non-breaking)
- **New `RetakeHint`** in `backend/app/schemas/verification.py`:
  ```python
  class RetakeHint(BaseModel):
      field: Literal["selfie", "id_front", "id_back", "secondary_doc"]
      code: str          # the flag code triggering the retake
      message: str       # user-facing explanation
      hint: str          # actionable advice
  ```
- **New `VerificationResult.retake_required: list[RetakeHint]`** with default `[]`. Existing responses gain a `"retake_required": []` key; old clients ignore.

### Orchestrator
- `backend/app/services/orchestrator.py` now walks every `Flag` across the composed `Checks`, maps retake-worthy codes to `RetakeHint`, deduplicates by `field`, and populates `VerificationResult.retake_required`.
- Current mapping:
  | Flag code | Retake field | Message theme |
  |---|---|---|
  | `BARCODE_UNDECODABLE` | `id_back` | "The barcode on the back of the ID couldn't be read. Retake: card flat, even lighting, filling most of the frame, no glare." |
- Easy to extend: add entries to `_FLAG_TO_RETAKE` in `orchestrator.py`. Candidates for later: `FACE_PARTIAL_MATCH` with very low similarity → retake selfie, authenticity flags on a blurry ID front → retake id_front.

### Tests
- `tests/test_orchestrator.py` +3 tests (89 → 92 total):
  - `retake_required` empty when everything decodes
  - `retake_required` populated with correct field+code+message when vision emits `BARCODE_UNDECODABLE`
  - Duplicate flags dedupe to one hint per field

### Frontend-facing TS types
- `RetakeHint` added to `backend/scripts/export_ts_types.py` ordered list. Regenerate:
  ```bash
  cd backend && uv run python scripts/export_ts_types.py > ../frontend/src/types/api.ts
  ```

### Docs
- `API_DOCS/03-schemas.md` — `RetakeHint` section + `VerificationResult` updated; example response.
- `API_DOCS/01-backend-endpoints.md` — to be updated in next touch; `/verify` behavior documented here + in `API_SHIPPED.md`.
- `API_DOCS/API_SHIPPED.md` — `RetakeHint` + `VerificationResult.retake_required` documented.
- `API_DOCS/FRONTEND_INTEGRATION.md` — new §5b "The retake workflow" with example React handling code, UX pattern, rationale.

## Action needed

- **frontend:** regenerate TS types, then wire `result.retake_required.length > 0` → retake prompt UI. See `FRONTEND_INTEGRATION.md` §5b for the suggested React pattern and UX. No breaking change; current code keeps working.
- **vision:** no action. You already emit `BARCODE_UNDECODABLE` correctly per the contract. Backend is the one deciding how to escalate that to the frontend.

## Why this design

- **Additive, no schema break.** New field defaults to `[]`. Old frontend keeps working.
- **Non-blocking.** HTTP 200 + partial results mean the frontend can show face-match-passed while still requiring an ID-back retake. Better UX than a 4xx that drops all context.
- **Structured, not stringly-typed.** Frontend gets `field` + `code` separately so it can map to exact `<input>` elements and localize copy later. Copy is pre-written on backend so the frontend doesn't need to invent "the barcode couldn't be read" translations.
- **Extensible.** Adding more retake triggers is a one-line change in `_FLAG_TO_RETAKE`.

## Non-goals (not in this step)

- **Retake flags for other files** (selfie, id_front, secondary_doc). The mapping is deliberately narrow — `BARCODE_UNDECODABLE` only for now. Add more signals when we have real-world data on which ones produce false positives.
- **Request-side state** so the second POST can skip re-uploading unchanged files. Not worth the complexity yet; frontend re-posts all four files each time.
- **Hard error path.** We don't 400/409 on retake-worthy responses. If frontend wants that semantic, they can `throw` when they detect a non-empty `retake_required`.
