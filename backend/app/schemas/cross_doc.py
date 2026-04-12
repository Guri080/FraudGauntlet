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


class CrossDocResult(BaseModel):
    """Composite result for `POST /verify/cross-doc`."""

    passed: bool
    confidence: float = Field(ge=0.0, le=1.0)
    fields: list[FieldMatch]
    multi_page_consistent: bool = True
    flags: list[Flag] = Field(default_factory=list)
