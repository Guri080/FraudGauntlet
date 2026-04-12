"""Pure-Python compliance engine (L4).

Consumes an `ExtractedId` + optional `ComplianceContext` and emits a
`ComplianceResult` with decorated `Flag` objects. No vision calls.
"""

from __future__ import annotations

from datetime import date

from app.rules import attach_rule
from app.schemas import ComplianceContext, ComplianceResult, ExtractedId, Flag

_EXPIRING_SOON_DAYS = 30


def _confidence(hard_count: int, soft_count: int) -> float:
    raw = 1.0 - 0.25 * hard_count - 0.1 * soft_count
    return max(0.0, min(1.0, raw))


def evaluate(
    extracted: ExtractedId,
    ctx: ComplianceContext | None = None,
    *,
    today: date | None = None,
) -> ComplianceResult:
    """Run all compliance checks, return a populated `ComplianceResult`.

    `today` is injectable for deterministic tests.
    """
    ctx = ctx or ComplianceContext()
    now = today or date.today()
    flags: list[Flag] = []

    # ---- Expiration ----
    days_to_expiration: int | None = None
    expiration_ok = True
    if extracted.expiration is None:
        expiration_ok = False  # can't prove validity
    else:
        delta = (extracted.expiration - now).days
        days_to_expiration = delta
        if delta < 0:
            flags.append(attach_rule("EXPIRED", days=abs(delta)))
            expiration_ok = False
        elif delta < _EXPIRING_SOON_DAYS:
            flags.append(attach_rule("EXPIRING_SOON", days=delta))

    # ---- In-state ----
    state_ok = True
    tx_state = (ctx.transaction_state or "").upper()
    issuing = (extracted.issuing_state or "").upper()
    if tx_state and issuing and tx_state != issuing:
        if tx_state == "TX":
            flags.append(attach_rule("OUT_OF_STATE_ID_TX"))
            state_ok = False
        elif tx_state == "FL":
            flags.append(attach_rule("OUT_OF_STATE_ID_FL"))
            state_ok = False

    # ---- Notary commission ----
    notary_ok = True
    if ctx.notary_commission_expires is not None and ctx.notary_commission_expires < now:
        flags.append(attach_rule("EXPIRED_NOTARY_COMMISSION"))
        notary_ok = False

    hard = sum(1 for f in flags if f.severity == "HARD_FAIL")
    soft = sum(1 for f in flags if f.severity == "SOFT_WARN")

    return ComplianceResult(
        passed=hard == 0 and expiration_ok,
        confidence=_confidence(hard, soft),
        expiration_ok=expiration_ok,
        state_ok=state_ok,
        id_type_ok=True,
        notary_commission_ok=notary_ok,
        days_to_expiration=days_to_expiration,
        flags=flags,
    )
