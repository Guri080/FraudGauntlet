"""ID-document schemas: OCR extraction, AAMVA barcode, authenticity, composite."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

from app.schemas._common import Flag


class ExtractedId(BaseModel):
    """Structured output from OCR of an ID front. All fields optional —
    OCR may miss any of them on a bad scan."""

    first_name: str | None = None
    last_name: str | None = None
    middle_name: str | None = None
    dob: date | None = None
    id_number: str | None = None
    expiration: date | None = None
    issue_date: date | None = None
    address: str | None = None
    license_class: str | None = None
    issuing_state: str | None = Field(default=None, description="Two-letter state code.")


class BarcodeResult(BaseModel):
    """PDF417 (AAMVA) barcode decoded from the ID back.

    Additive fields (`middle_name`, `issue_date`, `license_class`,
    `address`) surface AAMVA values that are also present on the card
    front — so the UI can fall back to them when OCR misses the front.
    They're optional; missing values stay `None`.
    """

    decoded: bool
    first_name: str | None = None
    last_name: str | None = None
    middle_name: str | None = None
    dob: date | None = None
    id_number: str | None = None
    expiration: date | None = None
    issue_date: date | None = None
    license_class: str | None = None
    address: str | None = None
    issuing_state: str | None = None
    flags: list[Flag] = Field(default_factory=list)


class AuthenticityScore(BaseModel):
    """Output of `VisionClient.authenticity(id_front, id_back)` — layout,
    font, field-format, security-feature heuristics."""

    overall_score: float = Field(ge=0.0, le=1.0)
    flags: list[Flag] = Field(default_factory=list)


class IdVerificationResult(BaseModel):
    """Composite result for `POST /verify/id`."""

    passed: bool
    confidence: float = Field(ge=0.0, le=1.0)
    extracted: ExtractedId
    barcode: BarcodeResult
    authenticity: AuthenticityScore
    flags: list[Flag] = Field(default_factory=list)
