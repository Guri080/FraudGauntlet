"""Pure-Python cross-document comparison (L3).

Compares an `ExtractedId` against a dict of fields parsed from a
secondary document. Uses rapidfuzz for name similarity; exact compare
for DOB; normalized compare for address.

For multi-page documents the orchestrator passes `page_discrepancies`
through from the vision fixture; this service focuses on field-level
matching.
"""

from __future__ import annotations

import re
from typing import Any

from rapidfuzz import fuzz

from app.rules import attach_rule
from app.schemas import CrossDocResult, ExtractedId, FieldMatch, Flag, PageDiscrepancy

_NAME_PARTIAL_THRESHOLD = 0.45
_NAME_MATCH_THRESHOLD = 0.80

_ADDRESS_NORMALIZE_RE = re.compile(r"[^a-z0-9\s]")
_ADDRESS_WS_RE = re.compile(r"\s+")


def _normalize_address(value: str) -> str:
    lowered = value.lower()
    stripped = _ADDRESS_NORMALIZE_RE.sub(" ", lowered)
    return _ADDRESS_WS_RE.sub(" ", stripped).strip()


def _match_name(id_value: str | None, doc_value: str | None) -> tuple[FieldMatch, Flag | None]:
    if not id_value or not doc_value:
        fm = FieldMatch(
            field="",  # caller sets
            id_value=id_value,
            doc_value=doc_value,
            match=False,
            confidence=0.0,
            flag=None,
        )
        return fm, None
    # Plain Levenshtein ratio on lowercased strings. WRatio/partial_ratio
    # are too lenient on nicknames — substring "Jen" inside "Jennifer"
    # should land in the PARTIAL band (soft warn), not the MATCH band.
    ratio = fuzz.ratio(id_value.lower(), doc_value.lower()) / 100.0
    flag: Flag | None = None
    if ratio < _NAME_PARTIAL_THRESHOLD:
        flag = attach_rule("NAME_MISMATCH")
    elif ratio < _NAME_MATCH_THRESHOLD:
        flag = attach_rule("NAME_PARTIAL_MATCH")
    return (
        FieldMatch(
            field="",
            id_value=id_value,
            doc_value=doc_value,
            match=ratio >= _NAME_MATCH_THRESHOLD,
            confidence=ratio,
            flag=flag,
        ),
        flag,
    )


def _match_dob(id_value: str | None, doc_value: str | None) -> tuple[FieldMatch, Flag | None]:
    if not id_value or not doc_value:
        return (
            FieldMatch(
                field="dob",
                id_value=id_value,
                doc_value=doc_value,
                match=False,
                confidence=0.0,
                flag=None,
            ),
            None,
        )
    match = id_value == doc_value
    flag = None if match else attach_rule("DOB_MISMATCH")
    return (
        FieldMatch(
            field="dob",
            id_value=id_value,
            doc_value=doc_value,
            match=match,
            confidence=1.0 if match else 0.0,
            flag=flag,
        ),
        flag,
    )


def _match_address(id_value: str | None, doc_value: str | None) -> tuple[FieldMatch, Flag | None]:
    if not id_value or not doc_value:
        return (
            FieldMatch(
                field="address",
                id_value=id_value,
                doc_value=doc_value,
                match=False,
                confidence=0.0,
                flag=None,
            ),
            None,
        )
    normalized_match = _normalize_address(id_value) == _normalize_address(doc_value)
    flag = None if normalized_match else attach_rule("ADDRESS_MISMATCH")
    return (
        FieldMatch(
            field="address",
            id_value=id_value,
            doc_value=doc_value,
            match=normalized_match,
            confidence=1.0 if normalized_match else 0.4,
            flag=flag,
        ),
        flag,
    )


def compare(
    extracted: ExtractedId,
    doc_fields: dict[str, str] | None,
    *,
    multi_page: dict[str, Any] | None = None,
) -> CrossDocResult:
    """Compare an ID against a supporting document.

    `doc_fields` keys are canonical: `first_name`, `last_name`, `dob`, `address`.
    `multi_page` is optional; when provided, its `pages_analyzed` and
    `page_discrepancies` are folded into the result (and a
    `MULTI_PAGE_INCONSISTENCY` flag is emitted if any discrepancies exist).
    """
    fields_out: list[FieldMatch] = []
    agg_flags: list[Flag] = []

    doc_fields = doc_fields or {}

    fm, flag = _match_name(extracted.first_name, doc_fields.get("first_name"))
    fm = fm.model_copy(update={"field": "first_name"})
    fields_out.append(fm)
    if flag is not None:
        agg_flags.append(flag)

    fm, flag = _match_name(extracted.last_name, doc_fields.get("last_name"))
    fm = fm.model_copy(update={"field": "last_name"})
    fields_out.append(fm)
    if flag is not None:
        agg_flags.append(flag)

    dob_id = extracted.dob.isoformat() if extracted.dob else None
    fm, flag = _match_dob(dob_id, doc_fields.get("dob"))
    fields_out.append(fm)
    if flag is not None:
        agg_flags.append(flag)

    fm, flag = _match_address(extracted.address, doc_fields.get("address"))
    fields_out.append(fm)
    if flag is not None:
        agg_flags.append(flag)

    pages_analyzed = 1
    page_discrepancies: list[PageDiscrepancy] = []
    multi_page_consistent = True
    if multi_page:
        pages_analyzed = int(multi_page.get("pages_analyzed", 1))
        raw_discrepancies = multi_page.get("page_discrepancies", []) or []
        page_discrepancies = [PageDiscrepancy.model_validate(d) for d in raw_discrepancies]
        if page_discrepancies:
            multi_page_consistent = False
            agg_flags.append(attach_rule("MULTI_PAGE_INCONSISTENCY"))

    hard = sum(1 for f in agg_flags if f.severity == "HARD_FAIL")
    soft = sum(1 for f in agg_flags if f.severity == "SOFT_WARN")
    confidence = max(0.0, min(1.0, 1.0 - 0.3 * hard - 0.1 * soft))

    return CrossDocResult(
        passed=hard == 0,
        confidence=confidence,
        fields=fields_out,
        multi_page_consistent=multi_page_consistent,
        pages_analyzed=pages_analyzed,
        page_discrepancies=page_discrepancies,
        flags=agg_flags,
    )
