"""Image preprocessing — single source of truth for the model's input contract.

Contract: 224x224 RGB, ImageNet normalization, NCHW float32 tensor.
"""

from __future__ import annotations

import io

import numpy as np
import torch
from PIL import Image, UnidentifiedImageError

INPUT_SIZE: tuple[int, int] = (224, 224)
IMAGENET_MEAN: tuple[float, float, float] = (0.485, 0.456, 0.406)
IMAGENET_STD: tuple[float, float, float] = (0.229, 0.224, 0.225)


def decode_image(data: bytes, *, max_pixels: int) -> Image.Image:
    """Decode bytes into a PIL Image, normalized to RGB. Raises ValueError on bad input."""
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError(f"Could not decode image: {exc}") from exc
    if image.width * image.height > max_pixels:
        raise ValueError(
            f"Image exceeds maximum pixel count of {max_pixels:,}. "
            f"Received {image.width * image.height:,} pixels."
        )
    if image.mode != "RGB":
        image = image.convert("RGB")
    return image


def preprocess(image: Image.Image, device: torch.device | str = "cpu") -> torch.Tensor:
    """Resize, normalize, and convert a PIL image to an NCHW float32 tensor on `device`."""
    resized = image.resize(INPUT_SIZE, Image.Resampling.LANCZOS)
    arr = np.asarray(resized, dtype=np.float32) / 255.0
    mean = np.array(IMAGENET_MEAN, dtype=np.float32)
    std = np.array(IMAGENET_STD, dtype=np.float32)
    arr = (arr - mean) / std
    tensor = torch.from_numpy(arr.transpose(2, 0, 1)).unsqueeze(0).contiguous()
    return tensor.to(device, non_blocking=True)
