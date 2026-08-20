"""
VaaniRAG — Latency Instrumentation
Tracks per-stage timing for every pipeline request.
"""
import time
import functools
from typing import Callable, Dict, Optional
from dataclasses import dataclass, field
from app.core.logging import get_logger

logger = get_logger("latency")


@dataclass
class LatencyTracker:
    """Tracks timing for each pipeline stage within a single request."""
    request_id: str
    stages: Dict[str, float] = field(default_factory=dict)
    _start_times: Dict[str, float] = field(default_factory=dict)

    def start(self, stage: str):
        self._start_times[stage] = time.perf_counter()

    def end(self, stage: str) -> float:
        if stage not in self._start_times:
            return 0.0
        elapsed_ms = (time.perf_counter() - self._start_times[stage]) * 1000
        self.stages[stage] = round(elapsed_ms, 2)
        return elapsed_ms

    def record(self, stage: str, elapsed_ms: float):
        self.stages[stage] = round(elapsed_ms, 2)

    @property
    def total_ms(self) -> float:
        return round(sum(self.stages.values()), 2)

    def log_summary(self):
        logger.info(
            "latency_summary",
            request_id=self.request_id,
            stages=self.stages,
            total_ms=self.total_ms,
        )

    def to_dict(self) -> dict:
        return {
            "stages": self.stages,
            "total_ms": self.total_ms
        }
