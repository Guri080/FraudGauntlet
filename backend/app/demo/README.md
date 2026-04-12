# `/demo/` — Mock frontend for `POST /verify`

A single-page, zero-build HTML UI that exercises the real backend
pipeline against `MockVisionClient` fixtures. Lets the backend team
demo end-to-end *today* without waiting for the Next.js frontend.

## What this is

- A vanilla HTML / CSS / JS page served by FastAPI's `StaticFiles` at
  `http://localhost:8000/demo/`.
- Same origin as the API → no CORS, no env-var wiring, nothing to
  configure.
- A preset bar that picks one of five fraud scenarios and **renames**
  your uploaded ID-front/back files in-flight so `MockVisionClient`'s
  filename substring matcher selects the right fixture.
- A result renderer that shows verdict, trust score, reasons, and
  every `Flag` with its full regulatory citation.

## What this is NOT

- Not the real frontend. The Next.js app in `frontend/` will replace it.
- Not styled for demo day. It is a developer tool.
- Not authenticated. **Do not expose port 8000 to the public internet
  while `/demo/` is mounted.**
- Not wired to a real vision service. When `USE_MOCK_VISION=false` it
  will 503 until Step 7 ships the real HTTP client.

## How to run

```bash
cd backend
uv run uvicorn app.main:app --reload --port 8000
```

Then open <http://localhost:8000/demo/>.

## How mock scenario selection works

`MockVisionClient` (in `backend/app/services/vision_client.py`) decides
which fixture JSON to serve by matching a substring against the
uploaded ID-front filename:

| Filename contains… | Fixture returned | Scenario |
|---|---|---|
| `photo_swap` | `photo_swap.json` | Photo-swap tampering |
| `barcode_desync` | `barcode_desync.json` | Front OCR vs. back PDF417 disagree |
| `multi_page_inconsistency` | `multi_page_inconsistency.json` | Salone v. Stovall multi-page drift |
| `expired_id` | `expired_id.json` | ID expired 3 days ago |
| `vision_coverage` | `vision_coverage.json` | Exercises every vision flag (coverage test only) |
| anything else | `clean_pass.json` | Valid clean pass |

The UI's **preset buttons** just pick one of these substrings and
rewrite the file you upload with a matching name. So any JPEG works as
input — only the filename carries the signal.

## Adding a new scenario

1. Drop a new JSON under `backend/tests/fixtures/vision/<slug>.json`
   with the shape documented in `API_DOCS/02-vision-endpoints.md`.
2. Add the slug to `_SCENARIOS` in
   `backend/app/services/vision_client.py` (order matters — first
   substring match wins; put more specific slugs before prefixes).
3. Add a preset button in `backend/app/demo/index.html` with
   `data-scenario="<slug>"`.
4. If the scenario introduces a new flag code, add it to
   `backend/app/rules.yaml` and `API_DOCS/04-flag-codes.md` —
   `test_every_yaml_entry_is_referenced_somewhere` will fail if you
   add it to yaml but never emit it.

## Turning off mocks

Set `USE_MOCK_VISION=false` in `backend/.env`. The demo page will then
hit the real vision service at `VISION_BASE_URL`. Until Step 7 lands,
`RealVisionClient` raises `VisionUnavailable` and the demo will show a
503 problem+json error.

## When to delete this

Once the Next.js frontend (`frontend/` at the repo root) is consuming
`POST /api/v1/verify` and rendering results in its own dev server:

1. Remove the `app.mount("/demo", ...)` block in
   `backend/app/main.py`.
2. Delete `backend/app/demo/` and this README.
3. Delete `backend/tests/test_demo_static.py`.
4. Drop the `StaticFiles` import from `main.py` if no other mounts
   remain.

The Next.js app is the real UI. This demo exists only as scaffolding
so the backend isn't blocked waiting for it.
