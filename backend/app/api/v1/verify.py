"""`POST /api/v1/verify` — master verification pipeline.

Thin: parses multipart, saves to a per-request tempdir, calls the
orchestrator, returns a `VerificationResult`. All business logic lives
downstream.
"""

from __future__ import annotations

import tempfile
from datetime import date
from pathlib import Path
from typing import cast

from fastapi import APIRouter, File, Form, UploadFile

from app.deps import SettingsDep, VisionClientDep
from app.schemas import ComplianceContext, VerificationResult
from app.services.orchestrator import run_verification
from app.utils.uploads import save_uploads_to_tmp

router = APIRouter()


@router.post("/verify", response_model=VerificationResult)
async def verify(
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
        return await run_verification(
            selfie=cast(Path, paths["selfie"]),
            id_front=cast(Path, paths["id_front"]),
            id_back=cast(Path, paths["id_back"]),
            secondary_doc=paths.get("secondary_doc"),
            context=ctx,
            vision=vision,
        )
