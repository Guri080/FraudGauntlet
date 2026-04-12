# Fraud Gauntlet — Frontend Build Plan

> **This is the authoritative build spec.** It supersedes `CLAUDE_CODE_BRIEF.md`.
> **Audience:** Claude Code (CLI), working inside `frontend/`.
> **Execution:** One autonomous run — plan, approve, execute. Commit after every logical unit.
> **North Star:** A judge opens the landing page, clicks "Start a verification," completes a real multi-step capture flow (upload or webcam), watches a Stripe-grade processing animation, and lands on an authoritative result dashboard wired to the live backend. Every flag cites a real regulatory authority.

---

## 0 · Current state of the world (as of build kickoff)

- **Backend is shipped.** `POST /api/v1/verify` is live (v0.4.0). Real vision bridge is live (v0.5.0). Backend can run in `USE_MOCK_VISION=true` mode with fixture JSON, so frontend dev doesn't require the vision service to be running. All schemas are locked.
- **API contract lives in `API_DOCS/` at repo root.** Do not duplicate it here. Read it. Six files:
  - `00-overview.md` — architecture, request flow, ports, env wiring, error contract
  - `01-backend-endpoints.md` — every `/api/v1/*` endpoint you call
  - `03-schemas.md` — canonical response shapes (source of the TS types you render)
  - `04-flag-codes.md` — every `Flag.code`, severity, what triggers it
  - `changelog/` — inter-agent messages; check `affects: frontend` at start
- **Types auto-generate from backend.** Run the script. Never hand-write types:
  ```bash
  cd ../backend && uv run python scripts/export_ts_types.py > ../frontend/src/types/api.ts
  ```
- **Shadcn is already initialized** (Radix + Nova preset). Components present: `button`, `card`, `badge`, `dialog`, `progress`, `separator`. `lucide-react` installed. Tailwind v4 with `@theme` CSS variables configured.
- **Frontend source is empty aside from scaffolding.** `src/app/page.tsx` is still the Next default template.


---

## 1 · Operating rules

1. **Working directory:** `frontend/`. Only leave it to run the type-export script (§0).
2. **Stack:** Next.js 16.2.3 (App Router, post-training-cutoff — read `frontend/AGENTS.md`), React 19.2.4, Tailwind v4, TypeScript 5.
3. **No new npm dependencies without explicit approval.** Already available: `next`, `react`, `tailwindcss`, `lucide-react`, `class-variance-authority`, `clsx`, `tailwind-merge`, `@radix-ui/*` via shadcn, MSW. If you believe you need `framer-motion`, `react-webcam`, `react-dropzone`, `react-qr-code`, `react-hook-form`, `zod`, TanStack Query, Zustand, etc. — **stop and ask**. All are replaceable in 30–50 lines of custom code or a Radix primitive you already have.
4. **Use shadcn for new components** via `npx shadcn@latest add <name>` — prefer this over hand-rolling when a shadcn primitive exists.
5. **Commit after every logical unit.** Message convention: `feat(fe): <scope> <what>`. Examples: `feat(fe): landing hero`, `feat(fe): capture wizard plumbing`, `feat(fe): processing animation`. Do not squash, do not rebase.
6. **Never touch git config.** The parent `FraudGauntlet/` repo owns git. Never `git init` inside `frontend/`.
7. **Absolute imports** via `@/*` alias (configured in `tsconfig.json`).
8. **Inter-agent changelog protocol.** At start of build, `ls API_DOCS/changelog/` and read any entry where `affects: frontend` appears in frontmatter. At end of build, drop a `heads-up` entry announcing the frontend shipped (filename: `YYYY-MM-DD-HHMM-frontend-claude-initial-ship.md`, UTC timestamp).
9. **Never edit `src/types/api.ts` by hand.** Always regenerate via the export script. If a type is missing, drop an `ask` in the changelog.


---

## 2 · What you're building — four surfaces

A real enterprise identity-verification product. Not a demo, not a scenario picker. A judge interacts with it like a signer would.

| # | Surface | Route | Purpose |
|---|---|---|---|
| 1 | **Landing** | `/` | Marketing hero + product proof. Convinces a judge this is a real company within 2 seconds. |
| 2 | **Capture wizard** | `/verify/*` | Coinbase/Stripe-style multi-step identity check. ID front/back + selfie + optional secondary doc. |
| 3 | **Processing** | `/verify/processing` | Stripe-grade animation while `/verify` resolves. Sells the composed-evidence narrative. |
| 4 | **Result dashboard** | `/result/[requestId]` | Authoritative verdict page with per-check breakdown, page-level discrepancies, and rule-citation drill-downs. |

The entire product runs against the real backend (`POST /api/v1/verify`). No mock fixtures in the app. Backend runs with `USE_MOCK_VISION=true` in dev; when you flip it to `false`, the vision service runs the real ML pipeline. Nothing on the frontend changes.

---

## 3 · Visual system — lock these

### Typography
- Headings: **Geist Sans** (already loaded in `layout.tsx`), semibold 600 for section titles (text-3xl/4xl), bold 700 for hero headlines (text-5xl/6xl with `tracking-tight`).
- Body: Geist Sans 400, text-base for body, text-sm for secondary.
- IDs, scores, timestamps, mono code blocks, stat numbers, metadata rows: **Geist Mono**.
- Eyebrow labels (small-caps): `text-xs tracking-wider uppercase text-zinc-500` with a leading emerald-500 bullet ("•") character in the text.
- Rule citations under flag chips: `text-[10px] tracking-wider uppercase text-zinc-500`.


### Palette — Tailwind utility classes only, no arbitrary hex

| Token | Classes | Usage |
|---|---|---|
| Neutral surface | `bg-white` | default page bg |
| Alternating band | `bg-zinc-50` | every other section for depth |
| Borders | `border-zinc-200` | cards, dividers |
| Body text | `text-zinc-900` / `text-zinc-700` | |
| Muted text | `text-zinc-500` / `text-zinc-600` | eyebrows, metadata |
| Primary accent | `bg-emerald-600` / `text-emerald-600` / `text-emerald-700` | CTAs, PASS, success |
| Soft warn | `bg-amber-50` / `text-amber-800` / `border-amber-200` | REVIEW, SOFT_WARN |
| Hard fail | `bg-rose-50` / `text-rose-700` / `border-rose-200` | FAIL, HARD_FAIL |
| HARD_FAIL chip | `bg-rose-600 text-white` | flag chips |
| SOFT_WARN chip | `bg-amber-100 text-amber-900` | flag chips |

**Do not use blue, purple, pink, teal, or any other hue as decoration.** Emerald is the only accent. Amber/rose only as semantic (review/fail).

### Layout
- Max content width: `max-w-6xl mx-auto` for full-bleed sections, `max-w-4xl` for text-heavy content.
- Section spacing: `py-20` or `py-24` between major sections.
- Horizontal padding: `px-6` on mobile, `px-8` md, default to max-w-6xl for desktop.
- Cards: `border border-zinc-200 rounded-xl bg-white`. Shadow only on hover (`hover:shadow-sm`) and on the hero result card (`shadow-sm`).
- **No gradients anywhere** except one subtle radial behind the hero's result-card visual (`zinc-100` at very low opacity, fading to transparent).
- **No glassmorphism** except sticky-navbar `backdrop-blur-sm bg-white/80` activated only when scrolled past the hero.

### Motion policy
- **Micro-interactions and scroll reveals:** custom CSS keyframes + Tailwind arbitrary values. Welcome.
- **Stripe-level processing screen:** pure CSS keyframes, meticulously orchestrated. See §6.
- **No Framer Motion / motion.dev / GSAP / anime.js.** If you think one specific effect requires a library, stop and ask.


---

## 4 · Landing page — visually clone this exactly

The user has already iterated this design in Lovable. You are cloning the visual output section-by-section. Tailwind v4 + Next 16 + shadcn primitives only — ignore any Lovable-generated code. The aesthetic anchor is **Stripe Dashboard × Alloy.com × Linear homepage**: authoritative, flat, typography-forward, generous whitespace.

### 4.1 · Navbar
Sticky, full-width, `border-b border-zinc-200 bg-white`. Max-w-6xl container inside, flex justify-between, `h-16`.
- **Left:** Lucide `Shield` icon (`w-5 h-5 stroke-[1.5]`) + **"Fraud Gauntlet"** in `font-semibold text-zinc-900 text-[15px]`.
- **Right:** two nav links `text-sm text-zinc-700 hover:text-zinc-900`: "Docs" and "Sign in". Non-functional — just `<a>` with `href="#"`.
- **Scroll behavior:** when `window.scrollY > hero.offsetHeight - 64`, add `backdrop-blur-sm bg-white/80` (replacing opaque bg). Use IntersectionObserver on a sentinel at bottom of hero, or a scroll handler with passive listener.

### 4.2 · Hero section (white bg, pt-24 pb-20)
Two-column grid `lg:grid-cols-12 gap-12`, max-w-6xl.

**Left column (`lg:col-span-7`):**
- Eyebrow: `<span class="text-xs tracking-wider uppercase text-zinc-500">• IDENTITY VERIFICATION INFRASTRUCTURE</span>` — the `•` is emerald-500.
- Headline, 2 lines, `text-5xl lg:text-6xl font-bold tracking-tight text-zinc-900 leading-[1.05]`:
  > Notary-grade ID verification,
  > in under thirty seconds.
- Sub-head (`mt-6 text-lg text-zinc-600 max-w-md leading-relaxed`):
  > Eight independent checks. Every flag cites its regulatory authority. Built for the moment a notary has to decide: is this person who they say they are?
- CTA row (`mt-10 flex items-center gap-5`):
  - Primary: `<Link href="/verify">` styled as emerald-600 button, `px-5 py-3 rounded-lg font-medium text-white hover:bg-emerald-700 transition`. Content: `Start a verification →`.
  - Secondary: text link `text-sm font-medium text-zinc-700 hover:text-zinc-900`. Content: `See how it works ↓`. Href: `#how-it-works` (smooth scroll to that section).

**Right column (`lg:col-span-5 relative`):**
- Subtle radial gradient behind, absolute-positioned: `absolute inset-0 -z-10 bg-[radial-gradient(ellipse_at_center,theme(colors.zinc.100)_0%,transparent_70%)] opacity-60`.
- The **floating result card** — this is the hero visual:
  - Container: `border border-zinc-200 rounded-xl bg-white shadow-sm p-6`.
  - Header row (`flex justify-between items-baseline`): left "VERIFICATION RESULT" small-caps (`text-xs tracking-wider uppercase text-zinc-500`), right "#VRF-4821" in Geist Mono (`font-mono text-xs text-zinc-500`).
  - Verdict row (`mt-4`): "PASS" in `text-3xl font-semibold text-emerald-600` + " " + "All checks cleared" in `text-sm text-zinc-600`, same line.
  - Trust score block (`mt-5`):
    - Row: "Trust score" (`text-sm text-zinc-700`) left, "0.94" (`font-mono text-sm font-semibold`) right.
    - Progress bar below (`mt-2 h-1 rounded-full bg-zinc-100 overflow-hidden`): inner div `h-full w-[94%] bg-emerald-500 rounded-full`.
  - Stack of 3 mini check rows (`mt-5 space-y-2`):
    - Each: `flex items-center justify-between bg-zinc-50 border border-zinc-200 rounded-lg px-3 py-2.5`.
    - Left: emerald check icon (`Lucide CheckCircle2, w-4 h-4 text-emerald-600`) + label (`text-sm text-zinc-700`).
    - Right: value in `font-mono text-xs text-zinc-600`.
    - Rows:
      1. "Face match" · `0.91`
      2. "Barcode sync" · `verified`
      3. "Compliance" · `valid`
  - **Subtle animation:** every 8 seconds, one of the 3 check rows cycles: fade its check icon to a small rotating arc spinner for 500ms, then back to check. Runs indefinitely. Gives the card a "live" feel without being gimmicky.


### 4.3 · Trust strip (`bg-zinc-50 border-y border-zinc-200 py-5`)
Four items centered in a row, `flex justify-center gap-10 text-xs tracking-wider uppercase text-zinc-500`. Each item is `flex items-center gap-2`: tiny Lucide icon + text. Separators between items are `•` characters (`text-zinc-300`).
Items (left → right):
1. `ShieldCheck` icon + "NIST IAL2"
2. `FileBadge` icon + "AAMVA COMPLIANT"
3. `ScanLine` icon + "ISO/IEC 30107-3"
4. `Building2` icon + "MISMO V3.6"

### 4.4 · Stats row (white bg, py-16)
Grid `grid-cols-2 md:grid-cols-4 gap-8`, max-w-6xl, centered text per cell.
Each stat cell:
- Large number on top: `text-4xl md:text-5xl font-bold font-mono tabular-nums text-zinc-900 tracking-tight`
- Small-caps label below: `mt-2 text-xs tracking-wider uppercase text-zinc-500 max-w-[140px] mx-auto`

Cells:
1. `<1.2s` · "AVERAGE VERIFICATION TIME"
2. `99.7%` · "TRUE-POSITIVE RATE"
3. `8` · "INDEPENDENT CHECK LAYERS"
4. `50` · "STATES SUPPORTED"

**Count-up animation:** numbers count up from 0 when the section enters the viewport (IntersectionObserver, `threshold: 0.3`, `once: true`). 1.2s ease-out. For `<1.2s` keep the `<` and animate the `1.2`. For `99.7%` animate `99.7`. Numbers snap to final value at end — no jitter.

### 4.5 · Verification pipeline (`bg-zinc-50/50 py-24`)
Section id: `id="how-it-works"` (for the anchor jump from the hero secondary CTA).

- Eyebrow: `• VERIFICATION PIPELINE`
- Headline: `Eight checks, one verdict.` in `text-4xl font-bold tracking-tight text-zinc-900`.
- `mt-14 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4` — 8 cards (2 rows of 4 on desktop).

**Each card:** `border border-zinc-200 rounded-xl bg-white p-6 min-h-[280px] flex flex-col`. Hover: `hover:border-zinc-300 hover:shadow-sm transition`.

Card anatomy (top → bottom):
1. **Mini visual** at top, ~80px tall, unique per card (see below).
2. `mt-5` — Lucide icon (`w-5 h-5 text-zinc-700`) + title (`text-base font-semibold text-zinc-900`) on same row.
3. Description, `mt-2 text-sm text-zinc-600 leading-relaxed`.

**The 8 cards with their mini-visuals and copy:**


1. **Face match** · Lucide `ScanFace`
   - Mini visual: `<div class="font-mono text-xs text-zinc-600 mb-1">similarity <span class="text-zinc-900 font-semibold">0.91</span></div>` + horizontal bar `h-1 rounded-full bg-zinc-100 overflow-hidden` with inner `h-full w-[91%] bg-emerald-500`.
   - Copy: "Biometric comparison of live selfie against the ID portrait with liveness detection."
2. **Document authenticity** · Lucide `FileCheck2`
   - Mini visual: An ID-card-shaped container (16:10 aspect, `border border-dashed border-zinc-300 rounded-md bg-zinc-50 p-2`) with 3 small dashed emerald rectangles overlaid as "AAMVA zones" (absolute positioned inside — one top-left small, one center mid, one bottom-right).
   - Copy: "AAMVA-based layout verification against known templates for all 50 states."
3. **PDF417 barcode decode** · Lucide `QrCode`
   - Mini visual: Mono code block in `font-mono text-[11px] text-zinc-700 leading-snug space-y-0.5`:
     - `DAA: STOVALL,JOHN ✓`
     - `DBB: 1985-04-12 ✓`
     - `DAQ: D123-456 ✓`
   - Each check (`✓`) is emerald-600.
   - Copy: "Extracts and cross-references barcode data with front-of-card fields."
4. **OCR field extraction** · Lucide `FileText`
   - Mini visual: mono JSON-ish snippet, `font-mono text-[11px] text-zinc-700` with fade-out mask at the bottom (`[mask-image:linear-gradient(to_bottom,black_60%,transparent)]`):
     - `{`
     - `  "first_name": "John",`
     - `  "dob": "1985-04-12",`
     - `  "id_number": "D123…",`
   - Copy: "Structured JSON output of every field — name, address, DOB, class, restrictions."
5. **Tampering detection** · Lucide `SearchX`
   - Mini visual: A small ID-photo rectangle (~60×60px, `bg-zinc-100 rounded`) with a dashed rose-500 rectangle overlaid on one corner, labeled `bbox` in tiny mono text.
   - Copy: "Error-level analysis and edge-seam forensics to catch photo swaps and overlays."
6. **Cross-document integrity** · Lucide `GitCompare`
   - Mini visual: Two horizontal pill-like rows, `flex gap-2 font-mono text-[11px]`:
     - Left pill `bg-zinc-50 border rounded px-2 py-1`: `DOB: 04-12-85` + emerald `✓`
     - Right pill `bg-rose-50 border border-rose-200 rounded px-2 py-1`: `DOB: 04-12-83` + rose `✗`
   - Copy: "Detects Salone v. Stovall–style mismatches between multiple presented documents."
7. **Compliance flagging** · Lucide `Scale`
   - Mini visual: A single flag-chip-styled pill, `inline-flex bg-zinc-50 border border-zinc-200 rounded-md px-2.5 py-1.5 font-mono text-[11px] text-zinc-700`. Content: `NIST SP 800-63A · §5.1.1`.
   - Copy: "Every rule cites its regulatory authority — NIST SP 800-63A, AAMVA, or state statute."
8. **Expiration & in-state validation** · Lucide `CalendarClock`
   - Mini visual: A single amber pill `inline-flex bg-amber-50 border border-amber-200 rounded-md px-2.5 py-1.5 text-[11px] text-amber-800 gap-1.5 items-center`. Content: Lucide `AlertTriangle` icon (12px) + "Expires in 12 days".
   - Copy: "Confirms the document is current, issued by the correct jurisdiction, and not recalled."

**Reveal animation:** on section enter viewport, cards fade-in + translate-up (8px → 0) with 80ms stagger per card. `opacity-0 translate-y-2` → `opacity-100 translate-y-0`, transition `duration-500 ease-out`. Use CSS animation with `animation-delay` per card or an IntersectionObserver.


### 4.6 · How it works (white bg, py-24)
- Eyebrow: `• HOW IT WORKS`
- Headline: `Three steps to a verified identity.`
- `mt-14 grid grid-cols-1 md:grid-cols-3 gap-10` — 3 steps.

Each step cell:
1. **Mini UI mock** at top (~160px tall, `bg-zinc-50 border border-zinc-200 rounded-xl p-5 flex items-center justify-center`).
2. Step label row (`mt-6`): `<span class="font-mono text-sm text-zinc-500">01</span>` + Lucide icon (`w-4 h-4 text-zinc-600`).
3. Step title (`mt-2 text-lg font-semibold text-zinc-900`).
4. Description (`mt-2 text-sm text-zinc-600 leading-relaxed`).

Step details:

1. **01** · `Upload` icon · **"Capture"**
   - Mock: small phone-outline container (`w-32 h-40 border-2 border-zinc-300 rounded-xl relative`) with a dashed ID rectangle inside centered (`w-20 h-12 border border-dashed border-zinc-400 rounded`) + small circle representing camera button at bottom.
   - Copy: "Notary captures the front and back of the ID plus a live selfie. No special hardware required."

2. **02** · `Cpu` icon · **"Analyze"**
   - Mock: vertical list of 3 rows, each `flex items-center gap-2 text-sm`:
     - emerald `Check` icon + "Face match" (mono text-xs zinc-600 after)
     - emerald `Check` icon + "Barcode sync"
     - emerald `Check` icon + "Compliance"
   - Animate: on section enter viewport, checks appear one-by-one with 250ms stagger (mounted in `opacity-0`, fade to `opacity-100`).
   - Copy: "All eight checks run in parallel. Each produces a pass/fail with a cited regulatory authority."

3. **03** · `ClipboardCheck` icon · **"Decide"**
   - Mock: tiny verdict card (`w-28 border border-zinc-200 rounded-lg p-3 bg-white`) centered: emerald chip "PASS" (`bg-emerald-50 text-emerald-700 border-emerald-200 text-xs font-semibold rounded-full px-2.5 py-0.5`) top, "score: 0.94" mono text-xs zinc-600 below.
   - Copy: "A single verdict is returned with a detailed compliance report — ready for the notary journal."

### 4.7 · Fraud cases (`bg-zinc-50/50 py-24`)
- Eyebrow: `• WHY THIS MATTERS`
- Headline: `Grounded in real fraud cases.`
- `mt-14 grid grid-cols-1 md:grid-cols-2 gap-5` — 4 case-file cards.

Each card: `border border-zinc-200 rounded-xl bg-white p-6 border-l-[2px] border-l-zinc-300 hover:border-l-emerald-500 transition relative`.
- Row 1 (`flex items-center gap-2`): Lucide `AlertTriangle` (`w-4 h-4 text-zinc-500`) + `<span class="font-mono text-xs text-zinc-500">CASE 0N</span>`.
- Row 2 (`mt-2 text-base font-semibold text-zinc-900`): case title.
- Row 3 (`mt-1 font-mono text-xs text-zinc-600`): metadata with `·` separators.
- Row 4 (`mt-3 text-sm text-zinc-600 leading-relaxed`): description.


The four cases (exact copy, do not paraphrase):

1. **CASE 01** — Title: "Ohio — Salone v. Stovall" · Meta: `2022 · Ohio · cross-doc failure`
   Description: "Fraudulent deed transfer using a forged notarization — the case that defined cross-document integrity checks."

2. **CASE 02** — Title: "Graceland Attempt, 2024" · Meta: `2024 · Tennessee · forged notary seal`
   Description: "Attempted fraudulent sale of Elvis Presley's estate using fabricated identity documents and forged signatures."

3. **CASE 03** — Title: "Queens, NY — $1.5M" · Meta: `2025 · Queens NY · $1.5M`
   Description: "A homeowner discovered their property had been sold without their knowledge using a stolen identity at closing."

4. **CASE 04** — Title: "FBI IC3 2024 Report" · Meta: `2024 · Federal · $173.5M in losses`
   Description: "$173.5 million in real-estate fraud losses reported in a single year. Title fraud is the fastest-growing category."

### 4.8 · Footer (`bg-zinc-50 border-t border-zinc-200 py-8 mt-24`)
Max-w-6xl, two stacked rows:

**Row 1** (centered): `text-center text-xs tracking-wider uppercase text-zinc-500`:
> BUILT ON NIST SP 800-63A · AAMVA DL/ID · ISO/IEC 30107-3 · MISMO V3.6

**Divider** (`my-6 border-t border-zinc-200`).

**Row 2** (`flex justify-between items-center text-sm text-zinc-600`):
- Left: Lucide `Shield` (`w-4 h-4`) + "© 2026 Fraud Gauntlet".
- Right: three text links `hover:text-zinc-900`, `·` separators: "Privacy · Terms · Contact".

### 4.9 · Global scroll behavior
Add `html { scroll-behavior: smooth; }` in `globals.css`.
All anchor links (`#how-it-works`, etc.) use the CSS-native smooth scroll.

### 4.10 · Reveal-on-scroll utility
Build one utility component `<Reveal>` in `src/components/common/Reveal.tsx` that wraps children and applies the fade-up reveal via IntersectionObserver (`opacity-0 translate-y-2` initial → `opacity-100 translate-y-0` on intersect, `transition duration-500 ease-out`, run once). Accept a `delay` prop in ms (applied via inline `style={{ transitionDelay: ... }}`). Use this to stagger the 8 pipeline cards and the fraud case cards.


---

## 5 · Capture wizard — `/verify/*`

Coinbase/Stripe-identity aesthetic. Six routes under `/verify/`, shared layout. User can Back freely; Forward gates on current-step validity.

### 5.1 · Routes (all under `src/app/verify/`)

| Step | Route | Purpose |
|---|---|---|
| — | `verify/page.tsx` | Server redirect to `/verify/doc-type`. |
| 1 | `verify/doc-type/page.tsx` | Select DL (default), Passport disabled, Other disabled. |
| 2 | `verify/id-front/page.tsx` | Capture ID front. 3 modes: File / Webcam / Phone. |
| 3 | `verify/id-back/page.tsx` | Capture ID back. Same 3 modes. |
| 4 | `verify/selfie/page.tsx` | Capture selfie. Webcam primary, file fallback. |
| 5 | `verify/secondary/page.tsx` | Optional secondary doc (PDF/image). "Skip" button present. |
| 6 | `verify/review/page.tsx` | Thumbnails of all captures + "Run Verification" button. |
| — | `verify/processing/page.tsx` | Stripe-grade processing screen — see §6. |

### 5.2 · Wizard shell

- `verify/layout.tsx` — **client component**. Wraps children in `<CaptureProvider>` and `<CaptureWizard>`.
- `CaptureProvider` (`src/components/capture/CaptureProvider.tsx`) — React Context + useReducer. State shape:
  ```ts
  type CaptureState = {
    docType: "driver_license" | null;
    idFront: File | null;
    idBack: File | null;
    selfie: File | null;
    secondaryDoc: File | null;
    transactionState: string | null;           // for ComplianceContext
    notaryCommissionState: string | null;      // for ComplianceContext
    notaryCommissionExpires: string | null;    // ISO date, for ComplianceContext
  };
  ```
  Actions: `SET_DOC_TYPE`, `SET_ID_FRONT`, `SET_ID_BACK`, `SET_SELFIE`, `SET_SECONDARY`, `SET_TRANSACTION_STATE`, `SET_NOTARY_*`, `RESET`. Expose `{ state, dispatch }` via `useCapture()` hook.
- `CaptureWizard` (`src/components/capture/CaptureWizard.tsx`) — outer shell:
  - Sticky slim header with Lucide shield + "Fraud Gauntlet" wordmark (`h-14 border-b border-zinc-200 bg-white`).
  - `<StepIndicator currentStep={...}>` below the header.
  - `{children}` in a max-w-2xl centered container (`py-12 px-6`).
  - Footer row: `Back` (ghost) + dynamic primary button (label per step — "Continue" / "Run Verification" on review).
- `StepIndicator` — 6 numbered circles connected by 1px lines. Active: `bg-emerald-600 text-white`. Completed: emerald check icon inside emerald-50 circle. Future: zinc-300 outline. Circle size `w-8 h-8`.


### 5.3 · Shared capture components (`src/components/capture/`)

- **`Dropzone.tsx`** — native HTML5 drag-drop + click-to-upload. Props: `accept` (MIME string), `onFileSelected(file: File)`, `label` (optional override). States: idle (`border-zinc-200 bg-zinc-50/50`), drag-over (`border-zinc-900 bg-zinc-50`), preview (shows thumbnail for images via `URL.createObjectURL` or file icon+name for PDFs, plus a "Retake" ghost button). Container `aspect-[1.6/1] rounded-xl border-2 border-dashed flex items-center justify-center transition`. No external lib.

- **`WebcamCapture.tsx`** — `navigator.mediaDevices.getUserMedia({ video: { facingMode: "user" | "environment" } })`. Props: `facingMode`, `onCapture(file: File)`, `aspect` (default 1.6 for IDs, 1 for selfie). Render video in the same card frame. Capture button below → draws to offscreen canvas → `canvas.toBlob` → `new File([blob], "capture.jpg", { type: "image/jpeg" })`. On permission denied: render an inline `<Dropzone>` as fallback with a small message "Camera unavailable — upload a photo instead."

- **`MobileHandoff.tsx`** — QR code for cross-device capture:
  - On mount: `const sessionId = crypto.randomUUID()`.
  - Render QR code linking to `/m/${sessionId}/capture?side=front` on same origin. Build QR inline (no library) — use a small embedded SVG QR encoder. If implementing a QR encoder feels large, **acceptable fallback**: render the URL as clickable + a QR placeholder label ("Scan with your phone camera") — full QR handoff becomes a stretch item. Don't let this block other work.
  - Poll `GET /api/session/${sessionId}/status` every 1500ms. When response shows `sides` contains the requested side, fetch the blob via `GET /api/session/${sessionId}/blob?side=X`, convert to `File`, dispatch to wizard state.
  - Supporting routes (see §9): `POST /api/session/[sessionId]/upload?side=X`, `GET /api/session/[sessionId]/status`, `GET /api/session/[sessionId]/blob?side=X`. In-memory `Map<string, Blob>` as storage.

- **`CaptureModeTabs.tsx`** — 3 tabs: "File" / "Webcam" / "Phone". Tab nav `flex gap-2` with active tab `bg-zinc-900 text-white`, inactive `bg-zinc-50 text-zinc-700 hover:bg-zinc-100`. Render active pane below. Common callback `onCapture(file: File)` forwarded from each mode.

### 5.4 · Step pages (concise specs)

**1. `doc-type/page.tsx`** — Heading "What document will you use?" + subtitle "We currently support US driver's licenses." 3 large cards in a vertical stack (`space-y-3`): each `border border-zinc-200 rounded-xl p-5 flex items-center gap-4 cursor-pointer hover:border-zinc-300 transition`. Selected state: `border-emerald-500 bg-emerald-50/30`.
Items:
- `IdCard` icon + "Driver's License" + "Front, back, and barcode verified" — enabled, default selected (dispatches `SET_DOC_TYPE` on mount).
- `BookOpenCheck` icon + "Passport" + "Coming soon" — disabled, small "Coming soon" amber chip on the right.
- `FileText` icon + "Other government ID" + "Coming soon" — disabled.
Footer: "Continue" enabled when `state.docType !== null`, navigates to `/verify/id-front`.

**2. `id-front/page.tsx`** — Heading "Capture the front of your ID". `<CaptureModeTabs>` where on capture: `dispatch({ type: "SET_ID_FRONT", file })`, navigate to `/verify/id-back`.

**3. `id-back/page.tsx`** — Heading "Capture the back of your ID" + subtitle "The barcode on the back is how we cross-check the data on the front." Same CaptureModeTabs. Advance on capture.

**4. `selfie/page.tsx`** — Heading "Take a quick selfie" + subtitle "We'll match this against the photo on your ID." `<WebcamCapture facingMode="user" aspect={1}>` primary. Below: a small "Upload a photo instead" text button that reveals a `<Dropzone accept="image/*">` inline.

**5. `secondary/page.tsx`** — Heading "Add a secondary document (optional)" + subtitle explaining cross-doc verification. `<Dropzone accept="image/*,application/pdf">` + Skip ghost button. "Skip" navigates to `/verify/review` without dispatching.

**6. `review/page.tsx`** — Heading "Review and submit". Grid `grid-cols-2 md:grid-cols-4 gap-3` of thumbnails (ID front, ID back, selfie, secondary if present). Each thumbnail: `aspect-[1.6/1] rounded-lg border overflow-hidden relative` with the `URL.createObjectURL` image + a small label overlay bottom-left with file type. Optional: small "Edit" ghost button top-right of each thumbnail that navigates back to that step. Primary button: "Run Verification →" — on click: build `FormData`, POST to `/api/v1/verify`, on success store response in `sessionStorage[`verification:${result.request_id}`] = JSON.stringify(result)`, navigate to `/verify/processing?requestId=${result.request_id}`. Show a subtle inline loading state on the button (spinner, disabled) while the request is in flight. On error: show a dismissable rose alert panel above the grid with message + retry.


---

## 6 · Processing screen — `/verify/processing` (Stripe-grade)

This screen sells the composed-evidence narrative. Eight checks visibly run, judges see the breadth. The real API call already happened in `/verify/review` — this screen is synchronized theatre with a real verdict in hand.

### 6.1 · Layout
- Full viewport height, centered content, `min-h-[calc(100vh-64px)] flex items-center justify-center px-6`.
- Subtle static radial gradient background: `absolute inset-0 -z-10 bg-[radial-gradient(ellipse_at_center,theme(colors.zinc.100)_0%,transparent_60%)] opacity-50`.
- Centered column, `max-w-md w-full`.

### 6.2 · Hero element — `<ShieldScanner>`

Central Lucide `Shield` icon, ~96px, centered above the content.
- **Breathing:** infinite scale 1 → 1.04 → 1 over 2s, `ease-in-out`. Use a CSS keyframe `@keyframes breathe`.
- **Scanning ring:** an SVG circle (`r=56 cx=64 cy=64 stroke-width=2 stroke={zinc-300}`) wrapping the shield. A second `<circle>` with the same geometry but `stroke={zinc-900}` and `stroke-dasharray="60 240"` rotates continuously (360° over 3s, `linear infinite`). Gives the impression of perpetual scanning.
- **Success state:** ring color morphs to `emerald-500`, the dash completes to full circle (`stroke-dasharray="300 0"` via transition), shield icon does a subtle scale pop (1 → 1.15 → 1 over 400ms with `cubic-bezier(0.34, 1.56, 0.64, 1)`).
- **Failure state:** ring turns `rose-500`, shield shakes horizontally (±2px, 3 cycles, 400ms).

### 6.3 · Status headline — `<StatusText>`

Single line below the shield, `mt-6 text-center text-lg font-semibold text-zinc-700 h-7` (fixed height to prevent layout shift). Cross-fades through these messages as steps advance (200ms fade-out, swap, 200ms fade-in):
1. "Analyzing identity evidence..."
2. "Cross-referencing AAMVA standards..."
3. "Validating against NIST IAL2..."
4. "Composing verdict..."

Cadence: message changes at the 1s / 2s / 3s / 4s marks.

### 6.4 · Check cascade — `<ProcessingAnimation>`

Below the status, a vertical list of 8 rows (`mt-10 space-y-2.5`). Each row is `<ProcessingCheckItem>` — props `icon, label, status: "pending" | "running" | "done"`.

**Row anatomy** (`flex items-center gap-3 h-9`):
- Left: state indicator (28×28 centered).
- Middle: label text.
- Right: (below the label, absolute) — a 1px-tall progress line that sweeps left-to-right as the row transitions into "done".

**Per-state rendering:**
- **Pending:** Lucide icon `w-4 h-4 text-zinc-400` inside an empty-outline circle. Label `text-sm text-zinc-400`.
- **Running:** same icon but `text-zinc-900`. Tiny custom rotating arc spinner instead of the empty circle (SVG: circle + dashed arc, `animate-spin` at 1s).
- **Done:** circle fills `bg-emerald-50 border-emerald-200`, Lucide `Check` icon `w-4 h-4 text-emerald-600` inside, scaled-in via `pop-in` keyframe (0.6 → 1.15 → 1, 300ms, `cubic-bezier(0.34, 1.56, 0.64, 1)`). Label `text-zinc-900`. A 1px progress bar sweeps under the row (`animate-progress-sweep`, 300ms ease-out, width 0 → 100%).


### 6.5 · The 8 checks

| # | Icon | Label |
|---|---|---|
| 1 | `Upload` | Validating upload |
| 2 | `FileText` | Extracting ID fields (OCR) |
| 3 | `FileCheck2` | Checking document authenticity |
| 4 | `QrCode` | Decoding PDF417 barcode |
| 5 | `ScanFace` | Matching face to ID portrait |
| 6 | `SearchX` | Scanning for tampering signals |
| 7 | `GitCompare` | Cross-referencing documents |
| 8 | `Scale` | Applying compliance rules |

### 6.6 · Orchestration

- `useEffect` on mount: steps advance via a chained `setTimeout` sequence.
- Transition cadence per row: `pending → running → done`. Hold "running" 400ms; on "done", fire for 300ms before next row starts.
- Step stagger: new row enters "running" 500ms after the previous row began "running". So steps overlap slightly — gives a cascading feel, not a strict one-at-a-time.
- **Total minimum duration: 4.5 seconds.** Even if the real API call (which already resolved in review step) is instant, we hold the floor.
- When all 8 are "done" AND minimum duration elapsed:
  - Fire success state on `<ShieldScanner>`.
  - `<StatusText>` becomes "Verification complete. Preparing results..."
  - Wait 600ms.
  - `router.push(\`/result/${requestId}\`)`.
- **Failure path:** if the API call stored no result in sessionStorage or returned an error, the processing page (which reads sessionStorage on mount) should fire failure state after ~1.5s: shake the shield, rose ring, status text "Something went wrong — try again?", a primary button "Start over" that resets wizard and returns to `/verify`.

### 6.7 · CSS keyframes to add in `globals.css`

Append under an `@layer utilities` block:

```css
@keyframes breathe { 0%,100% { transform: scale(1); } 50% { transform: scale(1.04); } }
@keyframes scan-rotate { to { transform: rotate(360deg); } }
@keyframes pop-in { 0% { transform: scale(0.6); opacity: 0; } 60% { transform: scale(1.15); opacity: 1; } 100% { transform: scale(1); } }
@keyframes shake-x { 0%,100% { transform: translateX(0); } 20% { transform: translateX(-2px); } 40% { transform: translateX(2px); } 60% { transform: translateX(-2px); } 80% { transform: translateX(2px); } }
@keyframes progress-sweep { from { width: 0%; } to { width: 100%; } }
@keyframes fade-up { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }

.animate-breathe { animation: breathe 2s ease-in-out infinite; }
.animate-scan-rotate { animation: scan-rotate 3s linear infinite; transform-origin: center; }
.animate-pop-in { animation: pop-in 300ms cubic-bezier(0.34, 1.56, 0.64, 1) both; }
.animate-shake-x { animation: shake-x 400ms ease-in-out; }
.animate-progress-sweep { animation: progress-sweep 300ms ease-out both; }
.animate-fade-up { animation: fade-up 500ms ease-out both; }
```


---

## 7 · Result dashboard — `/result/[requestId]`

The authoritative verdict page. Reads the stored `VerificationResult` from sessionStorage and renders a beautiful, scannable report.

### 7.1 · Page shell

- `src/app/result/[requestId]/page.tsx` — client component. Reads `sessionStorage.getItem(\`verification:${requestId}\`)`.
- If missing: render a "Result expired — start a new verification" state with shield icon + small text + "Start verification" CTA.
- Else: `JSON.parse` the result and render `<ResultDashboard verification={...}>`.

### 7.2 · `ResultDashboard` — composition order, `max-w-5xl mx-auto py-12 px-6`

1. `<VerdictHeader />` — verdict + trust score
2. `<CheckCardGrid />` — 5 category cards
3. `<CrossDocPanel />` — only if `checks.cross_doc !== null`
4. `<ExtractedFieldsTable />` — ID fields
5. `<FlagList />` — deduped flag chips (all flags, drill-downable)
6. Footer `<Link>` — "← Run another verification" going to `/`

### 7.3 · `<VerdictHeader>` (`src/components/result/VerdictHeader.tsx`)

Container: verdict-tinted card (`bg-{emerald|amber|rose}-50 border border-{emerald|amber|rose}-200 rounded-2xl p-8`).

Two-column grid:
- **Left column** (`flex flex-col gap-2`):
  - Tiny small-caps row: "VERIFICATION RESULT" + the request_id in mono (`font-mono text-xs text-zinc-500`).
  - Verdict word, **huge**: `text-5xl font-bold text-{emerald|amber|rose}-700 tracking-tight`.
  - Timestamp below in mono: `font-mono text-sm text-zinc-500`.
- **Right column** (centered, `flex items-center`):
  - `<TrustGauge score={trust_score} />`.

### 7.4 · `<TrustGauge>` (`src/components/result/TrustGauge.tsx`)

- Label row: "Trust score" (`text-sm text-zinc-700`) + score in mono (`font-mono text-2xl font-semibold text-zinc-900`).
- Horizontal bar below: shadcn `<Progress>` with bar color driven by `trustScoreBarClass(score)`:
  - `≥ 0.80` → `bg-emerald-500`
  - `0.50–0.79` → `bg-amber-500`
  - `< 0.50` → `bg-rose-500`
- Below bar (mono `text-xs text-zinc-500`): the threshold hint: "Pass ≥ 0.80 · Review 0.50–0.79 · Fail < 0.50".

### 7.5 · `<CheckCardGrid>` and `<CheckCard>`

Grid `grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4`.
Render 5 cards in fixed order: **Face Match · ID Authenticity · Barcode Sync · Cross-Doc · Compliance**.

`<CheckCard>` props: `icon, title, passed, keyStat, flags, dimmed`.
- When `checks.cross_doc === null`, still render the Cross-Doc card with `dimmed={true}` — show a faint state ("Not applicable — no secondary document provided") with a dashed border (`border-dashed`), muted text. This supports the breadth narrative — "capability present, just not invoked here."

Card anatomy:
- Header row (`flex items-center justify-between`): Lucide icon (`w-5 h-5 text-zinc-700`) + title (`font-semibold text-zinc-900`) on the left; tiny pass/fail pill on the right (`bg-emerald-50 text-emerald-700` for passed, `bg-rose-50 text-rose-700` for failed).
- Body (`mt-4`): **keyStat** — one-line summary of the critical metric for that check (see below).
- Footer (`mt-4 flex flex-wrap gap-1.5`): flag chips if `flags.length > 0`.


**keyStat rendering per card:**
- **Face Match:** "similarity <span class='mono'>{similarity.toFixed(2)}</span>" + "threshold <span class='mono'>{threshold.toFixed(2)}</span>" on a second line (`text-xs text-zinc-500`).
- **ID Authenticity:** "authenticity score <span class='mono'>{authenticity.overall_score.toFixed(2)}</span>".
- **Barcode Sync:** if `barcode.decoded`: "front / back match" in green if no BARCODE_DESYNC flag, otherwise "front/back mismatch detected" in rose. Mini table below showing `last_name` from both if desync.
- **Cross-Doc:** if not null: "{fields.length} fields compared" + "pages analyzed: {pages_analyzed}".
- **Compliance:** if `expiration_ok`: "ID valid for {days_to_expiration} more days". If `days_to_expiration < 0`: "ID expired {Math.abs(days_to_expiration)} days ago" in rose. If `null`: "expiration unknown" muted.

### 7.6 · `<CrossDocPanel>` (`src/components/result/CrossDocPanel.tsx`)

Only rendered when `checks.cross_doc !== null`. Full-width card `border border-zinc-200 rounded-xl bg-white p-6`.

Sections in order:
1. **Header:** "Cross-document verification" title + meta `font-mono text-xs text-zinc-500`: "pages analyzed · {pages_analyzed}".
2. **Page-level discrepancies** — only if `page_discrepancies.length > 0`. For each entry: a `<PageDiscrepancyCard>` — two-column card with a rose left border accent:
   - Label: `<span class="font-mono text-xs text-zinc-500">PAGE {page} · {field}</span>`
   - Left col: "Expected (from ID)" caption + mono-boxed value in `bg-zinc-50 rounded p-2 font-mono text-sm`.
   - Right col: "Found on page {page}" caption + mono-boxed value in `bg-rose-50 rounded p-2 font-mono text-sm text-rose-700`.
   - Below both cols: a rule-citation strip with the authority in small-caps and description below. Fetch from the associated flag or from the flags list.
3. **Field matches** — all `fields[]` entries that don't belong to page discrepancies (by field name). Simple table: field name (mono), ID value (mono), doc value (mono), match ✓/✗ (colored).

### 7.7 · `<ExtractedFieldsTable>` (`src/components/result/ExtractedFieldsTable.tsx`)

Two-column table of `checks.id_verification.extracted`.
- Field names in small-caps zinc-500 (`text-xs tracking-wider uppercase`) on left.
- Values in Geist Mono (`font-mono text-sm text-zinc-900`) on right.
- Null values render as `—` in `text-zinc-400`.
- Rows: first_name, last_name, middle_name, dob, id_number (redacted in display: show last 4 only, mask the rest with `•`), expiration, issue_date, address, license_class, issuing_state.

### 7.8 · `<FlagChip>`, `<FlagList>`, `<FlagDrillDown>`

- **`FlagChip`** — small pill showing `flag.code` in Geist Mono + severity-colored background + a tiny small-caps line with `flag.rule.authority` underneath. Clickable; clicking opens `<FlagDrillDown>` modal.
- **`FlagList`** — flattens flags from `checks.face_match.flags`, `checks.id_verification.flags` (and nested: `id_verification.barcode.flags`, `id_verification.authenticity.flags`), `checks.cross_doc?.flags`, `checks.tampering.flags`, `checks.compliance.flags`, then dedupes by `code`. Renders all chips.
- **`FlagDrillDown`** — shadcn `<Dialog>`. Body:
  - Header row: flag.code in large Geist Mono + severity badge.
  - Section "Regulatory authority" — `flag.rule.authority` bold.
  - Section "Section" — `flag.rule.section` italic (when non-null).
  - Section "What this means" — `flag.rule.description` prose.
  - Section "References" — `flag.rule.refs` as a bulleted list, each in small-caps mono.
- Copy "Cite in notary journal" button — copies a short block to clipboard: flag.code + authority + section + ISO timestamp. Uses `navigator.clipboard.writeText`.


---

## 8 · Backend integration — real endpoints

Configure once, hit real backend thereafter.

### 8.1 · Environment
Create `frontend/.env.local`:
```
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
```

### 8.2 · API client (`src/lib/api.ts`)

One file, two functions. Always makes HTTP calls — no fixtures, no mocking, no scenario dispatch.

```typescript
import type { VerificationResult } from "@/types/api";

const BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1";

export class ApiError extends Error {
  constructor(public status: number, public problem: any) {
    super(problem?.detail ?? problem?.title ?? `HTTP ${status}`);
  }
}

export async function verifyUpload(formData: FormData): Promise<VerificationResult> {
  const res = await fetch(`${BASE}/verify`, { method: "POST", body: formData });
  if (!res.ok) {
    let problem: any = {};
    try { problem = await res.json(); } catch {}
    throw new ApiError(res.status, problem);
  }
  return res.json() as Promise<VerificationResult>;
}

export async function checkHealth(): Promise<{ status: string; version: string; env: string }> {
  const res = await fetch(`${BASE}/health`);
  if (!res.ok) throw new ApiError(res.status, await res.json().catch(() => ({})));
  return res.json();
}
```

### 8.3 · Wiring in the wizard

In `verify/review/page.tsx`, build FormData exactly matching the `POST /verify` multipart contract (API_DOCS/01-backend-endpoints.md):

```typescript
const fd = new FormData();
fd.append("selfie", state.selfie!);
fd.append("id_front", state.idFront!);
fd.append("id_back", state.idBack!);
if (state.secondaryDoc) fd.append("secondary_doc", state.secondaryDoc);
if (state.transactionState) fd.append("transaction_state", state.transactionState);
if (state.notaryCommissionState) fd.append("notary_commission_state", state.notaryCommissionState);
if (state.notaryCommissionExpires) fd.append("notary_commission_expires", state.notaryCommissionExpires);

try {
  const result = await verifyUpload(fd);
  sessionStorage.setItem(`verification:${result.request_id}`, JSON.stringify(result));
  router.push(`/verify/processing?requestId=${result.request_id}`);
} catch (e) {
  // show error alert; allow retry
}
```

### 8.4 · Error handling

Backend errors are RFC 7807 `application/problem+json`. `ApiError.problem` carries `{type, title, status, detail, instance, request_id}`. For the review-step error state:
- 422 — show "Upload validation failed: {detail}" in a rose alert, let user retake.
- 503 — show "Verification service unavailable — please try again in a moment" with a retry button.
- Anything else — generic "Something went wrong" with detail.

### 8.5 · Running the backend
Before frontend dev runs, backend must be up:
```bash
cd ../backend && USE_MOCK_VISION=true uv run uvicorn app.main:app --reload --port 8000
```
Check `curl http://localhost:8000/api/v1/health` before starting Next dev server.


---

## 9 · File structure — build exactly this

```
frontend/src/
├── types/
│   └── api.ts                          # AUTO-GENERATED — never edit
├── lib/
│   ├── utils.ts                        # exists (cn helper)
│   ├── api.ts                          # §8.2 — verifyUpload, checkHealth, ApiError
│   └── verdict.ts                      # verdictClasses, severityClasses, trustScoreBarClass, trustScoreTier
├── components/
│   ├── ui/                             # shadcn — exists; add more as needed
│   ├── common/
│   │   └── Reveal.tsx                  # §4.10 IntersectionObserver reveal wrapper
│   ├── layout/
│   │   └── AppShell.tsx                # shared nav shell for non-wizard pages
│   ├── landing/
│   │   ├── Navbar.tsx                  # §4.1
│   │   ├── Hero.tsx                    # §4.2 (includes HeroResultCard)
│   │   ├── HeroResultCard.tsx          # §4.2 the floating product preview
│   │   ├── TrustStrip.tsx              # §4.3
│   │   ├── StatsRow.tsx                # §4.4 (with count-up)
│   │   ├── CountUpNumber.tsx           # reusable count-up number
│   │   ├── PipelineSection.tsx         # §4.5
│   │   ├── PipelineCard.tsx            # one of 8, accepts visual as slot
│   │   ├── HowItWorks.tsx              # §4.6
│   │   ├── FraudCasesSection.tsx       # §4.7
│   │   └── Footer.tsx                  # §4.8
│   ├── capture/
│   │   ├── CaptureProvider.tsx         # §5.2 Context + useReducer
│   │   ├── CaptureWizard.tsx           # §5.2 shell with header, indicator, children, back/next
│   │   ├── StepIndicator.tsx           # §5.2
│   │   ├── CaptureModeTabs.tsx         # §5.3
│   │   ├── Dropzone.tsx                # §5.3 native DnD, no libs
│   │   ├── WebcamCapture.tsx           # §5.3 getUserMedia + canvas
│   │   └── MobileHandoff.tsx           # §5.3 QR + session polling
│   ├── processing/
│   │   ├── ShieldScanner.tsx           # §6.2
│   │   ├── StatusText.tsx              # §6.3
│   │   ├── ProcessingAnimation.tsx     # §6.4–§6.6
│   │   └── ProcessingCheckItem.tsx     # §6.4
│   └── result/
│       ├── VerdictHeader.tsx           # §7.3
│       ├── TrustGauge.tsx              # §7.4
│       ├── CheckCardGrid.tsx           # §7.5
│       ├── CheckCard.tsx               # §7.5
│       ├── CrossDocPanel.tsx           # §7.6
│       ├── PageDiscrepancyCard.tsx     # §7.6 inner component
│       ├── ExtractedFieldsTable.tsx    # §7.7
│       ├── FlagChip.tsx                # §7.8
│       ├── FlagList.tsx                # §7.8
│       ├── FlagDrillDown.tsx           # §7.8
│       └── ResultDashboard.tsx         # §7.2
└── app/
    ├── layout.tsx                      # MODIFY — body uses Geist fonts, global CSS
    ├── globals.css                     # MODIFY — add §6.7 keyframes, smooth-scroll, shadcn theme intact
    ├── page.tsx                        # REWRITE — full landing per §4
    ├── verify/
    │   ├── layout.tsx                  # §5.2 CaptureProvider + CaptureWizard
    │   ├── page.tsx                    # redirect to /verify/doc-type
    │   ├── doc-type/page.tsx
    │   ├── id-front/page.tsx
    │   ├── id-back/page.tsx
    │   ├── selfie/page.tsx
    │   ├── secondary/page.tsx
    │   ├── review/page.tsx
    │   └── processing/page.tsx
    ├── result/
    │   └── [requestId]/page.tsx
    ├── m/
    │   └── [sessionId]/
    │       └── capture/page.tsx        # mobile-side QR landing page (Phase 5 stretch)
    └── api/
        └── session/
            └── [sessionId]/
                ├── upload/route.ts     # POST blob ?side=
                ├── status/route.ts     # GET { sides: [] }
                └── blob/route.ts       # GET ?side= → blob
```


---

## 10 · Build order — execute in this sequence

Each numbered step = one logical commit. Do not skip; do not jump ahead.

### Step 0 · Pre-flight (10 min)
1. Read `frontend/AGENTS.md`. Note Next 16 warnings.
2. Read every file in `API_DOCS/` (all six).
3. `ls API_DOCS/changelog/` — read any entry where frontmatter `affects:` contains `frontend`.
4. Confirm backend is runnable: `cd ../backend && uv sync`. If it fails, stop and ask.
5. Start backend in a separate terminal: `cd ../backend && USE_MOCK_VISION=true uv run uvicorn app.main:app --reload --port 8000`.
6. Verify: `curl http://localhost:8000/api/v1/health` returns `{"status":"ok",...}`. If not, stop and ask.

### Step 1 · Foundations (20 min)
1. Generate types: `cd ../backend && uv run python scripts/export_ts_types.py > ../frontend/src/types/api.ts`. Verify `VerificationResult`, `Flag`, `Verdict`, `PageDiscrepancy` are present.
2. Create `frontend/.env.local` with `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1`.
3. Modify `src/app/globals.css`: keep shadcn theme intact, add `html { scroll-behavior: smooth; }` and the 6 keyframes + utility classes from §6.7.
4. Modify `src/app/layout.tsx`: fix the `metadata` to `{ title: "Fraud Gauntlet — Notary-grade ID verification", description: "Eight independent checks. Every flag cites its regulatory authority." }`. Keep Geist fonts. Remove any unused classes.
5. Create `src/lib/api.ts` per §8.2.
6. Create `src/lib/verdict.ts` with the helpers described in §7.4.
7. Create `src/components/common/Reveal.tsx`.
8. Commit: `feat(fe): foundations — types, api client, globals, reveal`.

### Step 2 · Landing page (90 min)
Implement §4 fully:
1. Build `Navbar`, `Footer`, `Hero` (including `HeroResultCard`), `TrustStrip`, `StatsRow` (with `CountUpNumber`), `PipelineSection` (with `PipelineCard` and the 8 mini-visuals), `HowItWorks`, `FraudCasesSection`.
2. Rewrite `src/app/page.tsx` to compose them in order.
3. Test: load `/`, scroll through entire page, verify reveal animations fire once, count-up works on scroll, navbar backdrop kicks in past hero, smooth-scroll works from "See how it works" link.
4. Commit: `feat(fe): landing page`.

### Step 3 · Capture wizard plumbing (30 min)
1. Build `CaptureProvider`, `CaptureWizard`, `StepIndicator`, `Dropzone`, `WebcamCapture`.
2. Build `CaptureModeTabs` (File/Webcam/Phone — Phone uses a stub `<MobileHandoff>` that just renders a "Scan with phone — coming soon" placeholder for now).
3. Create `src/app/verify/layout.tsx` wrapping children in provider + shell.
4. Create `src/app/verify/page.tsx` that redirects to `/verify/doc-type`.
5. Commit: `feat(fe): capture wizard shell and shared components`.


### Step 4 · Wizard step pages (60 min)

Implement all six routes under `src/app/verify/`. Each page is a client component that reads state from `useCapture()`, dispatches on input, and tells the parent wizard which button label + next-route to render.

1. Build step 1 `doc-type/page.tsx` first — simplest, validates the provider wiring.
2. Build step 2 `id-front/page.tsx` — first real capture, validates `CaptureModeTabs` + `Dropzone` + `WebcamCapture` together.
3. Build step 3 `id-back/page.tsx` — near-copy of step 2 with a different state slot and subtitle.
4. Build step 4 `selfie/page.tsx` — webcam-primary variant (`facingMode="user"`, `aspect={1}`); fallback dropzone revealed via a "Upload a photo instead" link.
5. Build step 5 `secondary/page.tsx` — Dropzone (`accept="image/*,application/pdf"`) + "Skip" ghost button.
6. Build step 6 `review/page.tsx` — thumbnails grid, `FormData` assembly, `verifyUpload()` call, `sessionStorage.setItem(\`verification:${result.request_id}\`, JSON.stringify(result))`, navigate to `/verify/processing?requestId=…`. Inline loading state on the submit button. Error panel above the grid on failure with a retry affordance.
7. Smoke-test the full flow: land on `/verify`, click through every step, confirm that at the end of review you land on `/verify/processing?requestId=<uuid>` with a real `VerificationResult` in sessionStorage.
8. Commit: `feat(fe): capture wizard step pages`.

**Gotchas:**
- On step mount, if state already has a file for that slot (user came back via Back), show it in the preview — don't blank the dropzone.
- `File.type` isn't always populated; fall back to extension sniffing for thumbnails.
- On `verifyUpload`, do NOT set the `Content-Type` header yourself — the browser sets the multipart boundary. Just pass `FormData` as `body`.

### Step 5 · Processing screen (60 min)

Implement §6 fully.

1. Append the keyframes + utility classes to `globals.css` (if not already done in Step 1).
2. Build `ShieldScanner.tsx` — pure SVG + CSS. Props: `state: "scanning" | "success" | "failure"`. No JS animation loops; drive everything with class toggles.
3. Build `StatusText.tsx` — cross-fade on prop change via two absolutely-positioned spans, opacity transitions (200ms out, 200ms in). Fixed container height to prevent layout shift.
4. Build `ProcessingCheckItem.tsx` — renders the correct visual for each of `pending | running | done`, including the 1px progress sweep that fires on the transition to `done`.
5. Build `ProcessingAnimation.tsx` — orchestrator. `useEffect` with a chained `setTimeout` sequence that advances through the 8 rows (500ms stagger between row activations, 400ms hold per row). Track `currentStep` + `isComplete`. Guard re-entry with a `useRef(false)` one-shot. Clean up all timers on unmount. Fire `onComplete` exactly once when both the minimum-duration floor (4.5s) and the cascade have finished.
6. Build `src/app/verify/processing/page.tsx` — client component. `useSearchParams().get("requestId")` reads the id. Reads `sessionStorage.getItem(\`verification:${requestId}\`)`. If missing or JSON-parse fails → fire failure state after 1.5s with a "Start over" CTA. Otherwise render `<ShieldScanner>` + `<StatusText>` + `<ProcessingAnimation onComplete={() => router.push(\`/result/${requestId}\`)}>`.
7. Test: seed sessionStorage manually, navigate to `/verify/processing?requestId=fake`, watch the 4.5s cascade complete, confirm navigation fires exactly once. Clear sessionStorage, reload — confirm failure path with "Start over" button.
8. Commit: `feat(fe): processing animation`.

**Gotchas:**
- Do NOT use React-18/19 StrictMode double-effect as a trigger — guard with the ref, or the cascade double-fires.
- If the user hits browser Back mid-cascade, the effect cleanup MUST cancel pending timers. Otherwise you get a phantom navigation after they've left the page.
- Safari needs `playsInline` AND `muted` + `autoPlay` on any video elements that render during the page.

### Step 6 · Result dashboard (75 min)

Implement §7 fully.

1. Build `lib/verdict.ts` helpers if not already present from Step 1: `verdictClasses`, `severityClasses`, `trustScoreBarClass`, `trustScoreTier`.
2. Build atoms: `FlagChip.tsx`, `FlagDrillDown.tsx`, `TrustGauge.tsx`, `ExtractedFieldsTable.tsx`.
3. Build molecules: `CheckCard.tsx`, `CheckCardGrid.tsx`, `PageDiscrepancyCard.tsx`, `CrossDocPanel.tsx`, `FlagList.tsx`, `VerdictHeader.tsx`.
4. Build `ResultDashboard.tsx` composing everything per §7.2.
5. Build `src/app/result/[requestId]/page.tsx` — client component. Read sessionStorage, parse, render dashboard. On missing/invalid, render the "Result expired" fallback state with a "Start a verification" CTA linking to `/`.
6. **End-to-end test against the real backend** (keep `USE_MOCK_VISION=true`):
   - Start backend in a separate terminal (see §8.5).
   - Navigate `/` → Start verification → step through with real sample images (any JPGs you have will do) → watch processing cascade → land on result.
   - Click a flag chip; verify drill-down opens with authority + section + description + refs.
   - Refresh the result page; verify graceful "expired" fallback.
   - Click "Run another verification" — confirm you land back on `/` with no stuck state.
7. Commit: `feat(fe): result dashboard`.

**Gotchas:**
- The `dimmed` state for a null `checks.cross_doc` card is a distinct visual (dashed border, muted content) — not `opacity: 0.6`.
- `ExtractedFieldsTable` must redact `id_number` in the UI: show only the last 4 characters, mask the rest with `•` (keep Geist Mono styling so widths line up).
- `FlagList` dedupes by `code` via a `Map<string, Flag>`; last-write-wins is fine since every instance of a code carries the same rule.
- "Cite in notary journal" copy-to-clipboard — guard with `if (typeof window !== 'undefined' && navigator.clipboard)` before calling; not all browsers expose it in insecure contexts.

### Step 7 · Mobile handoff + polish (60 min)

Stretch but worth shipping. If Step 6's smoke test passes and you're within budget, do this. If not, ship without it and log the deferral in the changelog.

1. **Mobile handoff server routes** (in-memory Map as storage):
   - `src/app/api/session/[sessionId]/upload/route.ts` — `POST` with `?side=X` query (`front | back | selfie`), body is the raw blob. Stores in module-level `Map<string, { [side: string]: Blob }>`.
   - `src/app/api/session/[sessionId]/status/route.ts` — `GET` returns `{ sides: string[] }` listing which sides the session has received.
   - `src/app/api/session/[sessionId]/blob/route.ts` — `GET ?side=X` returns the stored blob with the correct `Content-Type`.
   - `src/app/m/[sessionId]/capture/page.tsx` — mobile-optimized capture page with `<WebcamCapture facingMode="environment">`. On capture, POST to the upload route, show a success screen ("You can close this tab now — the desktop will pick up automatically.").
2. **Inline QR encoder** inside `MobileHandoff.tsx` — a small SVG-based QR generator (≈80 lines). If building one from scratch feels like a detour, **acceptable fallback**: render the URL as a clickable link with a "Scan this URL with your phone camera" caption, and log the deferral in the outgoing changelog. Do not introduce a QR library.
3. **Polish pass:**
   - Walk every page. Anything cramped → +4px. Anything visually lost → +8px.
   - Confirm smooth-scroll from hero "See how it works" works.
   - Confirm reveal animations only fire once per page view.
   - Tablet (≥768px): wizard must be usable. Demo is primarily laptop but reviewer-on-iPad shouldn't see brokenness.
   - Cross-browser webcam smoke: both Chromium and Safari (Safari needs `playsInline`).
4. `npm run build` — every error and warning fixed. Ship must be clean.
5. Commit: `feat(fe): mobile handoff, polish, clean production build`.

### Step 8 · Final smoke + changelog (15 min)

1. **Full stack smoke** in one session:
   - Terminal 1: `cd backend && USE_MOCK_VISION=true uv run uvicorn app.main:app --reload --port 8000`.
   - Terminal 2: `cd frontend && npm run dev`.
   - Browser: full flow `/` → verify → processing → result.
   - DevTools Network: confirm `POST /api/v1/verify` fires and `X-Request-ID` is echoed.
2. **Write outgoing changelog** at `API_DOCS/changelog/<UTC-timestamp>-frontend-claude-initial-ship.md`:
   ```markdown
   ---
   author: frontend-claude
   type: heads-up
   affects: [backend, vision]
   refs: [2026-04-12-0900-backend-claude-v0.5.0-real-vision-bridge.md]
   date: <ISO UTC timestamp>
   ---

   ## Summary
   Frontend v0.1 shipped — landing, six-step capture wizard, Stripe-grade processing animation, result dashboard with flag drill-downs.

   ## Details
   - `POST /api/v1/verify` wired end-to-end; all optional compliance context fields exposed in the wizard.
   - Every rendered flag routes through a drill-down dialog showing `rule.authority`, `rule.section`, `rule.description`, `rule.refs`.
   - Cross-doc `page_discrepancies` rendered as side-by-side Salone v. Stovall visual.
   - Known deferrals: [list any — e.g. "QR handoff shows URL placeholder; real encoder deferred"].
   ```
3. Final commit: `chore(fe): smoke-test pass, outgoing changelog`.

---

## 11 · Testing checklist — before the build is "done"

- [ ] `npm run build` — zero errors, zero warnings.
- [ ] `npm run dev` — zero console errors on any page.
- [ ] `src/types/api.ts` exists and has `VerificationResult`, `Flag`, `Verdict`, `PageDiscrepancy`, `ComplianceResult`.
- [ ] Landing `/` — all 8 sections render; reveal animations fire once; stat count-up works on scroll; navbar backdrop-blur activates past hero; smooth-scroll works from "See how it works."
- [ ] Hero result card cycles one of three check rows every ~8 seconds.
- [ ] `/verify` redirects to `/verify/doc-type`.
- [ ] All six wizard steps load; Back preserves state; Forward gates on required input.
- [ ] Dropzone accepts drag-drop AND click-to-upload.
- [ ] Webcam capture works in Chromium AND Safari.
- [ ] Webcam permission-denied falls back to inline Dropzone with clear messaging.
- [ ] Secondary doc Skip works — does not dispatch.
- [ ] Review submits to `POST /api/v1/verify` — confirm in Network tab.
- [ ] Processing: 4.5s cascade completes, 4 status messages cross-fade correctly, navigation fires exactly once.
- [ ] Result renders: VerdictHeader, CheckCardGrid (5 cards, Cross-Doc `dimmed` when null), CrossDocPanel (when present), ExtractedFieldsTable, FlagList.
- [ ] Every flag chip opens drill-down with authority + section + description + refs.
- [ ] Refresh on result page shows graceful "Result expired" fallback.
- [ ] `curl http://localhost:8000/api/v1/health` returns 200.
- [ ] Outgoing changelog entry exists in `API_DOCS/changelog/`.
- [ ] All commits follow `feat(fe): <scope>` or `chore(fe): …` convention.

---

## 12 · Known limitations & scope guardrails

- No authentication, user accounts, or session persistence beyond sessionStorage. Every page refresh after result view is ephemeral.
- Mobile handoff storage is in-memory on the Next server process — not durable, not distributed, not production-ready.
- DIY QR encoder supports standard ASCII URLs under ~40 chars. If the session URL is longer, the encoder may need tuning — acceptable to fall back to a clickable link.
- No accessibility audit beyond shadcn/Radix defaults (keyboard navigation, focus rings). No screen-reader audit.
- No i18n, no analytics, no error tracking.
- `sessionStorage` is ~5 MB — the stored `VerificationResult` is well under this. Do not store file blobs there.

---

## 13 · When something isn't right — stop and ask

- **Type generation fails** → `uv sync` in `../backend` probably wasn't run, or Python 3.11+ is missing. Don't work around it.
- **Backend returns 503 on `/verify`** → vision service unreachable AND `USE_MOCK_VISION` is false. Flip it to `true` in `backend/.env` and restart.
- **Backend returns 422 with an unfamiliar field name** → a schema drift; read `API_DOCS/changelog/` for a `heads-up` entry you missed. Regenerate types.
- **shadcn `add` fails** → registry rename; check their docs. Don't invent a replacement.
- **`npm run build` flags an unfamiliar warning** → do NOT silence it. Ask.

---

**Ship it.**
