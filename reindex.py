"""
reindex.py  —  wipe old CLIP embeddings, rebuild with DINOv2.

Run ONCE after switching to tile_embedder.py:
    python reindex.py
"""

import os
import sqlite3
import pickle
from tile_embedder import get_embedding, EMBEDDING_META

DB_PATH          = "data/tiles.db"
IMAGE_BASE_FOLDER = "tile_images"


def reindex():
    conn   = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # ── 1. Add embedding_version column if it doesn't exist yet ──
    try:
        cursor.execute("ALTER TABLE tiles ADD COLUMN embedding_version TEXT")
        conn.commit()
    except sqlite3.OperationalError:
        pass  # column already exists

    # ── 2. Fetch every row that needs re-embedding ────────────────
    cursor.execute("SELECT rowid, image_path FROM tiles")
    rows = cursor.fetchall()

    print(f"Re-indexing {len(rows)} tiles with {EMBEDDING_META['model']} "
          f"(version={EMBEDDING_META['version']})...\n")

    ok, skipped = 0, 0

    for rowid, image_path in rows:
        if not image_path or not os.path.exists(image_path):
            print(f"  ⚠  Missing image, skipping rowid={rowid}: {image_path}")
            skipped += 1
            continue

        emb  = get_embedding(image_path)
        blob = pickle.dumps(emb)

        cursor.execute(
            "UPDATE tiles SET embedding=?, embedding_version=? WHERE rowid=?",
            (blob, EMBEDDING_META["version"], rowid),
        )
        print(f"  ✓  rowid={rowid}  {os.path.basename(image_path)}")
        ok += 1

    conn.commit()
    conn.close()

    print(f"\nDone — updated: {ok}, skipped: {skipped}")
    print("All stored embeddings now match tile_embedder.py v" +
          EMBEDDING_META["version"])


if __name__ == "__main__":
    reindex()