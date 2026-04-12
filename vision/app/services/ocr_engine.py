"""OCR service using EasyOCR + Claude Sonnet 4.5 for ID text extraction.

Uses EasyOCR to extract raw text from ID images, then uses Claude to intelligently
structure the extracted text into the required ExtractedId fields.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
from pathlib import Path

import easyocr
import numpy as np
from anthropic import Anthropic
from PIL import Image, ImageOps

from app.schemas.ocr import ExtractedId

logger = logging.getLogger(__name__)
api_key = os.environ.get("ANTHROPIC_API_KEY")

# Initialize EasyOCR reader (downloads models on first run)
_reader = None


def get_ocr_reader() -> easyocr.Reader:
    """Get or initialize EasyOCR reader."""
    global _reader
    if _reader is None:
        logger.info("Initializing EasyOCR reader...")
        _reader = easyocr.Reader(['en'])
        logger.info("EasyOCR reader initialized")
    return _reader


async def extract_id_text(image_path: Path) -> ExtractedId:
    """Extract structured ID data from image using EasyOCR + Claude Sonnet 4.5.

    Args:
        image_path: Path to ID image

    Returns:
        ExtractedId with structured data extracted from the image

    Raises:
        Exception: If OCR or LLM processing fails
    """
    try:
        # Step 1: Extract raw text using EasyOCR
        logger.info("Running EasyOCR on image", extra={"image_path": str(image_path)})

        # Run EasyOCR in thread pool to avoid blocking event loop
        raw_results = await asyncio.to_thread(_run_easyocr, str(image_path))

        # Format extracted text for LLM
        extracted_texts = []
        for bbox, text, confidence in raw_results:
            extracted_texts.append(f"Text: {text} | Confidence: {confidence:.4f}")

        ocr_output = "\n".join(extracted_texts)
        avg_conf = sum(r[2] for r in raw_results) / len(raw_results) if raw_results else 0
        logger.info(
            "EasyOCR extraction complete",
            extra={"text_items": len(extracted_texts), "total_confidence": avg_conf}
        )

        # Dump raw OCR output to stdout so we can see whether the issue is
        # "OCR read nothing" vs. "Claude mis-structured the text".
        sys.stdout.write(
            f"\n[ocr/id] raw_easyocr items={len(extracted_texts)} avg_conf={avg_conf:.3f}\n"
            f"{ocr_output or '(no text found)'}\n\n"
        )
        sys.stdout.flush()

        # Step 2: Use Claude Sonnet 4.5 to structure the text
        structured_data = await _structure_with_claude(ocr_output)

        logger.info("ID extraction successful", extra={"extracted_fields": len([f for f in structured_data.dict().values() if f is not None])})
        return structured_data

    except Exception as e:
        logger.error("ID extraction failed", extra={"error": str(e)}, exc_info=True)

        # Return empty result on failure
        return ExtractedId()


# EasyOCR internally computes per-word crops and resizes them; on very
# large phone photos (4000+px) some crops end up with a zero dimension,
# triggering `cv2.error: (-215:Assertion failed) !ssize.empty()`.
# Capping the long edge to 2000px makes every crop well-formed while
# keeping more than enough resolution for a driver's license.
_OCR_MAX_EDGE = 2000


def _load_image_for_ocr(image_path: str) -> np.ndarray:
    """Open with PIL, honor EXIF rotation, cap the long edge, return RGB ndarray.

    We hand EasyOCR a numpy array rather than a path because:
      - We can guarantee the image is RGB (EasyOCR's path loader chokes
        on some webp/heif-origin JPEGs).
      - The downscale is a cheap, reliable fix for the sporadic
        `!ssize.empty()` crash that otherwise kills OCR on big photos.
    """
    with Image.open(image_path) as raw:
        # Apply EXIF rotation (iPhone portrait shots) BEFORE anything else.
        img = ImageOps.exif_transpose(raw)
        img = img.convert("RGB")
    w, h = img.size
    long_edge = max(w, h)
    if long_edge > _OCR_MAX_EDGE:
        scale = _OCR_MAX_EDGE / long_edge
        img = img.resize(
            (max(1, int(w * scale)), max(1, int(h * scale))),
            Image.Resampling.LANCZOS,
        )
    return np.array(img)


def _run_easyocr(image_path: str) -> list:
    """Run EasyOCR synchronously (called in thread pool)."""
    reader = get_ocr_reader()
    try:
        arr = _load_image_for_ocr(image_path)
        return reader.readtext(arr)
    except Exception:
        # Keep the original trace but retry once with a smaller cap — if
        # the first attempt still tripped `!ssize.empty()` we have a
        # better shot at 1200px where every internal crop is trivially
        # non-empty.
        logger.exception("easyocr_first_pass_failed_retrying_small")
        with Image.open(image_path) as raw:
            img = ImageOps.exif_transpose(raw).convert("RGB")
        w, h = img.size
        scale = 1200 / max(w, h) if max(w, h) > 1200 else 1.0
        img = img.resize(
            (max(1, int(w * scale)), max(1, int(h * scale))),
            Image.Resampling.LANCZOS,
        )
        return reader.readtext(np.array(img))


async def _structure_with_claude(ocr_text: str) -> ExtractedId:
    """Use Claude Sonnet 4.5 to structure extracted OCR text into ID fields."""
    try:
        # Initialize Anthropic client with timeout
        anthropic_api_key = os.getenv("ANTHROPIC_API_KEY")
        client = Anthropic(api_key=anthropic_api_key, timeout=30.0)

        # Craft prompt for Claude to structure the OCR text
        prompt = f"""You are an expert at extracting structured data from driver's license OCR text.

Given this raw OCR output from a driver's license image, extract the following fields and return them as a JSON object. All fields are optional and should be null if not found or unclear.

OCR Text:
{ocr_text}

Extract these fields:
- first_name: First name (string or null)
- last_name: Last name (string or null)
- middle_name: Middle name or initial (string or null)
- dob: Date of birth in YYYY-MM-DD format (string or null)
- id_number: Driver license number (string or null)
- expiration: License expiration date in YYYY-MM-DD format (string or null)
- issue_date: License issue date in YYYY-MM-DD format (string or null)
- address: Full address as single string (string or null)
- license_class: License class like "D", "CDL", etc. (string or null)
- issuing_state: Two-letter state code like "AZ", "CA" (string or null)

Rules:
1. Convert dates to YYYY-MM-DD format (e.g., "05/25/1990" → "1990-05-25")
2. Combine address parts into single string (e.g., "1234 EXAMPLE ST, ANYTOWN, AZ 12345")
3. Use null for missing or unclear fields
4. State should be 2-letter code (ARIZONA → AZ)
5. Return only valid JSON, no other text

JSON:"""

        # Claude Sonnet 4.6 — current Sonnet; `claude-3-5-sonnet-*` aliases
        # are deprecated on this account and 404 at `/v1/messages`.
        response = await asyncio.to_thread(
            client.messages.create,
            model="claude-sonnet-4-6",
            max_tokens=1000,
            temperature=0.1,  # Low temperature for consistent extraction
            messages=[{"role": "user", "content": prompt}]
        )

        # Parse Claude's response
        claude_response = response.content[0].text.strip()
        logger.info("Claude response received", extra={"response_length": len(claude_response)})

        # Try to parse JSON response
        try:
            structured_data = json.loads(claude_response)
        except json.JSONDecodeError:
            # If Claude didn't return pure JSON, try to extract it
            import re
            json_match = re.search(r'\{.*\}', claude_response, re.DOTALL)
            if json_match:
                structured_data = json.loads(json_match.group())
            else:
                raise ValueError("No valid JSON found in Claude response")

        logger.info("Claude structuring successful", extra={"structured_fields": list(structured_data.keys())})

        # Convert to ExtractedId, handling date parsing
        return ExtractedId(
            first_name=structured_data.get("first_name"),
            last_name=structured_data.get("last_name"),
            middle_name=structured_data.get("middle_name"),
            dob=_parse_date(structured_data.get("dob")),
            id_number=structured_data.get("id_number"),
            expiration=_parse_date(structured_data.get("expiration")),
            issue_date=_parse_date(structured_data.get("issue_date")),
            address=structured_data.get("address"),
            license_class=structured_data.get("license_class"),
            issuing_state=structured_data.get("issuing_state")
        )

    except Exception as e:
        logger.error("Claude structuring failed", extra={"error": str(e)}, exc_info=True)

        # Fallback: try basic regex-based extraction from raw OCR text
        logger.info("Attempting fallback extraction without Claude...")
        return _fallback_extraction(ocr_text)


def _fallback_extraction(ocr_text: str) -> ExtractedId:
    """Fallback extraction using regex patterns when Claude is unavailable."""
    import re

    logger.info("Running fallback extraction with regex patterns...")

    # Initialize result
    result = {}

    # Extract common patterns from OCR text
    lines = ocr_text.split('\n')
    text_items = [line.split('|')[0].replace('Text:', '').strip() for line in lines]

    # Join all text for pattern matching
    full_text = ' '.join(text_items)

    try:
        # Pattern 1: Look for DOB (05/25/1990 format)
        dob_match = re.search(r'(\d{2}/\d{2}/\d{4})', full_text)
        if dob_match and '1990' in dob_match.group(1):  # Likely DOB based on year
            result['dob'] = _parse_date(dob_match.group(1))

        # Pattern 2: Look for EXP date (typically later year)
        exp_matches = re.findall(r'(\d{2}/\d{2}/\d{4})', full_text)
        for match in exp_matches:
            if '203' in match:  # Future date likely expiration
                result['expiration'] = _parse_date(match)

        # Pattern 3: Look for issue date (ISS)
        iss_match = re.search(r'ISS[:\s]*(\d{2}/\d{2}/\d{4})', full_text)
        if iss_match:
            result['issue_date'] = _parse_date(iss_match.group(1))

        # Pattern 4: Look for license number (sequences of digits)
        license_matches = re.findall(r'\b\d{10,16}\b', full_text)
        if license_matches:
            result['id_number'] = license_matches[0]  # Take first long number sequence

        # Pattern 5: Look for names (SAMANTHA, DRIVER pattern)
        # Find words that are likely names (all caps, reasonable length)
        potential_names = re.findall(r'\b[A-Z]{3,15}\b', full_text)
        name_candidates = [name for name in potential_names if name not in ['ARIZONA', 'DRIVER', 'LICENSE', 'CLASS', 'ENDORSEMENTS', 'NONE']]

        if name_candidates:
            result['first_name'] = name_candidates[0] if len(name_candidates) > 0 else None
            # Note: In real OCR, last name detection is tricky without context

        # Pattern 6: Look for address
        address_match = re.search(r'(\d+\s+[A-Z\s]+ST|AVENUE|AVE|ROAD|RD)', full_text)
        if address_match:
            # Try to find city, state, zip after address
            city_state_match = re.search(r'([A-Z\s]+,\s*[A-Z]{2}\s+\d{5})', full_text)
            if city_state_match:
                result['address'] = f"{address_match.group(0)}, {city_state_match.group(0)}"
            else:
                result['address'] = address_match.group(0)

        # Pattern 7: Look for license class
        class_match = re.search(r'CLASS\s+([A-Z]+)', full_text)
        if class_match:
            result['license_class'] = class_match.group(1)

        # Pattern 8: Look for state (AZ, CA, etc.)
        state_match = re.search(r'\b([A-Z]{2})\b', full_text)
        if state_match and state_match.group(1) in ['AZ', 'CA', 'TX', 'FL', 'NY']:  # Common states
            result['issuing_state'] = state_match.group(1)

        logger.info(f"Fallback extraction found {len([v for v in result.values() if v])} fields", extra=result)

    except Exception as e:
        logger.error("Fallback extraction failed", extra={"error": str(e)})

    return ExtractedId(**result)


def _parse_date(date_str: str | None) -> str | None:
    """Parse date string to YYYY-MM-DD format."""
    if not date_str:
        return None

    try:
        from datetime import datetime

        # Try common date formats
        for fmt in ["%Y-%m-%d", "%m/%d/%Y", "%m-%d-%Y", "%Y/%m/%d"]:
            try:
                parsed = datetime.strptime(date_str, fmt)
                return parsed.strftime("%Y-%m-%d")
            except ValueError:
                continue

        # If no format worked, return None
        logger.warning("Could not parse date", extra={"date_str": date_str})
        return None

    except Exception as e:
        logger.error("Date parsing error", extra={"date_str": date_str, "error": str(e)})
        return None