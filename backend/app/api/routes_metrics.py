"""VaaniRAG — Metrics Route"""
from fastapi import APIRouter
from app.evaluation.metrics import metrics_store

router = APIRouter()


@router.get("")
async def get_metrics():
    """
    Returns real performance metrics accumulated from actual queries.
    Includes P50, P70, P90, P100 latency percentiles and guardrail stats.
    """
    return metrics_store.get_summary()


@router.get("/history")
async def get_metrics_history(limit: int = 100):
    """Return recent query history for the performance dashboard."""
    all_metrics = metrics_store.get_all()
    recent = all_metrics[-limit:]
    return {
        "total": len(all_metrics),
        "history": [
            {
                "request_id": m.request_id,
                "query": m.query,
                "total_ms": m.total_ms,
                "embedding_ms": m.embedding_ms,
                "retrieval_ms": m.retrieval_ms,
                "generation_ms": m.generation_ms,
                "guardrail_triggered": m.guardrail_triggered,
                "grounded": m.grounded,
                "retrieved_docs": m.retrieved_docs,
                "avg_similarity": m.avg_similarity,
                "timestamp": m.timestamp,
            }
            for m in recent
        ],
    }
