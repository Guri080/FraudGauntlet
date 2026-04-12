"""Verify the TypeScript export script produces a valid, complete file."""

from __future__ import annotations

from scripts.export_ts_types import render


def test_ts_export_contains_every_public_schema() -> None:
    ts = render()
    expected = [
        "export type Verdict",
        "export interface RuleCitation",
        "export interface Flag",
        "export interface FaceMatchResult",
        "export interface ExtractedId",
        "export interface BarcodeResult",
        "export interface AuthenticityScore",
        "export interface IdVerificationResult",
        "export interface FieldMatch",
        "export interface PageDiscrepancy",
        "export interface CrossDocResult",
        "export interface TamperingResult",
        "export interface ComplianceResult",
        "export interface Checks",
        "export interface VerificationResult",
    ]
    for marker in expected:
        assert marker in ts, f"missing: {marker}"


def test_ts_export_renders_enum_as_string_union() -> None:
    ts = render()
    assert 'export type Verdict = "PASS" | "REVIEW" | "FAIL";' in ts


def test_ts_export_preserves_optional_vs_required() -> None:
    ts = render()
    # VerificationResult.request_id is required.
    assert "  request_id: string;" in ts
    # ExtractedId fields all default to None → optional in TS.
    assert "  first_name?: string | null;" in ts


def test_ts_export_has_header() -> None:
    ts = render()
    assert ts.startswith("// AUTO-GENERATED")
