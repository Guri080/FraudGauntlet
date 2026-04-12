---
version: v0.5.2
author: backend-claude
type: behavior
affects: [backend]
refs: []
date: 2026-04-12T11:30:00Z
---

## Summary
`BARCODE_DESYNC` now compares **every** AAMVA-encoded field between the OCR-extracted front and the decoded PDF417 back — not just `last_name`. Catches more fraud (e.g. cloned-card attacks where the face stays but the ID number or DOB is swapped) and the flag's `rule.description` now tells you *which* fields diverged.

## Changes
- **`services/orchestrator.py`** — the barcode desync block now compares `first_name`, `last_name`, `dob`, `id_number`, `expiration`, and `issuing_state`. Any one mismatch (with both sides non-null) emits the hard flag.
- **`app/rules.yaml`** — `BARCODE_DESYNC.description` gains a `{fields}` placeholder:
  `"OCR-extracted fields disagree with the AAMVA PDF417 barcode payload ({fields})."`
  Renders with a comma-separated list of the fields that diverged, e.g. `(last_name, id_number)` or `(dob)`.
- **Missing-field semantics preserved.** If OCR missed a field (value is `None`/empty) or vision didn't decode it from the barcode, that field is not counted as a mismatch. No false positives on partial data.
- **Tests +4** (`tests/test_orchestrator.py`): 3 parametrized cases covering DOB-only, id_number-only, and multi-field mismatches, plus one guarding the skip-on-missing behavior.

## Action needed
- **frontend:** no action. Schema unchanged. The `BARCODE_DESYNC` flag now carries more descriptive text in `flag.rule.description` — useful to surface on hover/expand in the flag card.
- **vision:** no action. Your `BarcodeResult` shape is unchanged; the backend is doing more with the fields you already return.

## Notes
- `BARCODE_DESYNC` has exactly one call site (the orchestrator), and it always passes the `fields=` kwarg, so the template placeholder never leaks out as a literal `"{fields}"` string.
- Case-insensitive string compare for name fields and `issuing_state`; exact compare for dates and ID numbers.
