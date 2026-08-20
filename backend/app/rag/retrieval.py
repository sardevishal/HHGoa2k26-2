"""
VaaniRAG — Hybrid Retrieval Pipeline
Combines FAISS semantic search + BM25 keyword search via Reciprocal Rank Fusion (RRF).
"""
import time
import math
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from rank_bm25 import BM25Okapi
from app.core.config import get_settings
from app.core.logging import get_logger
from app.rag.vector_store import get_vector_store
from app.services.embedding_service import EmbeddingService

logger = get_logger("retrieval")
settings = get_settings()


def _rrf_fusion(
    vector_results: List[Dict],
    bm25_results: List[Dict],
    alpha: float = 0.7,
    k: int = 60,
) -> List[Dict]:
    """
    Reciprocal Rank Fusion.
    alpha controls blend: 0 = pure BM25, 1 = pure vector.
    k = RRF constant (default 60 per original paper).
    """
    scores: Dict[str, float] = {}
    doc_map: Dict[str, Dict] = {}

    # Vector results contribution
    for rank, doc in enumerate(vector_results):
        cid = doc["chunk_id"]
        scores[cid] = scores.get(cid, 0) + alpha * (1 / (k + rank + 1))
        doc_map[cid] = doc

    # BM25 results contribution
    for rank, doc in enumerate(bm25_results):
        cid = doc["chunk_id"]
        scores[cid] = scores.get(cid, 0) + (1 - alpha) * (1 / (k + rank + 1))
        doc_map[cid] = doc

    # Sort by fused score
    sorted_ids = sorted(scores.keys(), key=lambda cid: scores[cid], reverse=True)
    results = []
    for cid in sorted_ids:
        doc = dict(doc_map[cid])
        doc["rrf_score"] = round(scores[cid], 6)
        results.append(doc)

    return results


class HybridRetriever:
    """
    Retrieval pipeline:
    1. Embed query
    2. FAISS vector search (semantic)
    3. BM25 keyword search
    4. RRF fusion
    5. Threshold filtering
    """

    def __init__(self, embedding_service: Optional[EmbeddingService] = None):
        self.embedding_svc = embedding_service or EmbeddingService()
        self._bm25: Optional[BM25Okapi] = None
        self._bm25_docs: List[Dict] = []
        self._bm25_built = False

    def _ensure_bm25(self):
        """Build BM25 index from vector store texts (lazy, done once)."""
        if self._bm25_built:
            return
        store = get_vector_store()
        if not store.is_loaded:
            logger.warning("bm25_skipped_no_index")
            return

        logger.info("bm25_building", documents=store.total_documents)
        t = time.perf_counter()
        texts = store._texts
        metadata = store._metadata
        tokenized = [text.lower().split() for text in texts]
        self._bm25 = BM25Okapi(tokenized)
        self._bm25_docs = [
            {
                "text": texts[i],
                "chunk_id": metadata[i].get("chunk_id", str(i)),
                "doc_id": metadata[i].get("doc_id", "unknown"),
                "source": metadata[i].get("source", "unknown"),
                "metadata": metadata[i],
            }
            for i in range(len(texts))
        ]
        self._bm25_built = True
        logger.info("bm25_built", elapsed_ms=round((time.perf_counter() - t) * 1000, 1))

    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        alpha: Optional[float] = None,
    ) -> Tuple[List[Dict], Dict[str, float]]:
        """
        Retrieve top-k relevant chunks for a query.
        Returns (results, timing_dict).
        """
        k = top_k or settings.top_k
        a = alpha if alpha is not None else settings.hybrid_alpha
        timing = {}

        store = get_vector_store()
        if not store.is_loaded:
            logger.error("retrieval_failed_no_index")
            return [], timing

        # 1. Embed query
        t = time.perf_counter()
        query_embedding = self.embedding_svc.embed(query)
        timing["embedding_ms"] = round((time.perf_counter() - t) * 1000, 2)

        # 2. Vector search
        t = time.perf_counter()
        vector_results = store.search(query_embedding, top_k=k * 2)  # over-fetch for fusion
        timing["vector_retrieval_ms"] = round((time.perf_counter() - t) * 1000, 2)

        # 3. BM25 search (if alpha < 1.0)
        bm25_results = []
        if a < 1.0:
            t = time.perf_counter()
            self._ensure_bm25()
            if self._bm25:
                query_tokens = query.lower().split()
                bm25_scores = self._bm25.get_scores(query_tokens)
                top_bm25_indices = np.argsort(bm25_scores)[::-1][: k * 2]
                bm25_results = [
                    {**self._bm25_docs[i], "score": float(bm25_scores[i])}
                    for i in top_bm25_indices
                    if bm25_scores[i] > 0
                ]
            timing["bm25_retrieval_ms"] = round((time.perf_counter() - t) * 1000, 2)

        # 4. Hybrid fusion
        t = time.perf_counter()
        if bm25_results and a < 1.0:
            fused = _rrf_fusion(vector_results, bm25_results, alpha=a)
        else:
            fused = vector_results
        timing["hybrid_fusion_ms"] = round((time.perf_counter() - t) * 1000, 2)

        # 5. Return top-k
        final = fused[:k]
        logger.info(
            "retrieval_complete",
            query_len=len(query),
            vector_hits=len(vector_results),
            bm25_hits=len(bm25_results),
            final_hits=len(final),
            **timing,
        )
        return final, timing
