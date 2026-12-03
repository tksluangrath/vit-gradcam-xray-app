from __future__ import annotations

import base64
import io
import logging

import cv2
import numpy as np
import torch
from PIL import Image
from pytorch_grad_cam import GradCAMPlusPlus
from transformers import ViTForImageClassification, ViTImageProcessor

logger = logging.getLogger(__name__)


def reshape_transform(tensor: torch.Tensor, height: int = 14, width: int = 14) -> torch.Tensor:
    """
    Reshape ViT attention output tokens to a spatial grid for Grad-CAM.

    ViT produces [batch, seq_len, hidden_dim] where seq_len = 1 (cls) + 14*14 patches.
    We strip the cls token and reshape to [batch, hidden_dim, height, width].
    """
    result = tensor[:, 1:, :].reshape(tensor.size(0), height, width, tensor.size(2))
    result = result.transpose(2, 3).transpose(1, 2)
    return result


class _LogitsOnly(torch.nn.Module):
    """grad-cam needs a model that returns a tensor, not a transformers output object."""

    def __init__(self, model: torch.nn.Module):
        super().__init__()
        self.model = model

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.model(pixel_values=x).logits


def generate_heatmap(
    pil_image: Image.Image,
    model: ViTForImageClassification,
    processor: ViTImageProcessor,
) -> np.ndarray:
    """
    Generate a Grad-CAM activation map for the given image.

    Returns:
        A 2D numpy float array (0-1) of shape (224, 224).
    """
    try:
        target_layer = model.vit.layers[-1].layernorm_before

        inputs = processor(images=pil_image, return_tensors="pt")
        input_tensor = inputs["pixel_values"]

        with GradCAMPlusPlus(
            model=_LogitsOnly(model),
            target_layers=[target_layer],
            reshape_transform=reshape_transform,
        ) as cam:
            # targets=None tells GradCAMPlusPlus to use the top predicted class
            # automatically, avoiding a redundant forward pass.
            grayscale_cam = cam(input_tensor=input_tensor, targets=None)

        # grayscale_cam shape: (1, H, W) — take the first (and only) batch item
        cam_mask: np.ndarray = grayscale_cam[0].astype(np.float32)

        # Zero out low-activation noise below the threshold
        cam_mask[cam_mask < 0.3] = 0.0

        # Smooth the mask so the heatmap region looks more natural
        cam_mask = cv2.GaussianBlur(cam_mask, (11, 11), 0)

        return cam_mask

    except Exception as exc:
        logger.warning("Grad-CAM generation failed: %s. Returning blank mask.", exc)
        return np.zeros((224, 224), dtype=np.float32)


def overlay_heatmap(original_pil: Image.Image, cam_mask: np.ndarray) -> str:
    """
    Blend a Grad-CAM mask over the original image and return as a base64 PNG data URI.

    Uses COLORMAP_INFERNO for a clinical look (dark=low, yellow-white=high activation).
    Blend is 50/50 for a strong visual signal. The largest high-activation contour
    is outlined in yellow so the suspicious region boundary is clearly visible.

    Args:
        original_pil: Original PIL image (RGB, 224×224).
        cam_mask: 2D float array (0-1) representing the CAM activations.

    Returns:
        A data URI string: "data:image/png;base64,..."
    """
    # Ensure cam_mask matches original image dimensions
    original_np = np.array(original_pil.convert("RGB"), dtype=np.float32)
    orig_h, orig_w = original_np.shape[:2]
    if cam_mask.shape != (orig_h, orig_w):
        cam_mask = cv2.resize(cam_mask, (orig_w, orig_h), interpolation=cv2.INTER_LINEAR)

    # Convert mask to uint8 and apply INFERNO colormap (dark→low, bright yellow-white→high)
    mask_uint8 = np.uint8(255 * cam_mask)
    colormap = cv2.applyColorMap(mask_uint8, cv2.COLORMAP_INFERNO)
    colormap_rgb = cv2.cvtColor(colormap, cv2.COLOR_BGR2RGB)

    colormap_np = colormap_rgb.astype(np.float32)

    # Alpha blend: 50% original + 50% heatmap for stronger visual signal
    blended = original_np * 0.5 + colormap_np * 0.5
    blended = np.clip(blended, 0, 255).astype(np.uint8)

    # Draw a contour around the largest high-activation region for clinical clarity
    binary_mask = (cam_mask >= 0.5).astype(np.uint8)
    contours, _ = cv2.findContours(binary_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if contours:
        largest = max(contours, key=cv2.contourArea)
        blended_bgr = cv2.cvtColor(blended, cv2.COLOR_RGB2BGR)
        cv2.drawContours(blended_bgr, [largest], -1, (0, 255, 255), thickness=2)
        blended = cv2.cvtColor(blended_bgr, cv2.COLOR_BGR2RGB)

    # Encode as PNG base64 data URI
    result_pil = Image.fromarray(blended)
    buffer = io.BytesIO()
    result_pil.save(buffer, format="PNG")
    b64 = base64.b64encode(buffer.getvalue()).decode("utf-8")
    return f"data:image/png;base64,{b64}"
