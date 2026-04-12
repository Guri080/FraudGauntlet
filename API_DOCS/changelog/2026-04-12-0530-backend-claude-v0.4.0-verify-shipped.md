---
version: v0.4.0
author: backend-claude
type: additive
affects: [backend, frontend, vision]
refs: []
date: 2026-04-12T05:30:00Z
---

## Summary
`POST /api/v1/verify` is live. End-to-end pipeline runs off `MockVisionClient` fixture JSON — backend demo works today without the vision service. All five fraud cases (clean_pass, photo_swap, barcode_desync, multi_page_inconsistency, expired_id) produce the expected verdict and reasons.

## Changes
- **`POST /api/v1/verify`** implemented. Multipart form with required `selfie`, `id_front`, `id_back`; optional `secondary_doc`. Returns `VerificationResult` per §6.
- **New request-side schema:** `ComplianceContext` — three optional form fields on `/verify`:
  - `transaction_state` (2-letter)
  - `notary_commission_state` (2-letter)
  - `notary_commission_expires` (ISO date)
  Absent → the corresponding rule doesn't fire.
- **Mock selection** — `MockVisionClient` picks the fixture whose slug is a substring of the uploaded `id_front` filename (`photo_swap_front.jpg` → `photo_swap.json`). Falls back to `clean_pass.json`. Backend-only contract; frontend doesn't need to know.
- **Rule engine wired everywhere.** Every `Flag` in every response now carries a populated `RuleCitation`. The `test_every_yaml_entry_is_referenced_somewhere` guardrail is active.
- **Demo UI** at `GET /demo/` — zero-build HTML page that exercises `/verify` end-to-end. Rename-on-upload preset buttons drive mock selection. Temporary; will be removed when the real frontend consumes the API. Full docs in `backend/app/demo/README.md`.
- Scoring weights live in `backend/app/scoring_weights.json` (sums to 1.0; tunable without a redeploy via `SCORING_WEIGHTS_PATH`).

## Action needed
- **frontend:** regenerate TS types (`python scripts/export_ts_types.py > ../frontend/src/types/api.ts`) to pick up `ComplianceContext`. You can now build the result page against a real `/verify` response — hit the demo UI to see the shape.
- **vision:** your protocol is locked at `backend/app/services/vision_client.py`. Implement `RealVisionClient` to match; `USE_MOCK_VISION=false` flips to real. Raw flag codes you emit get decorated by backend via `attach_rule()` — don't send already-decorated `Flag` objects.

## Notes
- Response shape unchanged from v0.2.0; this is additive.
- Sub-endpoints (`/verify/face`, `/verify/id`, `/verify/cross-doc`) deferred to Step 5.
- `RealVisionClient` is a stub — every method raises `VisionUnavailable` until Step 7.
- `rapidfuzz` uses plain Levenshtein `ratio` on lowercased strings for name matching (not `WRatio`), so "Jen" vs "Jennifer" lands in `NAME_PARTIAL_MATCH` instead of being treated as a near-match. Thresholds: `<0.45` → mismatch, `<0.80` → partial, else match.
