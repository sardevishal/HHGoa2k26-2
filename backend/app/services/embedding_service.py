"""
VaaniRAG — Embedding Service
Uses sentence-transformers for fast local embeddings.
Model is loaded once at startup and reused for all requests.
"""
import time
import numpy as np
from typing import List, Optional, Union
from functools import lru_cache
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("embedding")
settings = get_settings()


class EmbeddingService:
    """
    Singleton embedding service using sentence-transformers.
    Model: all-MiniLM-L6-v2 (384-dim, fast, accurate for semantic search).
    """
    _instance = None
    _model = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def _load_model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            logger.info("loading_embedding_model", model=settings.embedding_model)
            t = time.perf_counter()
            self._model = SentenceTransformer(settings.embedding_model)
            elapsed = (time.perf_counter() - t) * 1000
            logger.info("embedding_model_loaded", elapsed_ms=round(elapsed, 1))

    @property
    def model(self):
        self._load_model()
        return self._model

    @property
    def dimension(self) -> int:
        try:
            return self.model.get_embedding_dimension()
        except AttributeError:
            return self.model.get_sentence_embedding_dimension()

    def embed(self, text: str) -> np.ndarray:
        """Embed a single text string. Returns 1D numpy array."""
        t = time.perf_counter()
        embedding = self.model.encode(
            text,
            convert_to_numpy=True,
            normalize_embeddings=False,
        )
        elapsed_ms = (time.perf_counter() - t) * 1000
        logger.debug("embedded_single", chars=len(text), elapsed_ms=round(elapsed_ms, 2))
        return embedding.astype(np.float32)

    def embed_batch(
        self,
        texts: List[str],
        batch_size: int = 64,
        show_progress: bool = True,
    ) -> np.ndarray:
        """
        Embed a list of texts in batches.
        Returns 2D numpy array of shape (N, dimension).
        """
        t = time.perf_counter()
        embeddings = self.model.encode(
            texts,
            batch_size=batch_size,
            convert_to_numpy=True,
            normalize_embeddings=False,
            show_progress_bar=show_progress,
        )
        elapsed = time.perf_counter() - t
        logger.info(
            "embedded_batch",
            count=len(texts),
            elapsed_s=round(elapsed, 2),
            throughput=round(len(texts) / elapsed, 1),
        )
        return embeddings.astype(np.float32)
