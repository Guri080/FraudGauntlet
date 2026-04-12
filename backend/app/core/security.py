"""PII handling helpers.

`redact()` is the primitive used everywhere PII might land in logs or DB.
`redact_verification_result()` is a higher-level walker that applies the
redaction policy to a `VerificationResult` before persistence — leaves
verdict / trust_score / flags intact, masks `id_number` throughout.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.schemas import VerificationResult


def redact(value: str | None, *, keep: int = 0) -> str | None:
    """Return a redacted form of `value`, preserving the last `keep` chars.

    Empty / None inputs pass through unchanged so callers do not need to
    null-check before logging.
    """
    if value is None or value == "":
        return value
    if keep <= 0 or keep >= len(value):
        return "***"
    return f"***{value[-keep:]}"


def redact_verification_result(result: VerificationResult) -> VerificationResult:
    """Return a copy of `result` with `id_number` masked across every nested
    shape that holds it. Other fields (names, DOB, address, verdict, flags,
    citations) are preserved — they're useful for demo replay and the
    stored JSON is still meaningful.

    Policy: `id_number` is the one field that's most clearly sensitive and
    rarely needed post-verification. Keep last 4 chars for context.
    """
    checks = result.checks
    id_v = checks.id_verification
    new_extracted = id_v.extracted.model_copy(
        update={"id_number": redact(id_v.extracted.id_number, keep=4)}
    )
    new_barcode = id_v.barcode.model_copy(
        update={"id_number": redact(id_v.barcode.id_number, keep=4)}
    )
    new_id_v = id_v.model_copy(update={"extracted": new_extracted, "barcode": new_barcode})
    new_checks = checks.model_copy(update={"id_verification": new_id_v})
    return result.model_copy(update={"checks": new_checks})
