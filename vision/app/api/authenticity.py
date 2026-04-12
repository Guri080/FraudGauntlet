"""`POST /authenticity` — ID authenticity heuristics.

╔═══════════════════════════════════════════════════════════════════════╗
║  ⚠️  ⚠️  ⚠️   TEMPORARY PASS-THROUGH STUB   ⚠️  ⚠️  ⚠️               ║
║                                                                       ║
║  This is NOT real authenticity detection. It always returns           ║
║  `overall_score=0.9` with an empty flags list. A tampered or fake     ║
║  ID will be silently reported as "looks genuine" by this file.        ║
║                                                                       ║
║  DO NOT ship to a real demo or production without replacing this.     ║
║  It exists only so `backend/scripts/scan.py` can run end-to-end       ║
║  while teammate B's real authenticity ML is still being built.        ║
║                                                                       ║
║  The backend calls `/authenticity` as one of five parallel vision     ║
║  requests per `POST /verify`. A 404 here 503s the whole verify        ║
║  pipeline, so some response is needed during development even if      ║
║  the underlying ML isn't ready yet.                                   ║
║                                                                       ║
║  ─────── Replacement checklist for teammate B ─────────────           ║
║  1. Read the multipart files `id_front` and `id_back`.                ║
║  2. Run real heuristics:                                              ║
║       - Font / typography comparison vs. state templates              ║
║       - Field-format regex validation (license number format,         ║
║         date formats, etc.)                                           ║
║       - Layout / bounding-box drift from canonical template           ║
║       - Security-feature detection (hologram, microprint)             ║
║       - ID-type detection (is this even a government photo ID?)       ║
║  3. Return `AuthenticityResponse(overall_score, flags=[...])`.        ║
║  4. Emit raw flag code STRINGS in `flags` — never decorated           ║
║     `Flag` objects (backend attaches citations via `attach_rule()`).  ║
║  5. Valid raw codes (see `API_DOCS/04-flag-codes.md`):                ║
║       - FONT_INCONSISTENCY                                            ║
║       - FIELD_FORMAT_INVALID                                          ║
║       - LAYOUT_DRIFT                                                  ║
║       - SECURITY_FEATURE_MISSING                                      ║
║       - ID_TYPE_UNSUPPORTED                                           ║
║  6. `overall_score` ∈ [0,1]; higher = more likely genuine.            ║
║  7. Wrap CPU-bound work in `asyncio.to_thread` — don't block the      ║
║     event loop (parallel requests are real here).                     ║
║                                                                       ║
║  Contract source of truth: `backend/app/schemas/id_doc.py` →          ║
║  `AuthenticityScore`. Response must pass `AuthenticityScore.          ║
║  model_validate(your_dict)` on the backend side or the pipeline       ║
║  will 503.                                                            ║
║                                                                       ║
║  ─────── Removal signal ────────────────────────────────────          ║
║  When you ship real authenticity, delete this entire file's body      ║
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


class AuthenticityResponse(BaseModel):
    overall_score: float
    flags: list[str]


@router.post("/authenticity", response_model=AuthenticityResponse)
async def authenticity(
    id_front: UploadFile = File(...),
    id_back: UploadFile = File(...),
) -> AuthenticityResponse:
    """⚠️ STUB — see module docstring. Always returns "looks genuine"."""
    # Drain the uploads so the multipart parser is happy. Real impl would
    # read bytes into OpenCV/Pillow and run heuristics.
    await id_front.read()
    await id_back.read()
    # TODO(teammate B): replace with real font/layout/security-feature ML.
    # Until then, this lies about every ID being authentic.
    return AuthenticityResponse(overall_score=0.9, flags=[])
