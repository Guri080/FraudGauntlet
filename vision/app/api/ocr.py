"""`POST /ocr/id` — ID text extraction endpoint.

Accepts a multipart upload (`file`), saves to a tempdir, delegates to
`services.ocr_engine.extract_id_text`, returns an `ExtractedId`.
Content type is validated against the same whitelist the backend uses.
"""

from __future__ import annotations

import logging
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.schemas.ocr import ExtractedId
from app.services.ocr_engine import extract_id_text

logger = logging.getLogger(__name__)

router = APIRouter()

_ALLOWED_CONTENT_TYPES = frozenset({"image/jpeg", "image/jpg", "image/png", "image/webp"})
_CHUNK = 64 * 1024


@router.post("/ocr/id", response_model=ExtractedId)
async def ocr_id_endpoint(file: UploadFile = File(...)) -> ExtractedId:
    """Extract structured data from ID image using OCR and LLM.

    Args:
        file: Uploaded ID image file

    Returns:
        ExtractedId with structured data extracted from the image

    Raises:
        HTTPException: If unsupported content type
    """
    content_type = (file.content_type or "").lower()
    if content_type not in _ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=422,
            detail=f"unsupported content-type {content_type!r}",
        )

    with tempfile.NamedTemporaryFile(suffix=".img", delete=False) as tmp:
        path = Path(tmp.name)
        while True:
            chunk = await file.read(_CHUNK)
            if not chunk:
                break
            tmp.write(chunk)

    try:
        result = await extract_id_text(path)
        logger.info(
            "ocr_id_completed",
            extra={
                "extracted_fields": len([f for f in result.model_dump().values() if f is not None]),
                "has_name": bool(result.first_name or result.last_name),
                "has_dates": bool(result.dob or result.expiration),
            },
        )
        return result
    finally:
        path.unlink(missing_ok=True)