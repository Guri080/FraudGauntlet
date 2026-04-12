"""Vision-service facade.

The backend never imports CV libraries. Every call into vision goes
through the `VisionClient` Protocol below. Two concrete implementations:

- `MockVisionClient` reads fixture JSON from `backend/tests/fixtures/vision/`
  and selects which fixture by substring-matching the uploaded ID-front
  filename (e.g. `photo_swap_front.jpg` → `photo_swap.json`). Falls back
  to `clean_pass.json`. This lets the whole pipeline run without the real
  vision service.

- `RealVisionClient` is a plug-and-play HTTP bridge. Each method POSTs
  multipart to the vision service at `settings.vision_base_url` and
  parses the response into a Pydantic model. The vision teammate just
  needs to expose the endpoints documented in
  `API_DOCS/02-vision-endpoints.md`; no backend code changes when they
  ship. Flip `USE_MOCK_VISION=false` and it Just Works.
"""

from __future__ import annotations

import json
import mimetypes
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Protocol, cast

import httpx

from app.config import Settings
from app.core.errors import VisionUnavailable
from app.core.logging import get_logger
from app.rules import attach_rule
from app.schemas import (
    AuthenticityScore,
    BarcodeResult,
    ExtractedId,
    FaceMatchResult,
    FieldMatch,
    TamperingResult,
)

logger = get_logger(__name__)

_FIXTURES_DIR = Path(__file__).resolve().parent.parent.parent / "tests" / "fixtures" / "vision"
_DEFAULT_SCENARIO = "clean_pass"

# Ordered: first substring match wins. Longer/more-specific slugs come first so
# e.g. "expiring_soon" is picked before "expired_id". `clean_pass` is the fallback.
_SCENARIOS = (
    "vision_coverage",
    "multi_page_inconsistency",
    "low_face_confidence",
    "soft_authenticity",
    "expiring_soon",
    "barcode_desync",
    "partial_name",
    "out_of_state",
    "photo_swap",
    "expired_id",
    "clean_pass",
)

_RELATIVE_DATE_RE = re.compile(r"^([+-])(\d+)d$")


def _resolve_relative_dates(obj: Any, today: date) -> Any:
    """Replace `+Nd` / `-Nd` tokens with absolute ISO dates throughout `obj`.

    Only applied to fixture payloads by `MockVisionClient` so tests and demos
    don't rot as time marches. Real vision responses are never rewritten.
    """
    if isinstance(obj, dict):
        return {k: _resolve_relative_dates(v, today) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_resolve_relative_dates(v, today) for v in obj]
    if isinstance(obj, str):
        m = _RELATIVE_DATE_RE.match(obj)
        if m:
            sign, n = m.group(1), int(m.group(2))
            delta = timedelta(days=n if sign == "+" else -n)
            return (today + delta).isoformat()
    return obj


_DEFAULT_MIME = "application/octet-stream"


def decorate_raw_flags_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Replace raw-string flag entries in `payload['flags']` with decorated
    `Flag` dicts (via `attach_rule`). Returns the payload unchanged when no
    flags are present. Shared by `MockVisionClient` and `RealVisionClient`.

    Per CLAUDE.md §7: vision emits raw codes; backend decorates them with
    regulatory citations on the way out. Both clients apply the same rule
    so downstream code can always assume `Flag` objects.
    """
    flags = payload.get("flags", [])
    if not flags:
        return payload
    decorated = [attach_rule(f).model_dump() if isinstance(f, str) else f for f in flags]
    return {**payload, "flags": decorated}


def _guess_mime(path: Path) -> str:
    mime, _ = mimetypes.guess_type(path.name)
    return mime or _DEFAULT_MIME


# --------------------------- Protocol ---------------------------


class VisionClient(Protocol):
    """Exactly the surface the backend uses — nothing else."""

    async def face_match(self, selfie: Path, id_front: Path) -> FaceMatchResult: ...

    async def extract_id(self, id_front: Path) -> ExtractedId: ...

    async def decode_barcode(self, id_back: Path) -> BarcodeResult: ...

    async def authenticity(self, id_front: Path, id_back: Path) -> AuthenticityScore: ...

    async def tampering(self, id_front: Path) -> TamperingResult: ...

    async def cross_doc(self, extracted: ExtractedId, doc: Path) -> list[FieldMatch]: ...

    async def aclose(self) -> None: ...


def _pick_scenario(id_front: Path) -> str:
    """Return the scenario slug whose substring appears in the ID-front filename."""
    name = id_front.name.lower()
    for scenario in _SCENARIOS:
        if scenario in name:
            return scenario
    return _DEFAULT_SCENARIO


# --------------------------- Mock ---------------------------


class MockVisionClient:
    """Fixture-backed VisionClient for local dev and tests."""

    def __init__(self, fixtures_dir: Path | None = None) -> None:
        self._fixtures_dir = fixtures_dir or _FIXTURES_DIR
        self._cache: dict[str, dict[str, Any]] = {}

    def _load(self, scenario: str) -> dict[str, Any]:
        # Raw JSON is cached per scenario; relative date tokens (`+Nd`) are
        # resolved on every access so values stay current as the clock moves.
        if scenario not in self._cache:
            path = self._fixtures_dir / f"{scenario}.json"
            if not path.is_file():
                # Fallback so broken mocks don't explode the whole pipeline.
                path = self._fixtures_dir / f"{_DEFAULT_SCENARIO}.json"
            parsed = json.loads(path.read_text(encoding="utf-8"))
            self._cache[scenario] = cast(dict[str, Any], parsed)
        resolved = _resolve_relative_dates(self._cache[scenario], date.today())
        return cast(dict[str, Any], resolved)

    def _data_for(self, id_front: Path, key: str) -> dict[str, Any]:
        scenario = _pick_scenario(id_front)
        value = self._load(scenario).get(key, {})
        return cast(dict[str, Any], value)

    async def face_match(self, selfie: Path, id_front: Path) -> FaceMatchResult:
        return FaceMatchResult.model_validate(
            decorate_raw_flags_payload(self._data_for(id_front, "face_match"))
        )

    async def extract_id(self, id_front: Path) -> ExtractedId:
        return ExtractedId.model_validate(self._data_for(id_front, "extract_id"))

    async def decode_barcode(self, id_back: Path) -> BarcodeResult:
        # id_back filename also carries the scenario in demo (e.g. photo_swap_back.jpg).
        return BarcodeResult.model_validate(
            decorate_raw_flags_payload(self._data_for(id_back, "decode_barcode"))
        )

    async def authenticity(self, id_front: Path, id_back: Path) -> AuthenticityScore:
        return AuthenticityScore.model_validate(
            decorate_raw_flags_payload(self._data_for(id_front, "authenticity"))
        )

    async def tampering(self, id_front: Path) -> TamperingResult:
        return TamperingResult.model_validate(
            decorate_raw_flags_payload(self._data_for(id_front, "tampering"))
        )

    async def cross_doc(self, extracted: ExtractedId, doc: Path) -> list[FieldMatch]:
        # Not used by the MVP orchestrator — backend runs pure-Python cross_doc.
        # Returned here so the Protocol is satisfied and future integration is trivial.
        scenario = _pick_scenario(doc)
        raw = self._load(scenario).get("cross_doc_advisory", [])
        return [FieldMatch.model_validate(item) for item in raw]

    async def aclose(self) -> None:
        """Nothing to close for the mock; present for Protocol symmetry."""
        return None


# --------------------------- Real (HTTP bridge) ---------------------------


class RealVisionClient:
    """Plug-and-play HTTP bridge to the vision service.

    Every method POSTs multipart/form-data to `settings.vision_base_url`
    and parses the JSON response into a Pydantic model. The vision team
    only needs to honor the HTTP contract in
    `API_DOCS/02-vision-endpoints.md`; no backend code changes needed.

    Error mapping: 4xx/5xx, connection errors, and timeouts all surface
    as `VisionUnavailable` (RFC 7807 503 to the caller).
    """

    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        self._base_url = settings.vision_base_url.rstrip("/")
        self._timeout = settings.vision_timeout_seconds
        # `client` is injectable for tests (respx mounts against a specific instance).
        self._client = client or httpx.AsyncClient(timeout=self._timeout)
        self._owns_client = client is None

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    # ----- transport -----

    async def _post(
        self,
        endpoint: str,
        files: dict[str, tuple[str, bytes, str]],
        data: dict[str, str] | None = None,
    ) -> Any:
        """POST multipart and return the parsed JSON body (object or array)."""
        url = f"{self._base_url}{endpoint}"
        try:
            resp = await self._client.post(url, files=files, data=data)
        except httpx.TimeoutException as exc:
            raise VisionUnavailable(
                f"Vision service timed out at {endpoint} after {self._timeout}s",
                extras={"endpoint": endpoint},
            ) from exc
        except httpx.HTTPError as exc:
            raise VisionUnavailable(
                f"Vision service unreachable at {endpoint}: {exc}",
                extras={"endpoint": endpoint},
            ) from exc

        if resp.status_code >= 400:
            raise VisionUnavailable(
                f"Vision service returned {resp.status_code} at {endpoint}",
                extras={"endpoint": endpoint, "upstream_status": resp.status_code},
            )

        try:
            return resp.json()
        except ValueError as exc:
            raise VisionUnavailable(
                f"Vision service returned non-JSON body at {endpoint}",
                extras={"endpoint": endpoint},
            ) from exc

    @staticmethod
    def _file_part(path: Path) -> tuple[str, bytes, str]:
        return (path.name, path.read_bytes(), _guess_mime(path))

    # ----- methods (one per VisionClient contract) -----

    async def face_match(self, selfie: Path, id_front: Path) -> FaceMatchResult:
        body = await self._post(
            "/face-match",
            files={
                "selfie": self._file_part(selfie),
                "id_front": self._file_part(id_front),
            },
        )
        return FaceMatchResult.model_validate(
            decorate_raw_flags_payload(cast(dict[str, Any], body))
        )

    async def extract_id(self, id_front: Path) -> ExtractedId:
        body = await self._post(
            "/ocr/id",
            files={"file": self._file_part(id_front)},
        )
        return ExtractedId.model_validate(cast(dict[str, Any], body))

    async def decode_barcode(self, id_back: Path) -> BarcodeResult:
        body = await self._post(
            "/barcode/decode",
            files={"file": self._file_part(id_back)},
        )
        return BarcodeResult.model_validate(decorate_raw_flags_payload(cast(dict[str, Any], body)))

    async def authenticity(self, id_front: Path, id_back: Path) -> AuthenticityScore:
        body = await self._post(
            "/authenticity",
            files={
                "id_front": self._file_part(id_front),
                "id_back": self._file_part(id_back),
            },
        )
        return AuthenticityScore.model_validate(
            decorate_raw_flags_payload(cast(dict[str, Any], body))
        )

    async def tampering(self, id_front: Path) -> TamperingResult:
        body = await self._post(
            "/tampering",
            files={"file": self._file_part(id_front)},
        )
        return TamperingResult.model_validate(
            decorate_raw_flags_payload(cast(dict[str, Any], body))
        )

    async def cross_doc(self, extracted: ExtractedId, doc: Path) -> list[FieldMatch]:
        body = await self._post(
            "/cross-doc",
            files={"secondary_doc": self._file_part(doc)},
            data={"extracted_id": extracted.model_dump_json()},
        )
        # Vision's `/cross-doc` may return either a bare JSON array or an
        # object with a `"fields"` key — accept both.
        items = body if isinstance(body, list) else body.get("fields", [])
        return [FieldMatch.model_validate(item) for item in items]


# --------------------------- Factory ---------------------------


def build_vision_client(settings: Settings) -> VisionClient:
    """Factory used by `app.deps.get_vision_client`.

    Returns a `MockVisionClient` (fixture-backed) when `USE_MOCK_VISION=true`,
    else a `RealVisionClient` (HTTP bridge) pointed at `VISION_BASE_URL`.
    """
    if settings.use_mock_vision:
        return MockVisionClient()
    return RealVisionClient(settings)
