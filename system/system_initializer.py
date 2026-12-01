from vector_store import get_collection_count
from bm25_store import (
    initialize_bm25_from_milvus,
    is_bm25_ready,
)

_initialized = False


def initialize_system():
    """
    系統啟動時只執行一次。
    """

    global _initialized

    if _initialized:
        return

    print("=" * 60)
    print("Initializing MedRAG System...")
    print("=" * 60)

    # ---------- Milvus ----------
    count = get_collection_count()

    print(f"[Milvus] Collection contains {count} chunks.")

    # ---------- BM25 ----------
    if count > 0:

        if not is_bm25_ready():

            print("[BM25] Building index from Milvus...")

            initialize_bm25_from_milvus()

            print("[BM25] Ready.")

        else:

            print("[BM25] Already initialized.")

    else:

        print("[BM25] Skip (Milvus empty).")

    print("=" * 60)
    print("System Ready")
    print("=" * 60)

    _initialized = True