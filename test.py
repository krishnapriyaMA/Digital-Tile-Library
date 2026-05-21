import sqlite3
import pickle

from PIL import Image

from test_similarity_dino import get_embedding

DB_PATH = "data/tiles.db"

conn = sqlite3.connect(DB_PATH)

cursor = conn.cursor()

cursor.execute("""
    SELECT id, image_path
    FROM tiles
""")

rows = cursor.fetchall()

for tile_id, image_path in rows:

    print("Processing:", image_path)

    embedding = get_embedding(image_path)

    embedding_blob = pickle.dumps(
        embedding
    )

    cursor.execute("""
        UPDATE tiles
        SET embedding=?
        WHERE id=?
    """,
    (
        embedding_blob,
        tile_id
    ))

conn.commit()

conn.close()

print("All embeddings converted to DINO.")