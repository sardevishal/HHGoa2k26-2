"""
VaaniRAG — FAISS Vector Store
Persistent vector index with metadata storage.
Supports cosine similarity via normalized vectors + IndexFlatIP.
"""
import os
import json
import pickle
import numpy as np
import faiss
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("vector_store")
settings = get_settings()


class FAISSVectorStore:
    """
    Persistent FAISS vector store with metadata sidecar.
    Stores: index.faiss (vectors) + metadata.json (chunk metadata) + texts.pkl (raw texts)
    """

    def __init__(self, index_path: Optional[str] = None, dimension: int = 384):
        self.index_path = Path(index_path or settings.vector_db_path)
        self.index_path.mkdir(parents=True, exist_ok=True)
        self.dimension = dimension

        self._index: Optional[faiss.Index] = None
        self._metadata: List[Dict[str, Any]] = []
        self._texts: List[str] = []

        self._faiss_file = self.index_path / "index.faiss"
        self._meta_file = self.index_path / "metadata.json"
        self._texts_file = self.index_path / "texts.pkl"

    @property
    def is_loaded(self) -> bool:
        return self._index is not None and len(self._metadata) > 0

    @property
    def total_documents(self) -> int:
        return len(self._metadata)

    def load_if_exists(self) -> bool:
        """Load persisted index from disk if available. Returns True if loaded."""
        if (
            self._faiss_file.exists()
            and self._meta_file.exists()
            and self._texts_file.exists()
        ):
            try:
                self._index = faiss.read_index(str(self._faiss_file))
                with open(self._meta_file, "r", encoding="utf-8") as f:
                    self._metadata = json.load(f)
                with open(self._texts_file, "rb") as f:
                    self._texts = pickle.load(f)
                logger.info(
                    "index_loaded",
                    documents=len(self._metadata),
                    path=str(self.index_path),
                )
                return True
            except Exception as e:
                logger.error("index_load_failed", error=str(e))
                return False
        return False

    def build(self, embeddings: np.ndarray, metadata: List[Dict], texts: List[str]):
        """Build FAISS index from scratch. Normalizes vectors for cosine similarity."""
        assert len(embeddings) == len(metadata) == len(texts), \
            "embeddings, metadata, texts must have same length"

        # Normalize for cosine similarity via inner product
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1, norms)
        normalized = (embeddings / norms).astype(np.float32)

        self._index = faiss.IndexFlatIP(self.dimension)
        self._index.add(normalized)
        self._metadata = metadata
        self._texts = texts

        logger.info("index_built", vectors=len(embeddings), dimension=self.dimension)

    def save(self):
        """Persist the FAISS index and metadata to disk."""
        if self._index is None:
            raise ValueError("No index to save. Call build() first.")

        faiss.write_index(self._index, str(self._faiss_file))
        with open(self._meta_file, "w", encoding="utf-8") as f:
            json.dump(self._metadata, f, ensure_ascii=False)
        with open(self._texts_file, "wb") as f:
            pickle.dump(self._texts, f)

        logger.info("index_saved", path=str(self.index_path), documents=len(self._metadata))

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Search for top-k nearest neighbors.
        Returns list of dicts with text, score, metadata.
        """
        if self._index is None:
            raise ValueError("Index not loaded. Call load_if_exists() or build() first.")

        # Normalize query vector
        query = query_embedding.astype(np.float32).reshape(1, -1)
        norm = np.linalg.norm(query)
        if norm > 0:
            query = query / norm

        scores, indices = self._index.search(query, min(top_k, self.total_documents))
        
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self._metadata):
                continue
            results.append({
                "text": self._texts[idx],
                "score": float(score),
                "metadata": self._metadata[idx],
                "chunk_id": self._metadata[idx].get("chunk_id", str(idx)),
                "doc_id": self._metadata[idx].get("doc_id", "unknown"),
                "source": self._metadata[idx].get("source", "unknown"),
            })

        return results

    def get_stats(self) -> Dict[str, Any]:
        return {
            "total_documents": self.total_documents,
            "dimension": self.dimension,
            "index_loaded": self.is_loaded,
            "index_path": str(self.index_path),
        }


# Global singleton
_vector_store: Optional[FAISSVectorStore] = None


def get_vector_store() -> FAISSVectorStore:
    global _vector_store
    if _vector_store is None:
        _vector_store = FAISSVectorStore()
        _vector_store.load_if_exists()
    return _vector_store
