"""
VaaniRAG — Metrics Store
Accumulates per-query performance metrics for the dashboard.
"""
import threading
import numpy as np
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
from app.core.logging import get_logger

logger = get_logger("metrics")


@dataclass
class QueryMetric:
    request_id: str
    query: str
    total_ms: float
    embedding_ms: float
    retrieval_ms: float
    reranking_ms: float
    generation_ms: float
    guardrail_ms: float
    retrieved_docs: int
    avg_similarity: float
    guardrail_triggered: bool
    grounded: bool
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())


class MetricsStore:
    """Thread-safe in-memory metrics store."""

    def __init__(self):
        self._lock = threading.Lock()
        self._metrics: List[QueryMetric] = []

    def record(self, metric: QueryMetric):
        with self._lock:
            self._metrics.append(metric)
            logger.info("metric_recorded", request_id=metric.request_id, total_ms=metric.total_ms)

    def get_all(self) -> List[QueryMetric]:
        with self._lock:
            return list(self._metrics)

    def get_summary(self) -> Dict[str, Any]:
        with self._lock:
            if not self._metrics:
                return {"total_queries": 0}

            totals = [m.total_ms for m in self._metrics]
            embeddings = [m.embedding_ms for m in self._metrics]
            retrievals = [m.retrieval_ms for m in self._metrics]
            generations = [m.generation_ms for m in self._metrics]
            similarities = [m.avg_similarity for m in self._metrics]
            guardrail_triggered = [m for m in self._metrics if m.guardrail_triggered]

            def percentile(arr, p):
                return round(float(np.percentile(arr, p)), 2) if arr else 0.0

            return {
                "total_queries": len(self._metrics),
                "total_ms": {
                    "p50": percentile(totals, 50),
                    "p70": percentile(totals, 70),
                    "p90": percentile(totals, 90),
                    "p100": percentile(totals, 100),
                    "mean": round(float(np.mean(totals)), 2),
                },
                "embedding_ms": {
                    "p50": percentile(embeddings, 50),
                    "p70": percentile(embeddings, 70),
                    "mean": round(float(np.mean(embeddings)), 2),
                },
                "retrieval_ms": {
                    "p50": percentile(retrievals, 50),
                    "p70": percentile(retrievals, 70),
                    "mean": round(float(np.mean(retrievals)), 2),
                },
                "generation_ms": {
                    "p50": percentile(generations, 50),
                    "p70": percentile(generations, 70),
                    "mean": round(float(np.mean(generations)), 2),
                },
                "avg_similarity": round(float(np.mean(similarities)), 4),
                "guardrail_rejection_rate": round(
                    len(guardrail_triggered) / len(self._metrics), 4
                ),
                "avg_retrieved_docs": round(
                    float(np.mean([m.retrieved_docs for m in self._metrics])), 2
                ),
            }


# Global singleton
metrics_store = MetricsStore()
