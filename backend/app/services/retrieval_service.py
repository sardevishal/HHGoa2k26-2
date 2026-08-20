"""
VaaniRAG — RAG Query Orchestrator
The main pipeline:
QueryService → RetrievalService → RerankingService → GuardrailService → GenerationService
"""
import time
import uuid
import cachetools
import threading
from typing import Optional
from app.core.config import get_settings
from app.core.logging import get_logger
from app.rag.retrieval import HybridRetriever
from app.services.embedding_service import EmbeddingService
from app.services.reranker_service import RerankerService
from app.services.generation_service import GenerationService
from app.services.guardrail_service import GuardrailService
from app.schemas.response import RAGResponse, SourceDocument, LatencyBreakdown
from app.evaluation.latency import LatencyTracker
from app.evaluation.metrics import metrics_store, QueryMetric

logger = get_logger("query_service")
settings = get_settings()

# Query cache (LRU, max 256 entries, 10 min TTL)
_cache_lock = threading.Lock()
_query_cache: cachetools.TTLCache = cachetools.TTLCache(maxsize=256, ttl=600)


def _confidence_label(confidence: float) -> str:
    if confidence >= 0.7:
        return "High"
    elif confidence >= 0.4:
        return "Medium"
    return "Low"


def _trust_indicator(grounded: bool, confidence: float, guardrail: bool) -> str:
    if guardrail:
        return "✕ Not enough evidence"
    if grounded and confidence >= 0.7:
        return "✓ Grounded in retrieved context"
    if grounded and confidence >= 0.4:
        return "⚠ Limited context"
    return "✕ Not enough evidence"


class RAGOrchestrator:
    """
    Main RAG pipeline orchestrator.
    Each stage is clearly separated, timed, and error-handled.
    """

    def __init__(self):
        self.embedding_svc = EmbeddingService()
        self.retriever = HybridRetriever(self.embedding_svc)
        self.reranker = RerankerService()
        self.guardrail = GuardrailService()
        self.generation = GenerationService()

    async def query(
        self,
        raw_query: str,
        top_k: Optional[int] = None,
        stt_latency_ms: float = 0.0,
    ) -> RAGResponse:
        """
        Full RAG pipeline for a user query.
        Returns a fully structured RAGResponse.
        """
        request_id = str(uuid.uuid4())[:8]
        tracker = LatencyTracker(request_id=request_id)
        k = top_k or settings.top_k

        logger.info("query_started", request_id=request_id, query_preview=raw_query[:60])

        # ── 1. Guardrail: Input check ─────────────────────────
        tracker.start("guardrail_input")
        guard_input = self.guardrail.check_input(raw_query)
        tracker.end("guardrail_input")

        if not guard_input.passed:
            logger.info(
                "guardrail_input_rejected",
                request_id=request_id,
                reason=guard_input.reason,
            )
            return self._guardrail_response(
                request_id, raw_query, guard_input.refusal_message,
                guard_input.reason, tracker, stt_latency_ms
            )

        # ── 2. Query normalization ────────────────────────────
        tracker.start("query_processing")
        normalized_query = self.guardrail.normalize_query(raw_query)
        tracker.end("query_processing")

        # ── 3. Cache check ────────────────────────────────────
        cache_key = normalized_query.lower().strip()
        with _cache_lock:
            cached = _query_cache.get(cache_key)
        if cached:
            logger.info("cache_hit", request_id=request_id)
            # Update request_id for the cached response
            cached_copy = cached.model_copy(update={"request_id": request_id})
            return cached_copy

        # ── 4. Hybrid Retrieval (embed + vector + BM25) ───────
        tracker.start("retrieval")
        try:
            results, retrieval_timing = self.retriever.retrieve(normalized_query, top_k=k)
        except Exception as e:
            logger.error("retrieval_failed", request_id=request_id, error=str(e))
            return self._error_response(
                request_id, raw_query, "The knowledge search is temporarily unavailable. Please try again.",
                tracker, stt_latency_ms
            )
        tracker.end("retrieval")

        # Record sub-timings
        for stage, ms in retrieval_timing.items():
            tracker.record(stage, ms)

        # ── 5. Reranking ──────────────────────────────────────
        tracker.start("reranking")
        try:
            reranked = self.reranker.rerank(normalized_query, results)
        except Exception as e:
            logger.warning("reranking_failed", error=str(e))
            reranked = results  # Fallback to unreranked
        tracker.end("reranking")

        # ── 6. Guardrail: Retrieval quality check ─────────────
        tracker.start("guardrail_retrieval")
        guard_retrieval = self.guardrail.check_retrieval(reranked, normalized_query)
        tracker.end("guardrail_retrieval")

        if not guard_retrieval.passed:
            logger.info(
                "guardrail_retrieval_rejected",
                request_id=request_id,
                reason=guard_retrieval.reason,
            )
            return self._guardrail_response(
                request_id, raw_query, guard_retrieval.refusal_message,
                guard_retrieval.reason, tracker, stt_latency_ms
            )

        # ── 7. LLM Generation ─────────────────────────────────
        tracker.start("generation")
        top_docs = reranked[:k]
        try:
            gen_result = await self.generation.generate(normalized_query, top_docs)
        except Exception as e:
            logger.error("generation_failed", request_id=request_id, error=str(e))
            return self._error_response(
                request_id, raw_query, "I couldn't generate the answer right now. Please try again.",
                tracker, stt_latency_ms
            )
        tracker.end("generation")

        # ── 8. Assemble Response ──────────────────────────────
        avg_sim = sum(
            d.get("rerank_score", d.get("score", 0)) for d in top_docs
        ) / max(len(top_docs), 1)

        sources = [
            SourceDocument(
                doc_id=doc.get("doc_id", f"doc_{i}"),
                chunk_id=doc.get("chunk_id", f"chunk_{i}"),
                text=doc["text"],
                score=round(doc.get("rerank_score", doc.get("score", 0.0)), 4),
                metadata=doc.get("metadata", {}),
            )
            for i, doc in enumerate(top_docs)
        ]

        latency = LatencyBreakdown(
            stt_ms=round(stt_latency_ms, 2),
            query_processing_ms=tracker.stages.get("query_processing", 0),
            embedding_ms=tracker.stages.get("embedding_ms", 0),
            vector_retrieval_ms=tracker.stages.get("vector_retrieval_ms", 0),
            bm25_retrieval_ms=tracker.stages.get("bm25_retrieval_ms", 0),
            hybrid_fusion_ms=tracker.stages.get("hybrid_fusion_ms", 0),
            reranking_ms=tracker.stages.get("reranking", 0),
            guardrail_ms=tracker.stages.get("guardrail_input", 0) + tracker.stages.get("guardrail_retrieval", 0),
            generation_ms=tracker.stages.get("generation", 0),
            total_ms=tracker.total_ms,
        )

        response = RAGResponse(
            request_id=request_id,
            query=raw_query,
            answer=gen_result.answer,
            grounded=gen_result.grounded,
            confidence=round(gen_result.confidence, 3),
            confidence_label=_confidence_label(gen_result.confidence),
            sources=sources,
            retrieved_count=len(top_docs),
            guardrail_triggered=False,
            latency=latency,
            trust_indicator=_trust_indicator(gen_result.grounded, gen_result.confidence, False),
            is_dev_mode=gen_result.is_mock,
        )

        # Cache it
        with _cache_lock:
            _query_cache[cache_key] = response

        # Record metrics
        metrics_store.record(QueryMetric(
            request_id=request_id,
            query=normalized_query[:100],
            total_ms=latency.total_ms,
            embedding_ms=latency.embedding_ms,
            retrieval_ms=latency.vector_retrieval_ms,
            reranking_ms=latency.reranking_ms,
            generation_ms=latency.generation_ms,
            guardrail_ms=latency.guardrail_ms,
            retrieved_docs=len(top_docs),
            avg_similarity=round(avg_sim, 4),
            guardrail_triggered=False,
            grounded=gen_result.grounded,
        ))

        tracker.log_summary()
        logger.info(
            "query_complete",
            request_id=request_id,
            total_ms=latency.total_ms,
            sources=len(sources),
        )

        return response

    def _guardrail_response(
        self,
        request_id: str,
        query: str,
        message: str,
        reason: str,
        tracker: LatencyTracker,
        stt_latency_ms: float = 0.0,
    ) -> RAGResponse:
        metrics_store.record(QueryMetric(
            request_id=request_id,
            query=query[:100],
            total_ms=tracker.total_ms,
            embedding_ms=0,
            retrieval_ms=0,
            reranking_ms=0,
            generation_ms=0,
            guardrail_ms=tracker.stages.get("guardrail_input", 0),
            retrieved_docs=0,
            avg_similarity=0.0,
            guardrail_triggered=True,
            grounded=False,
        ))
        return RAGResponse(
            request_id=request_id,
            query=query,
            answer=message,
            grounded=False,
            confidence=0.0,
            confidence_label="Low",
            sources=[],
            retrieved_count=0,
            guardrail_triggered=True,
            guardrail_reason=reason,
            latency=LatencyBreakdown(
                stt_ms=stt_latency_ms,
                guardrail_ms=tracker.stages.get("guardrail_input", 0),
                total_ms=tracker.total_ms,
            ),
            trust_indicator="✕ Not enough evidence",
        )

    def _error_response(
        self,
        request_id: str,
        query: str,
        message: str,
        tracker: LatencyTracker,
        stt_latency_ms: float = 0.0,
    ) -> RAGResponse:
        return RAGResponse(
            request_id=request_id,
            query=query,
            answer=message,
            grounded=False,
            confidence=0.0,
            confidence_label="Low",
            sources=[],
            retrieved_count=0,
            guardrail_triggered=False,
            latency=LatencyBreakdown(
                stt_ms=stt_latency_ms,
                total_ms=tracker.total_ms,
            ),
            trust_indicator="✕ Not enough evidence",
        )


# Global singleton
_orchestrator: Optional[RAGOrchestrator] = None


def get_orchestrator() -> RAGOrchestrator:
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = RAGOrchestrator()
    return _orchestrator
