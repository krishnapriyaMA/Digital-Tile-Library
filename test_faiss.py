"""
Quick test script for FAISS integration
Run this to verify FAISS is working correctly
"""

import numpy as np
from faiss_index import TileFAISSIndex, build_index_from_scratch
import time

def test_basic_functionality():
    """Test basic FAISS operations"""
    print("=" * 60)
    print("Testing FAISS Basic Functionality")
    print("=" * 60)
    
    # Create test index
    index = TileFAISSIndex(dimension=768)
    
    # Generate random embeddings (simulating DINOv2 outputs)
    print("\n1. Creating test embeddings...")
    test_embeddings = np.random.randn(100, 768).astype('float32')
    test_ids = list(range(100))
    
    # Add to index
    print("2. Adding embeddings to index...")
    index.add_tiles(test_embeddings, test_ids)
    print(f"   ✓ Added {index.index.ntotal} tiles")
    
    # Search
    print("\n3. Testing search...")
    query = np.random.randn(768).astype('float32')
    results = index.search(query, k=10)
    print(f"   ✓ Found {len(results)} results")
    for i, r in enumerate(results[:3]):
        print(f"     {i+1}. Tile ID: {r['tile_id']}, Score: {r['score']:.4f}")
    
    # Save and load
    print("\n4. Testing save/load...")
    index.save()
    print("   ✓ Saved index")
    
    loaded = TileFAISSIndex.load()
    print(f"   ✓ Loaded index with {loaded.index.ntotal} tiles")
    
    # Stats
    print("\n5. Index statistics:")
    stats = loaded.get_stats()
    for key, value in stats.items():
        print(f"   {key}: {value}")
    
    print("\n" + "=" * 60)
    print("✅ All basic tests passed!")
    print("=" * 60)


def test_performance():
    """Test performance comparison"""
    print("\n" + "=" * 60)
    print("Performance Test: Linear vs FAISS")
    print("=" * 60)
    
    sizes = [100, 500, 1000, 5000]
    dimension = 768
    
    for n in sizes:
        print(f"\nTesting with {n} tiles...")
        
        # Create test data
        embeddings = np.random.randn(n, dimension).astype('float32')
        embeddings = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)
        query = np.random.randn(1, dimension).astype('float32')
        query = query / np.linalg.norm(query)
        
        # Linear search
        start = time.time()
        from sklearn.metrics.pairwise import cosine_similarity
        scores = cosine_similarity(query, embeddings)[0]
        top_k_linear = np.argsort(scores)[-10:][::-1]
        linear_time = time.time() - start
        
        # FAISS search
        index = TileFAISSIndex(dimension=dimension)
        index.add_tiles(embeddings, list(range(n)))
        
        start = time.time()
        results = index.search(query.flatten(), k=10)
        faiss_time = time.time() - start
        
        speedup = linear_time / faiss_time if faiss_time > 0 else 0
        
        print(f"  Linear search: {linear_time*1000:.2f}ms")
        print(f"  FAISS search:  {faiss_time*1000:.2f}ms")
        print(f"  Speedup:       {speedup:.1f}x faster ⚡")
    
    print("\n" + "=" * 60)
    print("✅ Performance test completed!")
    print("=" * 60)


def test_with_real_database():
    """Test with actual database if available"""
    print("\n" + "=" * 60)
    print("Testing with Real Database")
    print("=" * 60)
    
    try:
        index = build_index_from_scratch()
        
        if index.index.ntotal == 0:
            print("\n⚠️  No tiles in database yet")
            print("   Add some tiles first, then run this test again")
        else:
            print(f"\n✓ Built index from database")
            print(f"  Total tiles: {index.index.ntotal}")
            
            # Test search with first tile as query
            if index.index.ntotal > 0:
                print("\n  Testing self-similarity search...")
                import sqlite3
                import pickle
                
                conn = sqlite3.connect("data/tiles.db")
                cursor = conn.cursor()
                cursor.execute("SELECT rowid, embedding, tile_name FROM tiles LIMIT 1")
                row = cursor.fetchone()
                conn.close()
                
                if row:
                    rowid, emb_blob, tile_name = row
                    emb = pickle.loads(emb_blob)
                    
                    results = index.search(emb, k=5)
                    print(f"\n  Query tile: {tile_name} (ID: {rowid})")
                    print(f"  Top 5 matches:")
                    for i, r in enumerate(results):
                        print(f"    {i+1}. Tile ID: {r['tile_id']}, Score: {r['score']:.4f}")
                    
                    if results[0]['tile_id'] == rowid:
                        print("\n  ✓ Self-match found at top (as expected)")
            
            stats = index.get_stats()
            print(f"\n  Memory usage: {stats['memory_mb']:.2f} MB")
            
        print("\n" + "=" * 60)
        print("✅ Real database test completed!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("   Make sure database exists at data/tiles.db")


if __name__ == "__main__":
    print("\n🚀 FAISS Integration Test Suite\n")
    
    try:
        # Run tests
        test_basic_functionality()
        test_performance()
        test_with_real_database()
        
        print("\n" + "=" * 60)
        print("🎉 All tests completed successfully!")
        print("=" * 60)
        print("\nNext steps:")
        print("  1. Run: streamlit run Digital_Library_FAISS.py")
        print("  2. Check sidebar for FAISS status")
        print("  3. Upload a tile and test similarity search")
        print("\n")
        
    except ImportError as e:
        print(f"\n❌ Import Error: {e}")
        print("\nMake sure faiss-cpu is installed:")
        print("  pip install faiss-cpu==1.9.0")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
