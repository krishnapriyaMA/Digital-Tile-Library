"""
compare_models.py
Runs DINOv2 and CLIP on your tile images and shows scores side by side.
Helps decide which model works better for your tiles.

Usage:
    python compare_models.py
"""

import os
import torch
import numpy as np
from PIL import Image
from sklearn.metrics.pairwise import cosine_similarity

IMAGE_FOLDER = "tile_images"
device       = "cuda" if torch.cuda.is_available() else "cpu"

# =====================================================
# LOAD BOTH MODELS
# =====================================================
print("Loading DINOv2...")
from transformers import AutoImageProcessor, AutoModel
import torch.nn.functional as F
_dino_processor = AutoImageProcessor.from_pretrained("facebook/dinov2-base")
_dino_model     = AutoModel.from_pretrained("facebook/dinov2-base").to(device)
_dino_model.eval()

print("Loading CLIP...")
import open_clip
_clip_model, _, _clip_preprocess = open_clip.create_model_and_transforms(
    "ViT-L-14", pretrained="openai"
)
_clip_model = _clip_model.to(device)
_clip_model.eval()


# =====================================================
# EMBEDDING FUNCTIONS
# =====================================================
def dino_embedding(image):
    inputs = _dino_processor(images=image, return_tensors="pt").to(device)
    with torch.no_grad():
        out = _dino_model(**inputs)
        emb = out.last_hidden_state[:, 0, :]
        emb = F.normalize(emb, dim=-1)
    return emb.cpu().numpy().flatten()


def clip_embedding(image):
    tensor = _clip_preprocess(image).unsqueeze(0).to(device)
    with torch.no_grad():
        emb = _clip_model.encode_image(tensor)
        emb = emb / emb.norm(dim=-1, keepdim=True)
    return emb.cpu().numpy().flatten()


# =====================================================
# LOAD ALL IMAGES
# =====================================================
image_files = [
    f for f in os.listdir(IMAGE_FOLDER)
    if f.lower().endswith((".jpg", ".jpeg", ".png"))
]

print(f"\nFound {len(image_files)} images. Extracting embeddings...\n")

dino_embs, clip_embs, names = [], [], []

for file in image_files:
    path  = os.path.join(IMAGE_FOLDER, file)
    image = Image.open(path).convert("RGB")
    dino_embs.append(dino_embedding(image))
    clip_embs.append(clip_embedding(image))
    names.append(file)
    print(f"  ✓  {file}")


# =====================================================
# COMPARE SCORES SIDE BY SIDE
# =====================================================
print("\n" + "=" * 110)
print(f"{'Pair':<70}  {'DINOv2':>8}  {'CLIP':>8}  {'Winner':>8}")
print("=" * 110)

results = []
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        dino_score = float(cosine_similarity(
            dino_embs[i].reshape(1,-1), dino_embs[j].reshape(1,-1))[0][0])
        clip_score = float(cosine_similarity(
            clip_embs[i].reshape(1,-1), clip_embs[j].reshape(1,-1))[0][0])
        results.append((dino_score, clip_score, names[i], names[j]))

results.sort(key=lambda x: x[0], reverse=True)

for dino_score, clip_score, name_a, name_b in results:
    pair    = f"{name_a}  <->  {name_b}"[:68]
    diff    = dino_score - clip_score
    winner  = "DINO" if diff > 0.01 else "CLIP" if diff < -0.01 else "SAME"
    print(f"  {pair:<68}  {dino_score:>8.4f}  {clip_score:>8.4f}  {winner:>8}")

print("=" * 110)

# Summary
dino_wins = sum(1 for d,c,_,_ in results if d - c > 0.01)
clip_wins = sum(1 for d,c,_,_ in results if c - d > 0.01)
ties      = len(results) - dino_wins - clip_wins
print(f"\nSummary:  DINOv2 higher: {dino_wins}  |  CLIP higher: {clip_wins}  |  Similar: {ties}")
print("\nHigher score = model is MORE confident these tiles are similar.")
print("For same-series pairs, higher is better.")
print("For different-series pairs, lower is better.")