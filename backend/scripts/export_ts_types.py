"""Export backend Pydantic schemas to a single TypeScript file.

Run:
    python scripts/export_ts_types.py > ../frontend/src/types/api.ts

The generated file is the only type contract the frontend needs. It
covers every model in `app.schemas.__all__`, emits enums as string
unions (safer than TS `enum`), and preserves `date`/`datetime`/`UUID`
as `string` (ISO / hex).
"""

from __future__ import annotations

import sys
import types
import typing
from datetime import date, datetime
from enum import Enum
from pathlib import Path
from uuid import UUID

# Allow running as a script from backend/ root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pydantic import BaseModel  # noqa: E402

from app import schemas  # noqa: E402

_PRIMITIVE_TS: dict[type, str] = {
    str: "string",
    int: "number",
    float: "number",
    bool: "boolean",
    date: "string",
    datetime: "string",
    UUID: "string",
    type(None): "null",
}


def _render_type(tp: object) -> str:
    if tp in _PRIMITIVE_TS:
        return _PRIMITIVE_TS[tp]  # type: ignore[index]

    origin = typing.get_origin(tp)
    args = typing.get_args(tp)

    if origin is typing.Literal:
        parts: list[str] = []
        for a in args:
            parts.append(f'"{a}"' if isinstance(a, str) else str(a))
        return " | ".join(parts)

    if origin in (list, typing.List):  # noqa: UP006
        return f"Array<{_render_type(args[0])}>"

    if origin in (tuple,):
        return f"Array<{_render_type(args[0])}>"

    if origin in (dict, typing.Dict):  # noqa: UP006
        return f"Record<{_render_type(args[0])}, {_render_type(args[1])}>"

    if origin is typing.Union or origin is types.UnionType:
        return " | ".join(_render_type(a) for a in args)

    if isinstance(tp, type):
        if issubclass(tp, BaseModel):
            return tp.__name__
        if issubclass(tp, Enum):
            return tp.__name__

    return "unknown"


def _render_enum(cls: type[Enum]) -> str:
    members = " | ".join(f'"{m.value}"' for m in cls)
    return f"export type {cls.__name__} = {members};"


def _render_model(cls: type[BaseModel]) -> str:
    doc = (cls.__doc__ or "").strip().splitlines()[0] if cls.__doc__ else None
    lines: list[str] = []
    if doc:
        lines.append(f"/** {doc} */")
    lines.append(f"export interface {cls.__name__} {{")
    for name, field in cls.model_fields.items():
        ts = _render_type(field.annotation)
        optional = "?" if not field.is_required() else ""
        lines.append(f"  {name}{optional}: {ts};")
    lines.append("}")
    return "\n".join(lines)


def _ordered_models() -> list[type]:
    """Emit types in dependency order so forward refs aren't needed."""
    return [
        schemas.Verdict,
        schemas.RuleCitation,
        schemas.Flag,
        schemas.FaceMatchResult,
        schemas.ExtractedId,
        schemas.BarcodeResult,
        schemas.AuthenticityScore,
        schemas.IdVerificationResult,
        schemas.FieldMatch,
        schemas.PageDiscrepancy,
        schemas.CrossDocResult,
        schemas.TamperingResult,
        schemas.ComplianceContext,
        schemas.ComplianceResult,
        schemas.Checks,
        schemas.RetakeHint,
        schemas.VerificationResult,
    ]


def render() -> str:
    header = [
        "// AUTO-GENERATED from backend/app/schemas. Do not edit by hand.",
        "// Regenerate: `python scripts/export_ts_types.py > ../frontend/src/types/api.ts`",
        "",
    ]
    body: list[str] = []
    for model in _ordered_models():
        if isinstance(model, type) and issubclass(model, Enum):
            body.append(_render_enum(model))
        elif isinstance(model, type) and issubclass(model, BaseModel):
            body.append(_render_model(model))
        body.append("")
    return "\n".join(header + body).rstrip() + "\n"


def main() -> None:
    sys.stdout.write(render())


if __name__ == "__main__":
    main()
