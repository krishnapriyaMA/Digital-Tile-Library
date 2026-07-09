"""
train_projection.py
====================
Trains a small projection head on top of frozen DINOv2.
Teaches the model that same-series tiles = similar,
different-series tiles = different.

Usage:
    python train_projection.py

Output:
    data/projection_head.pt   ← trained weights
"""

import os
import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from PIL import Image
from transformers import AutoImageProcessor, AutoModel
from torch.utils.data import Dataset, DataLoader
import random

# =====================================================
# CONFIG
# =====================================================
IMAGE_FOLDER   = "tile_images"
SAVE_PATH      = "data/projection_head.pt"
EMBED_DIM      = 768   # DINOv2-base output
PROJ_DIM       = 256   # projected space
EPOCHS         = 50
LR             = 1e-3
MARGIN         = 0.4   # contrastive loss margin
device         = "cuda" if torch.cuda.is_available() else "cpu"
# =====================================================


# =====================================================
# POSITIVE + NEGATIVE PAIRS
# Edit this to match your actual image filenames
# =====================================================
SERIES = {
    "compton": [
        "compton-grey-4.jpg",
        "compton-sand-4.jpg",
        "compton-bianco_1.jpg",
    ],
    "pavo": [
        "754589_pavo_grey_30_30x60_1_.jpg",
        "754587_pavo_beige_30_30x60 (1).jpg",
        "754585_pavo_silver_30_30x60_1_.jpg",
    ],
    "blaine": [
        "blaine_beige-1 (1).jpg",
         "grey-1.jpg"
    ],
    "blaine_decor": [
        "baline-grey-decor-2.jpg",
        "blaine_beige-decor-2.jpg",
    ]
}
# =====================================================


# =====================================================
# LOAD DINOv2 (frozen — we only train the head)
# =====================================================
print(f"Loading DINOv2 on {device}...")
_processor = AutoImageProcessor.from_pretrained("facebook/dinov2-base")
_backbone  = AutoModel.from_pretrained("facebook/dinov2-base").to(device)
_backbone.eval()
for param in _backbone.parameters():
    param.requires_grad = False


def extract_embedding(image_path: str) -> torch.Tensor:
    """Extract frozen DINOv2 CLS embedding for an image."""
    image  = Image.open(image_path).convert("RGB")
    inputs = _processor(images=image, return_tensors="pt").to(device)
    with torch.no_grad():
        out = _backbone(**inputs)
        emb = out.last_hidden_state[:, 0, :]   # CLS token
    emb = F.normalize(emb, dim=-1)
    return emb.squeeze(0)   # (768,)


# =====================================================
# PROJECTION HEAD
# Small MLP: 768 → 512 → 256
# Only this gets trained
# =====================================================
class ProjectionHead(nn.Module):
    def __init__(self, in_dim=768, out_dim=256):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_dim, 512),
            nn.ReLU(),
            nn.LayerNorm(512),
            nn.Linear(512, out_dim),
        )

    def forward(self, x):
        return F.normalize(self.net(x), dim=-1)


# =====================================================
# PAIR DATASET
# Builds positive pairs (same series) and
# negative pairs (different series) from SERIES dict
# =====================================================
class PairDataset(Dataset):
    def __init__(self, embeddings_by_series):
        self.pairs = []

        series_names = list(embeddings_by_series.keys())

        # Positive pairs — same series
        for series, embs in embeddings_by_series.items():
            for i in range(len(embs)):
                for j in range(i + 1, len(embs)):
                    self.pairs.append((embs[i], embs[j], 1))  # 1 = similar

        # Negative pairs — different series
        for i in range(len(series_names)):
            for j in range(i + 1, len(series_names)):
                embs_a = embeddings_by_series[series_names[i]]
                embs_b = embeddings_by_series[series_names[j]]
                for ea in embs_a:
                    for eb in embs_b:
                        self.pairs.append((ea, eb, 0))  # 0 = different

        random.shuffle(self.pairs)
        print(f"  Dataset: {len(self.pairs)} pairs "
              f"({sum(1 for p in self.pairs if p[2]==1)} positive, "
              f"{sum(1 for p in self.pairs if p[2]==0)} negative)")

    def __len__(self):
        return len(self.pairs)

    def __getitem__(self, idx):
        ea, eb, label = self.pairs[idx]
        return ea, eb, torch.tensor(label, dtype=torch.float32)


# =====================================================
# CONTRASTIVE LOSS
# Pulls same-series embeddings together,
# pushes different-series embeddings apart
# =====================================================
def contrastive_loss(emb_a, emb_b, label, margin=MARGIN):
    """
    label=1 → same series  → minimize distance
    label=0 → diff series  → maximize distance (up to margin)
    """
    dist = F.pairwise_distance(emb_a, emb_b)
    loss = label * dist.pow(2) + \
           (1 - label) * F.relu(margin - dist).pow(2)
    return loss.mean()


# =====================================================
# MAIN TRAINING LOOP
# =====================================================
def train():
    os.makedirs("data", exist_ok=True)

    # -- Extract embeddings for all images ---------------
    print("\nExtracting DINOv2 embeddings...")
    embeddings_by_series = {}

    for series, filenames in SERIES.items():
        embs = []
        for fname in filenames:
            path = os.path.join(IMAGE_FOLDER, fname)
            if not os.path.exists(path):
                print(f"  ⚠  Not found, skipping: {path}")
                continue
            emb = extract_embedding(path)
            embs.append(emb)
            print(f"  ✓  {series}/{fname}")
        if embs:
            embeddings_by_series[series] = embs

    if len(embeddings_by_series) < 2:
        print("Need at least 2 series with images to train.")
        return

    # -- Build dataset + dataloader ----------------------
    print("\nBuilding pair dataset...")
    dataset    = PairDataset(embeddings_by_series)
    dataloader = DataLoader(dataset, batch_size=32, shuffle=True)

    # -- Init projection head ----------------------------
    head      = ProjectionHead(EMBED_DIM, PROJ_DIM).to(device)
    optimizer = torch.optim.Adam(head.parameters(), lr=LR)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
        optimizer, T_max=EPOCHS
    )

    # -- Train -------------------------------------------
    print(f"\nTraining projection head for {EPOCHS} epochs...\n")
    best_loss = float("inf")

    for epoch in range(1, EPOCHS + 1):
        total_loss = 0.0
        head.train()

        for ea, eb, label in dataloader:
            ea, eb, label = ea.to(device), eb.to(device), label.to(device)
            proj_a = head(ea)
            proj_b = head(eb)
            loss   = contrastive_loss(proj_a, proj_b, label)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total_loss += loss.item()

        scheduler.step()
        avg_loss = total_loss / len(dataloader)

        if avg_loss < best_loss:
            best_loss = avg_loss
            torch.save(head.state_dict(), SAVE_PATH)

        if epoch % 10 == 0 or epoch == 1:
            print(f"  Epoch {epoch:3d}/{EPOCHS}  loss: {avg_loss:.4f}"
                  f"{'  ← best' if avg_loss == best_loss else ''}")

    print(f"\n✅ Training complete. Best loss: {best_loss:.4f}")
    print(f"   Saved to: {SAVE_PATH}")


if __name__ == "__main__":
    train()