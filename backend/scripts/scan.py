"""End-to-end smoke test: run real ID images through the full backend pipeline.

Takes a selfie + ID front + ID back from `backend/samples/` (stems match by
convention — see `backend/samples/README.md`), POSTs them to
`POST /api/v1/verify` via an in-process ASGI transport, and pretty-prints the
full `VerificationResult` including every flag's regulatory citation and any
`retake_required` hints.

Usage:
    cd backend
    # In another terminal, boot vision:
    cd ../vision && uv run uvicorn app.main:app --port 9000 --reload
    # Back in backend:
    uv run python scripts/scan.py

Flags:
    --samples-dir PATH     default ./samples
    --transaction-state X  2-letter state; drives OUT_OF_STATE_ID_* compliance
    --mock-vision          use MockVisionClient instead of real :9000 (no
                           vision process needed)
    --persist              write the result to whatever DATABASE_URL is set
                           (default is DB-off during script runs so Supabase
                           stays clean)
    --json                 emit raw VerificationResult JSON instead of the
                           pretty summary
    --vision-url URL       override VISION_BASE_URL

Exits:
    0   verdict produced (regardless of PASS / REVIEW / FAIL)
    1   transport error (vision unreachable, bad multipart, etc.)
    2   missing required sample files
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any

# IMPORTANT: override env BEFORE importing app.main so pydantic-settings picks
# it up the first (and only) time. Mirrors the trick in tests/conftest.py.


def _prepare_env(args: argparse.Namespace) -> None:
    # Vision toggle. Script default is real vision; --mock-vision flips.
    os.environ["USE_MOCK_VISION"] = "true" if args.mock_vision else "false"
    if args.vision_url:
        os.environ["VISION_BASE_URL"] = args.vision_url
    # DB off by default — avoids accidental Supabase writes while iterating.
    os.environ["STORE_VERIFICATIONS"] = "true" if args.persist else "false"
    # Silence structlog INFO noise when emitting machine-readable JSON so
    # piping into jq works cleanly. In pretty mode the log lines are
    # informative debug output above the verdict card.
    if args.json:
        os.environ.setdefault("LOG_LEVEL", "WARNING")


_REQUIRED_STEMS = ("selfie", "id_front", "id_back")
_OPTIONAL_STEMS = ("secondary_doc",)
_IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")
_DOC_EXTS = (*_IMAGE_EXTS, ".pdf")

_CONTENT_TYPE = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
}


def _find(samples_dir: Path, stem: str, exts: tuple[str, ...]) -> Path | None:
    for ext in exts:
        p = samples_dir / f"{stem}{ext}"
        if p.is_file():
            return p
    return None


def _discover(samples_dir: Path) -> tuple[dict[str, Path], list[str]]:
    """Return {field_name: Path} and a list of missing required stems."""
    found: dict[str, Path] = {}
    missing: list[str] = []
    for stem in _REQUIRED_STEMS:
        p = _find(samples_dir, stem, _IMAGE_EXTS)
        if p is None:
            missing.append(stem)
        else:
            found[stem] = p
    for stem in _OPTIONAL_STEMS:
        p = _find(samples_dir, stem, _DOC_EXTS)
        if p is not None:
            found[stem] = p
    return found, missing


def _mime(p: Path) -> str:
    return _CONTENT_TYPE.get(p.suffix.lower(), "application/octet-stream")


# --------------------------- HTTP roundtrip ---------------------------


async def _run_verify(args: argparse.Namespace, files: dict[str, Path]) -> dict[str, Any]:
    # Import here so env overrides take effect first.
    from asgi_lifespan import LifespanManager
    from httpx import ASGITransport, AsyncClient

    from app.main import app

    multipart: dict[str, tuple[str, bytes, str]] = {}
    for field, path in files.items():
        multipart[field] = (path.name, path.read_bytes(), _mime(path))

    data: dict[str, str] = {}
    if args.transaction_state:
        data["transaction_state"] = args.transaction_state.upper()

    async with LifespanManager(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://scan", timeout=60.0) as client:
            resp = await client.post("/api/v1/verify", files=multipart, data=data)

    body: dict[str, Any] = resp.json()
    if resp.status_code >= 400:
        # Let the caller render / exit on this.
        body["_http_status"] = resp.status_code
    return body


# --------------------------- Pretty printing ---------------------------


_VERDICT_COLOR = {"PASS": "\033[32m", "REVIEW": "\033[33m", "FAIL": "\033[31m"}
_RESET = "\033[0m"
_DIM = "\033[2m"
_BOLD = "\033[1m"


def _use_color() -> bool:
    return sys.stdout.isatty() and os.environ.get("NO_COLOR") is None


def _color(text: str, code: str) -> str:
    if not _use_color():
        return text
    return f"{code}{text}{_RESET}"


def _print_error_body(body: dict[str, Any]) -> None:
    status = body.pop("_http_status", "??")
    print(_color(f"✗ HTTP {status} {body.get('title', 'Error')}", "\033[31m"))
    if body.get("detail"):
        print(f"  {body['detail']}")
    if body.get("instance"):
        print(_color(f"  instance: {body['instance']}", _DIM))
    if body.get("request_id"):
        print(_color(f"  request_id: {body['request_id']}", _DIM))
    suppress = {"type", "title", "status", "detail", "instance", "request_id"}
    extras = {k: v for k, v in body.items() if k not in suppress}
    if extras:
        print(_color(f"  extras: {json.dumps(extras)}", _DIM))


def _print_pretty(body: dict[str, Any], mock: bool) -> None:
    verdict = body["verdict"]
    score = body["trust_score"]
    reasons = body.get("reasons", [])
    retake = body.get("retake_required", [])
    checks = body.get("checks", {})

    color = _VERDICT_COLOR.get(verdict, "")
    mode_tag = _color("(mock vision)", _DIM) if mock else ""

    # ── Headline card ──────────────────────────────────────────────
    print()
    print(_color("╭─ VERIFICATION RESULT " + "─" * 40 + "╮", _DIM))
    print(f"│ request_id:  {body.get('request_id', '?')}  {mode_tag}")
    print(f"│ verdict:     {_color(verdict, color + _BOLD)}")
    bar_len = 24
    filled = int(round(score * bar_len))
    bar = _color("█" * filled, color) + _color("░" * (bar_len - filled), _DIM)
    print(f"│ trust_score: {score:.2f}  {bar}")
    if reasons:
        print(f"│ reasons:     {', '.join(reasons)}")
    print(_color("╰" + "─" * 62 + "╯", _DIM))

    # ── Retake prompts (if any) ────────────────────────────────────
    if retake:
        print()
        print(_color("⚠  RETAKE REQUIRED", "\033[33m"))
        for hint in retake:
            print(f"    • {_color(hint['field'], _BOLD)}  ({hint['code']})")
            print(f"      {hint['message']}")
            print(_color(f"      → {hint['hint']}", _DIM))

    # ── Per-check breakdown ────────────────────────────────────────
    print()
    print(_color("─ CHECKS " + "─" * 55, _DIM))

    def _render_check(name: str, data: dict[str, Any] | None) -> None:
        if data is None:
            print(f"  {name:<18} {_color('(not provided)', _DIM)}")
            return
        conf = data.get("confidence")
        flags = data.get("flags", []) or []
        hard = sum(1 for f in flags if f.get("severity") == "HARD_FAIL")
        icon = "✓" if data.get("passed") and not flags else ("✗" if hard else "⚠" if flags else "✓")
        tail = f"({len(flags)} flag{'s' if len(flags) != 1 else ''})" if flags else ""
        conf_str = f"confidence {conf:.2f}" if isinstance(conf, (int, float)) else ""
        print(f"  {name:<18} {conf_str}  {icon} {tail}".rstrip())
        for flag in flags:
            _render_flag(flag, indent=6)

    _render_check("face_match", checks.get("face_match"))
    _render_check("id_verification", checks.get("id_verification"))
    _render_check("cross_doc", checks.get("cross_doc"))
    _render_check("tampering", checks.get("tampering"))
    _render_check("compliance", checks.get("compliance"))

    # Extras worth calling out on the compliance + cross_doc cards.
    comp = checks.get("compliance") or {}
    if (days := comp.get("days_to_expiration")) is not None:
        msg = f"expired {abs(days)} day(s) ago" if days < 0 else f"{days} day(s) to expiration"
        print(_color(f"      days_to_expiration: {days} — {msg}", _DIM))

    xdoc = checks.get("cross_doc") or {}
    if xdoc.get("page_discrepancies"):
        print(
            _color(
                f"      page_discrepancies: {len(xdoc['page_discrepancies'])} across "
                f"{xdoc.get('pages_analyzed', '?')} pages",
                _DIM,
            )
        )
        for d in xdoc["page_discrepancies"]:
            print(
                _color(
                    f"        • page {d['page']} {d['field']}: expected {d['expected']!r} "
                    f"found {d['found']!r}",
                    _DIM,
                )
            )

    print()


def _render_flag(flag: dict[str, Any], indent: int) -> None:
    pad = " " * indent
    rule = flag.get("rule") or {}
    sev = flag.get("severity", "?")
    sev_color = "\033[31m" if sev == "HARD_FAIL" else "\033[33m"
    print(f"{pad}• {_color(flag.get('code', '?'), _BOLD)}  {_color(f'[{sev}]', sev_color)}")
    cite = " ".join(filter(None, [rule.get("authority"), rule.get("section")]))
    if cite:
        print(_color(f"{pad}  {cite}", _DIM))
    if rule.get("description"):
        print(_color(f'{pad}  "{rule["description"]}"', _DIM))


# --------------------------- Entry point ---------------------------


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run a full /verify scan against real vision + real sample JPEGs.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    default_samples = Path(__file__).resolve().parent.parent / "samples"
    parser.add_argument(
        "--samples-dir",
        type=Path,
        default=default_samples,
        help=f"Folder with selfie/id_front/id_back images (default: {default_samples})",
    )
    parser.add_argument(
        "--transaction-state",
        type=str,
        default=None,
        help="2-letter state code (e.g. TX). Drives OUT_OF_STATE_ID_* compliance checks.",
    )
    parser.add_argument(
        "--mock-vision",
        action="store_true",
        help="Use MockVisionClient instead of calling a real vision service.",
    )
    parser.add_argument(
        "--persist",
        action="store_true",
        help="Write the result to the configured DATABASE_URL (Supabase). Off by default.",
    )
    parser.add_argument("--json", action="store_true", help="Emit raw VerificationResult JSON.")
    parser.add_argument(
        "--vision-url",
        type=str,
        default=None,
        help="Override VISION_BASE_URL (default honors backend/.env).",
    )
    return parser.parse_args()


def main() -> int:
    args = _parse_args()

    samples_dir: Path = args.samples_dir.resolve()
    if not samples_dir.is_dir():
        print(_color(f"✗ samples dir not found: {samples_dir}", "\033[31m"), file=sys.stderr)
        return 2

    files, missing = _discover(samples_dir)
    if missing:
        print(_color("✗ missing required files in samples/:", "\033[31m"), file=sys.stderr)
        for stem in missing:
            print(
                f"    - {stem}{{{'/'.join(e.lstrip('.') for e in _IMAGE_EXTS)}}}", file=sys.stderr
            )
        print(file=sys.stderr)
        print(
            _color("See backend/samples/README.md for the expected layout.", _DIM), file=sys.stderr
        )
        return 2

    _prepare_env(args)

    body = asyncio.run(_run_verify(args, files))

    if "_http_status" in body:
        _print_error_body(body)
        return 1

    if args.json:
        print(json.dumps(body, indent=2))
        return 0

    _print_pretty(body, mock=args.mock_vision)
    return 0


if __name__ == "__main__":
    sys.exit(main())
