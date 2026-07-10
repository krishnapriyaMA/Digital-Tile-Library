import os
import sqlite3
import torch
import open_clip
import numpy as np
from PIL import Image
import pickle

IMAGE_FOLDER = "tile_images"

device = "cuda" if torch.cuda.is_available() else "cpu"

model, _, preprocess = open_clip.create_model_and_transforms(
    "ViT-B-32", pretrained="openai"
)
model.to(device)

def insert_tiles():

    conn = sqlite3.connect("tiles.db")
    cursor = conn.cursor()

    image_files = [
        f for f in os.listdir(IMAGE_FOLDER)
        if f.lower().endswith((".jpg", ".jpeg", ".png"))
    ]

    for image_name in image_files:

        image_path = os.path.join(IMAGE_FOLDER, image_name)
        image = preprocess(Image.open(image_path).convert("RGB")).unsqueeze(0).to(device)

        with torch.no_grad():
            embedding = model.encode_image(image)
            embedding /= embedding.norm(dim=-1, keepdim=True)

        embedding_np = embedding.cpu().numpy()

        # Convert numpy array to binary for storage
        embedding_blob = pickle.dumps(embedding_np)

        # Example market input (replace with actual logic later)
        market = "UK"

        cursor.execute("""
        INSERT INTO tiles (tile_name, image_path, market, embedding)
        VALUES (?, ?, ?, ?)
        """, (image_name, image_path, market, embedding_blob))

        print(f"Inserted {image_name}")

    conn.commit()
    conn.close()

if __name__ == "__main__":
    insert_tiles()
