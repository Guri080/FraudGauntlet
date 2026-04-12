"""`POST /authenticity` — ID authenticity detection using ResNet50.

Uses a trained ResNet50 model to analyze ID front and back images for authenticity.
Detects potential fraud indicators like font inconsistencies, layout drift,
security feature tampering, and field format violations.

Returns overall authenticity score (0-1, higher = more genuine) and specific
flag codes for detected issues. Raw flags are decorated with regulatory
citations by the backend layer.
"""

from __future__ import annotations

import logging
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel

from app.services.authenticity_checker import check_authenticity

logger = logging.getLogger(__name__)
router = APIRouter()


class AuthenticityResponse(BaseModel):
    overall_score: float
    flags: list[str]


@router.post("/authenticity", response_model=AuthenticityResponse)
async def authenticity(
    id_front: UploadFile = File(...),
    id_back: UploadFile = File(...),
) -> AuthenticityResponse:
    """Analyze ID authenticity using trained ResNet50 model.

    Processes both front and back images of an ID document to detect:
    - Font and typography inconsistencies
    - Layout drift from standard templates
    - Missing or tampered security features
    - Invalid field formats

    Returns:
        AuthenticityResponse with overall_score (0-1) and raw flag codes
    """
    temp_front = None
    temp_back = None

    try:
        # Validate file types
        for upload_file, side in [(id_front, "front"), (id_back, "back")]:
            if not upload_file.content_type or not upload_file.content_type.startswith("image/"):
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid file type for id_{side}. Expected image/*, got {upload_file.content_type}"
                )

        # Save uploaded files to temporary paths
        temp_front = _save_upload_to_temp(id_front)
        temp_back = _save_upload_to_temp(id_back)

        logger.info("Processing authenticity check", extra={
            "front_size": id_front.size,
            "back_size": id_back.size
        })

        # Run authenticity analysis
        overall_score, flags = await check_authenticity(temp_front, temp_back)

        return AuthenticityResponse(
            overall_score=overall_score,
            flags=flags
        )

    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        logger.error(f"Authenticity endpoint failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Internal error during authenticity analysis"
        )
    finally:
        # Clean up temporary files
        for temp_path in [temp_front, temp_back]:
            if temp_path and temp_path.exists():
                try:
                    temp_path.unlink()
                except Exception as e:
                    logger.warning(f"Failed to clean up temp file {temp_path}: {e}")


def _save_upload_to_temp(upload_file: UploadFile) -> Path:
    """Save uploaded file to temporary path for processing."""
    suffix = Path(upload_file.filename or "unknown").suffix or ".jpg"
    fd, temp_path = tempfile.mkstemp(suffix=suffix)

    try:
        with open(fd, 'wb') as f:
            f.write(upload_file.file.read())
        return Path(temp_path)
    except Exception:
        Path(temp_path).unlink(missing_ok=True)
        raise
