"""
bulk_insert.py  —  insert tiles with structured metadata.
Uses tile_embedder.py so embeddings always match the query side.
"""

import os
import sqlite3
import pickle
from tile_embedder import get_embedding, get_color_histogram, EMBEDDING_META

DB_PATH           = "data/tiles.db"
IMAGE_BASE_FOLDER = "tile_images"

# --------------------------------------------------
# Edit this list with your tile details
# --------------------------------------------------
tiles_data = [
    {
        "SKU": 718055,
        "buyer_name": "Topps",
        "tile_name": "COMPTON BIANCO (30x60 Cm)",
        "market": "UK",
        "size": "30x60",
        "finish": "Polished",
        "rectification": "Yes",
        "supplier": "",
        "image_file": "compton-bianco_1.jpg",
    },
    {
        "SKU": 718057,
        "buyer_name": "Topps",
        "tile_name": "COMPTON GREY (30x60 Cm)",
        "market": "UK",
        "size": "30x60",
        "finish": "Polished",
        "rectification": "Yes",
        "supplier": "",
        "image_file": "compton-grey-4.jpg",
    },
    {
        "SKU": 718056,
        "buyer_name": "Topps",
        "tile_name": "COMPTON SAND (30x60 Cm)",
        "market": "UK",
        "size": "30x60",
        "finish": "Polished",
        "rectification": "Yes",
        "supplier": "",
        "image_file": "compton-sand-4.jpg",
    },
      {
        "SKU": 754585,
        "buyer_name": "Topps",
        "tile_name": "PAVO SILVER (30X60 CM)",
        "market": "UK",
        "size": "30x60",
        "finish": "Sugar",
        "rectification": "Yes",
        "supplier": "",
        "image_file": "754585_pavo_silver_30_30x60_1_.jpg",
    },

    {
        "SKU": 754587,
        "buyer_name": "Topps",
        "tile_name": "PAVO BEIGE (30X60 CM)",
        "market": "UK",
        "size": "30x60",
        "finish": "Sugar",
        "rectification": "Yes",
        "supplier": "",
        "image_file": "754587_pavo_beige_30_30x60 (1).jpg",
    },

    {
        "SKU": 754589,
        "buyer_name": "Topps",
        "tile_name": "PAVO GREY (30X60 CM)",
        "market": "UK",
        "size": "30x60",
        "finish": "Sugar",
        "rectification": "Yes",
        "supplier": "",
        "image_file": "754589_pavo_grey_30_30x60_1_.jpg",
    },

    {
        "SKU": 750439,
        "buyer_name": "Topps",
        "tile_name": "BLAINE GREY (30x60 Cm)",
        "market": "UK",
        "size": "30x60",
        "finish": "Matte",
        "rectification": "Yes",
        "supplier": "",
        "image_file": "blaine_grey-1 (1).jpg",
    },

    {
        "SKU": 750440,
        "buyer_name": "Topps",
        "tile_name": "BLAINE GREY DECOR (30x60 Cm)",
        "market": "UK",
        "size": "30x60",
        "finish": "Matte",
        "rectification": "Yes",
        "supplier": "",
        "image_file": "baline-grey-decor-2.jpg",
    },

    {
        "SKU": 750441,
        "buyer_name": "Topps",
        "tile_name": "BLAINE BEIGE (30x60 Cm)",
        "market": "UK",
        "size": "30x60",
        "finish": "Matte",
        "rectification": "Yes",
        "supplier": "",
        "image_file": "blaine_beige-1 (1).jpg",
    },

    {
        "SKU": 750442,
        "buyer_name": "Topps",
        "tile_name": "BLAINE BEIGE DECOR (30x60 Cm)",
        "market": "UK",
        "size": "30x60",
        "finish": "Matte",
        "rectification": "Yes",
        "supplier": "",
        "image_file": "blaine_beige-decor-2.jpg",
    },

    {
        "SKU": 750575,
        "buyer_name": "Topps",
        "tile_name": "GRAVATAS (30x90 Cm)",
        "market": "UK",
        "size": "30x90",
        "finish": "Glossy",
        "rectification": "Yes",
        "supplier": "",
        "image_file": "gravatas.jpg",
    },

    {
        "SKU": 750576,
        "buyer_name": "Topps",
        "tile_name": "GRAVATAS DECOR (30x90 Cm)",
        "market": "UK",
        "size": "30x90",
        "finish": "Glossy",
        "rectification": "Yes",
        "supplier": "",
        "image_file": "gravatas_decor.jpg",
    },

    {
        "SKU": 752832,
        "buyer_name": "Topps",
        "tile_name": "GETTY BEIGE (30x60 Cm)",
        "market": "UK",
        "size": "30x60",
        "finish": "Matte",
        "rectification": "Yes",
        "supplier": "",
        "image_file": "752832-getty-beige-_1_.jpg",
    },

    {
        "SKU": 752833,
        "buyer_name": "Topps",
        "tile_name": "GETTY GREY (30x60 Cm)",
        "market": "UK",
        "size": "30x60",
        "finish": "Matte",
        "rectification": "Yes",
        "supplier": "",
        "image_file": "752833-getty-grey-_1__1.jpg",
    }
]
# --------------------------------------------------

def insert_tiles():
    conn   = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # ── Ensure new schema updates exist ──
    try:
        cursor.execute("ALTER TABLE tiles ADD COLUMN embedding_version TEXT")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE tiles ADD COLUMN color_histogram BLOB")
        conn.commit()
        print("🧱 Added color_histogram column to database.")
    except sqlite3.OperationalError:
        pass  # Column already exists

    inserted, skipped = 0, 0

    for tile in tiles_data:
        image_path = os.path.join(IMAGE_BASE_FOLDER, tile["image_file"])

        if not os.path.exists(image_path):
            print(f"  ⚠  Image not found, skipping: {image_path}")
            skipped += 1
            continue

        print(f"  Processing: {tile['tile_name']}")
        
        # 1. Compute visual embedding vector
        emb = get_embedding(image_path)
        emb_blob = pickle.dumps(emb)
        
        # 2. Compute color distribution array
        hist = get_color_histogram(image_path)
        hist_blob = pickle.dumps(hist)

        cursor.execute("""
            INSERT INTO tiles
                (SKU, buyer_name, tile_name, market, size,
                 finish, rectification, supplier, image_path,
                 embedding, embedding_version, color_histogram)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            tile["SKU"],
            tile["buyer_name"],
            tile["tile_name"],
            tile["market"],
            tile["size"],
            tile["finish"],
            tile["rectification"],
            tile["supplier"],
            image_path,
            emb_blob,
            EMBEDDING_META["version"],
            hist_blob  # Stored directly alongside your vectors
        ))
        inserted += 1

    conn.commit()
    conn.close()
    print(f"\n✅ Done! Inserted: {inserted}, skipped: {skipped}")

if __name__ == "__main__":
    insert_tiles()