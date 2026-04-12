# Vision Integration Guide

For teammate B (vision service). Everything you need to ship vision so the backend talks to it with zero code changes on our side.

## TL;DR

Stand up a FastAPI service on `http://localhost:9000` that exposes 6 POST endpoints + `/health`. When your `/health` returns 200 and at least one real endpoint honors the contract, backend flips `USE_MOCK_VISION=false` and you're integrated. **No backend changes required.**

---

## 1. What you're building

A **stateless inference service**. The backend is a live HTTP client (`RealVisionClient` at `backend/app/services/vision_client.py`) that POSTs multipart/form-data to your endpoints and parses JSON back. Your job:

- Accept images as multipart uploads
- Run CV / OCR / ML on them
- Return structured JSON matching the documented shapes
- **Emit raw flag code strings** in `flags` arrays — backend decorates them with regulatory citations

You do **not** need to know what a verdict is, cite any regulations, apply any rules, or aggregate anything. Backend does all that downstream.

---

## 2. The contract (6 endpoints + health)

All under `http://localhost:9000` (configurable via backend's `VISION_BASE_URL`). All JSON. All multipart inputs.

| Method | URL | Multipart fields | Response shape | Maps to |
|---|---|---|---|---|
| `POST` | `/ocr/id` | `file` (image) | `ExtractedId` | OCR the ID front |
| `POST` | `/face-match` | `selfie`, `id_front` | `FaceMatchResult` | Compare selfie to ID photo |
| `POST` | `/barcode/decode` | `file` (image of ID back) | `BarcodeResult` | PDF417 decode |
| `POST` | `/authenticity` | `id_front`, `id_back` | `AuthenticityScore` | Font / layout / security heuristics |
| `POST` | `/tampering` | `file` (image) | `TamperingResult` | ELA + edge-seam |
| `POST` | `/cross-doc` | `extracted_id` (form field, JSON string), `secondary_doc` (file) | `FieldMatch[]` OR `{ "fields": FieldMatch[] }` | Advisory LLM pass (optional — backend has a rapidfuzz fallback) |
| `GET` | `/health` | — | `{ "ocr": "ready", ... }` | Readiness |

Every response field is documented in `API_DOCS/03-schemas.md` and in `API_SHIPPED.md`. Don't add extra fields — backend's Pydantic parser will silently drop them. Don't skip documented fields — you'll get a 500 when backend validates the response.

---

## 3. Response shapes (copy these into your Pydantic models)

### ExtractedId (POST /ocr/id)

Every field optional — OCR may miss anything on a bad scan.

```python
class ExtractedId(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    middle_name: str | None = None
    dob: date | None = None
    id_number: str | None = None
    expiration: date | None = None
    issue_date: date | None = None
    address: str | None = None
    license_class: str | None = None
    issuing_state: str | None = None   # 2-letter
```

### FaceMatchResult (POST /face-match)

```python
class FaceMatchResult(BaseModel):
    passed: bool
    confidence: float                  # [0, 1]
    similarity: float                  # [0, 1] — raw embedding similarity
    threshold: float                   # threshold used to decide `passed`
    flags: list[str] = []              # raw codes only
```

Raw codes you may emit: `FACE_MISMATCH`, `FACE_PARTIAL_MATCH`, `LIVENESS_FAIL`.

### BarcodeResult (POST /barcode/decode)

```python
class BarcodeResult(BaseModel):
    decoded: bool
    first_name: str | None = None
    last_name: str | None = None
    middle_name: str | None = None
    dob: date | None = None
    id_number: str | None = None
    expiration: date | None = None
    issuing_state: str | None = None
    flags: list[str] = []
```

Raw codes you may emit: `BARCODE_UNDECODABLE` (when decode fails — set `decoded=false` and this flag).

### AuthenticityScore (POST /authenticity)

```python
class AuthenticityScore(BaseModel):
    overall_score: float               # [0, 1] — higher = more likely genuine
    flags: list[str] = []
```

Raw codes: `FONT_INCONSISTENCY`, `FIELD_FORMAT_INVALID`, `LAYOUT_DRIFT`, `SECURITY_FEATURE_MISSING`, `ID_TYPE_UNSUPPORTED`.

### TamperingResult (POST /tampering)

```python
class TamperingResult(BaseModel):
    passed: bool
    confidence: float                  # [0, 1]
    ela_score: float                   # [0, 1] — error-level analysis
    edge_seam_score: float             # [0, 1]
    photo_region_bbox: list[int] | None = None   # [x, y, w, h] of the suspect region
    flags: list[str] = []
```

Raw codes: `PHOTO_SWAP_SUSPECTED`, `ELA_ANOMALY`, `EDGE_SEAM_DETECTED`.

### FieldMatch (POST /cross-doc response item)

```python
class FieldMatch(BaseModel):
    field: str
    id_value: str | None = None
    doc_value: str | None = None
    match: bool
    confidence: float
    flag: str | None = None            # raw code, e.g. "NAME_PARTIAL_MATCH"
```

Raw codes: `NAME_MISMATCH`, `NAME_PARTIAL_MATCH`, `DOB_MISMATCH`, `ADDRESS_MISMATCH`, `MULTI_PAGE_INCONSISTENCY`.

**Note:** `/cross-doc` is optional. Backend has its own rapidfuzz-based implementation (`services/cross_doc.py`) and will use it if your endpoint is down or disabled. If you implement it, return either a bare array `[FieldMatch, ...]` OR an object `{ "fields": [FieldMatch, ...] }` — backend accepts both.

---

## 4. The one iron-clad rule — emit raw code strings, NOT decorated objects

```json
// ✅ CORRECT — what backend expects from you
{
  "passed": false,
  "confidence": 0.3,
  "ela_score": 0.85,
  "edge_seam_score": 0.7,
  "flags": ["PHOTO_SWAP_SUSPECTED"]
}

// ❌ WRONG — backend will silently ignore or fail validation
{
  "flags": [
    {
      "code": "PHOTO_SWAP_SUSPECTED",
      "severity": "HARD_FAIL",
      "rule": { "authority": "NIST", ... }
    }
  ]
}
```

**Why.** Backend owns `rules.yaml` and decorates every raw code with its regulatory citation via `attach_rule()` in `backend/app/rules.py`. That's the architectural seam — you stay out of the regulation business, backend stays out of the ML business.

The one case where a Pydantic schema on backend accepts either raw or decorated: `FieldMatch.flag` on the `/cross-doc` endpoint. Even there, prefer raw strings.

---

## 5. Where the code goes (you already have a scaffold)

`vision/app/api/` has empty router files to fill. You may need to create a couple more:

```
vision/app/api/
├── health.py          ✅ exists — implement GET /health
├── ocr.py             ✅ exists — implement POST /ocr/id
├── face_match.py      ✅ exists — implement POST /face-match
├── authenticity.py    ✅ exists — implement POST /authenticity
├── barcode.py         ⚠ CREATE — POST /barcode/decode
├── tampering.py       ⚠ CREATE — POST /tampering
└── cross_doc.py       ⚠ CREATE — POST /cross-doc (optional)
```

Wire each router in `vision/app/main.py`:

```python
from fastapi import FastAPI
from app.api import (authenticity, barcode, cross_doc, face_match,
                     health, ocr, tampering)

app = FastAPI(title="Vision Service", version="0.1.0")
app.include_router(health.router, tags=["health"])
app.include_router(ocr.router, tags=["ocr"])
app.include_router(face_match.router, tags=["face"])
app.include_router(barcode.router, tags=["barcode"])
app.include_router(authenticity.router, tags=["authenticity"])
app.include_router(tampering.router, tags=["tampering"])
app.include_router(cross_doc.router, tags=["cross-doc"])
```

---

## 6. Skeleton: one endpoint (copy, adapt for the other 5)

`vision/app/api/ocr.py`:

```python
import tempfile
from pathlib import Path
from fastapi import APIRouter, File, UploadFile
from app.schemas.ocr import ExtractedId
from app.services.ocr_engine import run_ocr

router = APIRouter()

@router.post("/ocr/id", response_model=ExtractedId)
async def ocr_id(file: UploadFile = File(...)) -> ExtractedId:
    with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
        tmp.write(await file.read())
        path = Path(tmp.name)
    try:
        return await run_ocr(path)
    finally:
        path.unlink(missing_ok=True)
```

Your `run_ocr` can do whatever — PaddleOCR, Tesseract, etc. Wrap sync CPU-heavy calls in `asyncio.to_thread`:

```python
async def run_ocr(path: Path) -> ExtractedId:
    raw = await asyncio.to_thread(paddle_ocr_sync_fn, path)
    return ExtractedId(first_name=raw["fn"], last_name=raw["ln"], ...)
```

Never block the event loop with a 30-second inference call directly — other requests will pile up.

---

## 7. The `/cross-doc` special case

Note: this is the only endpoint where input isn't just files.

```python
import json
from fastapi import APIRouter, File, Form, UploadFile
from app.schemas.cross_doc import FieldMatch, CrossDocAdvisory

router = APIRouter()

@router.post("/cross-doc")
async def cross_doc(
    extracted_id: str = Form(...),              # JSON string from backend
    secondary_doc: UploadFile = File(...),
) -> list[FieldMatch]:
    extracted = json.loads(extracted_id)        # dict matching ExtractedId
    fields = await compare_extracted_vs_doc(extracted, secondary_doc)
    return fields
```

Return either a list or a wrapping object — both work:

```python
return [FieldMatch(...), FieldMatch(...)]
# OR
return {"fields": [FieldMatch(...)]}
```

---

## 8. Testing in isolation (before touching backend)

Run your service:

```bash
cd vision
uv sync
uv run uvicorn app.main:app --reload --port 9000
```

Hit endpoints with curl and compare to the backend's fixture JSONs — they're the reference answers:

```bash
# Compare your output to a backend fixture
curl -F file=@samples/some_id.jpg http://localhost:9000/ocr/id | jq
cat ../backend/tests/fixtures/vision/clean_pass.json | jq .extract_id
# They should have the same shape (field names, types, optionality).
```

**Pro tip: use the backend fixtures as seed responses.** Instead of building full ML from day 1, return canned JSON first:

```python
@router.post("/ocr/id")
async def ocr_id(file: UploadFile = File(...)) -> ExtractedId:
    # TEMPORARY until real OCR lands
    return ExtractedId.model_validate({
        "first_name": "JANE", "last_name": "DOE", "dob": "1990-04-12",
        "id_number": "D12345678", "expiration": "2029-04-12", "issuing_state": "TX"
    })
```

Ship endpoints one at a time. Backend works with any mix of real + stubbed endpoints.

---

## 9. End-to-end test against the backend

1. **Terminal 1** — vision:
   ```bash
   cd vision && uv run uvicorn app.main:app --reload --port 9000
   ```
2. **Terminal 2** — backend against real vision:
   ```bash
   cd backend
   USE_MOCK_VISION=false uv run uvicorn app.main:app --reload --port 8000
   ```
3. **Terminal 3** — fire a request:
   ```bash
   curl -F selfie=@samples/me.jpg \
        -F id_front=@samples/id_front.jpg \
        -F id_back=@samples/id_back.jpg \
        http://localhost:8000/api/v1/verify | jq
   ```

**Expected happy path:** full `VerificationResult` with verdict + trust_score + flags + citations. If you see it, integration is complete.

**If backend returns 503:**
```json
{ "type": "about:blank", "title": "Vision Service Unavailable", "status": 503,
  "detail": "Vision service returned 500 at /ocr/id",
  "endpoint": "/ocr/id", "upstream_status": 500 }
```

The `endpoint` + `upstream_status` tell you exactly which of your routes failed. Check your terminal 1 for the traceback.

**If backend returns 500 "validation error":** your response shape doesn't match `ExtractedId` / `FaceMatchResult` / etc. Run `uv run python -c "from app.schemas import ExtractedId; print(ExtractedId.model_validate({...your json...}))"` on the backend side — the error points at the wrong field.

---

## 10. Error handling

Return 2xx on success. For errors:

- **4xx** — bad input from backend (wrong content type, missing field). Rare since backend builds multipart carefully.
- **5xx** — your fault (OCR crashed, model not loaded, etc.). Backend maps everything 4xx+5xx to `VisionUnavailable` (HTTP 503 from the frontend's perspective).

No need to return RFC 7807 or any specific error body — backend just needs an HTTP status. A plain string body is fine.

---

## 11. The raw-code cheat sheet (what you can emit in `flags`)

All codes are documented in `API_DOCS/04-flag-codes.md` with severity + citation. You only need to know **which codes are yours to emit** — here:

| Your module | Codes you emit |
|---|---|
| `/face-match` | `FACE_MISMATCH`, `FACE_PARTIAL_MATCH`, `LIVENESS_FAIL` |
| `/barcode/decode` | `BARCODE_UNDECODABLE` |
| `/authenticity` | `FONT_INCONSISTENCY`, `FIELD_FORMAT_INVALID`, `LAYOUT_DRIFT`, `SECURITY_FEATURE_MISSING`, `ID_TYPE_UNSUPPORTED` |
| `/tampering` | `PHOTO_SWAP_SUSPECTED`, `ELA_ANOMALY`, `EDGE_SEAM_DETECTED` |
| `/cross-doc` (optional) | `NAME_MISMATCH`, `NAME_PARTIAL_MATCH`, `DOB_MISMATCH`, `ADDRESS_MISMATCH`, `MULTI_PAGE_INCONSISTENCY` |

**Backend derives its own codes** that you don't need to emit:
- `BARCODE_DESYNC` — backend compares your OCR output vs your barcode output field-by-field. Don't emit this yourself.
- `EXPIRED` / `EXPIRING_SOON` — derived from `ExtractedId.expiration` in backend's compliance service.
- `OUT_OF_STATE_ID_TX` / `OUT_OF_STATE_ID_FL` / `EXPIRED_NOTARY_COMMISSION` — backend compliance from request context.

---

## 12. Golden rules

✅ **Do:**
- Match response shapes byte-for-byte (see §3 above).
- Emit raw code strings in `flags` — never decorated objects.
- Wrap CPU-heavy sync calls in `asyncio.to_thread`.
- Use `/health` to signal readiness — pre-warm models on FastAPI `lifespan`.
- Return structured errors (at minimum a proper HTTP status).
- Accept that backend validates every response — if your shape is wrong, the whole request fails on backend's side.

❌ **Don't:**
- Decorate flags yourself (backend's job).
- Compute verdicts or trust scores (backend's job).
- Cite NIST / MISMO / state law anywhere (backend's job).
- Import `cv2` / `paddleocr` / `deepface` / `mediapipe` outside `vision/`.
- Block the event loop with 30-second model calls.
- Add fields the backend doesn't know about (they get dropped).
- Rename fields to match your internal style (the contract is the contract).

---

## 13. "Am I done?" checklist

- [ ] `GET /health` returns 200 with any JSON body
- [ ] All 6 POST endpoints exist and accept the documented multipart fields
- [ ] Each endpoint returns JSON that `ExtractedId.model_validate(your_json)` etc. accepts on the backend side — this is the canonical test
- [ ] `flags` arrays contain strings, not objects
- [ ] Heavy sync work is wrapped in `asyncio.to_thread`
- [ ] Running backend with `USE_MOCK_VISION=false` + your vision service + a `curl` to `/api/v1/verify` produces a valid `VerificationResult`

When all six are checked, tell backend — flip the flag, ship it.

---

## 14. When to ping backend-claude

- Fields you **need** that aren't in the schema → ask, don't invent. Drop an entry in `API_DOCS/changelog/` with `type: ask`, `author: vision-claude`.
- Endpoint shape you think should change → ditto.
- Integration failing and you've triple-checked your response matches the schema → include the `request_id` from the backend's error response; logs are correlated by it.

Protocol details: `API_DOCS/changelog/README.md`.

---

## 15. Reference: how backend calls you

Just so you can mentally model the traffic:

```python
# backend/app/services/vision_client.py - RealVisionClient

async def extract_id(self, id_front: Path) -> ExtractedId:
    with id_front.open("rb") as f:
        resp = await client.post(
            f"{base_url}/ocr/id",
            files={"file": (id_front.name, f, mimetypes.guess_type(id_front)[0])},
            timeout=15.0,
        )
    resp.raise_for_status()
    body = resp.json()
    return ExtractedId.model_validate(body)
```

Each of your endpoints will be called like this — once per `/verify` request. Backend fires all five calls in parallel (`asyncio.gather`), so you can be fast by making each endpoint concurrent-safe.

---

That's the full surface. You're looking at ~6 FastAPI endpoint files, one Pydantic schema module, and however much actual ML you ship behind them. The interface is frozen — build the ML on your own timeline.
