"""Verification orchestrator.

Runs the vision pipeline in parallel, decorates raw flag codes via
`attach_rule()`, folds in pure-Python compliance + cross_doc, and
composes the final `VerificationResult`.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.core.logging import get_logger
from app.rules import attach_rule
from app.schemas import (
    AuthenticityScore,
    BarcodeResult,
    Checks,
    ComplianceContext,
    FaceMatchResult,
    Flag,
    IdVerificationResult,
    RetakeHint,
    TamperingResult,
    VerificationResult,
)
from app.scoring import score
from app.services import compliance as compliance_service
from app.services import cross_doc as cross_doc_service
from app.services.vision_client import MockVisionClient, VisionClient

logger = get_logger("orchestrator")


# Flag-code → retake ask. When one of these codes shows up in the final
# flags, the orchestrator emits a `RetakeHint` pointing at the specific
# upload the user needs to take again. This is how backend signals
# "please retake the ID back" to the frontend without failing the whole
# verification — partial results (face match, etc.) still come back.
_FLAG_TO_RETAKE: dict[str, tuple[str, str, str]] = {
    "BARCODE_UNDECODABLE": (
        "id_back",
        "The barcode on the back of the ID couldn't be read.",
        "Retake the back-of-ID photo: card flat, even lighting, filling most "
        "of the frame, no glare across the barcode.",
    ),
    "OCR_FRONT_UNREADABLE": (
        "id_front",
        "We couldn't read any text from the front of the ID.",
        "Retake the front-of-ID photo: fill the frame with the card, keep "
        "it flat and in focus, and avoid glare on the name/photo area.",
    ),
}


def _collect_retake_hints(flags: list[Flag]) -> list[RetakeHint]:
    """Walk all flags in the composed result; emit one RetakeHint per
    retake-worthy code, deduplicated by `field`."""
    by_field: dict[str, RetakeHint] = {}
    for flag in flags:
        mapping = _FLAG_TO_RETAKE.get(flag.code)
        if mapping is None:
            continue
        field, message, hint = mapping
        if field in by_field:
            continue  # first hint per field wins — avoids duplicate UI prompts
        by_field[field] = RetakeHint(
            field=field,
            code=flag.code,
            message=message,
            hint=hint,
        )
    return list(by_field.values())


def _decorate(flag_or_code: Flag | str) -> Flag:
    """Turn a raw code string into a decorated `Flag`; pass through `Flag`."""
    if isinstance(flag_or_code, Flag):
        return flag_or_code
    return attach_rule(flag_or_code)


def _decorate_flags(flags: list[Any]) -> list[Flag]:
    return [_decorate(f) for f in flags]


def _ne_str(a: str | None, b: str | None) -> bool:
    """True iff both values are present AND differ case-insensitively."""
    if not a or not b:
        return False
    return a.upper() != b.upper()


def _ne(a: object, b: object) -> bool:
    """True iff both values are present (non-None) AND differ."""
    return a is not None and b is not None and a != b


def _combine_id_confidence(
    authenticity: AuthenticityScore,
    barcode: BarcodeResult,
    flags: list[Flag],
) -> float:
    base = authenticity.overall_score
    if not barcode.decoded:
        base *= 0.9
    hard_penalty = 0.3 * sum(1 for f in flags if f.severity == "HARD_FAIL")
    soft_penalty = 0.1 * sum(1 for f in flags if f.severity == "SOFT_WARN")
    return max(0.0, min(1.0, base - hard_penalty - soft_penalty))


async def _fetch_multi_page_advisory(vision: VisionClient, id_front: Path) -> dict[str, Any] | None:
    """If using MockVisionClient, pull the `multi_page` block from the fixture."""
    if isinstance(vision, MockVisionClient):
        data = vision._data_for(id_front, "multi_page")  # noqa: SLF001
        return data or None
    return None


async def _fetch_doc_fields_advisory(vision: VisionClient, id_front: Path) -> dict[str, str]:
    """Mock-only: pull `doc_fields` stub from the fixture."""
    if isinstance(vision, MockVisionClient):
        raw = vision._data_for(id_front, "doc_fields")  # noqa: SLF001
        return {k: str(v) for k, v in raw.items()}
    return {}


async def run_verification(
    selfie: Path,
    id_front: Path,
    id_back: Path,
    secondary_doc: Path | None,
    context: ComplianceContext | None,
    vision: VisionClient,
) -> VerificationResult:
    """Execute the full verification pipeline and return a shaped result."""
    log = logger.bind(
        id_front=id_front.name,
        has_secondary_doc=secondary_doc is not None,
    )
    log.info("verification_started")

    # 1. Fan out to vision.
    face_raw, extracted, barcode_raw, auth_raw, tamper_raw = await asyncio.gather(
        vision.face_match(selfie, id_front),
        vision.extract_id(id_front),
        vision.decode_barcode(id_back),
        vision.authenticity(id_front, id_back),
        vision.tampering(id_front),
    )

    # 2. Decorate raw flag codes coming from vision fixtures/real.
    face = _rewrap_face(face_raw)
    barcode = _rewrap_barcode(barcode_raw)
    authenticity = _rewrap_authenticity(auth_raw)
    tamper = _rewrap_tamper(tamper_raw)

    # 3. Backend-derived: barcode desync across every AAMVA-encoded field.
    id_flags: list[Flag] = [*authenticity.flags, *barcode.flags]
    if barcode.decoded:
        # Guard: if OCR returned nothing comparable (no name on the front),
        # we cannot claim "Barcode Sync Passed" — we'd just be passing
        # vacuously because every `_ne_str(None, X)` returns False. Front
        # and back could be two completely different IDs and we'd never
        # notice. Emit a hard flag so the UI surfaces the gap.
        ocr_has_name = bool(extracted.first_name or extracted.last_name)
        if not ocr_has_name:
            id_flags.append(attach_rule("OCR_FRONT_UNREADABLE"))
        else:
            mismatches: list[str] = []
            if _ne_str(extracted.first_name, barcode.first_name):
                mismatches.append("first_name")
            if _ne_str(extracted.last_name, barcode.last_name):
                mismatches.append("last_name")
            if _ne(extracted.dob, barcode.dob):
                mismatches.append("dob")
            if _ne_str(extracted.id_number, barcode.id_number):
                mismatches.append("id_number")
            if _ne(extracted.expiration, barcode.expiration):
                mismatches.append("expiration")
            if _ne_str(extracted.issuing_state, barcode.issuing_state):
                mismatches.append("issuing_state")
            if mismatches:
                id_flags.append(attach_rule("BARCODE_DESYNC", fields=", ".join(mismatches)))

    id_verification = IdVerificationResult(
        passed=not any(f.severity == "HARD_FAIL" for f in id_flags),
        confidence=_combine_id_confidence(authenticity, barcode, id_flags),
        extracted=extracted,
        barcode=barcode,
        authenticity=authenticity,
        flags=id_flags,
    )

    # 4. Pure-Python services.
    # Pass the decoded barcode so compliance can fall back to AAMVA-encoded
    # expiration/issuing_state when OCR drops a field — otherwise a flaky
    # OCR pass yields "Expiration unknown" + a failed compliance card even
    # though the barcode clearly proved the ID isn't expired.
    compliance = compliance_service.evaluate(extracted, context, barcode=barcode)

    cross_doc_result = None
    if secondary_doc is not None:
        doc_fields = await _fetch_doc_fields_advisory(vision, id_front)
        multi_page = await _fetch_multi_page_advisory(vision, id_front)
        cross_doc_result = cross_doc_service.compare(extracted, doc_fields, multi_page=multi_page)

    # 5. Compose Checks and score.
    checks = Checks(
        face_match=face,
        id_verification=id_verification,
        cross_doc=cross_doc_result,
        tampering=tamper,
        compliance=compliance,
    )
    verdict, trust_score, reasons = score(checks)

    # 6. Detect retake-worthy flags across the whole result (e.g.
    # BARCODE_UNDECODABLE → ask the user to reshoot the ID back). Structured
    # so the frontend can pop a targeted retake UI without parsing flag text.
    all_flags: list[Flag] = [
        *checks.face_match.flags,
        *checks.id_verification.flags,
        *checks.tampering.flags,
        *checks.compliance.flags,
    ]
    if checks.cross_doc is not None:
        all_flags.extend(checks.cross_doc.flags)
    retake_required = _collect_retake_hints(all_flags)

    result = VerificationResult(
        request_id=uuid4(),
        timestamp=datetime.now(UTC),
        verdict=verdict,
        trust_score=trust_score,
        reasons=reasons,
        checks=checks,
        retake_required=retake_required,
    )
    log.info(
        "verification_completed",
        verdict=verdict.value,
        trust_score=trust_score,
        retake_fields=[h.field for h in retake_required],
    )
    return result


# ---------- small rewrap helpers (decorate raw-code flags in-place) ----------


def _rewrap_face(r: FaceMatchResult) -> FaceMatchResult:
    return r.model_copy(update={"flags": _decorate_flags(list(r.flags))})


def _rewrap_barcode(r: BarcodeResult) -> BarcodeResult:
    return r.model_copy(update={"flags": _decorate_flags(list(r.flags))})


def _rewrap_authenticity(r: AuthenticityScore) -> AuthenticityScore:
    return r.model_copy(update={"flags": _decorate_flags(list(r.flags))})


def _rewrap_tamper(r: TamperingResult) -> TamperingResult:
    return r.model_copy(update={"flags": _decorate_flags(list(r.flags))})
