import os
import torch
import open_clip
import numpy as np
from PIL import Image
from sklearn.metrics.pairwise import cosine_similarity

# -------- CONFIG --------
IMAGE_FOLDER = "tile_images"
SIMILARITY_THRESHOLD = 0.0   # change to 0.80 to filter
# ------------------------

device = "cuda" if torch.cuda.is_available() else "cpu"

# Load CLIP model
model, _, preprocess = open_clip.create_model_and_transforms(
    "ViT-B-32", pretrained="openai"
)
model.to(device)
model.eval()

def get_embedding(image_path):
    image = preprocess(Image.open(image_path).convert("RGB")).unsqueeze(0).to(device)
    with torch.no_grad():
        embedding = model.encode_image(image)
        embedding /= embedding.norm(dim=-1, keepdim=True)
    return embedding.cpu().numpy().flatten()

def compare_folder():

    image_files = [
        f for f in os.listdir(IMAGE_FOLDER)
        if f.lower().endswith((".jpg", ".jpeg", ".png"))
    ]

    if len(image_files) < 2:
        print("Need at least 2 images to compare.")
        return

    print(f"\nFound {len(image_files)} images.\n")

    embeddings = []
    names = []

    # Generate embeddings once
    for file in image_files:
        path = os.path.join(IMAGE_FOLDER, file)
        emb = get_embedding(path)
        embeddings.append(emb)
        names.append(file)

    embeddings = np.array(embeddings)

    print("Similarity Scores:\n")

    # Compare without redundancy
    for i in range(len(names)):
        for j in range(i + 1, len(names)):

            score = cosine_similarity(
                embeddings[i].reshape(1, -1),
                embeddings[j].reshape(1, -1)
            )[0][0]

            if score >= SIMILARITY_THRESHOLD:
                print(f"{names[i]}  <-->  {names[j]}  |  {score:.4f}")

if __name__ == "__main__":
    compare_folder()
