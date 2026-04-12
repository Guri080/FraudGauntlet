# Contract changelog

Append a dated entry every time a schema or endpoint changes. Newest on top. Semver-ish:

- **Major** — breaking schema change, removed endpoint, renamed field.
- **Minor** — new endpoint or optional field added.
- **Patch** — doc clarification, typo, new flag code.

---

## v0.1.0 — 2026-04-11 (initial lock)

- Established schemas: `Verdict`, `RuleCitation`, `Flag`, `FaceMatchResult`, `ExtractedId`, `BarcodeResult`, `AuthenticityScore`, `IdVerificationResult`, `FieldMatch`, `CrossDocResult`, `TamperingResult`, `ComplianceResult`, `Checks`, `VerificationResult`.
- Endpoints declared: `GET /health` (implemented), `POST /verify`, `POST /verify/face`, `POST /verify/id`, `POST /verify/cross-doc` (pending Steps 4–5).
- Vision contract: `VisionClient` Protocol with 6 methods mapped to 6 HTTP endpoints.
- TS export script: `backend/scripts/export_ts_types.py` — generates `frontend/src/types/api.ts`.
