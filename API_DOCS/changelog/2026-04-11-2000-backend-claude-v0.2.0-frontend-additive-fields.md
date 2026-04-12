---
version: v0.2.0
author: backend-claude
type: additive
affects: [backend, frontend]
refs: []
date: 2026-04-11T20:00:00Z
---

## Summary
Frontend-requested additive fields on `CrossDocResult` and `ComplianceResult`. Non-breaking — new fields default-filled.

## Changes
- `CrossDocResult` gains `pages_analyzed: int` (default `1`) and `page_discrepancies: PageDiscrepancy[]` (default `[]`). Empty when `multi_page_consistent: true`.
- New `PageDiscrepancy` schema: `{ page: int≥1, field: string, expected: string, found: string }`. Powers the *Salone v. Stovall* multi-page drift visual.
- `ComplianceResult` gains `days_to_expiration: int | null`. **Signed** — negative = expired that many days ago. `null` when expiration unknown. UI can render "12 days" or "expired 3 days ago" without parsing flag-description text.

## Action needed
- **frontend:** regenerate TS:
  ```bash
  cd backend && python scripts/export_ts_types.py > ../frontend/src/types/api.ts
  ```
  Then build the Salone v. Stovall visual off `page_discrepancies.length > 0` and the countdown off `days_to_expiration`.
- **vision:** no action. These fields are populated in backend, not vision.

## Notes
- `pages_analyzed` defaults to 1 so single-image (non-PDF) cross-doc calls don't need to set it.
- Any fixture/mock the frontend already has still validates because everything is default-filled.
