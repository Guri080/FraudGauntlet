"""Compliance result (L4): expiration, in-state, ID type, notary commission."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas._common import Flag


class ComplianceResult(BaseModel):
    """Composite result for `POST /compliance/check` / pipeline compliance step."""

    passed: bool
    confidence: float = Field(ge=0.0, le=1.0)
    expiration_ok: bool
    state_ok: bool
    id_type_ok: bool = True
    notary_commission_ok: bool = True
    days_to_expiration: int | None = Field(
        default=None,
        description=(
            "Signed days until the ID expires. Negative = already expired "
            "that many days ago. None when expiration is unknown."
        ),
    )
    flags: list[Flag] = Field(default_factory=list)
