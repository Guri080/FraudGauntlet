"""Verification replay / audit endpoints.

Reads from the SQLite store populated by `POST /verify`. All endpoints
honor the retention TTL — expired rows are swept in a background task
(see `app/main.py::_sweep_loop`).
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field

from app.db.store import (
    delete_verification,
    get_media,
    get_verification,
    list_recent,
    media_fields,
    summary_to_dict,
)
from app.schemas import VerificationResult

router = APIRouter()


class VerificationSummaryResponse(BaseModel):
    request_id: str
    created_at: str
    verdict: str
    trust_score: float


class VerificationListResponse(BaseModel):
    items: list[VerificationSummaryResponse]
    count: int = Field(description="Number of rows returned (<= limit).")


def _require_db(request: Request) -> object:
    db = getattr(request.app.state, "db", None)
    if db is None:
        raise HTTPException(
            status_code=503,
            detail="Verification store is disabled (STORE_VERIFICATIONS=false).",
        )
    return db


@router.get("/verifications", response_model=VerificationListResponse)
async def list_verifications(
    request: Request,
    limit: int = Query(default=20, ge=1, le=100),
) -> VerificationListResponse:
    db = _require_db(request)
    rows = await list_recent(db, limit=limit)  # type: ignore[arg-type]
    items = [VerificationSummaryResponse(**summary_to_dict(r)) for r in rows]
    return VerificationListResponse(items=items, count=len(items))


@router.get("/verifications/{request_id}", response_model=VerificationResult)
async def get_one(request: Request, request_id: UUID) -> VerificationResult:
    db = _require_db(request)
    stored = await get_verification(db, request_id)  # type: ignore[arg-type]
    if stored is None:
        raise HTTPException(status_code=404, detail="verification not found or expired")
    return stored.result


@router.get("/verifications/{request_id}/media/{field}")
async def get_media_for(request: Request, request_id: UUID, field: str) -> Response:
    db = _require_db(request)
    if field not in media_fields():
        raise HTTPException(
            status_code=400,
            detail=f"field must be one of {list(media_fields())}",
        )
    record = await get_media(db, request_id, field)  # type: ignore[arg-type]
    if record is None:
        raise HTTPException(
            status_code=404, detail="media not stored (STORE_MEDIA=false?) or expired"
        )
    blob, mime = record
    return Response(content=blob, media_type=mime)


@router.delete("/verifications/{request_id}", status_code=204)
async def delete_one(request: Request, request_id: UUID) -> Response:
    db = _require_db(request)
    deleted = await delete_verification(db, request_id)  # type: ignore[arg-type]
    if not deleted:
        raise HTTPException(status_code=404, detail="verification not found")
    return Response(status_code=204)
