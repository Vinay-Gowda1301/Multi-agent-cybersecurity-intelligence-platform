from src.hybrid_retrieval import HybridRetriever
from src.retrieval import retrieve as semantic_retrieve
_retriever = None
def search_policy(query: str, top_k: int = 6) -> list[dict]:
    global _retriever
    try:
        if _retriever is None: _retriever = HybridRetriever()
        return _retriever.retrieve(query, top_k=top_k)
    except Exception:
        # Graceful fallback keeps the Capstone-1 semantic retriever usable.
        return semantic_retrieve(query, top_k=top_k)
