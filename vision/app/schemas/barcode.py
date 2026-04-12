"""Pydantic response for `POST /barcode/decode`.

Mirrors `backend/app/schemas/id_doc.py::BarcodeResult` exactly. If you
change a field here, change it there too — backend validates the
response shape on receipt and silently drops extras.

Flags are **raw code strings**, not decorated objects. Backend decorates
via `attach_rule()` on receipt (see backend CLAUDE.md §7).
"""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class BarcodeResult(BaseModel):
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
    issuing_state: str | None = Field(default=None, description="Two-letter state code.")
    flags: list[str] = Field(default_factory=list)
