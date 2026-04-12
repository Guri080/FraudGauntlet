"""Shared primitives used across every result schema.

`Verdict`, `RuleCitation`, and `Flag` live here so sibling modules
(`face.py`, `id_doc.py`, …) can import them without creating a cycle
with `verification.py`. `verification.py` re-exports these so the
public API matches the CLAUDE.md §6 contract.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class Verdict(StrEnum):
    PASS = "PASS"
    REVIEW = "REVIEW"
    FAIL = "FAIL"


class RuleCitation(BaseModel):
    """Regulatory citation attached to every flag.

    Populated by `app.rules.attach_rule()` from `rules.yaml`.
    """

    authority: str | None = None
    section: str | None = None
    description: str
    refs: list[str] = Field(default_factory=list)


class Flag(BaseModel):
    """A single fraud / compliance signal with its regulatory citation."""

    code: str
    severity: Literal["HARD_FAIL", "SOFT_WARN"]
    rule: RuleCitation
