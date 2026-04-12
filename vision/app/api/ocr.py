"""`POST /ocr/id` — ID text extraction endpoint.

Accepts a multipart upload (`file`), saves to a tempdir, delegates to
`services.ocr_engine.extract_id_text`, returns an `ExtractedId`.
Content type is validated against the same whitelist the backend uses.
"""

from __future__ import annotations

import json
import logging
import sys
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.schemas.ocr import ExtractedId
from app.services.ocr_engine import extract_id_text

logger = logging.getLogger(__name__)

router = APIRouter()

_ALLOWED_CONTENT_TYPES = frozenset({"image/jpeg", "image/jpg", "image/png", "image/webp"})
_CHUNK = 64 * 1024

# Same suffix trick as face-match: downstream libs dispatch on file
# extension; a generic `.img` breaks some readers. Map mime → suffix.
_SUFFIX_BY_CONTENT_TYPE = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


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

    suffix = _SUFFIX_BY_CONTENT_TYPE.get(content_type, ".jpg")
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        path = Path(tmp.name)
        while True:
            chunk = await file.read(_CHUNK)
            if not chunk:
                break
            tmp.write(chunk)

    try:
        result = await extract_id_text(path)
        payload = result.model_dump(mode="json")
        non_null = sum(1 for v in payload.values() if v is not None)

        # Stream the full OCR JSON to stdout so it's visible in the
        # dev-server shell. The `sys.stdout.write` path sidesteps
        # uvicorn's default logging format — we want the raw JSON, not
        # a structlog line — and forces a flush so it appears immediately.
        banner = f"[ocr/id] filename={file.filename!r} content_type={content_type} fields={non_null}/10"
        sys.stdout.write(f"\n{banner}\n{json.dumps(payload, indent=2, default=str)}\n\n")
        sys.stdout.flush()

        logger.info(
            "ocr_id_completed",
            extra={
                # `filename` is reserved by stdlib LogRecord.
                "upload_name": file.filename,
                "extracted_fields": non_null,
                "has_name": bool(result.first_name or result.last_name),
                "has_dates": bool(result.dob or result.expiration),
                "result": payload,
            },
        )
        return result
    finally:
        path.unlink(missing_ok=True)