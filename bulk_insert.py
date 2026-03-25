import os
import sqlite3
import torch
import open_clip
import pickle
from PIL import Image

# ---------------- CONFIG ----------------
DB_PATH = "data/tiles.db"
IMAGE_BASE_FOLDER = "tile_images"
# ----------------------------------------

# Load CLIP model
device = "cuda" if torch.cuda.is_available() else "cpu"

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


# --------------------------------------------------
# 🔹 EDIT THIS SECTION WITH YOUR TILE DETAILS
# --------------------------------------------------

tiles_data = [
    {
        "SKU": 718055,
        "buyer_name": "Topps",
        "tile_name": "COMPTON BIANCO (30x60 Cm)​",
        "market": "UK",
        "size": "30x60",
        "finish": "Polished",
        "rectification": "Yes",  # Must be "Yes" or "No"
        "supplier": " ",
        "image_file": "compton-bianco_30x60.jpg",
    },
    {
        "SKU": 718057,
        "buyer_name": "Topps",
        "tile_name": "COMPTON GREY (30x60 Cm)​",
        "market": "UK",
        "size": "30x60",
        "finish": "Polished",
        "rectification": "Yes",
        "supplier": " ",
        "image_file": "compton-grey_30x60.jpg",
    },
    {
        "SKU": 718056,
        "buyer_name": "Topps",
        "tile_name": "COMPTON SAND (30x60 Cm)​​",
        "market": "UK",
        "size": "30x60",
        "finish": "Polished",
        "rectification": "Yes",
        "supplier": " ",
        "image_file": "compton-sand_30x60.jpg",
    },
    {
        "SKU": 754585,
        "buyer_name": "Topps",
        "tile_name": "PAVO SILVER (30X60 CM)​​​",
        "market": "UK",
        "size": "30x60",
        "finish": "Sugar",
        "rectification": "Yes",
        "supplier": " ",
        "image_file": "pavo_silver_30x60.jpg",
    },
    {
        "SKU": 754587,
        "buyer_name": "Topps",
        "tile_name": "PAVO BEIGE (30X60 CM)​​​",
        "market": "UK",
        "size": "30x60",
        "finish": "Sugar",
        "rectification": "Yes",
        "supplier": " ",
        "image_file": "pavo_beige_30x60.jpg",
    },
    {
        "SKU": 754589,
        "buyer_name": "Topps",
        "tile_name": "PAVO GREY (30X60 CM)​",
        "market": "UK",
        "size": "30x60",
        "finish": "Sugar",
        "rectification": "Yes",
        "supplier": " ",
        "image_file": "pavo_grey_30x60.jpg",
    },
    {
        "SKU": 750439,
        "buyer_name": "Topps",
        "tile_name": "BLAINE GREY (30x60 Cm)​​",
        "market": "UK",
        "size": "30x60",
        "finish": "Matte",
        "rectification": "Yes",
        "supplier": " ",
        "image_file": "blaine_grey30x60.jpg",
    },
    {
        "SKU": 750440,
        "buyer_name": "Topps",
        "tile_name": "BLAINE GREY DECOR (30x60 Cm)​",
        "market": "UK",
        "size": "30x60",
        "finish": "Matte",
        "rectification": "Yes",
        "supplier": " ",
        "image_file": "blaine_grey-decor_30x60.jpg",
    },
    {
        "SKU": 750441,
        "buyer_name": "Topps",
        "tile_name": "BLAINE BEIGE (30x60 Cm)​",
        "market": "UK",
        "size": "30x60",
        "finish": "Matte",
        "rectification": "Yes",
        "supplier": " ",
        "image_file": "blaine_beige_30x60.jpg",
    },
    {
        "SKU": 750442,
        "buyer_name": "Topps",
        "tile_name": "BLAINE BEIGE DECOR(30x60 Cm)​",
        "market": "UK",
        "size": "30x60",
        "finish": "Matte",
        "rectification": "Yes",
        "supplier": " ",
        "image_file": "blaine_beige-decor_30x60.jpg",
    },
    {
        "SKU": 750575,
        "buyer_name": "Topps",
        "tile_name": "GRAVATAS (30x90 Cm)​​",
        "market": "UK",
        "size": "30x60",
        "finish": "Glossy",
        "rectification": "Yes",
        "supplier": " ",
        "image_file": "gravatas_30x90.jpg",
    },
    {
        "SKU": 750576,
        "buyer_name": "Topps",
        "tile_name": "GRAVATAS DECOR(30x90 Cm)​​",
        "market": "UK",
        "size": "30x60",
        "finish": "Glossy",
        "rectification": "Yes",
        "supplier": " ",
        "image_file": "gravatas_decor_30x90.jpg",
    },
    {
        "SKU": 752832,
        "buyer_name": "Topps",
        "tile_name": "GETTY BEIGE (30x60 Cm)​​​",
        "market": "UK",
        "size": "30x60",
        "finish": "Matte",
        "rectification": "Yes",
        "supplier": " ",
        "image_file": "getty-beige_30x60.jpg",
    },
    {
        "SKU": 752833,
        "buyer_name": "Topps",
        "tile_name": "GETTY GREY (30x60 Cm)​​​",
        "market": "UK",
        "size": "30x60",
        "finish": "Matte",
        "rectification": "Yes",
        "supplier": " ",
        "image_file": "getty-grey_30x60.jpg",
    },
]

# --------------------------------------------------


def insert_tiles():

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    for tile in tiles_data:

        image_path = os.path.join(IMAGE_BASE_FOLDER, tile["image_file"])

        if not os.path.exists(image_path):
            print(f"⚠ Image not found: {image_path}")
            continue

        print(f"Inserting: {tile['tile_name']}")

        embedding = get_embedding(image_path)

        cursor.execute(
            """
            
SELECT 
SKU,
buyer_name,
tile_name,
tile_name,
market,
size,
finish,
rectification,
supplier,
image_path,
embedding
FROM tiles
""",
            (
                tile["SKU"],
                tile["buyer_name"],
                tile["tile_name"],
                tile["market"],
                tile["size"],
                tile["finish"],
                tile["rectification"],
                tile["supplier"],
                image_path,
                pickle.dumps(embedding),
            ),
        )

    conn.commit()
    conn.close()

    print("✅ Bulk insert completed successfully.")


if __name__ == "__main__":
    insert_tiles()

