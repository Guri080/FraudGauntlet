"""`POST /barcode/decode` — PDF417 back-barcode decoder endpoint.

Accepts a multipart upload (`file`), saves to a tempdir, delegates to
`services.barcode_decoder.decode`, returns a `BarcodeResult`. Content
type is validated against the same whitelist the backend uses.
"""

from __future__ import annotations

import logging
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.schemas.barcode import BarcodeResult
from app.services.barcode_decoder import decode

logger = logging.getLogger(__name__)

router = APIRouter()

_ALLOWED_CONTENT_TYPES = frozenset({"image/jpeg", "image/jpg", "image/png", "image/webp"})
_CHUNK = 64 * 1024


@router.post("/barcode/decode", response_model=BarcodeResult)
async def decode_barcode(file: UploadFile = File(...)) -> BarcodeResult:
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
        result = await decode(path)
        logger.info(
            "barcode_decoded",
            extra={"decoded": result.decoded, "flags": result.flags},
        )
        return result
    finally:
        path.unlink(missing_ok=True)
