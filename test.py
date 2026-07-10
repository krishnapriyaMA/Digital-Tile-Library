# check_models.py
#import requests, os
#from dotenv import load_dotenv
#load_dotenv()

#key = os.environ.get("GEMINI_API_KEY")
#r = requests.get(
 #   f"https://generativelanguage.googleapis.com/v1beta/models?key={key}"
#)
#models = r.json().get("models", [])
#for m in models:
 #   if "generateContent" in m.get("supportedGenerationMethods", []):

  #      print(m["name"])
# Inside test.py
import sqlite3
conn = sqlite3.connect("data/tiles.db")
cur = conn.cursor()
cur.execute("DELETE FROM tiles WHERE rowid = 34")
conn.commit()
print(f"Deleted {cur.rowcount} row(s)")
conn.close()