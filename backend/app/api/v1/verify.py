"""`POST /api/v1/verify` — master verification pipeline.

Thin: parses multipart, saves to a per-request tempdir, calls the
orchestrator, optionally persists the result + media, returns the
`VerificationResult` unchanged.

Persistence is opt-in via `settings.store_verifications`. When enabled,
the full `VerificationResult` is saved to SQLite (redacted per
`settings.redact_stored_pii`) along with the raw media bytes
(if `settings.store_media`). The live response is never altered.
"""

from __future__ import annotations

import mimetypes
import tempfile
from datetime import date
from pathlib import Path
from typing import cast

from fastapi import APIRouter, File, Form, Request, UploadFile

from app.core.security import redact_verification_result
from app.db.store import save_verification
from app.deps import SettingsDep, VisionClientDep
from app.schemas import ComplianceContext, VerificationResult
from app.services.orchestrator import run_verification
from app.utils.uploads import save_uploads_to_tmp

router = APIRouter()


def _read_media(paths: dict[str, Path | None]) -> tuple[dict[str, bytes], dict[str, str]]:
    blobs: dict[str, bytes] = {}
    mimes: dict[str, str] = {}
    for field, p in paths.items():
        if p is None:
            continue
        blobs[field] = p.read_bytes()
        mime, _ = mimetypes.guess_type(p.name)
        mimes[field] = mime or "application/octet-stream"
    return blobs, mimes


@router.post("/verify", response_model=VerificationResult)
async def verify(
    request: Request,
    vision: VisionClientDep,
    settings: SettingsDep,
    selfie: UploadFile = File(...),
    id_front: UploadFile = File(...),
    id_back: UploadFile = File(...),
    secondary_doc: UploadFile | None = File(default=None),
    transaction_state: str | None = Form(default=None),
    notary_commission_state: str | None = Form(default=None),
    notary_commission_expires: date | None = Form(default=None),
) -> VerificationResult:
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        paths = await save_uploads_to_tmp(
            tmpdir,
            settings.max_upload_mb,
            selfie=selfie,
            id_front=id_front,
            id_back=id_back,
            secondary_doc=secondary_doc,
        )
        ctx = ComplianceContext(
            transaction_state=transaction_state,
            notary_commission_state=notary_commission_state,
            notary_commission_expires=notary_commission_expires,
        )
        result = await run_verification(
            selfie=cast(Path, paths["selfie"]),
            id_front=cast(Path, paths["id_front"]),
            id_back=cast(Path, paths["id_back"]),
            secondary_doc=paths.get("secondary_doc"),
            context=ctx,
            vision=vision,
        )

        # Persist while the tempdir is still alive (bytes must be read now).
        db = getattr(request.app.state, "db", None)
        if settings.store_verifications and db is not None:
            media_blobs: dict[str, bytes] = {}
            media_mimes: dict[str, str] = {}
            if settings.store_media:
                media_blobs, media_mimes = _read_media(paths)
            stored_result = (
                redact_verification_result(result) if settings.redact_stored_pii else result
            )
            await save_verification(
                db,
                result=stored_result,
                media=media_blobs or None,
                media_mimes=media_mimes or None,
                retention_hours=settings.verification_retention_hours,
                redacted=settings.redact_stored_pii,
            )

        return result
