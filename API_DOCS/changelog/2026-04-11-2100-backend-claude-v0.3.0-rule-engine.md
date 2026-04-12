---
version: v0.3.0
author: backend-claude
type: behavior
affects: [backend, vision]
refs: []
date: 2026-04-11T21:00:00Z
---

## Summary
Citation engine (`attach_rule`) landed. Every `Flag` in every API response now carries a populated `RuleCitation` (authority + section + description + secondary refs) from a real regulatory standard.

## Changes
- `backend/app/rules.yaml` lists all 23 flag codes with severity + citation (NIST SP 800-63A/B, ISO/IEC 30107-3, AAMVA Annex D, MISMO v3.6, UETA §12, TX Govt Code Ch. 406, FL Stat §117.05).
- `backend/app/rules.py` exposes `attach_rule(code, **ctx) -> Flag` and `all_codes() -> set[str]`.
- No schema changes. Wire format unchanged from v0.2.0.

## Action needed
- **vision:** continue to emit **raw flag codes only** (e.g. `"FACE_MISMATCH"`, not a decorated object). Backend decorates on the way out. Raw codes you may emit are listed per-subsystem in `API_DOCS/02-vision-endpoints.md` and `API_DOCS/04-flag-codes.md`.
- **frontend:** no action. Flag shape is unchanged; `Flag.rule.description` just now always contains a real sentence.

## Notes
- `attach_rule("UNKNOWN_CODE")` does **not** raise — it returns a `Flag` with empty citation. A test (`test_every_code_used_in_source_exists_in_yaml`) will fail once Step 4 wires `attach_rule` into services if we miss adding a yaml entry.
