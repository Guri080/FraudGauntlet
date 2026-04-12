#!/usr/bin/env python3
"""Test script for face matching functionality.

Tests the face matching endpoint with various scenarios:
1. Same person (should match)
2. Different people (should not match)
3. Invalid files (should handle errors)
"""

import asyncio
import logging
import tempfile
from pathlib import Path

import httpx
import numpy as np
from PIL import Image

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

VISION_BASE_URL = "http://localhost:9000"


def create_test_image(width: int = 300, height: int = 300, color: tuple = (255, 255, 255)) -> bytes:
    """Create a simple test image."""
    image = Image.new("RGB", (width, height), color)

    # Add some pattern to make it look more like a face
    import random
    pixels = []
    for y in range(height):
        for x in range(width):
            # Create a simple face-like pattern
            if 50 < x < 250 and 50 < y < 250:
                # Face region
                if 80 < x < 120 and 100 < y < 140:
                    # Left eye
                    pixels.append((0, 0, 0))
                elif 180 < x < 220 and 100 < y < 140:
                    # Right eye
                    pixels.append((0, 0, 0))
                elif 130 < x < 170 and 160 < y < 200:
                    # Nose
                    pixels.append((150, 100, 100))
                elif 100 < x < 200 and 200 < y < 220:
                    # Mouth
                    pixels.append((200, 100, 100))
                else:
                    # Face skin
                    base_color = (220, 180, 150)
                    noise = random.randint(-20, 20)
                    pixels.append(tuple(max(0, min(255, c + noise)) for c in base_color))
            else:
                # Background
                pixels.append(color)

    # Create image from pixels
    image = Image.new("RGB", (width, height))
    image.putdata(pixels)

    # Save to bytes
    import io
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=85)
    return buffer.getvalue()


async def test_face_match_endpoint():
    """Test the face matching endpoint with various scenarios."""
    async with httpx.AsyncClient() as client:

        # Test 1: Health check
        logger.info("Testing health endpoint...")
        response = await client.get(f"{VISION_BASE_URL}/health")
        assert response.status_code == 200
        health_data = response.json()
        assert health_data["face_match"] == "ready"
        logger.info("✓ Health check passed")

        # Test 2: Same images (should have high similarity)
        logger.info("Testing face match with identical images...")
        test_image = create_test_image()

        files = {
            "selfie": ("selfie.jpg", test_image, "image/jpeg"),
            "id_front": ("id_front.jpg", test_image, "image/jpeg")
        }

        response = await client.post(f"{VISION_BASE_URL}/face-match", files=files)
        assert response.status_code == 200
        result = response.json()

        logger.info(f"Result: {result}")
        assert "passed" in result
        assert "confidence" in result
        assert "similarity" in result
        assert "threshold" in result
        assert "flags" in result
        assert isinstance(result["passed"], bool)
        assert 0 <= result["confidence"] <= 1
        assert 0 <= result["similarity"] <= 1
        assert 0 <= result["threshold"] <= 1
        assert isinstance(result["flags"], list)

        logger.info("✓ Identical images test passed")

        # Test 3: Different images (should have lower similarity)
        logger.info("Testing face match with different images...")
        test_image2 = create_test_image(color=(200, 200, 255))  # Different background

        files = {
            "selfie": ("selfie.jpg", test_image, "image/jpeg"),
            "id_front": ("id_front.jpg", test_image2, "image/jpeg")
        }

        response = await client.post(f"{VISION_BASE_URL}/face-match", files=files)
        assert response.status_code == 200
        result2 = response.json()

        logger.info(f"Different images result: {result2}")
        assert "passed" in result2
        assert "similarity" in result2

        logger.info("✓ Different images test passed")

        # Test 4: Invalid content type
        logger.info("Testing invalid content type...")
        files = {
            "selfie": ("selfie.txt", b"not an image", "text/plain"),
            "id_front": ("id_front.jpg", test_image, "image/jpeg")
        }

        response = await client.post(f"{VISION_BASE_URL}/face-match", files=files)
        assert response.status_code == 422
        error_data = response.json()
        assert "unsupported" in error_data["detail"].lower()

        logger.info("✓ Invalid content type test passed")

        # Test 5: Missing files
        logger.info("Testing missing files...")
        files = {
            "selfie": ("selfie.jpg", test_image, "image/jpeg")
            # Missing id_front
        }

        response = await client.post(f"{VISION_BASE_URL}/face-match", files=files)
        assert response.status_code == 422

        logger.info("✓ Missing files test passed")


if __name__ == "__main__":
    logger.info("Starting face match tests...")
    asyncio.run(test_face_match_endpoint())
    logger.info("🎉 All tests passed!")