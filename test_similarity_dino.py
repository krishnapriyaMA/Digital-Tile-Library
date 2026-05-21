import os
import torch
import numpy as np

from PIL import Image

from transformers import AutoImageProcessor, AutoModel

from sklearn.metrics.pairwise import cosine_similarity

# =====================================================
# CONFIG
# =====================================================

IMAGE_FOLDER = "tile_images"

SIMILARITY_THRESHOLD = 0.90

device = "cuda" if torch.cuda.is_available() else "cpu"

# =====================================================
# LOAD DINOv2
# =====================================================

processor = AutoImageProcessor.from_pretrained(
    "facebook/dinov2-base"
)

model = AutoModel.from_pretrained(
    "facebook/dinov2-base"
).to(device)

model.eval()

# =====================================================
# CROP CENTER
# =====================================================

def crop_center(image, crop_ratio=0.8):

    width, height = image.size

    new_width = int(width * crop_ratio)
    new_height = int(height * crop_ratio)

    left = (width - new_width) // 2
    top = (height - new_height) // 2

    right = left + new_width
    bottom = top + new_height

    return image.crop((left, top, right, bottom))

# =====================================================
# EMBEDDING
# =====================================================

def get_embedding(image_path):

    if isinstance(image_path, Image.Image):
        image = image_path.convert("RGB")
    else:
        image = Image.open(image_path).convert("RGB")

    image = crop_center(image)

    inputs = processor(
        images=image,
        return_tensors="pt"
    ).to(device)

    with torch.no_grad():

        outputs = model(**inputs)

        embedding = outputs.last_hidden_state.mean(dim=1)

    embedding = embedding.cpu().numpy().flatten()

    # normalize
    embedding = embedding / np.linalg.norm(
        embedding
    )

    return embedding

# =====================================================
# MAIN
# =====================================================

def compare_folder():

    image_files = [
        f for f in os.listdir(IMAGE_FOLDER)
        if f.lower().endswith(
            (".jpg", ".jpeg", ".png")
        )
    ]

    embeddings = []
    names = []

    print(f"\nFound {len(image_files)} images\n")

    # ---------------------------------------------

    for file in image_files:

        path = os.path.join(
            IMAGE_FOLDER,
            file
        )

        emb = get_embedding(path)

        embeddings.append(emb)

        names.append(file)

    # ---------------------------------------------

    print("=" * 100)

    print("SIMILARITY RESULTS")

    print("=" * 100)

    for i in range(len(names)):

        for j in range(i + 1, len(names)):

            score = cosine_similarity(
                embeddings[i].reshape(1, -1),
                embeddings[j].reshape(1, -1)
            )[0][0]

            print(
                f"{names[i]}  <-->  "
                f"{names[j]}  |  "
                f"Similarity: {score:.4f}"
            )

# =====================================================

if __name__ == "__main__":

    compare_folder()