# Overview — how the three services connect

```
┌─────────────┐       HTTP        ┌──────────────┐       HTTP        ┌──────────────┐
│  Frontend   │ ────────────────► │   Backend    │ ────────────────► │    Vision    │
│  (Next.js)  │                   │  (FastAPI)   │                   │  (FastAPI)   │
│   :3000     │ ◄──────────────── │    :8000     │ ◄──────────────── │    :9000     │
└─────────────┘    JSON / files   └──────────────┘    JSON / files   └──────────────┘
     UI                             orchestrator                       ML / CV / LLM
```

## Responsibilities at the boundary

| Service | Accepts | Produces | Never does |
|---|---|---|---|
| **Frontend** | user uploads, form inputs | HTTP calls to backend | talk to vision, run models, know rules |
| **Backend** | multipart files + JSON from frontend | `VerificationResult` JSON | import CV libs, run models |
| **Vision** | image paths + JSON from backend | typed inference results (OCR, face, tampering…) | apply rules, emit verdicts, cite regulations |

## Request flow — `POST /verify`

1. **Frontend → Backend** `POST /api/v1/verify` multipart (`selfie`, `id_front`, `id_back`, optional `secondary_doc`).
2. **Backend** validates upload size/type, assigns `request_id` (UUID), binds to logger.
3. **Backend → Vision** parallel calls via `VisionClient`:
   - `face_match(selfie, id_front)`
   - `extract_id(id_front)`
   - `decode_barcode(id_back)`
   - `authenticity(id_front, id_back)`
   - `tampering(id_front)`
   - `cross_doc(extracted, secondary_doc)` — only if `secondary_doc` present
4. **Backend** decorates raw vision codes with `attach_rule()` → `Flag` objects with citations.
5. **Backend** computes compliance (pure Python: expiration, state, notary).
6. **Backend** scores via `scoring.py` → `verdict`, `trust_score`, `reasons[]`.
7. **Backend → Frontend** returns `VerificationResult` JSON.

## Configuration wiring

| Variable | Lives in | Points at |
|---|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | `frontend/.env` | `http://localhost:8000/api/v1` |
| `VISION_BASE_URL` | `backend/.env` | `http://localhost:9000` |
| `USE_MOCK_VISION` | `backend/.env` | `true` → serve fixture JSON, skip vision |
| `CORS_ORIGINS` | `backend/.env` | comma-sep origins, default `http://localhost:3000` |
| `BIND_PORT` | `backend/.env`, `vision/.env` | `8000`, `9000` |

Changing the URL is the only thing that differs between *same machine*, *same VM*, and *split hosts*.

## Error contract

All backend errors use **RFC 7807 `application/problem+json`**:

```json
{
  "type": "about:blank",
  "title": "Validation Failed",
  "status": 422,
  "detail": "Request validation failed.",
  "instance": "/api/v1/verify",
  "request_id": "…"
}
```

Every response (success or error) carries `X-Request-ID`. Pass it on re-tries so logs line up across services.

## Mock mode

Backend can run the entire pipeline without the vision service by setting `USE_MOCK_VISION=true`. It reads fixture JSON from `backend/tests/fixtures/vision/` shaped exactly like real vision responses. This unblocks frontend development on day one.
