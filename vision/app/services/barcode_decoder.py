"""PDF417 back-barcode decode + AAMVA parser.

Two decoder engines plus a preprocessing ladder, in order:

1. **`zxing-cpp`** on the raw image — fast path for clean inputs.
2. **`zxing-cpp`** on progressively-tighter center crops with grayscale +
   autocontrast — catches phone-camera shots where the card is a small
   portion of the frame with lots of background (wallet, table, hands).
   At full res, zxing misses the barcode's quiet zone; cropping to
   roughly the card area restores it.
3. **`pdf417decoder`** (pure Python) on the raw image — last-chance
   fallback, decodes cleanly-framed synthetic fixtures.

Emits raw code string `BARCODE_UNDECODABLE` in `flags` when every
engine/preprocessing combo produces nothing. If we *did* decode but
the payload isn't AAMVA, we return `decoded=True` with all fields
`None` and no flag — a valid barcode, just not useful for ID verification.
"""

from __future__ import annotations

import asyncio
import logging
import re
import sys
from collections.abc import Iterator
from datetime import date
from pathlib import Path

from PIL import Image, ImageOps

from app.schemas.barcode import BarcodeResult

logger = logging.getLogger(__name__)

# AAMVA field codes we care about. Others (e.g. DAG street address,
# DAU height, DAY eye color) are parsed but ignored for now.
_FIRST_NAME = "DAC"
_LAST_NAME = "DCS"
_MIDDLE_NAME = "DAD"
_DOB = "DBB"
_EXPIRATION = "DBA"
_ISSUE_DATE = "DBD"
_LICENSE_NUMBER = "DAQ"
_LICENSE_CLASS = "DCA"
_ISSUING_STATE = "DAJ"
# Address components — AAMVA splits street / city / state / postal. We
# assemble a human-readable single-line address for UI display so the
# ID-card front address row can fall back when OCR misses it.
_ADDR_STREET = "DAG"
_ADDR_STREET2 = "DAH"
_ADDR_CITY = "DAI"
_ADDR_POSTAL = "DAK"

# AAMVA sentinel values that mean "field deliberately absent". Some states
# encode "no middle name" as the literal "NONE"; we treat these as None so
# downstream code doesn't try to match "NONE" against OCR text.
_AAMVA_SENTINELS = frozenset(
    {"NONE", "UNK", "UNKNOWN", "UNAVAIL", "UNAVAILABLE", "N/A", "NOT PROVIDED"}
)

# Many states pack the first field (usually DAQ) right after the subfile
# designator `DL` (or `ID`) on the same line as the ANSI header, with no
# newline in between. Split them before parsing so line-based extraction
# picks them up. Matches `DL` or `ID` followed immediately by a D-prefixed
# or Z-prefixed AAMVA field code. Fixed-width alternatives in the
# lookbehind (both 2 chars) are allowed in Python 3.7+.
_PACKED_HEADER_RE = re.compile(r"(?<=DL|ID)([DZ][A-Z]{2})")


def _parse_mmddyyyy(value: str | None) -> date | None:
    """AAMVA v8+ encodes dates as MMDDYYYY. Returns None on bad input."""
    if not value or len(value) != 8 or not value.isdigit():
        return None
    try:
        return date(int(value[4:8]), int(value[0:2]), int(value[2:4]))
    except ValueError:
        return None


def _parse_aamva(payload: str) -> dict[str, str]:
    """Walk a decoded PDF417 AAMVA payload; return {3-letter-code: value}.

    AAMVA payloads are mostly newline-separated records, each prefixed
    with a 3-letter code. One wrinkle: some state encodings (notably AZ,
    CA, TX) pack the first field immediately after the `DL` subfile
    designator on the same line as the ANSI file header. We normalize
    that by inserting a newline before any D-code that sits right after
    `DL`/`ID`, then split.

    Values equal to an AAMVA sentinel (`NONE`, `UNK`, etc.) are dropped
    so callers see `None` rather than the literal string.
    """
    # Split packed first-field (e.g. `...DLDAQP117...` → `...DL\nDAQP117...`).
    normalized = _PACKED_HEADER_RE.sub(r"\n\1", payload)

    fields: dict[str, str] = {}
    for line in normalized.splitlines():
        if len(line) < 3:
            continue
        code = line[:3]
        if not (code.isalpha() and code.isupper()):
            continue
        value = line[3:].strip()
        if not value or value.upper() in _AAMVA_SENTINELS:
            continue
        fields[code] = value
    return fields


def _decode_with_zxing(img: Image.Image) -> str | None:
    """Return the PDF417 payload text if zxing-cpp finds one, else None.

    We force `TextMode.Plain` so control bytes (\\n, \\r, \\x1e) come
    through as-is — the AAMVA line parser needs real newlines, not the
    `<LF>`/`<CR>` HRI escapes zxing emits by default.
    """
    try:
        import zxingcpp  # type: ignore[import-not-found]
    except ImportError:
        return None
    try:
        results = zxingcpp.read_barcodes(
            img,
            formats=zxingcpp.BarcodeFormat.PDF417,
            text_mode=zxingcpp.TextMode.Plain,
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("zxing_decode_raised: %s", exc)
        return None
    if not results:
        return None
    text: str = results[0].text
    return text


def _center_crop(img: Image.Image, pct: float) -> Image.Image:
    w, h = img.size
    cw, ch = int(w * pct), int(h * pct)
    x, y = (w - cw) // 2, (h - ch) // 2
    return img.crop((x, y, x + cw, y + ch))


def _preprocessing_ladder(img: Image.Image) -> Iterator[tuple[str, Image.Image]]:
    """Yield progressively-more-aggressive variants of the input image.

    Order is cheapest-first: the raw image works for most inputs. The
    tightened crops only matter when the card occupies a small portion
    of a phone-camera frame (and the barcode's quiet zone is swallowed
    by background noise at full resolution).
    """
    # 1. Raw — fastest path for well-framed images.
    yield ("raw", img)

    # 2. Grayscale + autocontrast on full image.
    gray = ImageOps.grayscale(img)
    yield ("gray+autoc", ImageOps.autocontrast(gray))

    # 3. Progressive center crops + gray/autoc.
    # 70% catches "card takes up most of frame" shots.
    # 50% catches "card centered with significant background" shots.
    for pct in (0.7, 0.5):
        cc = _center_crop(img, pct)
        yield (
            f"center-{int(pct * 100)}% gray+autoc",
            ImageOps.autocontrast(ImageOps.grayscale(cc)),
        )


def _decode_with_pdf417decoder(img: Image.Image) -> str | None:
    """Pure-Python fallback. Returns the payload text or None."""
    try:
        from pdf417decoder import PDF417Decoder  # type: ignore[import-untyped]
    except ImportError:
        return None
    try:
        decoder = PDF417Decoder(img)
        count = decoder.decode()
        if not count:
            return None
        payload = decoder.barcode_data_index_to_string(0)
    except Exception as exc:  # noqa: BLE001
        logger.warning("pdf417decoder_raised: %s", exc)
        return None
    if not payload:
        return None
    return str(payload)


def _decode_sync(path: Path) -> BarcodeResult:
    """Blocking decode — tried zxing-cpp first, pdf417decoder fallback."""
    try:
        with Image.open(path) as raw:
            raw.load()
            # Freshly-opened PIL images can be lazy; force into memory so
            # both decoders get a solid buffer.
            if raw.mode not in ("RGB", "L"):
                img: Image.Image = raw.convert("RGB")
            else:
                img = raw.copy()
    except Exception as exc:  # noqa: BLE001
        logger.warning("image_open_failed: %s", exc)
        return BarcodeResult(decoded=False, flags=["BARCODE_UNDECODABLE"])

    # Ladder: try zxing on each preprocessing variant, cheapest first.
    payload: str | None = None
    for tag, variant in _preprocessing_ladder(img):
        payload = _decode_with_zxing(variant)
        if payload is not None:
            logger.info("barcode_decoded_via_zxing", extra={"variant": tag})
            break

    # Final fallback: pdf417decoder on the raw image (pure-Python; handles
    # synthetic well-framed inputs).
    if payload is None:
        payload = _decode_with_pdf417decoder(img)
        if payload is not None:
            logger.info("barcode_decoded_via_pdf417decoder_fallback")

    if payload is None:
        return BarcodeResult(decoded=False, flags=["BARCODE_UNDECODABLE"])

    fields = _parse_aamva(payload)

    # Dump the raw AAMVA payload + parsed fields so we can tell whether
    # "Barcode Sync Passed" is real or a decode that missed fields.
    sys.stdout.write(
        "\n[barcode/decode] raw AAMVA payload:\n"
        f"{payload!r}\n"
        f"parsed_fields={fields}\n\n"
    )
    sys.stdout.flush()

    # AAMVA splits the address across DAG/DAH (street), DAI (city), DAJ
    # (state — also our issuing-state), DAK (postal). ZIP+4 is encoded as
    # 9 digits; format it `NNNNN-NNNN` when possible for readability.
    street_parts = [fields.get(_ADDR_STREET), fields.get(_ADDR_STREET2)]
    street = " ".join(p for p in street_parts if p)
    city = fields.get(_ADDR_CITY)
    state = fields.get(_ISSUING_STATE)
    postal_raw = fields.get(_ADDR_POSTAL)
    postal: str | None = None
    if postal_raw:
        digits = "".join(ch for ch in postal_raw if ch.isdigit())
        postal = f"{digits[:5]}-{digits[5:]}" if len(digits) == 9 else postal_raw
    city_state_zip = " ".join(
        p for p in [city, " ".join(x for x in [state, postal] if x)] if p and p.strip()
    )
    address = ", ".join(p for p in [street, city_state_zip] if p and p.strip()) or None

    return BarcodeResult(
        decoded=True,
        first_name=fields.get(_FIRST_NAME) or None,
        last_name=fields.get(_LAST_NAME) or None,
        middle_name=fields.get(_MIDDLE_NAME) or None,
        dob=_parse_mmddyyyy(fields.get(_DOB)),
        expiration=_parse_mmddyyyy(fields.get(_EXPIRATION)),
        issue_date=_parse_mmddyyyy(fields.get(_ISSUE_DATE)),
        id_number=fields.get(_LICENSE_NUMBER) or None,
        license_class=fields.get(_LICENSE_CLASS) or None,
        address=address,
        issuing_state=state or None,
        flags=[],
    )


async def decode(path: Path) -> BarcodeResult:
    """Decode the PDF417 on the given image file.

    CPU-bound (image decode + Reed-Solomon); wrapped in a thread so the
    FastAPI event loop keeps serving other requests.
    """
    return await asyncio.to_thread(_decode_sync, path)
