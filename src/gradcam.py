"""
MediVision — Grad-CAM Visualization
Highlights tumor-affected region on MRI image.
"""

import cv2
import numpy as np
import tensorflow as tf


def generate_gradcam(model, img_array: np.ndarray, orig_img: np.ndarray,
                     class_idx: int, last_conv_layer: str = "conv5_block3_out") -> str:
    """
    Generate Grad-CAM heatmap and overlay on original image.

    Args:
        model: Loaded Keras model
        img_array: Preprocessed image (1, 224, 224, 3)
        orig_img: Original RGB image as numpy array
        class_idx: Predicted class index
        last_conv_layer: Last conv layer name in ResNet50

    Returns:
        Path to saved heatmap image
    """
    # Build gradient model
    grad_model = tf.keras.models.Model(
        inputs=model.input,
        outputs=[model.get_layer(last_conv_layer).output, model.output]
    )

    with tf.GradientTape() as tape:
        conv_outputs, predictions = grad_model(img_array)
        loss = predictions[:, class_idx]

    # Compute gradients
    grads = tape.gradient(loss, conv_outputs)
    pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))

    conv_outputs = conv_outputs[0]
    heatmap = conv_outputs @ pooled_grads[..., tf.newaxis]
    heatmap = tf.squeeze(heatmap).numpy()

    # Normalize heatmap
    heatmap = np.maximum(heatmap, 0)
    if heatmap.max() > 0:
        heatmap /= heatmap.max()

    # Resize to image size
    heatmap_resized = cv2.resize(heatmap, (224, 224))
    heatmap_colored = cv2.applyColorMap(
        np.uint8(255 * heatmap_resized), cv2.COLORMAP_JET
    )

    # Overlay on original image
    orig_bgr = cv2.cvtColor(orig_img, cv2.COLOR_RGB2BGR)
    overlay = cv2.addWeighted(orig_bgr, 0.6, heatmap_colored, 0.4, 0)

    # Save
    output_path = "uploads/gradcam_output.jpg"
    cv2.imwrite(output_path, overlay)
    return output_path
