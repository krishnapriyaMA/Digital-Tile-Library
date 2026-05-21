import streamlit as st
import os
import sqlite3
import torch
import open_clip
from PIL import Image
from sklearn.metrics.pairwise import cosine_similarity
import pickle
from tiles_db import initialize_database
from test_similarity_dino import get_embedding

# ---------------- SESSION ----------------

if "page" not in st.session_state:
    st.session_state.page = "library"

if "selected_tile" not in st.session_state:
    st.session_state.selected_tile = None

if "similarity_checked" not in st.session_state:
    st.session_state.similarity_checked = False

if "new_embedding" not in st.session_state:
    st.session_state.new_embedding = None
if "menu" not in st.session_state:
    st.session_state.menu = "Add New Tile"

# ---------------- CONFIG ----------------

SIMILARITY_THRESHOLD = 0.94

UPLOAD_FOLDER = "uploads"
APPROVED_FOLDER = "tile_images"
DB_PATH = "data/tiles.db"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(APPROVED_FOLDER, exist_ok=True)

device = "cuda" if torch.cuda.is_available() else "cpu"

# ---------------- MODEL ----------------

@st.cache_resource
def load_model():

    model, _, preprocess = open_clip.create_model_and_transforms(
        "ViT-B-32",
        pretrained="openai"
    )

    model.to(device)
    model.eval()

    return model, preprocess


model, preprocess = load_model()

initialize_database()

# ---------------- EMBEDDING ----------------
def crop_center(image, crop_ratio=0.8):

    width, height = image.size

    new_width = int(width * crop_ratio)

    new_height = int(height * crop_ratio)

    left = (width - new_width) // 2

    top = (height - new_height) // 2

    right = left + new_width

    bottom = top + new_height

    return image.crop((left, top, right, bottom))

# ---------------- DATABASE ----------------

def get_all_tiles():

    conn = sqlite3.connect(DB_PATH)

    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            SKU,
            buyer_name,
            tile_name,
            market,
            size,
            finish,
            rectification,
            supplier,
            image_path,
            embedding
        FROM tiles
    """)

    rows = cursor.fetchall()

    conn.close()

    return rows


def insert_tile(tile_name, market, embedding, image_path):

    conn = sqlite3.connect(DB_PATH)

    cursor = conn.cursor()

    embedding_blob = pickle.dumps(embedding)

    cursor.execute("""
        INSERT INTO tiles
        (
            SKU,
            buyer_name,
            tile_name,
            market,
            size,
            rectification,
            finish,
            supplier,
            image_path,
            embedding
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """,
    (
        None,
        "TBD",
        tile_name,
        market,
        None,
        None,
        None,
        None,
        image_path,
        embedding_blob
    ))

    conn.commit()

    conn.close()

# ---------------- UI ----------------

st.title("🧱 DIGITAL TILE LIBRARY")

# ---------------- DETAILS PAGE ----------------

if st.session_state.page == "details":

    tile = st.session_state.selected_tile

    st.title("Tile Details")

    col1, col2 = st.columns([1, 2])

    with col1:
        st.image(tile["image"], width=350)

    with col2:

        SKU = st.text_input("SKU", value=tile["SKU"] or "")

        buyer = st.text_input("Buyer", value=tile["buyer"] or "")

        name = st.text_input("Tile Name", value=tile["name"] or "")

        market = st.selectbox(
            "Market",
            ["UK", "SA", "EU", "US"],
            index=["UK","SA","EU","US"].index(tile["market"])
        )

        size = st.text_input("Size", value=tile["size"] or "")

        rectification = st.selectbox(
            "Rectification",
            ["Yes","No"],
            index=["Yes","No"].index(tile["rectification"] or "No")
        )

        finish = st.text_input("Finish", value=tile["finish"] or "")

        supplier = st.text_input("Supplier", value=tile["supplier"] or "")

    colA, colB, colC = st.columns(3)

    # ---- SAVE ----

    with colA:

        if st.button("Save Changes"):

            conn = sqlite3.connect(DB_PATH)

            cursor = conn.cursor()

            cursor.execute("""
                UPDATE tiles
                SET
                    SKU=?,
                    buyer_name=?,
                    tile_name=?,
                    market=?,
                    size=?,
                    rectification=?,
                    finish=?,
                    supplier=?
                WHERE image_path=?
            """,
            (
                SKU,
                buyer,
                name,
                market,
                size,
                rectification,
                finish,
                supplier,
                tile["image"]
            ))

            conn.commit()

            conn.close()

            st.success("Updated")

    # ---- DELETE ----

    with colB:

        if st.button("Delete Tile"):

            conn = sqlite3.connect(DB_PATH)

            cursor = conn.cursor()

            cursor.execute(
                "DELETE FROM tiles WHERE image_path=?",
                (tile["image"],)
            )

            conn.commit()

            conn.close()

            st.session_state.page = "library"

            st.rerun()

    # ---- BACK ----

    with colC:

        if st.button("Back"):

            st.session_state.page = "library"
            st.session_state.menu="Tile Library"

            st.rerun()

        st.stop()

# ---------------- SIDEBAR ----------------

menu = st.sidebar.radio(
    "Navigation",
    ["Add New Tile", "Tile Library"],
    index=["Add New Tile", "Tile Library"].index(st.session_state.menu)
)

# ---------------- ADD TILE ----------------

if menu == "Add New Tile":

    tile_name = st.text_input("Tile Name")

    market = st.selectbox(
        "Market",
        ["UK", "SA", "EU", "US"]
    )

    uploaded_file = st.file_uploader(
        "Upload Tile Image",
        type=["jpg","jpeg","png"]
    )

    # show uploaded image
    if uploaded_file:

        image = Image.open(uploaded_file).convert("RGB")

        st.session_state.uploaded_image = image

        st.image(image, width=300)

    # ---------- CLICK BUTTON ----------

    if st.button("Check Similarity") and tile_name and uploaded_file:

        st.session_state.similarity_checked = True

        temp_path = os.path.join(UPLOAD_FOLDER,uploaded_file.name)

        st.session_state.uploaded_image.save(temp_path)

        st.session_state.new_embedding = get_embedding(
   st.session_state.uploaded_image
)

    # ---------- RUN SIMILARITY ----------
        if st.session_state.similarity_checked:
            new_embedding = st.session_state.new_embedding

            rows = get_all_tiles()

            similar_tiles = []

            same_market_conflict = False

            for row in rows:
                existing_market = row[3]

                image_path = row[8]

                embedding_blob = row[9]

                stored_embedding = pickle.loads(
                    embedding_blob
                )

                score = cosine_similarity(
                    new_embedding.reshape(1,-1),
                    stored_embedding.reshape(1,-1)
                )[0][0]

                print(f"{tile_name}  <-->  "f"{row[2]}  |  Similarity: {score:.4f}")


                if score >= SIMILARITY_THRESHOLD:

                    similar_tiles.append(
                        (
                            row[2],
                            existing_market,
                            score,
                            image_path
                        )
                    )

                    if existing_market == market:

                        same_market_conflict = True

            # ---------- SHOW RESULTS ----------

            if similar_tiles:

                st.warning("Similar tiles found")

                for name, m, score, img in similar_tiles:

                    col1, col2 = st.columns([1,2])

                    with col1:
                        st.image(img, width=120)

                    with col2:

                        st.write(name)

                        st.write("Market:", m)

                        st.write("Similarity:", round(score,3))

                if same_market_conflict:

                    st.error("Conflict in same market")

            else:

                st.success("No similar tiles found")

            # ---------- APPROVE BUTTON ----------

            if st.button("Approve & Insert"):

                save_path = os.path.join(
                    APPROVED_FOLDER,
                    uploaded_file.name
                )

                st.session_state.uploaded_image.save(
                    save_path
                )

                insert_tile(
                    tile_name,
                    market,
                    new_embedding,
                    save_path
                )

                st.success("Tile added")

                st.session_state.similarity_checked = False

# ---------------- LIBRARY ----------------

elif menu == "Tile Library" and st.session_state.page == "library":

    st.subheader("Tile Library")

    rows = get_all_tiles()

    if not rows:

        st.info("No tiles yet")

    else:

        markets = list(set([row[3] for row in rows]))

        selected_market = st.selectbox(
            "Filter by Market",
            ["All"] + markets
        )

        if selected_market != "All":

            rows = [
                row
                for row in rows
                if row[3] == selected_market
            ]

        cols = st.columns(4)

        for i, row in enumerate(rows):

            SKU = row[0]
            buyer = row[1]
            name = row[2]
            market = row[3]
            size = row[4]
            finish = row[5]
            rectification = row[6]
            supplier = row[7]
            image_path = row[8]

            with cols[i % 4]:

                st.image(image_path, width="stretch")

                st.write(name)

                st.caption(market)

                if st.button("View", key=i):

                    st.session_state.selected_tile = {

                        "SKU": SKU,
                        "buyer": buyer,
                        "name": name,
                        "market": market,
                        "size": size,
                        "finish": finish,
                        "rectification": rectification,
                        "supplier": supplier,
                        "image": image_path
                    }

                    st.session_state.page = "details"

                    st.rerun()