"""Cross-document comparison edge cases (CLAUDE.md §12)."""

from __future__ import annotations

from datetime import date

from app.schemas import ExtractedId
from app.services.cross_doc import compare


def _extracted(**overrides: object) -> ExtractedId:
    base = dict(
        first_name="Jennifer",
        last_name="Doe",
        dob=date(1990, 4, 12),
        address="123 Main St, Austin, TX 78701",
    )
    base.update(overrides)
    return ExtractedId(**base)  # type: ignore[arg-type]


def test_jen_vs_jennifer_is_partial_match_not_mismatch() -> None:
    res = compare(
        _extracted(first_name="Jennifer"),
        {
            "first_name": "Jen",
            "last_name": "Doe",
            "dob": "1990-04-12",
            "address": "123 Main St, Austin, TX 78701",
        },
    )
    first = next(f for f in res.fields if f.field == "first_name")
    assert first.flag is not None
    assert first.flag.code == "NAME_PARTIAL_MATCH"
    # hard flags should not fire for just a partial name
    assert all(f.severity != "HARD_FAIL" for f in res.flags)


def test_completely_different_name_is_hard_mismatch() -> None:
    res = compare(
        _extracted(first_name="Jennifer"),
        {
            "first_name": "Bob",
            "last_name": "Smith",
            "dob": "1990-04-12",
            "address": "123 Main St, Austin, TX 78701",
        },
    )
    codes = [f.code for f in res.flags]
    assert "NAME_MISMATCH" in codes
    assert res.passed is False


def test_dob_mismatch_is_hard_fail() -> None:
    res = compare(
        _extracted(),
        {
            "first_name": "Jennifer",
            "last_name": "Doe",
            "dob": "1991-04-12",
            "address": "123 Main St, Austin, TX 78701",
        },
    )
    assert "DOB_MISMATCH" in [f.code for f in res.flags]


def test_address_normalization_still_matches() -> None:
    res = compare(
        _extracted(),
        {
            "first_name": "Jennifer",
            "last_name": "Doe",
            "dob": "1990-04-12",
            "address": "123   Main  St., Austin, TX, 78701",
        },
    )
    addr = next(f for f in res.fields if f.field == "address")
    assert addr.match is True
    assert addr.flag is None


def test_multi_page_inconsistency_emits_hard_flag() -> None:
    res = compare(
        _extracted(),
        {
            "first_name": "Jennifer",
            "last_name": "Doe",
            "dob": "1990-04-12",
            "address": "123 Main St, Austin, TX 78701",
        },
        multi_page={
            "pages_analyzed": 2,
            "page_discrepancies": [
                {"page": 2, "field": "last_name", "expected": "Doe", "found": "Doh"}
            ],
        },
    )
    assert res.multi_page_consistent is False
    assert res.pages_analyzed == 2
    assert len(res.page_discrepancies) == 1
    assert "MULTI_PAGE_INCONSISTENCY" in [f.code for f in res.flags]
