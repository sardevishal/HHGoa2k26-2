"""
VaaniRAG — Pydantic Schemas for Request/Response
"""
from pydantic import BaseModel, Field
from typing import Optional, List


# ── Request Schemas ───────────────────────────────────────────

class TextQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500, description="User query text")
    top_k: Optional[int] = Field(default=None, ge=1, le=20, description="Number of docs to retrieve")
    chunking_strategy: Optional[str] = Field(default=None, description="Override chunking strategy")


# ── Response Schemas ──────────────────────────────────────────

class SourceDocument(BaseModel):
    doc_id: str
    chunk_id: str
    text: str
    score: float
    metadata: dict


class LatencyBreakdown(BaseModel):
    stt_ms: float = 0.0
    query_processing_ms: float = 0.0
    embedding_ms: float = 0.0
    vector_retrieval_ms: float = 0.0
    bm25_retrieval_ms: float = 0.0
    hybrid_fusion_ms: float = 0.0
    reranking_ms: float = 0.0
    guardrail_ms: float = 0.0
    generation_ms: float = 0.0
    total_ms: float = 0.0


class RAGResponse(BaseModel):
    request_id: str
    query: str
    answer: str
    grounded: bool
    confidence: float = Field(ge=0.0, le=1.0)
    confidence_label: str  # "High" / "Medium" / "Low"
    sources: List[SourceDocument]
    retrieved_count: int
    guardrail_triggered: bool
    guardrail_reason: Optional[str] = None
    latency: LatencyBreakdown
    trust_indicator: str  # "✓ Grounded" / "⚠ Limited" / "✕ No Evidence"
    is_dev_mode: bool = False  # flag when using mock services


class STTResponse(BaseModel):
    transcript: str
    language: Optional[str] = None
    confidence: Optional[float] = None
    latency_ms: float = 0.0
    is_mock: bool = False


class HealthResponse(BaseModel):
    status: str
    version: str
    index_loaded: bool
    total_documents: int
    embedding_model: str
    chunking_strategy: str
    environment: str
