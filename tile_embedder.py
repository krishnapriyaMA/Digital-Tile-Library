from dotenv import load_dotenv
load_dotenv()

"""
tile_embedder.py — CV2 + DINOv2 hybrid similarity.
Completely free, runs locally, no API needed.

Pipeline:
  1. CV2 color histogram  → fast color similarity (catches obvious mismatches)
  2. CV2 SSIM             → structural/pattern similarity
  3. DINOv2 CLS embedding → deep visual feature similarity
  Final score = weighted blend of all three
"""

import cv2
import torch
import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity as ssim
from transformers import AutoImageProcessor, AutoModel
import torch.nn.functional as F

# =====================================================
# CONFIG
# =====================================================
MODEL_NAME   = "facebook/dinov2-base"
VERSION      = "v_cv2_dino"

# Weights for final score
HIST_WEIGHT  = 0.10   # color histogram — minor signal
SSIM_WEIGHT  = 0.00   # disabled — hurts cross-colorway matching
DINO_WEIGHT  = 0.90   # DINOv2 dominates — best signal for series matching
# =====================================================

device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Loading {MODEL_NAME} on {device}...")

_processor = AutoImageProcessor.from_pretrained(MODEL_NAME)
_model     = AutoModel.from_pretrained(MODEL_NAME).to(device)
_model.eval()


# ---- CV2 helpers ------------------------------------

def _pil_to_cv2(image: Image.Image) -> np.ndarray:
    """Convert PIL image to CV2 BGR format."""
    return cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)


def _resize(image: np.ndarray, size: int = 512) -> np.ndarray:
    return cv2.resize(image, (size, size))


def _color_histogram_similarity(img_a: np.ndarray, img_b: np.ndarray) -> float:
    """
    Compare color histograms in HSV space.
    HSV is better than RGB for tile comparison —
    separates color (hue) from brightness (value).
    Returns 0.0 to 1.0.
    """
    hsv_a = cv2.cvtColor(img_a, cv2.COLOR_BGR2HSV)
    hsv_b = cv2.cvtColor(img_b, cv2.COLOR_BGR2HSV)

    score = 0.0
    weights = [0.5, 0.3, 0.2]   # H, S, V weights

    for ch, w in zip(range(3), weights):
        hist_a = cv2.calcHist([hsv_a], [ch], None, [64], [0, 256])
        hist_b = cv2.calcHist([hsv_b], [ch], None, [64], [0, 256])
        cv2.normalize(hist_a, hist_a)
        cv2.normalize(hist_b, hist_b)
        score += w * cv2.compareHist(hist_a, hist_b, cv2.HISTCMP_CORREL)

    return float(max(0.0, score))

def get_color_histogram(image_input) -> np.ndarray:
    """Extracts and concatenates normalized H, S, V histograms into a single flat array."""
    if isinstance(image_input, Image.Image):
        image = image_input.convert("RGB")
    else:
        image = Image.open(image_input).convert("RGB")
        
    cv_img = _resize(_pil_to_cv2(image))
    hsv = cv_img = cv2.cvtColor(cv_img, cv2.COLOR_BGR2HSV)
    
    hist_features = []
    # Extract features for H, S, and V channels
    for ch in range(3):
        hist = cv2.calcHist([hsv], [ch], None, [64], [0, 256])
        cv2.normalize(hist, hist)
        hist_features.append(hist.flatten())

        
    # Combine into a single array for easy DB storage
    return np.concatenate(hist_features)

def compare_precalculated_histograms(hist_a: np.ndarray, hist_b: np.ndarray) -> float:
    """Compares two pre-loaded histogram arrays without loading images."""
    # Split back into H, S, V pieces (64 bins each)
    h_a, s_a, v_a = np.split(hist_a, 3)
    h_b, s_b, v_b = np.split(hist_b, 3)
    
    weights = [0.5, 0.3, 0.2]
    score = (
        weights[0] * cv2.compareHist(h_a, h_b, cv2.HISTCMP_CORREL) +
        weights[1] * cv2.compareHist(s_a, s_b, cv2.HISTCMP_CORREL) +
        weights[2] * cv2.compareHist(v_a, v_b, cv2.HISTCMP_CORREL)
    )
    return float(max(0.0, score))
def _ssim_similarity(img_a: np.ndarray, img_b: np.ndarray) -> float:
    """
    Structural Similarity Index — compares luminance, contrast, structure.
    Good for detecting same pattern at different zoom levels.
    Returns 0.0 to 1.0.
    """
    gray_a = cv2.cvtColor(img_a, cv2.COLOR_BGR2GRAY)
    gray_b = cv2.cvtColor(img_b, cv2.COLOR_BGR2GRAY)
    score, _ = ssim(gray_a, gray_b, full=True)
    return float(max(0.0, score))


# ---- DINOv2 embedding -------------------------------

def get_embedding(image_input) -> np.ndarray:
    """DINOv2 CLS token embedding — used for DB storage."""
    if isinstance(image_input, Image.Image):
        image = image_input.convert("RGB")
    else:
        image = Image.open(image_input).convert("RGB")

    inputs = _processor(images=image, return_tensors="pt").to(device)
    with torch.no_grad():
        out = _model(**inputs)
        emb = out.last_hidden_state[:, 0, :]
        emb = F.normalize(emb, dim=-1)

    return emb.cpu().numpy().flatten()


# ---- Combined similarity ----------------------------

def get_combined_similarity(
    image_a: Image.Image,
    image_b: Image.Image,
    emb_a: np.ndarray = None,
    emb_b: np.ndarray = None,
) -> dict:
    """
    Full CV2 + DINOv2 similarity between two tile images.

    Returns:
        {
          "final_score":  0.0 - 1.0,
          "hist_score":   color histogram similarity,
          "ssim_score":   structural similarity,
          "dino_score":   DINOv2 embedding similarity,
          "same_series":  bool (final_score >= 0.75)
        }
    """
    from sklearn.metrics.pairwise import cosine_similarity

    # Convert to CV2
    cv_a = _resize(_pil_to_cv2(image_a))
    cv_b = _resize(_pil_to_cv2(image_b))

    # CV2 scores
    hist_score = _color_histogram_similarity(cv_a, cv_b)
    ssim_score = _ssim_similarity(cv_a, cv_b)

    # DINOv2 score
    if emb_a is None:
        emb_a = get_embedding(image_a)
    if emb_b is None:
        emb_b = get_embedding(image_b)

    dino_score = float(cosine_similarity(
        emb_a.reshape(1, -1),
        emb_b.reshape(1, -1)
    )[0][0])

    # Weighted final score
    final_score = (
        HIST_WEIGHT  * hist_score +
        SSIM_WEIGHT  * ssim_score +
        DINO_WEIGHT  * dino_score
    )

    return {
        "final_score": round(final_score, 4),
        "hist_score":  round(hist_score,  4),
        "ssim_score":  round(ssim_score,  4),
        "dino_score":  round(dino_score,  4),
        "same_series": final_score >= 0.80,
    }


EMBEDDING_META = {
    "model":   MODEL_NAME,
    "version": VERSION,
}