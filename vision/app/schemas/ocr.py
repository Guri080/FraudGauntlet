"""Pydantic response for `POST /ocr/id`.

Mirrors `backend/app/schemas/id_doc.py::ExtractedId` exactly. If you
change a field here, change it there too — backend validates the
response shape on receipt and silently drops extras.

All fields are optional — OCR may miss any field on a bad scan.
"""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class ExtractedId(BaseModel):
    first_name: str | None = Field(default=None, description="First name from ID")
    last_name: str | None = Field(default=None, description="Last name from ID")
    middle_name: str | None = Field(default=None, description="Middle name from ID")
    dob: date | None = Field(default=None, description="Date of birth (ISO date)")
    id_number: str | None = Field(default=None, description="ID/license number (redacted in logs)")
    expiration: date | None = Field(default=None, description="Expiration date (ISO date)")
    issue_date: date | None = Field(default=None, description="Issue date (ISO date)")
    address: str | None = Field(default=None, description="Address (single normalized string)")
    license_class: str | None = Field(default=None, description="License class (e.g. 'D', 'CDL')")
    issuing_state: str | None = Field(default=None, description="Two-letter state code")