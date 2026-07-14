"""
FAISS Index Manager for Tile Similarity Search
Provides fast approximate nearest neighbor search for tile embeddings.
"""

import faiss
import numpy as np
import pickle
import os
import sqlite3
from typing import List, Dict, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Paths
INDEX_PATH = "data/faiss.index"
MAPPING_PATH = "data/tile_ids.pkl"
DB_PATH = "data/tiles.db"


class TileFAISSIndex:
    """
    FAISS-based similarity search for tile embeddings.
    
    Uses IndexFlatIP (Inner Product) which is equivalent to cosine similarity
    when vectors are L2-normalized.
    
    For larger datasets (>10k tiles), consider:
    - IndexIVFFlat: Faster but approximate
    - IndexHNSWFlat: Best speed/accuracy tradeoff
    """
    
    def __init__(self, dimension: int = 768):
        """
        Initialize FAISS index.
        
        Args:
            dimension: Embedding dimension (768 for DINOv2-base)
        """
        self.dimension = dimension
        # IndexFlatIP: Exact search using inner product (cosine similarity)
        self.index = faiss.IndexFlatIP(dimension)
        self.tile_ids = []  # Maps FAISS index position → SQLite rowid
        logger.info(f"Initialized FAISS index with dimension {dimension}")
        
    def add_tiles(self, embeddings: np.ndarray, tile_ids: List[int]):
        """
        Add multiple tile embeddings to the index.
        
        Args:
            embeddings: Array of shape (n, dimension)
            tile_ids: List of SQLite rowids corresponding to each embedding
        """
        if len(embeddings) == 0:
            logger.warning("No embeddings to add")
            return
            
        # Ensure embeddings are 2D
        if embeddings.ndim == 1:
            embeddings = embeddings.reshape(1, -1)
        
        # L2 normalize for cosine similarity
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        norms[norms == 0] = 1  # Avoid division by zero
        embeddings_normalized = embeddings / norms
        
        # Add to FAISS index (requires float32)
        self.index.add(embeddings_normalized.astype('float32'))
        self.tile_ids.extend(tile_ids)
        
        logger.info(f"Added {len(tile_ids)} tiles to index. Total: {self.index.ntotal}")
        
    def add_single_tile(self, embedding: np.ndarray, tile_id: int):
        """
        Add a single tile embedding to the index.
        
        Args:
            embedding: 1D array of shape (dimension,)
            tile_id: SQLite rowid
        """
        self.add_tiles(embedding.reshape(1, -1), [tile_id])
        
    def search(self, query_embedding: np.ndarray, k: int = 10, 
               threshold: float = 0.0) -> List[Dict]:
        """
        Search for k most similar tiles.
        
        Args:
            query_embedding: Query vector of shape (dimension,)
            k: Number of results to return
            threshold: Minimum similarity score (0.0 to 1.0)
            
        Returns:
            List of dicts with keys: tile_id, score
            Sorted by score (descending)
        """
        if self.index.ntotal == 0:
            logger.warning("Index is empty, no results to return")
            return []
        
        # Ensure query is 2D and normalized
        query = query_embedding.reshape(1, -1)
        query = query / np.linalg.norm(query)
        
        # Limit k to available tiles
        k = min(k, self.index.ntotal)
        
        # Search
        distances, indices = self.index.search(query.astype('float32'), k)
        
        # Format results
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx != -1:  # Valid result
                score = float(dist)
                if score >= threshold:
                    results.append({
                        'tile_id': self.tile_ids[idx],
                        'score': score
                    })
        
        logger.info(f"Found {len(results)} tiles with score >= {threshold}")
        return results
    
    def remove_tile(self, tile_id: int):
        """
        Remove a tile from the index.
        Note: FAISS doesn't support efficient removal, so we rebuild the index.
        
        Args:
            tile_id: SQLite rowid to remove
        """
        if tile_id not in self.tile_ids:
            logger.warning(f"Tile {tile_id} not found in index")
            return
        
        logger.info(f"Rebuilding index without tile {tile_id}")
        self.rebuild_from_db(exclude_ids=[tile_id])
    
    def save(self):
        """Save index and mapping to disk."""
        os.makedirs(os.path.dirname(INDEX_PATH), exist_ok=True)
        
        faiss.write_index(self.index, INDEX_PATH)
        with open(MAPPING_PATH, 'wb') as f:
            pickle.dump(self.tile_ids, f)
        
        logger.info(f"Saved index with {self.index.ntotal} tiles to {INDEX_PATH}")
    
    @classmethod
    def load(cls, dimension: int = 768) -> 'TileFAISSIndex':
        """
        Load index from disk, or create new if not exists.
        
        Args:
            dimension: Embedding dimension
            
        Returns:
            Loaded or new TileFAISSIndex instance
        """
        if not os.path.exists(INDEX_PATH) or not os.path.exists(MAPPING_PATH):
            logger.info("Index files not found, creating new index")
            return cls(dimension)
        
        try:
            obj = cls(dimension)
            obj.index = faiss.read_index(INDEX_PATH)
            
            with open(MAPPING_PATH, 'rb') as f:
                obj.tile_ids = pickle.load(f)
            
            logger.info(f"Loaded index with {obj.index.ntotal} tiles from {INDEX_PATH}")
            return obj
            
        except Exception as e:
            logger.error(f"Error loading index: {e}. Creating new index.")
            return cls(dimension)
    
    def rebuild_from_db(self, exclude_ids: List[int] = None):
        """
        Rebuild FAISS index from SQLite database.
        Useful for maintenance or after deletions.
        
        Args:
            exclude_ids: List of tile IDs to exclude from rebuild
        """
        if exclude_ids is None:
            exclude_ids = []
        
        logger.info("Rebuilding FAISS index from database...")
        
        # Reset index
        self.index = faiss.IndexFlatIP(self.dimension)
        self.tile_ids = []
        
        # Load all tiles from DB
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT rowid, embedding 
            FROM tiles 
            WHERE embedding IS NOT NULL
        """)
        rows = cursor.fetchall()
        conn.close()
        
        if not rows:
            logger.warning("No tiles with embeddings found in database")
            return
        
        # Extract embeddings and IDs
        embeddings = []
        tile_ids = []
        
        for rowid, emb_blob in rows:
            if rowid in exclude_ids:
                continue
            
            try:
                emb = pickle.loads(emb_blob)
                embeddings.append(emb)
                tile_ids.append(rowid)
            except Exception as e:
                logger.warning(f"Failed to load embedding for tile {rowid}: {e}")
        
        if embeddings:
            self.add_tiles(np.array(embeddings), tile_ids)
            self.save()
            logger.info(f"Rebuilt index with {len(tile_ids)} tiles")
        else:
            logger.warning("No valid embeddings found during rebuild")
    
    def get_stats(self) -> Dict:
        """Get index statistics."""
        return {
            'total_tiles': self.index.ntotal,
            'dimension': self.dimension,
            'index_type': 'IndexFlatIP (Exact)',
            'memory_mb': self.index.ntotal * self.dimension * 4 / (1024 * 1024)  # float32
        }


def build_index_from_scratch() -> TileFAISSIndex:
    """
    Build FAISS index from scratch using all tiles in database.
    
    Returns:
        New TileFAISSIndex with all tiles loaded
    """
    logger.info("Building FAISS index from scratch...")
    index = TileFAISSIndex()
    index.rebuild_from_db()
    return index


if __name__ == "__main__":
    # Test/rebuild index
    print("Rebuilding FAISS index from database...")
    index = build_index_from_scratch()
    print(f"\nIndex Statistics:")
    stats = index.get_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")
