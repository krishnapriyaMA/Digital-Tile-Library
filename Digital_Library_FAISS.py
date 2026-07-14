from dotenv import load_dotenv
load_dotenv()

"""
FAISS-Enabled version of Digital Tile Library
This is an enhanced version with fast similarity search using FAISS.
"""

import os
import sqlite3
import pickle
import streamlit as st
from PIL import Image
from sklearn.metrics.pairwise import cosine_similarity

from tiles_db import initialize_database
from tile_embedder import get_embedding, EMBEDDING_META
from gemini_checker import check_tile_similarity
from faiss_index import TileFAISSIndex

# =====================================================
# SESSION STATE
# =====================================================
for key, default in [
    ("page", "library"),
    ("selected_tile", None),
    ("similarity_checked", False),
    ("new_embedding", None),
    ("menu", "Add New Tile"),
    ("uploaded_image", None),
]:
    if key not in st.session_state:
        st.session_state[key] = default

# =====================================================
# CONFIG
# =====================================================
UPLOAD_FOLDER        = "uploads"
APPROVED_FOLDER      = "tile_images"
DB_PATH              = "data/tiles.db"

os.makedirs(UPLOAD_FOLDER,   exist_ok=True)
os.makedirs(APPROVED_FOLDER, exist_ok=True)

initialize_database()

# =====================================================
# FAISS INDEX
# =====================================================
@st.cache_resource
def load_faiss_index():
    """
    Load or build FAISS index for fast similarity search.
    Cached so it only loads once per app session.
    """
    with st.spinner("Loading FAISS index..."):
        index = TileFAISSIndex.load()
        
        # If index is empty, rebuild from database
        if index.index.ntotal == 0:
            st.info("Building FAISS index from database... (first time only)")
            index.rebuild_from_db()
            if index.index.ntotal > 0:
                index.save()
        
        return index

try:
    faiss_index = load_faiss_index()
    FAISS_ENABLED = True
except Exception as e:
    st.error(f"FAISS initialization failed: {e}")
    FAISS_ENABLED = False
    faiss_index = None

# ── Remove DB rows where image file no longer exists on disk ──
def cleanup_missing_images():
    conn   = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT rowid, image_path FROM tiles")
    rows   = cursor.fetchall()
    removed = 0
    for rowid, image_path in rows:
        if image_path and not os.path.exists(os.path.normpath(image_path)):
            cursor.execute("DELETE FROM tiles WHERE rowid=?", (rowid,))
            removed += 1
    conn.commit()
    conn.close()
    if removed:
        st.toast(f"🧹 Removed {removed} tile(s) with missing images from DB.")
        # Rebuild FAISS index after cleanup
        if FAISS_ENABLED and faiss_index:
            faiss_index.rebuild_from_db()
            faiss_index.save()

cleanup_missing_images()

# =====================================================
# DATABASE HELPERS
# =====================================================
def get_all_tiles():
    conn   = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT SKU, buyer_name, tile_name, market, size,
               finish, rectification, supplier, image_path,
               embedding, embedding_version
        FROM tiles
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows


def insert_tile(tile_name, market, embedding, image_path):
    conn   = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute("ALTER TABLE tiles ADD COLUMN embedding_version TEXT")
    except sqlite3.OperationalError:
        pass
    cursor.execute("""
        INSERT INTO tiles
            (SKU, buyer_name, tile_name, market, size,
             rectification, finish, supplier, image_path,
             embedding, embedding_version)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        None, "TBD", tile_name, market,
        None, None, None, None,
        image_path,
        pickle.dumps(embedding),
        EMBEDDING_META["version"],
    ))
    rowid = cursor.lastrowid
    conn.commit()
    conn.close()
    
    # Add to FAISS index
    if FAISS_ENABLED and faiss_index:
        try:
            faiss_index.add_single_tile(embedding, rowid)
            faiss_index.save()
        except Exception as e:
            st.warning(f"Failed to add to FAISS index: {e}")

# =====================================================
# UI — TITLE
# =====================================================
st.title("🧱 DIGITAL TILE LIBRARY")

# Show FAISS status
if FAISS_ENABLED and faiss_index:
    stats = faiss_index.get_stats()
    st.sidebar.success(f"⚡ FAISS Enabled: {stats['total_tiles']} tiles indexed")
else:
    st.sidebar.warning("⚠️ FAISS Disabled (using linear search)")

# =====================================================
# DETAILS PAGE
# =====================================================
if st.session_state.page == "details":
    tile = st.session_state.selected_tile
    st.title("Tile Details")

    col1, col2 = st.columns([1, 2])
    with col1:
        st.image(os.path.normpath(tile["image"]), width=350)
    with col2:
        SKU           = st.text_input("SKU",       value=tile["SKU"]           or "")
        buyer         = st.text_input("Buyer",     value=tile["buyer"]         or "")
        name          = st.text_input("Tile Name", value=tile["name"]          or "")
        market        = st.selectbox("Market", ["UK","SA","EU","US"],
                            index=["UK","SA","EU","US"].index(tile["market"]))
        size          = st.text_input("Size",      value=tile["size"]          or "")
        rectification = st.selectbox("Rectification", ["Yes","No"],
                            index=["Yes","No"].index(tile["rectification"] or "No"))
        finish        = st.text_input("Finish",    value=tile["finish"]        or "")
        supplier      = st.text_input("Supplier",  value=tile["supplier"]      or "")

    colA, colB, colC = st.columns(3)

    with colA:
        if st.button("Save Changes"):
            conn   = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE tiles
                SET SKU=?, buyer_name=?, tile_name=?, market=?,
                    size=?, rectification=?, finish=?, supplier=?
                WHERE image_path=?
            """, (SKU, buyer, name, market, size,
                  rectification, finish, supplier, tile["image"]))
            conn.commit()
            conn.close()
            st.success("Updated")

    with colB:
        if st.button("Delete Tile"):
            conn   = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            # Get rowid before deletion
            cursor.execute("SELECT rowid FROM tiles WHERE image_path=?", (tile["image"],))
            result = cursor.fetchone()
            if result:
                rowid = result[0]
                # Delete from database
                cursor.execute("DELETE FROM tiles WHERE image_path=?", (tile["image"],))
                conn.commit()
                
                # Remove from FAISS index
                if FAISS_ENABLED and faiss_index:
                    try:
                        faiss_index.remove_tile(rowid)
                        faiss_index.save()
                    except Exception as e:
                        st.warning(f"Failed to update FAISS index: {e}")
            conn.close()
            
            # Also delete the image file from disk
            try:
                if os.path.exists(tile["image"]):
                    os.remove(tile["image"])
            except Exception:
                pass
            st.session_state.page = "library"
            st.rerun()

    with colC:
        if st.button("Back"):
            st.session_state.page = "library"
            st.session_state.menu = "Tile Library"
            st.rerun()

    st.stop()

# =====================================================
# SIDEBAR
# =====================================================
menu = st.sidebar.radio(
    "Navigation",
    ["Add New Tile", "Tile Library"],
    index=["Add New Tile", "Tile Library"].index(st.session_state.menu),
)

# =====================================================
# ADD NEW TILE
# =====================================================
if menu == "Add New Tile":
    tile_name     = st.text_input("Tile Name")
    market        = st.selectbox("Market", ["UK","SA","EU","US"])
    uploaded_file = st.file_uploader("Upload Tile Image", type=["jpg","jpeg","png"])

    if uploaded_file:
        image = Image.open(uploaded_file).convert("RGB")

        # ── Optional crop tool ───────────────────────────────────
        enable_crop = st.toggle("✂️ Crop image (remove white background)")
        if enable_crop:
            try:
                from streamlit_cropper import st_cropper
                st.write("Drag to select the tile area:")
                cropped = st_cropper(
                    image, realtime_update=True,
                    box_color="#FF4B4B", aspect_ratio=None
                )
                st.write("Preview:")
                st.image(cropped, width=300)
                image = cropped
            except ImportError:
                st.warning("Run `pip install streamlit-cropper` to enable cropping.")
                st.image(image, width=300)
        else:
            st.image(image, width=300)

        st.session_state.uploaded_image   = image
        st.session_state.uploaded_filename = uploaded_file.name

    # ── Check Similarity button ─────────────────────────────────
    if st.button("Check Similarity"):
        if not tile_name:
            st.warning("Please enter a tile name.")
        elif st.session_state.uploaded_image is None:
            st.warning("Please upload an image.")
        else:
            from tile_embedder import get_combined_similarity, get_embedding

            similar_tiles        = []
            same_market_conflict = False

            # Pre-compute embedding for uploaded image once
            query_emb = get_embedding(st.session_state.uploaded_image)

            if FAISS_ENABLED and faiss_index and faiss_index.index.ntotal > 0:
                # ========== FAISS MODE (FAST) ==========
                st.write("### 🔍 Checking against library with FAISS...")
                
                # FAISS search - returns top k candidates quickly
                with st.spinner("Searching for similar tiles..."):
                    faiss_results = faiss_index.search(
                        query_emb, 
                        k=min(50, faiss_index.index.ntotal),  # Get top 50 candidates
                        threshold=0.65  # Pre-filter very low similarity
                    )
                
                if not faiss_results:
                    st.success("✅ No similar tiles found.")
                else:
                    st.write(f"Found {len(faiss_results)} potential matches, verifying...")
                    
                    # Detailed comparison for top candidates only
                    progress_bar = st.progress(0)
                    for idx, result in enumerate(faiss_results):
                        tile_id = result['tile_id']
                        dino_score = result['score']
                        
                        # Load tile details from database
                        conn = sqlite3.connect(DB_PATH)
                        cursor = conn.cursor()
                        cursor.execute("""
                            SELECT tile_name, market, image_path, embedding
                            FROM tiles WHERE rowid=?
                        """, (tile_id,))
                        row = cursor.fetchone()
                        conn.close()
                        
                        if not row:
                            continue
                        
                        t_name, existing_market, image_path, stored_emb_blob = row
                        stored_emb = pickle.loads(stored_emb_blob)
                        
                        try:
                            stored_image = Image.open(
                                os.path.normpath(image_path)
                            ).convert("RGB")

                            # Full comparison (includes hist + SSIM)
                            result_full = get_combined_similarity(
                                st.session_state.uploaded_image,
                                stored_image,
                                emb_a=query_emb,
                                emb_b=stored_emb,
                            )

                            score       = result_full["final_score"]
                            same_series = result_full["same_series"]

                            print(
                                f"  {score:.4f}  |  {t_name}"
                                f"  hist={result_full['hist_score']:.3f}"
                                f"  ssim={result_full['ssim_score']:.3f}"
                                f"  dino={result_full['dino_score']:.3f}"
                                f"  match={same_series}"
                            )

                            reason = (
                                f"Color: {result_full['hist_score']:.2f}  "
                                f"Structure: {result_full['ssim_score']:.2f}  "
                                f"Visual: {result_full['dino_score']:.2f}"
                            )

                            if same_series:
                                similar_tiles.append(
                                    (t_name, existing_market, score, image_path, reason)
                                )
                                if existing_market == market:
                                    same_market_conflict = True

                        except Exception as e:
                            print(f"Error [{t_name}]: {e}")
                        
                        progress_bar.progress((idx + 1) / len(faiss_results))
                    
                    progress_bar.empty()
            
            else:
                # ========== FALLBACK: LINEAR SCAN (SLOW) ==========
                st.write("### 🔍 Checking against library (linear scan)...")
                st.info("💡 Tip: FAISS will speed this up significantly")
                
                rows = get_all_tiles()
                if not rows:
                    st.info("No tiles in library yet.")
                else:
                    for row in rows:
                        t_name          = row[2]
                        existing_market = row[3]
                        image_path      = row[8]
                        stored_emb      = pickle.loads(row[9])

                        with st.spinner(f"Comparing with **{t_name}**..."):
                            try:
                                stored_image = Image.open(
                                    os.path.normpath(image_path)
                                ).convert("RGB")

                                result = get_combined_similarity(
                                    st.session_state.uploaded_image,
                                    stored_image,
                                    emb_a=query_emb,
                                    emb_b=stored_emb,
                                )

                                score       = result["final_score"]
                                same_series = result["same_series"]

                                print(
                                    f"  {score:.4f}  |  {t_name}"
                                    f"  hist={result['hist_score']:.3f}"
                                    f"  ssim={result['ssim_score']:.3f}"
                                    f"  dino={result['dino_score']:.3f}"
                                    f"  match={same_series}"
                                )

                                reason = (
                                    f"Color: {result['hist_score']:.2f}  "
                                    f"Structure: {result['ssim_score']:.2f}  "
                                    f"Visual: {result['dino_score']:.2f}"
                                )

                                if same_series:
                                    similar_tiles.append(
                                        (t_name, existing_market, score, image_path, reason)
                                    )
                                    if existing_market == market:
                                        same_market_conflict = True

                            except Exception as e:
                                st.warning(f"Error checking {t_name}: {e}")
                                print(f"Error [{t_name}]: {e}")

            st.session_state.similarity_checked   = True
            st.session_state.similar_tiles        = similar_tiles
            st.session_state.same_market_conflict = same_market_conflict
            st.session_state.similarity_tilename  = tile_name
            st.session_state.similarity_market    = market
            st.session_state.query_embedding      = query_emb

    # ── Show results ─────────────────────────────────────────────
    if st.session_state.similarity_checked:
        similar_tiles        = st.session_state.get("similar_tiles", [])
        same_market_conflict = st.session_state.get("same_market_conflict", False)

        if similar_tiles:
            st.warning("⚠️ Similar tiles found:")
            for t_name, m, score, img, reason in sorted(
                similar_tiles, key=lambda x: x[2], reverse=True
            ):
                c1, c2 = st.columns([1, 2])
                with c1:
                    if img and os.path.exists(os.path.normpath(img)):
                        st.image(os.path.normpath(img), width=120)
                with c2:
                    st.write(f"**{t_name}**")
                    st.write("Market:", m)
                    st.write("Score:", round(score, 3))
                    st.caption(reason)
            if same_market_conflict:
                st.error("❌ Conflict: same tile already exists in this market.")
        else:
            st.success("✅ No similar tiles found.")

        # ── Approve & Insert ──────────────────────────────────────
        if st.button("Approve & Insert"):
            save_path   = os.path.join(
                APPROVED_FOLDER,
                st.session_state.get("uploaded_filename", "tile.jpg")
            )
            img_to_save = st.session_state.uploaded_image.copy()
            img_to_save.thumbnail((1024, 1024), Image.LANCZOS)
            img_to_save.save(save_path)
            emb = st.session_state.get("query_embedding")
            if emb is None:
                from tile_embedder import get_embedding
                emb = get_embedding(st.session_state.uploaded_image)
            insert_tile(
                st.session_state.get("similarity_tilename", ""),
                st.session_state.get("similarity_market", market),
                emb, save_path
            )
            st.success("✅ Tile added to library.")
            st.session_state.similarity_checked = False
            st.session_state.similar_tiles      = []
            st.session_state.uploaded_image     = None

# =====================================================
# TILE LIBRARY
# =====================================================
elif menu == "Tile Library" and st.session_state.page == "library":
    st.subheader("Tile Library")
    rows = get_all_tiles()

    if not rows:
        st.info("No tiles yet.")
    else:
        markets         = list(set(row[3] for row in rows))
        selected_market = st.selectbox("Filter by Market", ["All"] + markets)
        if selected_market != "All":
            rows = [r for r in rows if r[3] == selected_market]

        cols = st.columns(4)
        for i, row in enumerate(rows):
            with cols[i % 4]:
                img_path = os.path.normpath(row[8])
                st.image(img_path, width=160)
                st.write(row[2])
                st.caption(row[3])
                if st.button("View", key=f"view_{i}"):
                    st.session_state.selected_tile = {
                        "SKU":           row[0],
                        "buyer":         row[1],
                        "name":          row[2],
                        "market":        row[3],
                        "size":          row[4],
                        "finish":        row[5],
                        "rectification": row[6],
                        "supplier":      row[7],
                        "image":         row[8],
                    }
                    st.session_state.page = "details"
                    st.rerun()
