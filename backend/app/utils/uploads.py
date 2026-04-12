"""Multipart upload helpers.

Writes `UploadFile` instances to disk in a caller-provided tempdir with
the *original filename preserved* so `MockVisionClient`'s filename
substring matching keeps working through the pipeline.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import UploadFile

from app.core.errors import ValidationFailed

_ALLOWED_CONTENT_TYPES = frozenset(
    {"image/jpeg", "image/jpg", "image/png", "image/webp", "application/pdf"}
)


def _sanitize(name: str | None, fallback: str) -> str:
    if not name:
        return fallback
    # Strip any directory traversal; keep only the final component.
    base = Path(name).name
    # Defensive: disallow empty-after-strip, disallow leading dots that would
    # hide the file on *nix.
    return base.lstrip(".") or fallback


async def _save_one(tmpdir: Path, field: str, upload: UploadFile, max_bytes: int) -> Path:
    content_type = (upload.content_type or "").lower()
    if content_type not in _ALLOWED_CONTENT_TYPES:
        raise ValidationFailed(
            f"{field}: unsupported content-type {content_type!r}",
            extras={"field": field, "content_type": content_type},
        )
    name = _sanitize(upload.filename, f"{field}.bin")
    dest = tmpdir / f"{field}-{name}"
    total = 0
    with dest.open("wb") as fh:
        while True:
            chunk = await upload.read(1024 * 64)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise ValidationFailed(
                    f"{field}: file exceeds max size of {max_bytes} bytes",
                    extras={"field": field, "max_bytes": max_bytes},
                )
            fh.write(chunk)
    return dest


async def save_uploads_to_tmp(
    tmpdir: Path,
    max_upload_mb: int,
    **uploads: UploadFile | None,
) -> dict[str, Path | None]:
    """Save each non-None upload into `tmpdir` and return `{field: Path | None}`."""
    max_bytes = max_upload_mb * 1024 * 1024
    result: dict[str, Path | None] = {}
    for field, upload in uploads.items():
        if upload is None:
            result[field] = None
            continue
        result[field] = await _save_one(tmpdir, field, upload, max_bytes)
    return result
