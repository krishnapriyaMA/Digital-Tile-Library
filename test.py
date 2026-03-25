import sqlite3

conn = sqlite3.connect("data/tiles.db")
cursor = conn.cursor()

cursor.execute("DELETE FROM tiles WHERE tile_name = ?", ("test-image.png",))
conn.commit()

print("Deleted rows:", cursor.rowcount)

conn.close()
