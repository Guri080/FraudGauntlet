"""Compliance service edge cases (CLAUDE.md §12 reference list)."""

from __future__ import annotations

from datetime import date, timedelta

from app.schemas import ComplianceContext, ExtractedId
from app.services.compliance import evaluate

_TODAY = date(2026, 4, 12)


def _extracted(**overrides: object) -> ExtractedId:
    base = dict(
        first_name="JANE",
        last_name="DOE",
        dob=date(1990, 4, 12),
        issuing_state="TX",
        expiration=_TODAY + timedelta(days=365),
    )
    base.update(overrides)
    return ExtractedId(**base)  # type: ignore[arg-type]


def test_expiring_soon_in_12_days_is_soft_warn() -> None:
    res = evaluate(_extracted(expiration=_TODAY + timedelta(days=12)), today=_TODAY)
    codes = [f.code for f in res.flags]
    assert "EXPIRING_SOON" in codes
    assert "EXPIRED" not in codes
    assert res.passed is True  # soft warn, not a hard fail
    assert res.days_to_expiration == 12


def test_expired_3_days_ago_is_hard_fail() -> None:
    res = evaluate(_extracted(expiration=_TODAY - timedelta(days=3)), today=_TODAY)
    codes = [f.code for f in res.flags]
    assert "EXPIRED" in codes
    assert res.passed is False
    assert res.days_to_expiration == -3


def test_out_of_state_tx_signer() -> None:
    res = evaluate(
        _extracted(issuing_state="CA"),
        ctx=ComplianceContext(transaction_state="TX"),
        today=_TODAY,
    )
    codes = [f.code for f in res.flags]
    assert "OUT_OF_STATE_ID_TX" in codes
    assert res.state_ok is False


def test_out_of_state_fl_signer() -> None:
    res = evaluate(
        _extracted(issuing_state="NY"),
        ctx=ComplianceContext(transaction_state="FL"),
        today=_TODAY,
    )
    assert "OUT_OF_STATE_ID_FL" in [f.code for f in res.flags]


def test_expired_notary_commission_is_hard_fail() -> None:
    res = evaluate(
        _extracted(),
        ctx=ComplianceContext(notary_commission_expires=_TODAY - timedelta(days=30)),
        today=_TODAY,
    )
    assert "EXPIRED_NOTARY_COMMISSION" in [f.code for f in res.flags]
    assert res.notary_commission_ok is False
    assert res.passed is False


def test_no_expiration_marks_unverified() -> None:
    res = evaluate(_extracted(expiration=None), today=_TODAY)
    assert res.days_to_expiration is None
    assert res.expiration_ok is False
    assert res.passed is False
    assert not any(f.code == "EXPIRED" for f in res.flags)


def test_clean_id_with_no_context_passes() -> None:
    res = evaluate(_extracted(), today=_TODAY)
    assert res.passed is True
    assert res.flags == []
    assert res.confidence == 1.0
