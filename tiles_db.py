import sqlite3
import os

DB_PATH = "data/tiles.db"

def initialize_database():
    os.makedirs("data", exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS tiles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        SKU INTEGER,
        buyer_name TEXT NOT NULL,
        tile_name TEXT NOT NULL,
        market TEXT NOT NULL,
        size TEXT,
        rectification TEXT,
        finish TEXT,
        supplier TEXT,
        image_path TEXT,
        embedding BLOB
    )
    """)

    conn.commit()
    conn.close()

if __name__ == "__main__":
    initialize_database()
    print("Database created successfully.")
