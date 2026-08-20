"""
VaaniRAG — Benchmark Script
Runs the complete RAG pipeline over test queries and reports real P50/P70/P100.
Usage: python scripts/benchmark.py [--queries 100]

NOTE: All latency values are REAL measurements. Nothing is hardcoded.
"""
import sys
import asyncio
import time
import json
import argparse
import numpy as np
from pathlib import Path
from datetime import datetime

# Ensure backend is in path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.logging import configure_logging
from app.core.config import get_settings

configure_logging()
settings = get_settings()

# Test queries covering different types of questions from MS MARCO domain
SAMPLE_QUERIES = [
    "What is machine learning?",
    "How does the immune system work?",
    "What causes earthquakes?",
    "Who invented the telephone?",
    "What is photosynthesis?",
    "How do vaccines work?",
    "What is the speed of light?",
    "How does DNA replication work?",
    "What is inflation in economics?",
    "What causes climate change?",
    "What is the capital of Australia?",
    "How does the internet work?",
    "What is quantum computing?",
    "What is the greenhouse effect?",
    "How does the heart pump blood?",
    "What is artificial intelligence?",
    "How is electricity generated?",
    "What causes the tides?",
    "What is the Big Bang theory?",
    "How do computers store data?",
    "What is democracy?",
    "How does gravity work?",
    "What is the ozone layer?",
    "How are hurricanes formed?",
    "What is the human genome?",
    "What is blockchain technology?",
    "How does WiFi work?",
    "What causes cancer?",
    "What is natural language processing?",
    "How do solar panels work?",
    "What is the stock market?",
    "How does nuclear fission work?",
    "What is evolution?",
    "How do antibiotics work?",
    "What is the water cycle?",
    "How does GPS work?",
    "What is cognitive science?",
    "How are clouds formed?",
    "What is the periodic table?",
    "How does a combustion engine work?",
    "What is supply and demand?",
    "How do neurons communicate?",
    "What is plate tectonics?",
    "How are rainbows formed?",
    "What is dark matter?",
    "How does the liver function?",
    "What is a black hole?",
    "How do plants grow?",
    "What is the electoral college?",
    "How does osmosis work?",
]


async def run_benchmark(num_queries: int = 50, output_file: str = "benchmark_results.json"):
    from app.services.retrieval_service import get_orchestrator
    from app.rag.vector_store import get_vector_store

    print("\n" + "=" * 60)
    print("  VaaniRAG — RAG PERFORMANCE BENCHMARK")
    print("=" * 60)
    print(f"  Queries:   {num_queries}")
    print(f"  Timestamp: {datetime.utcnow().isoformat()}")
    print("=" * 60)

    # Check index
    store = get_vector_store()
    if not store.is_loaded:
        print("\n❌ Vector index not found. Run ingestion first:")
        print("   cd backend && python -m app.rag.ingestion\n")
        return

    print(f"\n✅ Index loaded: {store.total_documents:,} documents")
    print(f"   Embedding model: {settings.embedding_model}")
    print(f"   Chunking strategy: {settings.chunking_strategy}\n")

    orchestrator = get_orchestrator()
    queries = SAMPLE_QUERIES[:num_queries]
    if len(queries) < num_queries:
        # Repeat queries if we need more
        while len(queries) < num_queries:
            queries.extend(SAMPLE_QUERIES[:num_queries - len(queries)])

    results = []
    print(f"🔄 Running {num_queries} queries...\n")

    for i, query in enumerate(queries, 1):
        try:
            response = await orchestrator.query(query)
            lat = response.latency
            results.append({
                "query_index": i,
                "query": query[:60],
                "total_ms": lat.total_ms,
                "embedding_ms": lat.embedding_ms,
                "retrieval_ms": lat.vector_retrieval_ms,
                "reranking_ms": lat.reranking_ms,
                "generation_ms": lat.generation_ms,
                "guardrail_triggered": response.guardrail_triggered,
                "grounded": response.grounded,
                "retrieved_docs": response.retrieved_count,
                "confidence": response.confidence,
            })
            if i % 10 == 0:
                print(f"   [{i}/{num_queries}] last total: {lat.total_ms:.1f}ms")
        except Exception as e:
            print(f"   [ERROR] Query {i}: {str(e)[:80]}")
            results.append({
                "query_index": i,
                "query": query[:60],
                "total_ms": 0,
                "error": str(e)[:100],
            })

    # Calculate percentiles (only valid results)
    valid = [r for r in results if r.get("total_ms", 0) > 0]
    if not valid:
        print("\n❌ No valid results to report.\n")
        return

    def pct(arr, p):
        return round(float(np.percentile(arr, p)), 2)

    totals = [r["total_ms"] for r in valid]
    embeddings = [r.get("embedding_ms", 0) for r in valid]
    retrievals = [r.get("retrieval_ms", 0) for r in valid]
    generations = [r.get("generation_ms", 0) for r in valid]
    rerankings = [r.get("reranking_ms", 0) for r in valid]

    guardrail_count = sum(1 for r in valid if r.get("guardrail_triggered"))
    grounded_count = sum(1 for r in valid if r.get("grounded"))

    summary = {
        "timestamp": datetime.utcnow().isoformat(),
        "total_queries": num_queries,
        "valid_queries": len(valid),
        "settings": {
            "embedding_model": settings.embedding_model,
            "chunking_strategy": settings.chunking_strategy,
            "chunk_size": settings.chunk_size,
            "chunk_overlap": settings.chunk_overlap,
            "top_k": settings.top_k,
        },
        "total_latency": {
            "p50": pct(totals, 50),
            "p70": pct(totals, 70),
            "p90": pct(totals, 90),
            "p100": pct(totals, 100),
            "mean": round(float(np.mean(totals)), 2),
            "min": round(float(np.min(totals)), 2),
            "max": round(float(np.max(totals)), 2),
        },
        "embedding_latency": {
            "p50": pct(embeddings, 50),
            "p70": pct(embeddings, 70),
            "mean": round(float(np.mean(embeddings)), 2),
        },
        "retrieval_latency": {
            "p50": pct(retrievals, 50),
            "p70": pct(retrievals, 70),
            "mean": round(float(np.mean(retrievals)), 2),
        },
        "reranking_latency": {
            "p50": pct(rerankings, 50),
            "p70": pct(rerankings, 70),
            "mean": round(float(np.mean(rerankings)), 2),
        },
        "generation_latency": {
            "p50": pct(generations, 50),
            "p70": pct(generations, 70),
            "mean": round(float(np.mean(generations)), 2),
        },
        "quality": {
            "grounded_rate": round(grounded_count / len(valid), 4),
            "guardrail_rejection_rate": round(guardrail_count / len(valid), 4),
            "avg_confidence": round(
                float(np.mean([r.get("confidence", 0) for r in valid])), 4
            ),
        },
        "raw_results": results,
    }

    # Save results
    output_path = Path(output_file)
    with open(output_path, "w") as f:
        json.dump(summary, f, indent=2)

    print("\n" + "=" * 60)
    print("  BENCHMARK RESULTS (ALL VALUES ARE REAL MEASUREMENTS)")
    print("=" * 60)
    print(f"\n  Queries tested:     {len(valid)}/{num_queries}")
    print(f"\n  ── Total Latency ──────────────────────────────────")
    print(f"  P50:    {summary['total_latency']['p50']:>8.1f} ms")
    print(f"  P70:    {summary['total_latency']['p70']:>8.1f} ms")
    print(f"  P90:    {summary['total_latency']['p90']:>8.1f} ms")
    print(f"  P100:   {summary['total_latency']['p100']:>8.1f} ms")
    print(f"  Mean:   {summary['total_latency']['mean']:>8.1f} ms")
    print(f"\n  ── Stage Breakdown (P50) ──────────────────────────")
    print(f"  Embedding:  {summary['embedding_latency']['p50']:>8.1f} ms")
    print(f"  Retrieval:  {summary['retrieval_latency']['p50']:>8.1f} ms")
    print(f"  Reranking:  {summary['reranking_latency']['p50']:>8.1f} ms")
    print(f"  Generation: {summary['generation_latency']['p50']:>8.1f} ms")
    print(f"\n  ── Quality ────────────────────────────────────────")
    print(f"  Grounded rate:      {summary['quality']['grounded_rate']:.1%}")
    print(f"  Guardrail rejects:  {summary['quality']['guardrail_rejection_rate']:.1%}")
    print(f"  Avg confidence:     {summary['quality']['avg_confidence']:.3f}")
    print(f"\n  Results saved to: {output_path.absolute()}")
    print("=" * 60 + "\n")

    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="VaaniRAG Benchmark")
    parser.add_argument("--queries", type=int, default=50, help="Number of queries to benchmark")
    parser.add_argument("--output", type=str, default="benchmark_results.json", help="Output file")
    args = parser.parse_args()
    asyncio.run(run_benchmark(num_queries=args.queries, output_file=args.output))
