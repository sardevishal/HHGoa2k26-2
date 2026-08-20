# VaaniRAG 🎙️

> **Voice-Enabled Retrieval-Augmented Generation over AI4Bharat MS MARCO-XI**  
> HH Goa 2026 — Shortlisting Task 2

---

## What is VaaniRAG?

VaaniRAG is a production-quality, voice-enabled RAG assistant. Users speak a question naturally, and the system retrieves grounded answers from the AI4Bharat MS MARCO-XI knowledge base — with full source transparency, latency instrumentation, and multi-layer guardrails.

```
Voice → STT (Sarvam AI) → Embedding → Hybrid Retrieval (FAISS + BM25) 
     → Cross-Encoder Rerank → Guardrails → Gemini 3.6 Flash → Answer + Sources
```

---

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│                         USER                             │
│              Voice Input  /  Text Input                  │
└────────────────────────┬─────────────────────────────────┘
                         │
              ┌──────────▼──────────┐
              │   Sarvam AI STT     │  speech-to-text (Saarika v2)
              └──────────┬──────────┘
                         │
              ┌──────────▼──────────┐
              │   Query Service     │  normalize + validate
              └──────────┬──────────┘
                         │
              ┌──────────▼──────────┐
              │  Guardrail (Input)  │  off-topic / unsafe check
              └──────────┬──────────┘
                         │
              ┌──────────▼──────────┐
              │  Embedding Service  │  all-MiniLM-L6-v2 (384-dim)
              └──────────┬──────────┘
                         │
              ┌──────────▼──────────┐
              │  Hybrid Retrieval   │  FAISS + BM25 via RRF fusion
              └──────────┬──────────┘
                         │
              ┌──────────▼──────────┐
              │  Cross-Encoder      │  ms-marco-MiniLM-L-6-v2
              │  Reranker           │
              └──────────┬──────────┘
                         │
              ┌──────────▼──────────┐
              │ Guardrail (Retriev) │  low-relevance threshold
              └──────────┬──────────┘
                         │
              ┌──────────▼──────────┐
              │  Gemini 3.6 Flash   │  context-only generation
              └──────────┬──────────┘
                         │
              ┌──────────▼──────────┐
              │   Answer + Sources  │  confidence + trust indicator
              └─────────────────────┘
```

---

## Features

- 🎙 **Voice Input** — Sarvam AI Saarika v2 STT
- 🔍 **Hybrid Retrieval** — FAISS vector search + BM25, fused via Reciprocal Rank Fusion
- ✂️ **5 Chunking Strategies** — sentence, token, overlap, metadata, hybrid
- 🤖 **Gemini 3.6 Flash** — context-grounded generation, structured JSON output
- 🛡 **Multi-layer Guardrails** — off-topic, low-relevance, unsafe input, hallucination prevention
- ⚡ **Latency Instrumented** — per-stage timing, P50/P70/P100 metrics
- 📊 **Performance Dashboard** — real metrics, query history
- 🔄 **Query Caching** — LRU + TTL for repeated queries
- 📱 **Responsive** — works on desktop, tablet, mobile
- 🌐 **Text Fallback** — works without microphone for demo/testing

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 19 + TypeScript + Tailwind CSS v4 + Vite |
| Backend | Python + FastAPI |
| STT | Sarvam AI Saarika v2 |
| LLM | Google Gemini 3.6 Flash |
| Embeddings | sentence-transformers/all-MiniLM-L6-v2 (384-dim) |
| Vector DB | FAISS (persistent IndexFlatIP + cosine similarity) |
| Keyword Search | BM25 via rank_bm25 |
| Reranking | cross-encoder/ms-marco-MiniLM-L-6-v2 |
| Dataset | AI4Bharat/MSMARCO-XI |

---

## Chunking Strategies

| Strategy | Description |
|---|---|
| `sentence` | Split at sentence boundaries (NLTK punkt tokenizer) |
| `token` | Fixed token budget per chunk |
| `overlap` | Sliding window with configurable overlap |
| `metadata` | Full passage as chunk with rich metadata |
| `hybrid` | Sentence-aware splitting + overlap (recommended) |

Configure via `.env`:
```
CHUNKING_STRATEGY=hybrid
CHUNK_SIZE=256
CHUNK_OVERLAP=32
```

---

## Guardrails

1. **Input validation** — empty, too short, too long
2. **Off-topic detection** — pattern-based rejection of unrelated requests
3. **Unsafe content** — keyword patterns (hacking, weapons, etc.)
4. **Low-relevance** — threshold check on top reranked score
5. **Hallucination prevention** — strict prompt: "use only retrieved context"

---

## Latency Methodology

All latency values are **real measurements** from actual pipeline execution.

Stages measured independently:
- STT (Sarvam API) — *external, measured separately*
- Query normalization
- Embedding generation (all-MiniLM-L6-v2, cached after warmup)
- FAISS vector search
- BM25 search
- RRF fusion
- Cross-encoder reranking
- Guardrail checks
- Gemini generation

**Important**: STT latency (external API) is measured separately and clearly distinguished from RAG pipeline latency. The 200ms target refers to the RAG pipeline (embed + retrieve + rerank + generate), not STT.

---

## Installation

### Prerequisites
- Python 3.11+
- Node.js 18+
- Sarvam AI API key
- Google Gemini API key

### Backend Setup

```bash
cd backend
pip install -r requirements.txt

# Copy and fill environment variables
cp ../.env.example .env
# Edit .env with your API keys

# Run dataset ingestion (one-time, ~10-30 min for full dataset)
# Use --max-records for a smaller subset:
python -m app.rag.ingestion --max-records 10000

# Start backend
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
# Opens on http://localhost:5173
```

---

## Environment Variables

```env
SARVAM_API_KEY=your_key          # Sarvam AI STT
SARVAM_API_URL=https://api.sarvam.ai/speech-to-text

GEMINI_API_KEY=your_key          # Google Gemini LLM
GEMINI_MODEL=gemini-3.6-flash

EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
VECTOR_DB_PATH=./data/index

TOP_K=5
SIMILARITY_THRESHOLD=0.35
HYBRID_ALPHA=0.7                 # 0=BM25 only, 1=vector only

CHUNKING_STRATEGY=hybrid
CHUNK_SIZE=256
CHUNK_OVERLAP=32

DATASET_NAME=ai4bharat/MSMARCO-XI
DATASET_MAX_RECORDS=50000
```

---

## Dataset

**AI4Bharat / MS MARCO-XI** — [HuggingFace](https://huggingface.co/datasets/ai4bharat/MSMARCO-XI)

A multilingual extension of MS MARCO, containing passage retrieval pairs. Fields used:
- `passage` — document text (ingested as retrievable chunks)
- `query` — original question (stored as metadata)
- `passage_id` — document identifier
- `lang` — language tag
- `answers` — reference answers (stored as metadata)

---

## Benchmark

```bash
cd backend
python scripts/benchmark.py --queries 50
```

Sample output (real measurements will vary by hardware):
```
============================================================
  VaaniRAG — RAG PERFORMANCE BENCHMARK
============================================================
  Queries:   50
  
  ── Total Latency ──────────────────────────────────
  P50:       XX.X ms   ← real measurement
  P70:       XX.X ms
  P90:       XX.X ms
  P100:      XX.X ms
  Mean:      XX.X ms
  
  ── Stage Breakdown (P50) ──────────────────────────
  Embedding:   XX.X ms
  Retrieval:   XX.X ms
  Reranking:   XX.X ms
  Generation:  XX.X ms
```

All values above come from actual pipeline execution. No values are hardcoded.

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/voice/transcribe` | Transcribe audio blob → text |
| POST | `/api/query` | Text query → grounded answer |
| POST | `/api/query/voice` | Audio → STT → RAG answer |
| GET | `/api/health` | Health check + index status |
| GET | `/api/metrics` | P50/P70/P100 performance data |
| GET | `/api/metrics/history` | Recent query history |
| GET | `/docs` | Swagger API documentation |

---

## Project Structure

```
HHGoa2/
├── backend/
│   ├── app/
│   │   ├── main.py               ← FastAPI app + lifespan
│   │   ├── core/                 ← Config (pydantic-settings) + structured logging
│   │   ├── api/                  ← Route handlers (voice, query, health, metrics)
│   │   ├── services/             ← STT, embedding, reranker, generation, guardrails
│   │   ├── rag/                  ← Chunking, ingestion, vector store, hybrid retrieval
│   │   ├── evaluation/           ← Latency tracker, metrics store (P50/P70/P100)
│   │   └── schemas/              ← Pydantic models
│   ├── data/index/               ← Persistent FAISS index (index.faiss + metadata.json)
│   └── scripts/benchmark.py     ← Real latency benchmarking
├── frontend/
│   ├── src/
│   │   ├── components/           ← VoiceRecorder, AnswerCard, LoadingState, Waveform...
│   │   ├── pages/                ← Home, Performance dashboard
│   │   ├── hooks/                ← useVoiceRecorder, useRAGQuery
│   │   ├── services/api.ts       ← Typed API client
│   │   └── types/index.ts        ← TypeScript interfaces
│   └── vite.config.ts            ← Vite + TailwindCSS v4 + proxy config
├── .env.example
├── .gitignore
└── README.md
```

---

## Service Orchestration

```
RAGOrchestrator
├── VoiceService (SpeechService)     → Sarvam AI STT
├── EmbeddingService                 → all-MiniLM-L6-v2 (singleton)
├── HybridRetriever                  → FAISS + BM25 + RRF
├── RerankerService                  → cross-encoder/ms-marco-MiniLM-L-6-v2
├── GuardrailService                 → input + retrieval quality checks
└── GenerationService                → Gemini 3.6 Flash (context-only)
```

Each service:
- Has clear typed input/output
- Is independently error-handled
- Is timed with LatencyTracker
- Falls back gracefully when API is unavailable
- Is a singleton (loaded once at startup)

---

Built with ❤️ for HH Goa 2026
