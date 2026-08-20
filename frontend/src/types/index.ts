// VaaniRAG — Type definitions matching backend schemas

export interface LatencyBreakdown {
  stt_ms: number;
  query_processing_ms: number;
  embedding_ms: number;
  vector_retrieval_ms: number;
  bm25_retrieval_ms: number;
  hybrid_fusion_ms: number;
  reranking_ms: number;
  guardrail_ms: number;
  generation_ms: number;
  total_ms: number;
}

export interface SourceDocument {
  doc_id: string;
  chunk_id: string;
  text: string;
  score: number;
  metadata: Record<string, unknown>;
}

export interface RAGResponse {
  request_id: string;
  query: string;
  answer: string;
  grounded: boolean;
  confidence: number;
  confidence_label: 'High' | 'Medium' | 'Low';
  sources: SourceDocument[];
  retrieved_count: number;
  guardrail_triggered: boolean;
  guardrail_reason?: string;
  latency: LatencyBreakdown;
  trust_indicator: string;
  is_dev_mode: boolean;
}

export interface STTResponse {
  transcript: string;
  language?: string;
  confidence?: number;
  latency_ms: number;
  is_mock: boolean;
}

export interface HealthResponse {
  status: string;
  version: string;
  index_loaded: boolean;
  total_documents: number;
  embedding_model: string;
  chunking_strategy: string;
  environment: string;
}

export interface MetricsSummary {
  total_queries: number;
  total_ms?: {
    p50: number;
    p70: number;
    p90: number;
    p100: number;
    mean: number;
  };
  embedding_ms?: { p50: number; p70: number; mean: number };
  retrieval_ms?: { p50: number; p70: number; mean: number };
  generation_ms?: { p50: number; p70: number; mean: number };
  avg_similarity?: number;
  guardrail_rejection_rate?: number;
  avg_retrieved_docs?: number;
}

export interface QueryHistoryItem {
  request_id: string;
  query: string;
  total_ms: number;
  embedding_ms: number;
  retrieval_ms: number;
  generation_ms: number;
  guardrail_triggered: boolean;
  grounded: boolean;
  retrieved_docs: number;
  avg_similarity: number;
  timestamp: string;
}

export type AppState =
  | { status: 'idle' }
  | { status: 'recording' }
  | { status: 'transcribing' }
  | { status: 'transcript_ready'; transcript: string }
  | { status: 'searching' }
  | { status: 'thinking' }
  | { status: 'done'; response: RAGResponse }
  | { status: 'error'; message: string };
