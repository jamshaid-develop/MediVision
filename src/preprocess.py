"""
MediVision — Image Preprocessor
Resizes and normalizes MRI images for ResNet50 input.
"""

import cv2
import numpy as np
from PIL import Image


IMG_SIZE = (224, 224)


def preprocess_image(image_path: str) -> np.ndarray:
    """
    Load and preprocess image for model inference.
    Returns: numpy array shape (1, 224, 224, 3)
    """
    img = Image.open(image_path).convert("RGB")
    img = img.resize(IMG_SIZE)
    arr = np.array(img, dtype=np.float32) / 255.0
    return np.expand_dims(arr, axis=0)


def preprocess_for_gradcam(image_path: str) -> np.ndarray:
    """Returns preprocessed array AND original RGB image for overlay."""
    img = Image.open(image_path).convert("RGB")
    img = img.resize(IMG_SIZE)
    arr = np.array(img, dtype=np.float32) / 255.0
    return np.expand_dims(arr, axis=0), np.array(img)
