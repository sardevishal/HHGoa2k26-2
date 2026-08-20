// VaaniRAG — API Service Layer
import axios, { AxiosError } from 'axios';
import type { RAGResponse, STTResponse, HealthResponse, MetricsSummary, QueryHistoryItem } from '../types';

const API_BASE = '/api';

const api = axios.create({
  baseURL: API_BASE,
  timeout: 60000, // 60s for LLM calls
});

// Request interceptor for logging
api.interceptors.request.use((config) => {
  config.metadata = { startTime: Date.now() };
  return config;
});

// Response interceptor for error normalization
api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    const detail = (error.response?.data as { detail?: string })?.detail;
    const message =
      detail ||
      error.message ||
      'An unexpected error occurred. Please try again.';
    throw new Error(message);
  }
);

// ── Health ────────────────────────────────────────────────────

export async function fetchHealth(): Promise<HealthResponse> {
  const { data } = await api.get<HealthResponse>('/health');
  return data;
}

// ── STT (Voice Transcription) ─────────────────────────────────

export async function transcribeAudio(
  audioBlob: Blob,
  language: string = 'en-IN'
): Promise<STTResponse> {
  const formData = new FormData();
  formData.append('file', audioBlob, 'audio.webm');
  formData.append('language', language);

  const { data } = await api.post<STTResponse>('/voice/transcribe', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 30000,
  });
  return data;
}

// ── RAG Query ─────────────────────────────────────────────────

export async function queryText(
  query: string,
  topK?: number
): Promise<RAGResponse> {
  const { data } = await api.post<RAGResponse>('/query', {
    query,
    top_k: topK,
  });
  return data;
}

export async function queryVoice(
  audioBlob: Blob,
  language: string = 'en-IN',
  topK?: number
): Promise<RAGResponse> {
  const formData = new FormData();
  formData.append('file', audioBlob, 'audio.webm');
  formData.append('language', language);
  if (topK) formData.append('top_k', String(topK));

  const { data } = await api.post<RAGResponse>('/query/voice', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 60000,
  });
  return data;
}

// ── Metrics ───────────────────────────────────────────────────

export async function fetchMetrics(): Promise<MetricsSummary> {
  const { data } = await api.get<MetricsSummary>('/metrics');
  return data;
}

export async function fetchMetricsHistory(
  limit: number = 100
): Promise<{ total: number; history: QueryHistoryItem[] }> {
  const { data } = await api.get(`/metrics/history?limit=${limit}`);
  return data;
}

// Extend axios config type for metadata
declare module 'axios' {
  interface InternalAxiosRequestConfig {
    metadata?: { startTime: number };
  }
}
