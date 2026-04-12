"""`POST /face-match` — Face similarity comparison endpoint.

Accepts two multipart uploads (`selfie`, `id_front`), saves to tempdirs,
delegates to `services.face_matcher.face_match`, returns a `FaceMatchResult`.
Content types are validated against the same whitelist the backend uses.
"""

from __future__ import annotations

import logging
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.schemas.face_match import FaceMatchResult
from app.services.face_matcher import face_match

logger = logging.getLogger(__name__)

router = APIRouter()

_ALLOWED_CONTENT_TYPES = frozenset({"image/jpeg", "image/jpg", "image/png", "image/webp"})
_CHUNK = 64 * 1024

# Mime → suffix. DeepFace reads images via imageio, which dispatches on file
# suffix; a generic ".img" falls all the way through to the SimpleITK plugin
# and raises `ImportError: itk could not be found`. Give it a real extension
# so the normal PIL/JPEG/PNG readers are picked.
_SUFFIX_BY_CONTENT_TYPE = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


@router.post("/face-match", response_model=FaceMatchResult)
async def face_match_endpoint(
    selfie: UploadFile = File(...),
    id_front: UploadFile = File(...)
) -> FaceMatchResult:
    """Compare selfie against ID front photo for facial similarity.

    Args:
        selfie: Uploaded selfie image file
        id_front: Uploaded ID front image file

    Returns:
        FaceMatchResult with similarity metrics and any flags

    Raises:
        HTTPException: If unsupported content type
    """
    # Validate content types
    selfie_content_type = (selfie.content_type or "").lower()
    if selfie_content_type not in _ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=422,
            detail=f"unsupported selfie content-type {selfie_content_type!r}",
        )

    id_front_content_type = (id_front.content_type or "").lower()
    if id_front_content_type not in _ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=422,
            detail=f"unsupported id_front content-type {id_front_content_type!r}",
        )

    selfie_suffix = _SUFFIX_BY_CONTENT_TYPE.get(selfie_content_type, ".jpg")
    id_front_suffix = _SUFFIX_BY_CONTENT_TYPE.get(id_front_content_type, ".jpg")

    # Save selfie to temporary file
    with tempfile.NamedTemporaryFile(suffix=selfie_suffix, delete=False) as tmp_selfie:
        selfie_path = Path(tmp_selfie.name)
        while True:
            chunk = await selfie.read(_CHUNK)
            if not chunk:
                break
            tmp_selfie.write(chunk)

    # Save id_front to temporary file
    with tempfile.NamedTemporaryFile(suffix=id_front_suffix, delete=False) as tmp_id_front:
        id_front_path = Path(tmp_id_front.name)
        while True:
            chunk = await id_front.read(_CHUNK)
            if not chunk:
                break
            tmp_id_front.write(chunk)

    try:
        result = await face_match(selfie_path, id_front_path)
        logger.info(
            "face_match_completed",
            extra={
                "passed": result.passed,
                "similarity": result.similarity,
                "flags": result.flags
            },
        )
        return result
    finally:
        # Clean up temporary files
        selfie_path.unlink(missing_ok=True)
        id_front_path.unlink(missing_ok=True)