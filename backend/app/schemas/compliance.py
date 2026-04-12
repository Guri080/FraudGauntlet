"""Compliance result (L4): expiration, in-state, ID type, notary commission."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

from app.schemas._common import Flag


class ComplianceContext(BaseModel):
    """Optional request-side input for `POST /verify` compliance checks.

    Every field is optional: when absent, the corresponding rule simply
    doesn't fire (rather than failing the request). This keeps the
    endpoint usable for a quick ID-only verify with no transaction context.
    """

    transaction_state: str | None = Field(
        default=None,
        description="Two-letter state code of the transaction (e.g. 'TX').",
    )
    notary_commission_state: str | None = Field(
        default=None,
        description="Two-letter state code where the notary is commissioned.",
    )
    notary_commission_expires: date | None = Field(
        default=None,
        description="Expiration date of the notary commission, ISO-8601.",
    )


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
