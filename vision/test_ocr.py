#!/usr/bin/env python3
"""Test script for OCR functionality.

Tests the OCR service with EasyOCR + Claude integration:
1. Test EasyOCR extraction directly
2. Test Claude structuring with sample data
3. Test complete OCR pipeline
4. Test HTTP endpoint (if service is running)
"""

import asyncio
import logging
import tempfile
from pathlib import Path

import httpx
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from app.services.ocr_engine import extract_id_text, get_ocr_reader

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

VISION_BASE_URL = "http://localhost:9000"


def create_sample_id_image() -> bytes:
    """Create a sample ID image with text similar to your example."""

    # Create a 800x500 image
    img = Image.new("RGB", (800, 500), color=(240, 240, 255))
    draw = ImageDraw.Draw(img)

    # Try to use a system font, fallback to default
    try:
        font_large = ImageFont.truetype("/System/Library/Fonts/Arial.ttf", 24)
        font_medium = ImageFont.truetype("/System/Library/Fonts/Arial.ttf", 18)
        font_small = ImageFont.truetype("/System/Library/Fonts/Arial.ttf", 14)
    except:
        font_large = ImageFont.load_default()
        font_medium = ImageFont.load_default()
        font_small = ImageFont.load_default()

    # Add text elements similar to the example
    texts = [
        ("ARIZONA", 50, 30, font_large, (0, 0, 0)),
        ("The Grand Canyon State", 50, 60, font_medium, (100, 100, 100)),
        ("DRIVER LICENSE", 300, 30, font_large, (0, 0, 0)),

        ("SAMANTHA", 50, 150, font_large, (0, 0, 0)),
        ("DRIVER", 50, 180, font_medium, (0, 0, 0)),

        ("1234567890", 400, 100, font_medium, (0, 0, 0)),

        ("DOB", 50, 220, font_medium, (0, 0, 0)),
        ("05/25/1990", 100, 220, font_medium, (0, 0, 0)),

        ("EXP", 250, 220, font_medium, (0, 0, 0)),
        ("05/25/2032", 290, 220, font_medium, (0, 0, 0)),

        ("ISS", 450, 220, font_medium, (0, 0, 0)),
        ("06/01/2022", 490, 220, font_medium, (0, 0, 0)),

        ("1234 EXAMPLE ST", 50, 260, font_medium, (0, 0, 0)),
        ("ANYTOWN, AZ 12345", 50, 290, font_medium, (0, 0, 0)),

        ("CLASS D", 50, 330, font_medium, (0, 0, 0)),
        ("ENDORSEMENTS: NONE", 200, 330, font_medium, (0, 0, 0)),

        ("SEX F", 50, 360, font_medium, (0, 0, 0)),
        ("HGT 5'-02\"", 150, 360, font_medium, (0, 0, 0)),
        ("WGT 180 lb", 300, 360, font_medium, (0, 0, 0)),

        ("DD: 1234567890123456", 50, 400, font_small, (0, 0, 0)),
    ]

    for text, x, y, font, color in texts:
        draw.text((x, y), text, font=font, fill=color)

    # Add a simple rectangular border
    draw.rectangle([10, 10, 790, 490], outline=(0, 0, 0), width=2)

    # Convert to bytes
    import io
    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=85)
    return buffer.getvalue()


async def test_easyocr_direct():
    """Test EasyOCR functionality directly."""
    logger.info("Testing EasyOCR directly...")

    try:
        # Create a test image
        image_data = create_sample_id_image()

        # Save to temporary file
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
            tmp.write(image_data)
            image_path = Path(tmp.name)

        try:
            # Initialize OCR reader
            reader = get_ocr_reader()
            logger.info("EasyOCR reader initialized")

            # Run OCR
            results = await asyncio.to_thread(reader.readtext, str(image_path))

            logger.info(f"EasyOCR extracted {len(results)} text items:")
            for bbox, text, confidence in results:
                logger.info(f"  Text: {text} | Confidence: {confidence:.4f}")

            return True

        finally:
            image_path.unlink(missing_ok=True)

    except Exception as e:
        logger.error(f"EasyOCR test failed: {e}", exc_info=True)
        return False


async def test_ocr_pipeline():
    """Test the complete OCR pipeline with EasyOCR + Claude."""
    logger.info("Testing complete OCR pipeline...")

    try:
        # Create a test image
        image_data = create_sample_id_image()

        # Save to temporary file
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
            tmp.write(image_data)
            image_path = Path(tmp.name)

        try:
            # Run complete OCR pipeline
            result = await extract_id_text(image_path)

            logger.info("OCR Pipeline Results:")
            logger.info(f"  First Name: {result.first_name}")
            logger.info(f"  Last Name: {result.last_name}")
            logger.info(f"  DOB: {result.dob}")
            logger.info(f"  ID Number: {result.id_number}")
            logger.info(f"  Expiration: {result.expiration}")
            logger.info(f"  Issue Date: {result.issue_date}")
            logger.info(f"  Address: {result.address}")
            logger.info(f"  License Class: {result.license_class}")
            logger.info(f"  Issuing State: {result.issuing_state}")

            # Check that at least some fields were extracted
            fields_extracted = [
                result.first_name, result.last_name, result.dob, result.id_number,
                result.expiration, result.issue_date, result.address,
                result.license_class, result.issuing_state
            ]

            non_null_fields = [f for f in fields_extracted if f is not None]
            logger.info(f"Successfully extracted {len(non_null_fields)}/9 fields")

            return len(non_null_fields) > 0

        finally:
            image_path.unlink(missing_ok=True)

    except Exception as e:
        logger.error(f"OCR pipeline test failed: {e}", exc_info=True)
        return False


async def test_ocr_endpoint():
    """Test the OCR HTTP endpoint."""
    logger.info("Testing OCR HTTP endpoint...")

    try:
        async with httpx.AsyncClient() as client:
            # Test health endpoint first
            response = await client.get(f"{VISION_BASE_URL}/health")
            if response.status_code == 200:
                health_data = response.json()
                logger.info(f"Health status: {health_data}")

                if health_data.get("ocr") != "ready":
                    logger.warning("OCR not marked as ready in health check")
            else:
                logger.warning(f"Health check failed: {response.status_code}")

            # Test OCR endpoint
            image_data = create_sample_id_image()

            files = {
                "file": ("test_id.jpg", image_data, "image/jpeg")
            }

            response = await client.post(f"{VISION_BASE_URL}/ocr/id", files=files)

            if response.status_code == 200:
                result = response.json()
                logger.info("OCR Endpoint Results:")
                logger.info(f"  Response: {result}")
                return True
            else:
                logger.error(f"OCR endpoint failed: {response.status_code} - {response.text}")
                return False

    except Exception as e:
        logger.error(f"OCR endpoint test failed: {e}", exc_info=True)
        return False


async def run_all_tests():
    """Run all OCR tests."""
    logger.info("🔬 Starting OCR Tests...")

    # Test 1: EasyOCR directly
    easyocr_ok = await test_easyocr_direct()
    logger.info(f"✓ EasyOCR Direct: {'PASS' if easyocr_ok else 'FAIL'}")

    # Test 2: Complete pipeline
    pipeline_ok = await test_ocr_pipeline()
    logger.info(f"✓ OCR Pipeline: {'PASS' if pipeline_ok else 'FAIL'}")

    # Test 3: HTTP endpoint (optional)
    endpoint_ok = await test_ocr_endpoint()
    logger.info(f"✓ OCR Endpoint: {'PASS' if endpoint_ok else 'FAIL'}")

    # Summary
    total_tests = 3
    passed_tests = sum([easyocr_ok, pipeline_ok, endpoint_ok])

    logger.info(f"🎯 Test Results: {passed_tests}/{total_tests} passed")

    if passed_tests == total_tests:
        logger.info("🎉 All OCR tests passed!")
    else:
        logger.info("⚠️ Some tests failed - check logs above")

    return passed_tests == total_tests


if __name__ == "__main__":
    asyncio.run(run_all_tests())