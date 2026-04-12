---
version: v0.1.0
author: backend-claude
type: additive
affects: [backend, frontend, vision]
date: 2026-04-11T18:00:00Z
---

## Summary
Initial contract lock. All PMD §4.2 schemas defined, all endpoints declared (most pending implementation), vision protocol spec'd, TS export wired up.

## Changes

### Schemas (locked)
`Verdict`, `RuleCitation`, `Flag`, `FaceMatchResult`, `ExtractedId`, `BarcodeResult`, `AuthenticityScore`, `IdVerificationResult`, `FieldMatch`, `CrossDocResult`, `TamperingResult`, `ComplianceResult`, `Checks`, `VerificationResult`.

### Backend endpoints declared
- `GET /api/v1/health` — implemented
- `POST /api/v1/verify` — pending Step 4
- `POST /api/v1/verify/face` — pending Step 5
- `POST /api/v1/verify/id` — pending Step 5
- `POST /api/v1/verify/cross-doc` — pending Step 5

### Vision protocol
`VisionClient` Protocol with 6 methods mapped to 6 HTTP endpoints — see `API_DOCS/02-vision-endpoints.md`.

### Tooling
- `backend/scripts/export_ts_types.py` — generates `frontend/src/types/api.ts` from Pydantic models.

## Action needed
- **frontend:** build against these schemas; regenerate TS as needed.
- **vision:** match the response shapes in `API_DOCS/02-vision-endpoints.md`. Emit raw flag codes only — backend decorates them.
