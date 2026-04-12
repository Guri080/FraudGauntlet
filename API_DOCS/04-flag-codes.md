# Flag codes

Every `Flag.code` the backend can emit. Populated from `backend/app/rules.yaml`; this doc mirrors it.

- **Severity** — `HARD_FAIL` short-circuits `verdict = FAIL` regardless of score. `SOFT_WARN` contributes to `REVIEW` threshold.
- **Emitter** — which service originates the raw code.
  - *vision* — vision emits the raw code; backend decorates with `attach_rule()`.
  - *backend* — backend derives the code from rules + `ExtractedId` / context.

## Compliance (L4)

| Code | Severity | Emitter | Triggered by |
|---|---|---|---|
| `EXPIRED` | HARD_FAIL | backend | `expiration < today` |
| `EXPIRING_SOON` | SOFT_WARN | backend | `0 ≤ days_left < 30` |
| `OUT_OF_STATE_ID_TX` | SOFT_WARN | backend | TX transaction + non-TX `issuing_state` |
| `OUT_OF_STATE_ID_FL` | SOFT_WARN | backend | FL transaction + non-FL `issuing_state` |
| `ID_TYPE_UNSUPPORTED` | HARD_FAIL | backend | non-photo / non-government ID |
| `EXPIRED_NOTARY_COMMISSION` | HARD_FAIL | backend | notary commission lookup returns expired |

## Authenticity (L1)

| Code | Severity | Emitter | Triggered by |
|---|---|---|---|
| `BARCODE_DESYNC` | HARD_FAIL | backend | OCR fields ≠ AAMVA barcode fields |
| `BARCODE_UNDECODABLE` | SOFT_WARN | vision | PDF417 decode failure |
| `FONT_INCONSISTENCY` | SOFT_WARN | vision | font classifier disagrees with template |
| `FIELD_FORMAT_INVALID` | SOFT_WARN | vision | field fails regex (e.g. license number) |
| `LAYOUT_DRIFT` | SOFT_WARN | vision | bounding-box positions drift from template |
| `SECURITY_FEATURE_MISSING` | SOFT_WARN | vision | hologram / microprint heuristic misses |

## Biometrics (face / liveness)

| Code | Severity | Emitter | Triggered by |
|---|---|---|---|
| `FACE_MISMATCH` | HARD_FAIL | vision | similarity < threshold |
| `FACE_PARTIAL_MATCH` | SOFT_WARN | vision | similarity in grey zone |
| `LIVENESS_FAIL` | HARD_FAIL | vision | anti-spoof check fails |

## Cross-document (L3)

| Code | Severity | Emitter | Triggered by |
|---|---|---|---|
| `NAME_MISMATCH` | HARD_FAIL | backend | rapidfuzz ratio < 0.6 |
| `NAME_PARTIAL_MATCH` | SOFT_WARN | backend | 0.6 ≤ ratio < 0.85 |
| `DOB_MISMATCH` | HARD_FAIL | backend | dates differ |
| `ADDRESS_MISMATCH` | SOFT_WARN | backend | normalized addresses differ |
| `MULTI_PAGE_INCONSISTENCY` | HARD_FAIL | backend/vision | names/addresses drift across pages (*Salone v. Stovall*) |

## Tampering

| Code | Severity | Emitter | Triggered by |
|---|---|---|---|
| `PHOTO_SWAP_SUSPECTED` | HARD_FAIL | vision | ELA + edge-seam both high |
| `ELA_ANOMALY` | SOFT_WARN | vision | ELA alone elevated |
| `EDGE_SEAM_DETECTED` | SOFT_WARN | vision | edge-seam classifier positive |

## Adding a new code

1. Add entry to `backend/app/rules.yaml` with `severity`, `authority`, `section`, `description`, `secondary_refs`.
2. Add row to this table.
3. Bump [05-changelog.md](./05-changelog.md).
4. `test_rules.py` will fail if a code is used in code but not in yaml (or vice versa).
