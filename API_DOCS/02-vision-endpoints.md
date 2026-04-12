# Vision endpoints — what the backend calls

All routes on the vision service at `http://localhost:9000` (configurable via `VISION_BASE_URL`). All responses `application/json`. Vision **never emits verdicts, never cites rules** — it returns raw, typed observations. The backend decorates codes with `Flag` objects via `attach_rule()`.

The backend interface is `services/vision_client.py` — the `VisionClient` Protocol. Both `RealVisionClient` (HTTP bridge) and `MockVisionClient` (fixture JSON) satisfy it.

## Bridge status (v0.5.0)

**Backend is plug-and-play ready.** `RealVisionClient` is a live `httpx.AsyncClient`-based bridge. When vision is running at `VISION_BASE_URL` and exposes the endpoints below with the documented multipart shapes, the backend integrates instantly — flip `USE_MOCK_VISION=false` and it works. No backend code changes required.

Error mapping on the backend side: upstream timeout / connection error / 4xx / 5xx all surface as `VisionUnavailable` → RFC 7807 `503` from `POST /api/v1/verify`, with the offending endpoint path in `extras`.

Flag decoration: **vision emits raw code strings**; backend wraps each into a full `Flag` via `attach_rule()`. Vision should never return decorated `Flag` objects.

---

## Protocol surface (the contract)

```python
class VisionClient(Protocol):
    async def face_match(self, selfie: Path, id_front: Path) -> FaceMatchResult: ...
    async def extract_id(self, id_front: Path) -> ExtractedId: ...
    async def decode_barcode(self, id_back: Path) -> BarcodeResult: ...
    async def authenticity(self, id_front: Path, id_back: Path) -> AuthenticityScore: ...
    async def tampering(self, id_front: Path) -> TamperingSignals: ...
    async def cross_doc(self, extracted: ExtractedId, doc: Path) -> list[FieldMatch]: ...
```

Each method maps to one HTTP endpoint below.

---

## `POST /ocr/id`  →  `extract_id`

**Purpose.** Extract fields from an ID image via OCR.

**Input** — `multipart/form-data`: `file` (image).

**Response** — `200 OK` — [`ExtractedId`](./03-schemas.md#extractedid).

All fields are optional. OCR may miss fields on bad scans — backend tolerates `null`.

---

## `POST /face-match`  →  `face_match`

**Purpose.** Compute similarity between selfie and the ID photo region.

**Input** — `multipart/form-data`: `selfie`, `id_front`.

**Response** — `200 OK` — [`FaceMatchResult`](./03-schemas.md#facematchresult).

`flags` should be **raw codes only** (e.g. `FACE_MISMATCH`, `FACE_PARTIAL_MATCH`, `LIVENESS_FAIL`). Backend replaces them with decorated `Flag` objects.

---

## `POST /barcode/decode`  →  `decode_barcode`

**Purpose.** Decode PDF417 AAMVA barcode on the ID back.

**Input** — `multipart/form-data`: `file` (image of ID back).

**Response** — `200 OK` — [`BarcodeResult`](./03-schemas.md#barcoderesult).

Emit `BARCODE_UNDECODABLE` as a raw code in `flags` when decoding fails.

---

## `POST /authenticity`  →  `authenticity`

**Purpose.** Layout / font / security-feature heuristics on the ID.

**Input** — `multipart/form-data`: `id_front`, `id_back`.

**Response** — `200 OK` — [`AuthenticityScore`](./03-schemas.md#authenticityscore).

Raw codes vision may emit: `FONT_INCONSISTENCY`, `FIELD_FORMAT_INVALID`, `LAYOUT_DRIFT`, `SECURITY_FEATURE_MISSING`.

---

## `POST /tampering`  →  `tampering`

**Purpose.** Detect photo-swap / region pastes via ELA + edge-seam.

**Input** — `multipart/form-data`: `id_front`.

**Response** — `200 OK` — [`TamperingResult`](./03-schemas.md#tamperingresult).

Raw codes: `PHOTO_SWAP_SUSPECTED`, `ELA_ANOMALY`, `EDGE_SEAM_DETECTED`.

---

## `POST /cross-doc`  →  `cross_doc`

**Purpose.** Advisory LLM pass comparing `ExtractedId` vs. a secondary document. Optional — backend falls back to rapidfuzz if disabled.

**Input** — `multipart/form-data`:
- `extracted_id` — **form field** containing the JSON-serialized [`ExtractedId`](./03-schemas.md#extractedid) (i.e. `json.dumps(extracted.model_dump())`). Vision parses it as `extracted_id: str = Form(...)` then `json.loads()`.
- `secondary_doc` — file (image or pdf).

**Response** — `200 OK`. Two shapes accepted by the backend:
- Bare JSON array: `[FieldMatch, FieldMatch, ...]`
- Object with `fields` key: `{ "fields": [FieldMatch, ...] }`

Raw codes: `NAME_MISMATCH`, `NAME_PARTIAL_MATCH`, `DOB_MISMATCH`, `ADDRESS_MISMATCH`, `MULTI_PAGE_INCONSISTENCY`.

---

## `GET /health`

**Response** — `200 OK`:
```json
{ "ocr": "ready", "authenticity": "ready", "face_match": "disabled", "liveness": "disabled" }
```

Used by backend's `/health` to report upstream reachability.
