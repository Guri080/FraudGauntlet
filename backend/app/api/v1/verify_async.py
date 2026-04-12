"""Async (polling) variant of `POST /verify`.

Flow:
  1. `POST /verify/async` — client uploads multipart; we copy the bytes
     into a persistent tempdir, enqueue a background task, and return
     `{job_id, status: "pending"}` immediately.
  2. `GET  /verify/jobs/{job_id}` — client polls. While pending: 200 with
     `{status: "pending"}`. On success: 200 with the full
     `VerificationResult` under `{status: "done", result: ...}`. On
     failure: 200 with `{status: "error", error: {...}}` so the client
     can distinguish "still working" from "gave up".

This avoids the frontend holding a 30+ second HTTP connection open while
vision crunches OCR/face-match — which was causing `VisionUnavailable`
503s whenever the backend's own vision_timeout fired before vision
responded.
"""

from __future__ import annotations

import asyncio
import mimetypes
import shutil
import tempfile
from datetime import date
from pathlib import Path
from typing import cast
from uuid import UUID

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel

from app.core.errors import DomainError
from app.core.logging import get_logger
from app.core.security import redact_verification_result
from app.db.store import save_verification
from app.deps import SettingsDep, VisionClientDep
from app.schemas import ComplianceContext, VerificationResult
from app.services.jobs import Job, JobStore
from app.services.orchestrator import run_verification
from app.services.vision_client import VisionClient
from app.utils.uploads import save_uploads_to_tmp

router = APIRouter()
logger = get_logger("api.verify_async")


class JobStartResponse(BaseModel):
    job_id: UUID
    status: str = "pending"


class JobErrorBody(BaseModel):
    status: int
    code: str
    detail: str


class JobStatusResponse(BaseModel):
    job_id: UUID
    status: str  # "pending" | "done" | "error"
    result: VerificationResult | None = None
    error: JobErrorBody | None = None


def _get_store(request: Request) -> JobStore:
    store = getattr(request.app.state, "job_store", None)
    if store is None:
        store = JobStore()
        request.app.state.job_store = store
    return cast(JobStore, store)


def _read_media(paths: dict[str, Path | None]) -> tuple[dict[str, bytes], dict[str, str]]:
    blobs: dict[str, bytes] = {}
    mimes: dict[str, str] = {}
    for field_name, p in paths.items():
        if p is None:
            continue
        blobs[field_name] = p.read_bytes()
        mime, _ = mimetypes.guess_type(p.name)
        mimes[field_name] = mime or "application/octet-stream"
    return blobs, mimes


async def _run_job(
    *,
    app_state: object,
    store: JobStore,
    job: Job,
    workdir: Path,
    paths: dict[str, Path | None],
    context: ComplianceContext,
    vision: VisionClient,
    store_verifications: bool,
    store_media: bool,
    redact_stored_pii: bool,
    retention_hours: int,
) -> None:
    try:
        result = await run_verification(
            selfie=cast(Path, paths["selfie"]),
            id_front=cast(Path, paths["id_front"]),
            id_back=cast(Path, paths["id_back"]),
            secondary_doc=paths.get("secondary_doc"),
            context=context,
            vision=vision,
        )

        db = getattr(app_state, "db", None)
        if store_verifications and db is not None:
            media_blobs: dict[str, bytes] = {}
            media_mimes: dict[str, str] = {}
            if store_media:
                media_blobs, media_mimes = _read_media(paths)
            stored_result = redact_verification_result(result) if redact_stored_pii else result
            await save_verification(
                db,
                result=stored_result,
                media=media_blobs or None,
                media_mimes=media_mimes or None,
                retention_hours=retention_hours,
                redacted=redact_stored_pii,
            )

        store.mark_done(job, result)
    except DomainError as exc:
        logger.warning(
            "verify_job_failed",
            job_id=str(job.id),
            code=exc.__class__.__name__,
            detail=exc.detail,
        )
        store.mark_error(
            job,
            status=exc.status_code,
            detail=exc.detail,
            code=exc.__class__.__name__,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("verify_job_crashed", job_id=str(job.id))
        store.mark_error(
            job,
            status=500,
            detail=str(exc) or "verification failed",
            code="InternalError",
        )
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


@router.post("/verify/async", response_model=JobStartResponse)
async def verify_async(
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
) -> JobStartResponse:
    # Persistent tempdir — NOT a context manager — because the background
    # task owns cleanup (see `_run_job`'s finally).
    workdir = Path(tempfile.mkdtemp(prefix="fg-verify-"))
    paths = await save_uploads_to_tmp(
        workdir,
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

    store = _get_store(request)
    job = await store.create()
    job.task = asyncio.create_task(
        _run_job(
            app_state=request.app.state,
            store=store,
            job=job,
            workdir=workdir,
            paths=paths,
            context=ctx,
            vision=vision,
            store_verifications=settings.store_verifications,
            store_media=settings.store_media,
            redact_stored_pii=settings.redact_stored_pii,
            retention_hours=settings.verification_retention_hours,
        )
    )
    logger.info("verify_job_started", job_id=str(job.id))
    return JobStartResponse(job_id=job.id)


@router.get("/verify/jobs/{job_id}", response_model=JobStatusResponse)
async def verify_job_status(request: Request, job_id: UUID) -> JobStatusResponse:
    store = _get_store(request)
    job = store.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job not found or expired")

    if job.status == "done":
        return JobStatusResponse(job_id=job.id, status="done", result=job.result)
    if job.status == "error":
        return JobStatusResponse(
            job_id=job.id,
            status="error",
            error=JobErrorBody(
                status=job.error_status or 500,
                code=job.error_code or "InternalError",
                detail=job.error_detail or "verification failed",
            ),
        )
    return JobStatusResponse(job_id=job.id, status="pending")
