"""Face matching service using DeepFace.

Uses VGG-Face model with cosine similarity to compare selfie against ID photo.
Returns structured results matching the backend contract.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from deepface import DeepFace

from app.schemas.face_match import FaceMatchResult

logger = logging.getLogger(__name__)


async def face_match(selfie_path: Path, id_front_path: Path) -> FaceMatchResult:
    """Compare selfie against ID front photo using DeepFace.

    Args:
        selfie_path: Path to selfie image
        id_front_path: Path to ID front image

    Returns:
        FaceMatchResult with similarity score and flags

    Raises:
        Exception: If face matching fails (no faces detected, etc.)
    """
    try:
        # Run DeepFace.verify in thread pool to avoid blocking event loop
        result = await asyncio.to_thread(
            DeepFace.verify,
            img1_path=str(selfie_path),
            img2_path=str(id_front_path),
            model_name="VGG-Face",
            distance_metric="cosine",
            detector_backend="opencv"
        )

        logger.info(
            "deepface_result",
            extra={
                "verified": result["verified"],
                "distance": result["distance"],
                "threshold": result["threshold"],
                "deepface_confidence": result["confidence"],
                "model": result["model"],
                "time": result["time"]
            }
        )

        # Extract values from DeepFace result
        verified: bool = result["verified"]
        distance: float = result["distance"]
        threshold: float = result["threshold"]
        deepface_confidence: float = result["confidence"]  # This is 0-100 scale

        # Convert DeepFace metrics to our contract format
        # For cosine distance: similarity = 1 - distance (closer to 1 = more similar)
        similarity = max(0.0, min(1.0, 1.0 - distance))

        # Convert DeepFace confidence from 0-100 to 0-1 scale
        confidence = deepface_confidence / 100.0

        # Determine flags based on similarity ranges
        flags: list[str] = []

        if similarity < 0.4:
            # Very low similarity - hard fail
            flags.append("FACE_MISMATCH")
        elif similarity < 0.7:
            # Medium similarity - soft warning
            flags.append("FACE_PARTIAL_MATCH")
        # High similarity (>= 0.7) - no flags

        # The `passed` field should match DeepFace's `verified` result
        passed = verified

        logger.info(
            "face_match_result",
            extra={
                "passed": passed,
                "confidence": confidence,
                "similarity": similarity,
                "threshold": threshold,
                "flags": flags
            }
        )

        return FaceMatchResult(
            passed=passed,
            confidence=confidence,
            similarity=similarity,
            threshold=threshold,
            flags=flags
        )

    except Exception as e:
        logger.error("face_match_failed", extra={"error": str(e)}, exc_info=True)

        # Return failure result with appropriate flag
        return FaceMatchResult(
            passed=False,
            confidence=0.0,
            similarity=0.0,
            threshold=0.68,  # DeepFace default for VGG-Face + cosine
            flags=["FACE_MISMATCH"]
        )