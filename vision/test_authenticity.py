"""Tests for authenticity endpoint."""

import asyncio
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.services.authenticity_checker import check_authenticity


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def sample_id_image():
    """Create a sample ID-like image for testing."""
    # Create a simple RGB image
    img = Image.new('RGB', (800, 500), color='white')

    # Save to temporary file
    fd, temp_path = tempfile.mkstemp(suffix='.jpg')
    with open(fd, 'wb') as f:
        img.save(f, format='JPEG')

    yield Path(temp_path)

    # Cleanup
    Path(temp_path).unlink(missing_ok=True)


def test_health_endpoint_shows_authenticity_ready(client):
    """Test that health endpoint shows authenticity as ready."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["authenticity"] == "ready"


@pytest.mark.asyncio
async def test_authenticity_service_direct(sample_id_image):
    """Test authenticity service directly."""
    # Test with same image as front and back
    overall_score, flags = await check_authenticity(sample_id_image, sample_id_image)

    # Should return valid score and flags
    assert isinstance(overall_score, float)
    assert 0.0 <= overall_score <= 1.0
    assert isinstance(flags, list)
    # Flags should be strings from the valid set
    valid_flags = {"FONT_INCONSISTENCY", "FIELD_FORMAT_INVALID", "LAYOUT_DRIFT", "SECURITY_FEATURE_MISSING"}
    for flag in flags:
        assert flag in valid_flags


def test_authenticity_endpoint_success(client, sample_id_image):
    """Test successful authenticity endpoint call."""
    with open(sample_id_image, 'rb') as f:
        files = {
            'id_front': ('front.jpg', f, 'image/jpeg'),
            'id_back': ('back.jpg', f, 'image/jpeg')
        }
        response = client.post("/authenticity", files=files)

    assert response.status_code == 200
    data = response.json()

    # Check response structure
    assert "overall_score" in data
    assert "flags" in data

    # Check data types and ranges
    assert isinstance(data["overall_score"], float)
    assert 0.0 <= data["overall_score"] <= 1.0
    assert isinstance(data["flags"], list)

    # All flags should be valid codes
    valid_flags = {"FONT_INCONSISTENCY", "FIELD_FORMAT_INVALID", "LAYOUT_DRIFT", "SECURITY_FEATURE_MISSING"}
    for flag in data["flags"]:
        assert flag in valid_flags


def test_authenticity_endpoint_invalid_file_type(client):
    """Test authenticity endpoint with invalid file type."""
    # Create a text file instead of image
    with tempfile.NamedTemporaryFile(suffix='.txt', mode='w', delete=False) as f:
        f.write("not an image")
        txt_path = f.name

    try:
        with open(txt_path, 'rb') as f:
            files = {
                'id_front': ('front.txt', f, 'text/plain'),
                'id_back': ('back.txt', f, 'text/plain')
            }
            response = client.post("/authenticity", files=files)

        assert response.status_code == 400
        assert "Invalid file type" in response.json()["detail"]
    finally:
        Path(txt_path).unlink(missing_ok=True)


def test_authenticity_endpoint_missing_file(client, sample_id_image):
    """Test authenticity endpoint with missing file."""
    with open(sample_id_image, 'rb') as f:
        files = {
            'id_front': ('front.jpg', f, 'image/jpeg'),
            # Missing id_back
        }
        response = client.post("/authenticity", files=files)

    assert response.status_code == 422  # Validation error


if __name__ == "__main__":
    # Run simple test
    print("Running basic authenticity tests...")

    # Test model loading
    print("1. Testing model loading...")
    from app.services.authenticity_checker import get_authenticity_model
    try:
        model, device, transform = get_authenticity_model()
        print(f"   ✅ Model loaded on {device}")
    except Exception as e:
        print(f"   ❌ Model loading failed: {e}")
        exit(1)

    # Test service function
    print("2. Testing authenticity service...")
    try:
        # Create test image
        img = Image.new('RGB', (800, 500), color='blue')
        fd, temp_path = tempfile.mkstemp(suffix='.jpg')
        with open(fd, 'wb') as f:
            img.save(f, format='JPEG')

        # Test service
        result = asyncio.run(check_authenticity(Path(temp_path), Path(temp_path)))
        overall_score, flags = result
        print(f"   ✅ Service returned score={overall_score:.3f}, flags={len(flags)}")

        # Cleanup
        Path(temp_path).unlink()
    except Exception as e:
        print(f"   ❌ Service test failed: {e}")
        exit(1)

    # Test endpoint
    print("3. Testing authenticity endpoint...")
    try:
        client = TestClient(app)

        # Create test image
        img = Image.new('RGB', (800, 500), color='green')
        fd, temp_path = tempfile.mkstemp(suffix='.jpg')
        with open(fd, 'wb') as f:
            img.save(f, format='JPEG')

        # Test endpoint
        with open(temp_path, 'rb') as f:
            files = {
                'id_front': ('front.jpg', f, 'image/jpeg'),
                'id_back': ('back.jpg', f, 'image/jpeg')
            }
            response = client.post("/authenticity", files=files)

        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Endpoint returned score={data['overall_score']:.3f}, flags={len(data['flags'])}")
        else:
            print(f"   ❌ Endpoint failed: {response.status_code} - {response.text}")
            exit(1)

        # Cleanup
        Path(temp_path).unlink()
    except Exception as e:
        print(f"   ❌ Endpoint test failed: {e}")
        exit(1)

    print("\n✅ All basic tests passed! Authenticity service is working correctly.")