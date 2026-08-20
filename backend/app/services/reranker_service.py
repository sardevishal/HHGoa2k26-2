"""
VaaniRAG — Cross-Encoder Reranking Service
Uses cross-encoder/ms-marco-MiniLM-L-6-v2 for relevance reranking.
Falls back to vector score sorting if model unavailable.
"""
import time
import numpy as np
from typing import List, Dict, Any, Optional
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("reranker")
settings = get_settings()

RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"


class RerankerService:
    """
    Cross-encoder reranker for relevance scoring.
    Singleton — model loaded once.
    """
    _instance = None
    _model = None
    _available = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def _load_model(self):
        if self._available is not None:
            return
        try:
            from sentence_transformers import CrossEncoder
            logger.info("loading_reranker", model=RERANKER_MODEL)
            t = time.perf_counter()
            self._model = CrossEncoder(RERANKER_MODEL, max_length=512)
            elapsed = (time.perf_counter() - t) * 1000
            self._available = True
            logger.info("reranker_loaded", elapsed_ms=round(elapsed, 1))
        except Exception as e:
            logger.warning("reranker_unavailable", error=str(e))
            self._available = False

    def rerank(
        self,
        query: str,
        candidates: List[Dict[str, Any]],
        threshold: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        """
        Rerank candidates using cross-encoder scores.
        Filters out results below threshold.
        Returns sorted list with 'rerank_score' added.
        """
        if not candidates:
            return candidates

        self._load_model()
        min_sim = threshold if threshold is not None else settings.similarity_threshold

        t = time.perf_counter()

        if self._available and self._model:
            pairs = [(query, doc["text"]) for doc in candidates]
            try:
                scores = self._model.predict(pairs)
                # Normalize cross-encoder scores to [0, 1] via sigmoid
                scores = 1 / (1 + np.exp(-np.array(scores)))

                for i, doc in enumerate(candidates):
                    doc["rerank_score"] = float(scores[i])

                # Sort by rerank score
                ranked = sorted(candidates, key=lambda x: x["rerank_score"], reverse=True)

                # Filter by threshold
                filtered = [d for d in ranked if d["rerank_score"] >= min_sim]

                elapsed_ms = (time.perf_counter() - t) * 1000
                logger.info(
                    "reranking_complete",
                    candidates=len(candidates),
                    filtered=len(filtered),
                    elapsed_ms=round(elapsed_ms, 2),
                )
                return filtered

            except Exception as e:
                logger.warning("reranker_predict_failed", error=str(e))
                # Fall through to score-based fallback

        # Fallback: use original vector score
        for doc in candidates:
            doc["rerank_score"] = doc.get("score", doc.get("rrf_score", 0.0))

        ranked = sorted(candidates, key=lambda x: x["rerank_score"], reverse=True)
        filtered = [d for d in ranked if d.get("score", 0) >= min_sim]

        elapsed_ms = (time.perf_counter() - t) * 1000
        logger.info(
            "reranking_fallback",
            candidates=len(candidates),
            filtered=len(filtered),
            elapsed_ms=round(elapsed_ms, 2),
        )
        return filtered
