"""
test_similarity_dino.py — compare all tile images in folder.
"""

import os
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from tile_embedder import get_embedding

# =====================================================
# CONFIG
# =====================================================
IMAGE_FOLDER         = "tile_images"
SIMILARITY_THRESHOLD = 0.85
# =====================================================


def compare_folder():
    image_files = [
        f for f in os.listdir(IMAGE_FOLDER)
        if f.lower().endswith((".jpg", ".jpeg", ".png"))
    ]

    print(f"\nFound {len(image_files)} images")
    print("Extracting embeddings...\n")

    embeddings, names = [], []
    for file in image_files:
        embeddings.append(get_embedding(os.path.join(IMAGE_FOLDER, file)))
        names.append(file)
        print(f"  ✓  {file}")

    print("\n" + "=" * 100)
    print(f"SIMILARITY RESULTS  |  threshold: {SIMILARITY_THRESHOLD}  |  sorted high → low")
    print("=" * 100)

    results = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            score = float(cosine_similarity(
                embeddings[i].reshape(1, -1),
                embeddings[j].reshape(1, -1)
            )[0][0])
            results.append((score, names[i], names[j]))

    results.sort(key=lambda x: x[0], reverse=True)

    for score, name_a, name_b in results:
        if score >= SIMILARITY_THRESHOLD:
            label = "  ← MATCH"
        elif score >= 0.75:
            label = "  related"
        else:
            label = ""
        print(f"  {score:.4f}  |  {name_a:<45}  <-->  {name_b:<45}{label}")

    matches = [r for r in results if r[0] >= SIMILARITY_THRESHOLD]
    print("\n" + "=" * 100)
    print(f"Matches: {len(matches)} / {len(results)}")


if __name__ == "__main__":
    compare_folder()