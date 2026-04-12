"""Tests for the citation engine.

These guard the CLAUDE.md §7 contract:
- every yaml entry has required fields + valid severity
- attach_rule produces a decorated `Flag`
- template placeholders render
- every code used in `app/` source appears in yaml (forward safety net —
  will start firing once services call `attach_rule()` in Step 4)
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from app.rules import _RULES_PATH, all_codes, attach_rule

_VALID_SEVERITIES = {"HARD_FAIL", "SOFT_WARN"}

_APP_DIR = Path(__file__).resolve().parent.parent / "app"
_CODE_LITERAL_RE = re.compile(r'attach_rule\(\s*"([A-Z_]+)"')


def _source_codes() -> set[str]:
    """Grep `app/` for `attach_rule("CODE"...)` literals."""
    found: set[str] = set()
    for path in _APP_DIR.rglob("*.py"):
        if path.name == "rules.py":  # skip the engine itself
            continue
        found.update(_CODE_LITERAL_RE.findall(path.read_text(encoding="utf-8")))
    return found


def test_every_yaml_entry_has_required_fields() -> None:
    import yaml

    raw = yaml.safe_load(_RULES_PATH.read_text(encoding="utf-8"))
    assert isinstance(raw, dict) and raw, "rules.yaml is empty"
    for code, rule in raw.items():
        assert isinstance(rule, dict), f"{code}: not a mapping"
        assert rule.get("severity") in _VALID_SEVERITIES, f"{code}: bad severity"
        assert rule.get("description"), f"{code}: empty description"
        assert rule.get("authority"), f"{code}: missing authority"


def test_attach_rule_populates_citation() -> None:
    flag = attach_rule("EXPIRED", days=3)
    assert flag.code == "EXPIRED"
    assert flag.severity == "HARD_FAIL"
    assert flag.rule.authority == "NIST SP 800-63A"
    assert "3" in flag.rule.description
    assert flag.rule.refs  # non-empty secondary refs


def test_attach_rule_renders_template() -> None:
    flag = attach_rule("EXPIRING_SOON", days=12)
    assert "12" in flag.rule.description
    assert flag.severity == "SOFT_WARN"


def test_attach_rule_unknown_code_returns_empty_citation() -> None:
    """Unknown codes should not raise — they just produce an empty Flag."""
    flag = attach_rule("TOTALLY_MADE_UP_CODE")
    assert flag.code == "TOTALLY_MADE_UP_CODE"
    assert flag.severity == "SOFT_WARN"  # default
    assert flag.rule.description == ""
    assert flag.rule.authority is None


def test_every_code_used_in_source_exists_in_yaml() -> None:
    """Forward safety net: any `attach_rule("X")` literal in `app/` must
    resolve in rules.yaml. Currently vacuous — no callers yet."""
    missing = _source_codes() - all_codes()
    assert not missing, f"codes used in source but missing from yaml: {sorted(missing)}"


@pytest.mark.skip(reason="re-enable after Step 4 orchestrator wires attach_rule into services")
def test_every_yaml_entry_is_referenced_somewhere() -> None:
    unused = all_codes() - _source_codes()
    assert not unused, f"yaml entries never used in source: {sorted(unused)}"
