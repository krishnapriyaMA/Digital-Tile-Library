import os
import torch
import open_clip
import numpy as np
from PIL import Image
from sklearn.metrics.pairwise import cosine_similarity

# =========================================================
# CONFIG
# =========================================================

IMAGE_FOLDER = "tile_images"

# Show only scores above this
SIMILARITY_THRESHOLD = 0.94

# Weightage
# Pattern should dominate
GRAY_WEIGHT = 0.75
RGB_WEIGHT = 0.25

# Focus on tile center
CROP_RATIO = 0.5

# =========================================================

device = "cuda" if torch.cuda.is_available() else "cpu"

print(f"\nUsing device: {device}")

# =========================================================
# LOAD CLIP MODEL
# =========================================================

model, _, preprocess = open_clip.create_model_and_transforms(
    "ViT-B-32",
    pretrained="openai"
)

model.to(device)
model.eval()

# =========================================================
# CENTER CROP
# =========================================================

def crop_center(image, crop_ratio=CROP_RATIO):

    width, height = image.size

    new_width = int(width * crop_ratio)
    new_height = int(height * crop_ratio)

    left = (width - new_width) // 2
    top = (height - new_height) // 2

    right = left + new_width
    bottom = top + new_height

    return image.crop((left, top, right, bottom))

# =========================================================
# GENERATE RGB + GRAYSCALE EMBEDDINGS
# =========================================================
def get_embedding(image_path):

    # Load image
    if isinstance(image_path, Image.Image):
        image = image_path.convert("RGB")
    else:
        image = Image.open(image_path).convert("RGB")

    # Crop to focus on tile pattern
    image = crop_center(image)

    # ---------------- RGB VERSION ----------------

    rgb_tensor = preprocess(image).unsqueeze(0).to(device)

    # ---------------- GRAYSCALE VERSION ----------------

    gray_image = image.convert("L").convert("RGB")

    gray_tensor = preprocess(gray_image).unsqueeze(0).to(device)

    # ---------------- ENCODING ----------------

    with torch.no_grad():

        rgb_embedding = model.encode_image(rgb_tensor)

        gray_embedding = model.encode_image(gray_tensor)

        # Normalize
        rgb_embedding /= rgb_embedding.norm(dim=-1, keepdim=True)

        gray_embedding /= gray_embedding.norm(dim=-1, keepdim=True)

    # Convert to numpy
    rgb_embedding = rgb_embedding.cpu().numpy().flatten()

    gray_embedding = gray_embedding.cpu().numpy().flatten()

    # Final hybrid embedding
    final_embedding = (
        0.50 * gray_embedding +
        0.50 * rgb_embedding
    )
    final_embedding = final_embedding / np.linalg.norm(
    final_embedding
)


    return final_embedding

# =========================================================
# FINAL HYBRID SIMILARITY
# =========================================================

def calculate_similarity(rgb1, gray1, rgb2, gray2):

    # RGB similarity
    rgb_score = cosine_similarity(
        rgb1.reshape(1, -1),
        rgb2.reshape(1, -1)
    )[0][0]

    # Grayscale similarity
    gray_score = cosine_similarity(
        gray1.reshape(1, -1),
        gray2.reshape(1, -1)
    )[0][0]

    # Final weighted score
    final_score = (
        (GRAY_WEIGHT * gray_score) +
        (RGB_WEIGHT * rgb_score)
    )

    return final_score, rgb_score, gray_score

# =========================================================
# MAIN COMPARISON
# =========================================================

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

    # =====================================================
    # GENERATE EMBEDDINGS ONCE
    # =====================================================

    print("Generating embeddings...\n")

    for file in image_files:

        path = os.path.join(IMAGE_FOLDER, file)

        rgb_emb, gray_emb = get_embedding(path)

        embeddings.append({
            "name": file,
            "rgb": rgb_emb,
            "gray": gray_emb
        })

    print("Embeddings generated.\n")

    # =====================================================
    # COMPARE ALL IMAGES
    # =====================================================

    print("=" * 100)
    print("SIMILARITY RESULTS")
    print("=" * 100)

    for i in range(len(embeddings)):

        for j in range(i + 1, len(embeddings)):

            img1 = embeddings[i]
            img2 = embeddings[j]

            final_score, rgb_score, gray_score = calculate_similarity(
                img1["rgb"],
                img1["gray"],
                img2["rgb"],
                img2["gray"]
            )

            if final_score >= SIMILARITY_THRESHOLD:

                print(f"\n{img1['name']}")
                print(f"{img2['name']}")

                print(f"FINAL SCORE : {final_score:.4f}")
                print(f"PATTERN     : {gray_score:.4f}")
                print(f"COLOR       : {rgb_score:.4f}")

                print("-" * 100)

# =========================================================
# ENTRY
# =========================================================

if __name__ == "__main__":

    compare_folder()