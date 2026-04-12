"""`POST /barcode/decode` — PDF417 back-barcode decoder endpoint.

Accepts a multipart upload (`file`), saves to a tempdir, delegates to
`services.barcode_decoder.decode`, returns a `BarcodeResult`. Content
type is validated against the same whitelist the backend uses.
"""

from __future__ import annotations

import json
import logging
import sys
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.schemas.barcode import BarcodeResult
from app.services.barcode_decoder import decode

logger = logging.getLogger(__name__)

router = APIRouter()

_ALLOWED_CONTENT_TYPES = frozenset({"image/jpeg", "image/jpg", "image/png", "image/webp"})
_CHUNK = 64 * 1024

_SUFFIX_BY_CONTENT_TYPE = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


@router.post("/barcode/decode", response_model=BarcodeResult)
async def decode_barcode(file: UploadFile = File(...)) -> BarcodeResult:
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
        result = await decode(path)
        payload = result.model_dump(mode="json")

        # Full BarcodeResult JSON straight to stdout for dev visibility.
        banner = (
            f"[barcode/decode] filename={file.filename!r} content_type={content_type} "
            f"decoded={result.decoded}"
        )
        sys.stdout.write(f"\n{banner}\n{json.dumps(payload, indent=2, default=str)}\n\n")
        sys.stdout.flush()

        logger.info(
            "barcode_decoded",
            extra={
                # NB: `filename` is reserved by stdlib LogRecord — use
                # `upload_name` to avoid KeyError on record creation.
                "upload_name": file.filename,
                "decoded": result.decoded,
                "flags": result.flags,
                "result": payload,
            },
        )
        return result
    finally:
        path.unlink(missing_ok=True)
