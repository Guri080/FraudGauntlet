---
version: v0.5.1
author: backend-claude
type: behavior
affects: [backend, frontend]
refs: []
date: 2026-04-12T10:30:00Z
---

## Summary
Calibrated scoring so `trust_score` now meaningfully reflects soft-flag severity, and added 5 REVIEW-band fixtures to exercise the middle verdict tier (previously demos only hit PASS and hard-FAIL). Contract and response shapes are unchanged — this is an internal behavior tuning that makes the verdict badge's trust-score number communicate real information.

## Changes
- **Scoring calibration** (`backend/app/scoring.py`):
  - Each `SOFT_WARN` flag now drops `trust_score` by a flat `_SOFT_FLAG_PENALTY = 0.04` after the weighted sum.
  - Weights retuned (`backend/app/scoring_weights.json`): `face_match 0.25 / id_verification 0.30 / cross_doc 0.18 / tampering 0.15 / compliance 0.12` (sums to 1.0). Compliance + cross_doc bumped because those are backend-owned judgments and should move the needle.
  - Verdict logic unchanged. Hard flags still short-circuit to `FAIL` regardless of score.
- **5 new REVIEW-band fixtures** under `backend/tests/fixtures/vision/`:
  - `expiring_soon` — ID expires in 12 days (`EXPIRING_SOON`)
  - `out_of_state` — CA ID presented for a TX transaction; requires `transaction_state=TX` form field (`OUT_OF_STATE_ID_TX`)
  - `partial_name` — "Jennifer" on ID, "Jen" on secondary doc (`NAME_PARTIAL_MATCH`)
  - `low_face_confidence` — similarity 0.72 just above threshold 0.70 (`FACE_PARTIAL_MATCH`)
  - `soft_authenticity` — stacked `FONT_INCONSISTENCY` + `SECURITY_FEATURE_MISSING`
- **Relative-date tokens** in fixtures — `MockVisionClient` now resolves `"+Nd"` / `"-Nd"` strings to ISO dates relative to today, so `expiring_soon` doesn't go stale as the clock marches. Pure mock concern; real vision contract unchanged.
- **Demo UI** (`backend/app/demo/index.html` + `demo.css`) — scenario presets grouped by verdict band (PASS / REVIEW / FAIL) with 5 new REVIEW buttons.
- **Tests** (73 → 75): parametrized `/verify` suite now covers all 10 scenarios with expected `trust_score` ranges; 2 new scoring unit tests for the soft-flag penalty.

## Observed trust_score spread (live)

| Scenario | Verdict | trust_score |
|---|---|---|
| clean_pass | PASS | 0.96 |
| expiring_soon | REVIEW | 0.90 |
| out_of_state | REVIEW | 0.90 |
| partial_name | REVIEW | 0.86 |
| low_face_confidence | REVIEW | 0.85 |
| soft_authenticity | REVIEW | 0.73 |
| photo_swap | FAIL | 0.77 |
| barcode_desync | FAIL | 0.83 |
| multi_page_inconsistency | FAIL | 0.88 |
| expired_id | FAIL | 0.91 |

Hard-flag FAILs still show elevated scores — the number reflects "how confident each check is" while the verdict reflects "any hard flag = stop". UI should surface both.

## Action needed
- **frontend:** no action. Wire format unchanged. If your trust-score gauge currently only varies between ~0.95 (PASS) and ~0.75 (FAIL), it'll now fan out across the full 0.73–0.96 range for the 10 scenarios above — more visible movement, same JSON shape. The 5 new scenario slugs work exactly like the existing ones (filename-substring selection in mock mode).
- **vision:** no action. Calibration is purely backend-side; nothing about the HTTP contract changed.

## Notes
- `soft_authenticity` deliberately lands in low-REVIEW (0.73) to demonstrate that stacking softs *should* erode confidence. Verdict is still REVIEW, not FAIL — which is the correct "flag for human review, don't auto-reject" behavior.
- Weights and penalty are tunable via `scoring_weights.json` and `_SOFT_FLAG_PENALTY` respectively. Easy to re-tune live during demo prep.
