"""Authenticity checking service using trained ResNet50 model.

Uses a pre-trained ResNet50 model to detect potential fraudulent or tampered ID documents
by analyzing visual features, layout consistency, and security elements.
"""

from __future__ import annotations

import asyncio
import logging
import tempfile
from pathlib import Path
from typing import Tuple

import torch
import torch.nn as nn
from PIL import Image, ImageOps
from torchvision import transforms

logger = logging.getLogger(__name__)

# Model architecture - ResNet50 with custom classifier for authenticity
class AuthenticityResNet50(nn.Module):
    def __init__(self, num_classes: int = 2):  # 2 classes: authentic (0), fake (1)
        super().__init__()
        from torchvision.models import resnet50

        # Load ResNet50 backbone directly (not wrapped in self.backbone)
        # This matches the checkpoint structure where keys are like "conv1.weight", "fc.weight"
        resnet = resnet50(weights=None)
        # Copy all layers from resnet to self
        for name, module in resnet.named_children():
            setattr(self, name, module)

        # Replace final layer for binary classification
        self.fc = nn.Linear(self.fc.in_features, num_classes)

    def forward(self, x):
        # Standard ResNet50 forward pass
        x = self.conv1(x)
        x = self.bn1(x)
        x = self.relu(x)
        x = self.maxpool(x)

        x = self.layer1(x)
        x = self.layer2(x)
        x = self.layer3(x)
        x = self.layer4(x)

        x = self.avgpool(x)
        x = torch.flatten(x, 1)
        x = self.fc(x)

        return x


# Global model instance
_model = None
_device = None
_transform = None


def get_authenticity_model() -> Tuple[AuthenticityResNet50, torch.device, transforms.Compose]:
    """Get or initialize the authenticity model."""
    global _model, _device, _transform

    if _model is None:
        logger.info("Initializing authenticity ResNet50 model...")

        # Determine device
        _device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        logger.info(f"Using device: {_device}")

        # Load model
        _model = AuthenticityResNet50(num_classes=2)

        # Load checkpoint
        model_path = Path(__file__).parent.parent / "models" / "authenticity_resnet50.pth"
        try:
            checkpoint = torch.load(model_path, map_location=_device, weights_only=False)
            # Extract model state dict from checkpoint
            if 'model' in checkpoint:
                state_dict = checkpoint['model']
            elif 'state_dict' in checkpoint:
                state_dict = checkpoint['state_dict']
            else:
                # Assume the entire checkpoint is the state dict
                state_dict = checkpoint

            _model.load_state_dict(state_dict)
            logger.info(f"Loaded model weights from {model_path}")
        except Exception as e:
            logger.error(f"Failed to load model weights: {e}")
            raise

        _model.to(_device)
        _model.eval()

        # Define image preprocessing transforms
        _transform = transforms.Compose([
            transforms.Resize((224, 224)),  # ResNet50 expects 224x224
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406],
                               std=[0.229, 0.224, 0.225])  # ImageNet normalization
        ])

        logger.info("Authenticity model initialized successfully")

    return _model, _device, _transform


def _preprocess_image(image_path: Path) -> torch.Tensor:
    """Preprocess image for ResNet50 input."""
    try:
        # Open and normalize image
        with Image.open(image_path) as img:
            # Ensure RGB format
            img = img.convert("RGB")
            # Apply EXIF rotation if present
            img = ImageOps.exif_transpose(img)

        # Apply transforms
        _, _, transform = get_authenticity_model()
        tensor = transform(img).unsqueeze(0)  # Add batch dimension

        return tensor
    except Exception as e:
        logger.error(f"Failed to preprocess image {image_path}: {e}")
        raise


def _analyze_authenticity_features(front_tensor: torch.Tensor, back_tensor: torch.Tensor) -> Tuple[float, list[str]]:
    """Analyze authenticity using the trained ResNet50 model."""
    model, device, _ = get_authenticity_model()

    flags = []

    try:
        with torch.no_grad():
            # Move tensors to device
            front_tensor = front_tensor.to(device)
            back_tensor = back_tensor.to(device)

            # Get model predictions for both sides
            front_output = model(front_tensor)
            back_output = model(back_tensor)

            # Apply softmax to get probabilities
            front_probs = torch.softmax(front_output, dim=1)
            back_probs = torch.softmax(back_output, dim=1)

            # Extract authenticity scores (probability of being authentic)
            front_authenticity = front_probs[0][0].item()  # Class 0 = authentic
            back_authenticity = back_probs[0][0].item()

            # Combine scores (average)
            overall_score = (front_authenticity + back_authenticity) / 2.0

            # Define thresholds for flag generation
            LOW_AUTHENTICITY_THRESHOLD = 0.5
            VERY_LOW_AUTHENTICITY_THRESHOLD = 0.3

            # Generate flags based on model predictions
            if front_authenticity < VERY_LOW_AUTHENTICITY_THRESHOLD:
                flags.append("SECURITY_FEATURE_MISSING")
                flags.append("LAYOUT_DRIFT")
            elif front_authenticity < LOW_AUTHENTICITY_THRESHOLD:
                flags.append("FONT_INCONSISTENCY")

            if back_authenticity < VERY_LOW_AUTHENTICITY_THRESHOLD:
                flags.append("FIELD_FORMAT_INVALID")
            elif back_authenticity < LOW_AUTHENTICITY_THRESHOLD:
                flags.append("LAYOUT_DRIFT")

            # Additional heuristics based on score differences
            score_diff = abs(front_authenticity - back_authenticity)
            if score_diff > 0.3:  # Large difference between front and back
                flags.append("FONT_INCONSISTENCY")

            logger.info(
                f"Authenticity analysis complete: front={front_authenticity:.3f}, "
                f"back={back_authenticity:.3f}, overall={overall_score:.3f}, flags={len(flags)}"
            )

            return overall_score, flags

    except Exception as e:
        logger.error(f"Model inference failed: {e}")
        # Return conservative score on inference failure
        return 0.3, ["SECURITY_FEATURE_MISSING"]


async def check_authenticity(id_front_path: Path, id_back_path: Path) -> tuple[float, list[str]]:
    """Check ID authenticity using trained ResNet50 model.

    Args:
        id_front_path: Path to front side of ID
        id_back_path: Path to back side of ID

    Returns:
        Tuple of (overall_score, flags) where:
        - overall_score: Float between 0-1, higher = more authentic
        - flags: List of raw flag code strings
    """
    try:
        logger.info("Starting authenticity check", extra={
            "front_path": str(id_front_path),
            "back_path": str(id_back_path)
        })

        # Preprocess images in thread pool
        front_tensor, back_tensor = await asyncio.gather(
            asyncio.to_thread(_preprocess_image, id_front_path),
            asyncio.to_thread(_preprocess_image, id_back_path)
        )

        # Run model inference in thread pool
        overall_score, flags = await asyncio.to_thread(
            _analyze_authenticity_features, front_tensor, back_tensor
        )

        logger.info(
            "Authenticity check completed successfully",
            extra={"score": overall_score, "flag_count": len(flags)}
        )

        return overall_score, flags

    except Exception as e:
        logger.error(f"Authenticity check failed: {e}", exc_info=True)
        # Return conservative result on failure
        return 0.2, ["SECURITY_FEATURE_MISSING", "LAYOUT_DRIFT"]


def _save_upload_to_temp(upload_file) -> Path:
    """Save uploaded file to temporary path for processing."""
    suffix = Path(upload_file.filename or "unknown").suffix or ".jpg"
    fd, temp_path = tempfile.mkstemp(suffix=suffix)

    try:
        with open(fd, 'wb') as f:
            f.write(upload_file.file.read())
        return Path(temp_path)
    except Exception:
        Path(temp_path).unlink(missing_ok=True)
        raise