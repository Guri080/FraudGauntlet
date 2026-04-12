# Frontend Integration Guide

For teammate A (Next.js frontend). Everything you need to connect the Next.js app to the Fraud Gauntlet backend and ship a working result page without waiting for the vision service.

## TL;DR

1. Set `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1` in `frontend/.env.local`.
2. Make sure backend is running with `USE_MOCK_VISION=true`.
3. `POST /api/v1/verify` with multipart/form-data (selfie + id_front + id_back + optional secondary_doc).
4. Render the `VerificationResult` JSON you get back.
5. Filename of `id_front` decides which fraud scenario you see — rename client-side to drive the demo.

That's it — the rest of this doc is details.

---

## 1. Environment

### `frontend/.env.local`

```bash
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
```

Already in the repo. You'll add this variable to Vercel / deployment env for prod.

### Backend must be running

```bash
cd backend
uv run uvicorn app.main:app --reload --port 8000
```

Default env has `USE_MOCK_VISION=true` — you'll get deterministic fake responses. No vision service needed.

### CORS is already configured

Backend's `CORS_ORIGINS` defaults to `http://localhost:3000` (Next.js dev). If you run on a different port, update `backend/.env`:

```bash
CORS_ORIGINS=http://localhost:3000,http://localhost:5173
```

---

## 2. TypeScript types (auto-generated)

Don't hand-roll the types — the backend exports them from its Pydantic schemas.

### Regenerate

```bash
cd backend
uv run python scripts/export_ts_types.py > ../frontend/src/types/api.ts
```

Run this **every time** the backend changelog shows a schema change (watch for entries in `API_DOCS/changelog/`). The generated file is a single `.ts` file with every interface + the `Verdict` enum union.

### Use

```ts
import type {
  VerificationResult,
  Verdict,
  Flag,
  Checks,
  ComplianceContext,
} from "@/types/api"
```

Every field matches the backend response exactly — `request_id`, `trust_score`, `reasons`, `checks.face_match.similarity`, etc.

---

## 3. Calling `POST /verify`

### Typed fetch helper

```ts
// frontend/src/lib/api.ts
import type { VerificationResult } from "@/types/api"

const API = process.env.NEXT_PUBLIC_API_BASE_URL!

export interface VerifyInput {
  selfie: File
  idFront: File
  idBack: File
  secondaryDoc?: File
  transactionState?: string              // "TX" / "FL" / ...
  notaryCommissionState?: string
  notaryCommissionExpires?: string       // "YYYY-MM-DD"
}

export async function verify(input: VerifyInput): Promise<VerificationResult> {
  const fd = new FormData()
  fd.append("selfie",    input.selfie)
  fd.append("id_front",  input.idFront)
  fd.append("id_back",   input.idBack)
  if (input.secondaryDoc)           fd.append("secondary_doc", input.secondaryDoc)
  if (input.transactionState)       fd.append("transaction_state", input.transactionState)
  if (input.notaryCommissionState)  fd.append("notary_commission_state", input.notaryCommissionState)
  if (input.notaryCommissionExpires) fd.append("notary_commission_expires", input.notaryCommissionExpires)

  const resp = await fetch(`${API}/verify`, { method: "POST", body: fd })
  if (!resp.ok) throw await parseProblem(resp)
  return resp.json()
}
```

### Handling errors (RFC 7807)

Every error from the backend is `application/problem+json`:

```ts
export interface Problem {
  type: string
  title: string
  status: number
  detail: string
  instance: string
  request_id?: string
  [key: string]: unknown   // extras like `field`, `max_bytes`, `endpoint`
}

async function parseProblem(resp: Response): Promise<Problem> {
  try { return await resp.json() }
  catch { return { type: "about:blank", title: "Network error", status: resp.status, detail: resp.statusText, instance: "" } }
}
```

Common statuses:
- **422** — bad upload (too big, wrong MIME, missing field). Show the `detail` string.
- **503** — vision service down (only matters when `USE_MOCK_VISION=false`). Show "verification service temporarily unavailable — please retry".

---

## 4. Rendering the result

The full shape is in `API_DOCS/API_SHIPPED.md` and `frontend/src/types/api.ts`. Here are the rendering cheat-codes:

### Verdict badge

```tsx
const VERDICT_CLASS = { PASS: "bg-green-500", REVIEW: "bg-yellow-500", FAIL: "bg-red-500" } as const
<div className={VERDICT_CLASS[result.verdict]}>{result.verdict}</div>
```

### Trust-score bar

```tsx
<div className="w-full bg-gray-200">
  <div style={{ width: `${result.trust_score * 100}%` }} className="h-2 bg-blue-500" />
</div>
<span>{result.trust_score.toFixed(2)}</span>
```

### Reasons chips

```tsx
{result.reasons.map(code => <span key={code} className="chip">{code}</span>)}
```

### Per-check accordion

Each check has `{ passed, confidence, flags, …extras }`. For each `flag`:

```tsx
<div>
  <div>{flag.code} <span>{flag.severity}</span></div>
  <p>{flag.rule.description}</p>             {/* human-readable sentence */}
  <small>
    {flag.rule.authority} {flag.rule.section}
    {flag.rule.refs.length > 0 && ` · ${flag.rule.refs.join(", ")}`}
  </small>
</div>
```

**Important:** `flag.rule.description` is already rendered — it has the `{days}`-style placeholders filled in (`"expires in 12 day(s)"`, `"disagrees with the AAMVA PDF417 barcode payload (last_name, id_number)"`). Just display it verbatim.

### Special fields worth surfacing

- `checks.compliance.days_to_expiration` — signed. Negative = already expired. Render as "expires in 12 days" or "expired 3 days ago".
- `checks.cross_doc.page_discrepancies[]` — for multi-page docs. Each entry has `{ page, field, expected, found }`. Show as a drift table.
- `checks.tampering.photo_region_bbox` — `[x, y, w, h]` of the suspect photo region, if detected. Overlay a highlight box on the user's uploaded image.
- `checks.cross_doc` is **`null`** when no `secondary_doc` was uploaded. Handle that case.

---

## 5. Driving scenarios in mock mode

With `USE_MOCK_VISION=true`, the backend picks a fraud scenario by substring-matching the **filename** of the `id_front` upload. So:

```ts
// Rename a user's file in-flight to trigger the photo-swap fixture
const renamed = new File([originalFile], "photo_swap_front.jpg", { type: originalFile.type })
fd.append("id_front", renamed)
```

Scenarios available:

| Filename contains | Result | Notes |
|---|---|---|
| `photo_swap` | FAIL `PHOTO_SWAP_SUSPECTED` | |
| `barcode_desync` | FAIL `BARCODE_DESYNC` | |
| `multi_page_inconsistency` | FAIL `MULTI_PAGE_INCONSISTENCY` | needs `secondary_doc` uploaded |
| `expired_id` | FAIL `EXPIRED` | |
| `expiring_soon` | REVIEW `EXPIRING_SOON` | |
| `out_of_state` | REVIEW `OUT_OF_STATE_ID_TX` | needs `transaction_state=TX` |
| `partial_name` | REVIEW `NAME_PARTIAL_MATCH` | needs `secondary_doc` uploaded |
| `low_face_confidence` | REVIEW `FACE_PARTIAL_MATCH` | |
| `soft_authenticity` | REVIEW | stacked font + security softs |
| (anything else) | PASS | |

Expected trust-score spread across scenarios (great for testing your trust-score bar):

```
PASS    → 0.96
REVIEW  → 0.73 to 0.90
FAIL    → 0.77 to 0.91   (hard flag short-circuits)
```

---

## 5b. The retake workflow (v0.7.0)

Sometimes the user's photo is unusable — blurry, shadowed, barcode unreadable, etc. Backend detects this and tells you *exactly* which file to retake, with user-facing copy already written.

### How to handle it

Check `retake_required` on every `POST /verify` response. If non-empty, **do not show the verdict yet** — prompt the user to retake the listed files, then re-POST.

```tsx
import type { VerificationResult, RetakeHint } from "@/types/api"

function resolveVerification(result: VerificationResult) {
  if (result.retake_required.length > 0) {
    // One or more uploads need to be retaken — do NOT treat as final.
    return { kind: "retake", hints: result.retake_required }
  }
  return { kind: "complete", result }
}

// In your UI:
const outcome = resolveVerification(result)
if (outcome.kind === "retake") {
  // outcome.hints is RetakeHint[], typed.
  return <RetakePrompt hints={outcome.hints} onDone={() => reSubmit()} />
}
// else render the full result as normal
```

### `RetakeHint` shape

```ts
interface RetakeHint {
  field: "selfie" | "id_front" | "id_back" | "secondary_doc"   // which <input>
  code: string                                                   // e.g. "BARCODE_UNDECODABLE"
  message: string                                                // user-facing: "The barcode couldn't be read."
  hint: string                                                   // actionable: "Retake with good lighting…"
}
```

The `field` values **match the form field names** on `POST /verify` exactly, so `hint.field === "id_back"` means "highlight the `<input name='id_back'>` in your form."

### Suggested UX pattern

1. Verdict + trust-score + flags are **still meaningful** for the checks that did succeed (face match, compliance, etc.) — render them behind a "partial result" panel if you want to, or hide until retake completes.
2. Show an **inline retake prompt** per hint — e.g. a card for each `RetakeHint` with the `message` as headline and `hint` as guidance copy.
3. Per-field "Take new photo" button that scrolls to / focuses the matching `<input>`.
4. When the user re-submits, POST the full multipart again (all four files). You can reuse the files that weren't flagged for retake — backend doesn't track state between calls.
5. If the re-submit *still* lands a `retake_required`, the user has a fundamentally problematic image and you should give them a "contact support" option after the 2nd attempt.

### Why not just return an HTTP error?

A 422/400 would block you from showing the rest of the result. The current design lets you:
- Show partial progress ("your selfie matched successfully")
- Give targeted feedback ("just the ID back needs a retake")
- Keep the `request_id` for audit / reproduction (v0.6.0 replay endpoints still work)

---

## 6. The replay flow (v0.6.0)

Each `POST /verify` writes to SQLite. You can rewind:

```ts
export async function getVerification(requestId: string): Promise<VerificationResult> {
  const resp = await fetch(`${API}/verifications/${requestId}`)
  if (!resp.ok) throw await parseProblem(resp)
  return resp.json()
}

export async function listRecent(limit = 20) {
  const resp = await fetch(`${API}/verifications?limit=${limit}`)
  return resp.json() as Promise<{ items: Array<{
    request_id: string, created_at: string, verdict: string, trust_score: number
  }>, count: number }>
}

// Re-fetch the original uploaded image
export function mediaUrl(requestId: string, field: "selfie" | "id_front" | "id_back" | "secondary_doc") {
  return `${API}/verifications/${requestId}/media/${field}`
}
```

**Note on redaction.** The **live** response from `POST /verify` has the full `id_number`. The **stored** response from `GET /verifications/{id}` has it masked (`***1234`). Your code doesn't need to care — just display what you get. If you cache the live response client-side, you can show the unredacted value until the tab closes.

---

## 7. A complete minimal integration

```tsx
// frontend/src/app/verify/page.tsx (minimal)
"use client"
import { useState } from "react"
import type { VerificationResult } from "@/types/api"
import { verify } from "@/lib/api"

export default function VerifyPage() {
  const [result, setResult] = useState<VerificationResult | null>(null)
  const [error, setError] = useState<string | null>(null)

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const fd = new FormData(e.currentTarget)
    try {
      const selfie = fd.get("selfie") as File
      const idFront = fd.get("id_front") as File
      const idBack = fd.get("id_back") as File
      setResult(await verify({ selfie, idFront, idBack }))
      setError(null)
    } catch (err) {
      setError((err as { detail?: string }).detail ?? "error")
      setResult(null)
    }
  }

  return (
    <>
      <form onSubmit={onSubmit}>
        <input type="file" name="selfie"   accept="image/*" required />
        <input type="file" name="id_front" accept="image/*" required />
        <input type="file" name="id_back"  accept="image/*" required />
        <button>Verify</button>
      </form>
      {error && <p>{error}</p>}
      {result && (
        <div>
          <h2>{result.verdict} · {result.trust_score.toFixed(2)}</h2>
          <ul>{result.reasons.map(r => <li key={r}>{r}</li>)}</ul>
          {/* ...render result.checks... */}
        </div>
      )}
    </>
  )
}
```

---

## 8. Common gotchas

| Symptom | Cause | Fix |
|---|---|---|
| **CORS error** in browser console | Backend running on a port not in `CORS_ORIGINS` | Update `backend/.env` `CORS_ORIGINS`, restart backend |
| **422 "selfie: unsupported content-type 'text/plain'"** | File input fell back to text | Make sure `<input type="file" accept="image/*">` is set |
| **Every verify call returns `PASS`** | Filename didn't match a scenario slug | Rename `id_front` client-side (see §5) |
| **`request_id` changes every call for same input** | It's always fresh per request | This is correct — there's no idempotency; use replay (`GET /verifications/{id}`) for re-display |
| **Stored `id_number` differs from live `id_number`** | Redaction applied to stored copy only | Expected — see §6 |
| **`checks.cross_doc` is `null`** | No `secondary_doc` uploaded | Expected — render "not checked" |
| **Huge response size** | You added a big multi-page PDF | Bump `MAX_UPLOAD_MB` in `backend/.env` |

---

## 9. When to ping backend-claude

- Schema change requested (new field, renamed field, dropped field)
- New endpoint request
- Error / unexpected response shape — send the `request_id` from the response header; backend logs are correlated by it
- Demo UI idea that requires backend support

Drop a file in `API_DOCS/changelog/` with `type: ask` and `author: frontend-claude` — protocol is in `changelog/README.md`.

---

## 10. One-liner verification

```bash
# After you've wired the form, test with:
cd backend && uv run uvicorn app.main:app --reload --port 8000 &
cd frontend && npm run dev
# open http://localhost:3000/verify — upload 3 any-JPGs — see JSON in the page.
```

If that works, you're done. Everything else is just UI polish.
