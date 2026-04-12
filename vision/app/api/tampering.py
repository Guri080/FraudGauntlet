"""`POST /tampering` — photo-swap / region-paste detection.

╔═══════════════════════════════════════════════════════════════════════╗
║  ⚠️  ⚠️  ⚠️   TEMPORARY PASS-THROUGH STUB   ⚠️  ⚠️  ⚠️               ║
║                                                                       ║
║  This is NOT real tampering detection. It always returns              ║
║  `passed=True` with low ELA / edge-seam scores and an empty flags     ║
║  list. A **photo-swap attack** — one of our North-Star demo fraud     ║
║  cases per CLAUDE.md §1 — WILL NOT BE CAUGHT by this file.            ║
║                                                                       ║
║  DO NOT ship to a real demo or production without replacing this.     ║
║  It exists only so `backend/scripts/scan.py` can run end-to-end       ║
║  while teammate B's real tampering ML is still being built.           ║
║                                                                       ║
║  The backend calls `/tampering` as one of five parallel vision        ║
║  requests per `POST /verify`. A 404 here 503s the whole verify        ║
║  pipeline, so some response is needed during development even if      ║
║  the underlying ML isn't ready yet.                                   ║
║                                                                       ║
║  ─────── Replacement checklist for teammate B ─────────────           ║
║  1. Read the multipart `file` (image of the ID front).                ║
║  2. Run real tampering signals:                                       ║
║       - Error Level Analysis (ELA) on the portrait region —           ║
║         pasted photos compress differently than the surrounding       ║
║         card substrate; JPEG ghosts appear at the paste boundary.     ║
║       - Edge-seam detection (Canny + morphological ops) around the    ║
║         portrait bbox to find unnatural rectangular discontinuities.  ║
║       - EXIF metadata anomalies (double-save, missing camera info)    ║
║         as a weak additional signal.                                  ║
║       - Face-region localization so `photo_region_bbox` can point     ║
║         at the suspect rectangle for the frontend to highlight.       ║
║  3. Return `TamperingResponse(passed, confidence, ela_score,          ║
║     edge_seam_score, photo_region_bbox, flags=[...])`.                ║
║  4. Emit raw flag code STRINGS in `flags` — never decorated           ║
║     `Flag` objects (backend attaches citations via `attach_rule()`).  ║
║  5. Valid raw codes (see `API_DOCS/04-flag-codes.md`):                ║
║       - PHOTO_SWAP_SUSPECTED (hard flag — both ELA + edge-seam high)  ║
║       - ELA_ANOMALY (soft — ELA alone elevated)                       ║
║       - EDGE_SEAM_DETECTED (soft — edge-seam classifier positive)     ║
║  6. `ela_score` and `edge_seam_score` both ∈ [0,1]; higher = more     ║
║     suspicious. `photo_region_bbox` = [x, y, w, h] or null.           ║
║  7. Wrap CPU-bound work in `asyncio.to_thread` — don't block the      ║
║     event loop.                                                       ║
║                                                                       ║
║  Contract source of truth: `backend/app/schemas/tampering.py` →       ║
║  `TamperingResult`. Response must pass `TamperingResult.              ║
║  model_validate(your_dict)` on the backend side or the pipeline       ║
║  will 503.                                                            ║
║                                                                       ║
║  ─────── Removal signal ────────────────────────────────────          ║
║  When you ship real tampering ML, delete this entire file's body      ║
║  and replace. Also remove the `# stub; teammate B to replace` tag     ║
║  from `vision/app/main.py`, and drop the corresponding warning from   ║
║  `API_DOCS/changelog/2026-04-12-1930-backend-claude-scan-script.md`.  ║
║                                                                       ║
║  Introduced in: commit alongside `backend/scripts/scan.py` by         ║
║  backend-claude, 2026-04-12.                                          ║
╚═══════════════════════════════════════════════════════════════════════╝
"""

from __future__ import annotations

from fastapi import APIRouter, File, UploadFile
from pydantic import BaseModel

router = APIRouter()


class TamperingResponse(BaseModel):
    passed: bool
    confidence: float
    ela_score: float
    edge_seam_score: float
    photo_region_bbox: list[int] | None = None
    flags: list[str]


@router.post("/tampering", response_model=TamperingResponse)
async def tampering(file: UploadFile = File(...)) -> TamperingResponse:
    """⚠️ STUB — see module docstring. Always returns "looks untampered"."""
    await file.read()
    # TODO(teammate B): replace with real ELA + edge-seam detection.
    # Until then, PHOTO_SWAP_SUSPECTED will NEVER fire from this endpoint —
    # the fraud signal our demo is built around is silently disabled here.
    return TamperingResponse(
        passed=True,
        confidence=0.9,
        ela_score=0.15,
        edge_seam_score=0.12,
        photo_region_bbox=None,
        flags=[],
    )
