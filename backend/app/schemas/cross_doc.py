"""Cross-document match schemas (ID vs. secondary doc, multi-page consistency)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas._common import Flag


class FieldMatch(BaseModel):
    """A single per-field comparison between the ID and a secondary doc."""

    field: str
    id_value: str | None = None
    doc_value: str | None = None
    match: bool
    confidence: float = Field(ge=0.0, le=1.0)
    flag: Flag | None = None


class PageDiscrepancy(BaseModel):
    """A field that differs between pages of a multi-page document.

    Used for the Salone v. Stovall case where page 1 and page 2 of the
    same instrument disagree on name or address. `page_discrepancies[]`
    on `CrossDocResult` is empty whenever `multi_page_consistent` is true.
    """

    page: int = Field(ge=1, description="1-indexed page on which the drift was detected.")
    field: str = Field(description="Canonical field name, e.g. 'last_name', 'address'.")
    expected: str = Field(description="Value from the canonical / first page.")
    found: str = Field(description="Value found on this page.")


class CrossDocResult(BaseModel):
    """Composite result for `POST /verify/cross-doc`."""

    passed: bool
    confidence: float = Field(ge=0.0, le=1.0)
    fields: list[FieldMatch]
    multi_page_consistent: bool = True
    pages_analyzed: int = Field(
        default=1,
        ge=1,
        description="Number of pages inspected. 1 for single-image docs.",
    )
    page_discrepancies: list[PageDiscrepancy] = Field(
        default_factory=list,
        description="Per-page drift findings; empty when multi_page_consistent is true.",
    )
    flags: list[Flag] = Field(default_factory=list)
