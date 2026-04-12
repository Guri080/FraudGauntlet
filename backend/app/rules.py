"""Regulatory citation engine.

`attach_rule(code, **ctx)` wraps a raw flag code (from vision or derived
in backend) into a fully-populated `Flag` with its `RuleCitation`. The
citation table lives in `rules.yaml` next to this module.

Per CLAUDE.md §7: every `Flag.code` in any API response arrives as a
decorated object, never a bare string. Vision emits raw codes; backend
decorates them on the way out.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, cast

import yaml

from app.schemas import Flag, RuleCitation

_RULES_PATH = Path(__file__).parent / "rules.yaml"


@lru_cache(maxsize=1)
def _load() -> dict[str, dict[str, Any]]:
    """Parse rules.yaml exactly once per process."""
    data = yaml.safe_load(_RULES_PATH.read_text(encoding="utf-8")) or {}
    return cast(dict[str, dict[str, Any]], data)


def attach_rule(code: str, **ctx: Any) -> Flag:
    """Return a fully-decorated `Flag` for the given code.

    `ctx` fills `{placeholders}` in the YAML `description` template
    (e.g. `attach_rule("EXPIRING_SOON", days=12)`). Unknown codes return
    a `Flag` with an empty citation — tests catch this so we notice fast.
    """
    rule = _load().get(code, {})
    desc_template: str = rule.get("description", "")
    description = desc_template.format(**ctx) if ctx and desc_template else desc_template
    severity = rule.get("severity", "SOFT_WARN")
    return Flag(
        code=code,
        severity=severity,
        rule=RuleCitation(
            authority=rule.get("authority"),
            section=rule.get("section"),
            description=description,
            refs=list(rule.get("secondary_refs") or []),
        ),
    )


def all_codes() -> set[str]:
    """Every flag code defined in `rules.yaml`. Used by tests."""
    return set(_load().keys())
