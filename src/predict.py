"""
MediVision — Inference Engine
Loads model once, runs prediction + Grad-CAM.
"""

import json
import logging
import os
from functools import lru_cache

import numpy as np
import tensorflow as tf

from src.preprocess import preprocess_image, preprocess_for_gradcam
from src.gradcam import generate_gradcam

logger = logging.getLogger(__name__)

MODEL_PATH      = os.getenv("MODEL_PATH", "model/brain_tumor.h5")
CLASS_NAMES_PATH = os.getenv("CLASS_NAMES_PATH", "model/class_names.json")

# Tumor info shown in UI and report
TUMOR_INFO = {
    "glioma": {
        "full_name": "Glioma Tumor",
        "description": "Gliomas arise from glial cells in the brain or spine. They are the most common primary brain tumors.",
        "severity": "High",
        "color": "#e74c3c",
    },
    "meningioma": {
        "full_name": "Meningioma Tumor",
        "description": "Meningiomas grow from the meninges — membranes surrounding the brain and spinal cord. Usually benign.",
        "severity": "Medium",
        "color": "#f39c12",
    },
    "notumor": {
        "full_name": "No Tumor Detected",
        "description": "No signs of tumor found in the MRI scan. Regular follow-up recommended.",
        "severity": "None",
        "color": "#2ecc71",
    },
    "pituitary": {
        "full_name": "Pituitary Tumor",
        "description": "Pituitary tumors form in the pituitary gland. Most are benign (adenomas).",
        "severity": "Medium",
        "color": "#f39c12",
    },
}


@lru_cache(maxsize=1)
def load_model():
    """Load model once and cache."""
    logger.info("Loading MediVision model from %s", MODEL_PATH)
    model = tf.keras.models.load_model(MODEL_PATH)
    logger.info("Model loaded successfully.")
    return model


def load_class_names() -> list:
    with open(CLASS_NAMES_PATH, "r") as f:
        return json.load(f)


def predict(image_path: str) -> dict:
    """
    Full inference pipeline:
    1. Preprocess image
    2. Run prediction
    3. Generate Grad-CAM
    4. Return structured result

    Returns dict with prediction, confidence, gradcam path, tumor info.
    """
    model      = load_model()
    class_names = load_class_names()

    # Preprocess
    img_array, orig_img = preprocess_for_gradcam(image_path)

    # Predict
    preds      = model.predict(img_array, verbose=0)[0]
    class_idx  = int(np.argmax(preds))
    confidence = float(preds[class_idx]) * 100
    label      = class_names[class_idx]

    # All class probabilities
    all_probs = {class_names[i]: round(float(preds[i]) * 100, 2) for i in range(len(class_names))}

    # Grad-CAM
    gradcam_path = generate_gradcam(model, img_array, orig_img, class_idx)

    # Tumor info
    info = TUMOR_INFO.get(label.lower(), {
        "full_name": label,
        "description": "Consult a medical professional for detailed diagnosis.",
        "severity": "Unknown",
        "color": "#95a5a6",
    })

    return {
        "label":        label,
        "full_name":    info["full_name"],
        "confidence":   round(confidence, 2),
        "severity":     info["severity"],
        "description":  info["description"],
        "color":        info["color"],
        "all_probs":    all_probs,
        "gradcam_path": gradcam_path,
    }
