"""
VaaniRAG — Dataset Ingestion Pipeline
Loads AI4Bharat/MSMARCO-XI, chunks, embeds, and builds FAISS index.
Run this script once: python -m app.rag.ingestion
Index is persistent — never re-embedded on application startup.
"""
import os
import sys
import time
import numpy as np
from pathlib import Path
from typing import List, Dict, Any
from tqdm import tqdm

# Allow running as a script
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.core.config import get_settings
from app.core.logging import get_logger, configure_logging
from app.rag.chunking import DocumentChunker, Chunk
from app.rag.vector_store import FAISSVectorStore
from app.services.embedding_service import EmbeddingService

configure_logging()
logger = get_logger("ingestion")
settings = get_settings()


def load_dataset_records(max_records: int = None) -> List[Dict[str, Any]]:
    """
    Load and normalize records from AI4Bharat/MSMARCO-XI dataset.
    Returns list of dicts with id, text, source, metadata.
    """
    logger.info("loading_dataset", dataset=settings.dataset_name)

    try:
        from datasets import load_dataset
        dataset = load_dataset(
            settings.dataset_name,
            split=settings.dataset_split,
        )
    except Exception as e:
        logger.error("dataset_load_failed", error=str(e))
        raise

    logger.info("dataset_loaded", total_rows=len(dataset))

    # Inspect fields
    sample = dataset[0]
    logger.info("dataset_fields", fields=list(sample.keys()))

    records = []
    limit = max_records or settings.dataset_max_records

    for i, row in enumerate(dataset):
        if i >= limit:
            break

        # AI4Bharat MSMARCO-XI schema:
        # Fields may include: query, query_id, passage, passage_id, answers, lang, etc.
        # We build a record for each passage with original query as metadata.

        passage_text = (
            row.get("passage")
            or row.get("text")
            or row.get("document")
            or row.get("context")
            or ""
        )
        if not passage_text or not passage_text.strip():
            continue

        query_text = row.get("query") or row.get("question") or ""
        answers = row.get("answers") or row.get("answer") or []
        if isinstance(answers, str):
            answers = [answers]

        passage_id = str(row.get("passage_id") or row.get("id") or i)
        query_id = str(row.get("query_id") or f"q_{i}")

        records.append({
            "id": f"doc_{passage_id}",
            "text": passage_text.strip(),
            "source": settings.dataset_name,
            "metadata": {
                "passage_id": passage_id,
                "query_id": query_id,
                "original_query": query_text,
                "answers": answers[:3] if answers else [],
                "lang": row.get("lang") or row.get("language") or "en",
                "dataset": settings.dataset_name,
                "record_index": i,
            },
        })

    logger.info("records_normalized", count=len(records))
    return records


def run_ingestion(force: bool = False):
    """
    Full ingestion pipeline:
    1. Check if index already exists (skip if not forced)
    2. Load dataset
    3. Chunk documents
    4. Generate embeddings
    5. Build + save FAISS index
    """
    index_path = Path(settings.vector_db_path)
    faiss_file = index_path / "index.faiss"

    if faiss_file.exists() and not force:
        logger.info("index_exists_skipping", path=str(faiss_file))
        print(f"\n✅ Index already exists at {faiss_file}. Use --force to re-index.\n")
        return

    print("\n🚀 VaaniRAG Ingestion Pipeline Starting...\n")
    t_start = time.perf_counter()

    # 1. Load dataset
    print("📚 Loading dataset...")
    records = load_dataset_records(max_records=settings.dataset_max_records)
    print(f"   ✓ Loaded {len(records):,} passages")

    # 2. Chunk
    print(f"\n✂️  Chunking with strategy: {settings.chunking_strategy}...")
    chunker = DocumentChunker(
        strategy=settings.chunking_strategy,
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )
    chunks: List[Chunk] = chunker.chunk_batch(records)
    print(f"   ✓ Created {len(chunks):,} chunks from {len(records):,} passages")

    # 3. Embeddings
    print(f"\n🔢 Generating embeddings ({settings.embedding_model})...")
    embedding_svc = EmbeddingService()
    texts = [c.text for c in chunks]

    t_embed_start = time.perf_counter()
    embeddings = embedding_svc.embed_batch(texts, batch_size=settings.embedding_batch_size)
    embed_time = time.perf_counter() - t_embed_start

    print(f"   ✓ Embedded {len(embeddings):,} chunks in {embed_time:.1f}s")
    print(f"   ✓ Embedding dimension: {embeddings.shape[1]}")

    # 4. Build + Save FAISS index
    print("\n💾 Building FAISS index...")
    metadata = [c.to_dict() for c in chunks]
    store = FAISSVectorStore(dimension=embeddings.shape[1])
    store.build(embeddings, metadata, texts)
    store.save()

    total_time = time.perf_counter() - t_start
    print(f"\n✅ Ingestion complete!")
    print(f"   Passages:  {len(records):,}")
    print(f"   Chunks:    {len(chunks):,}")
    print(f"   Vectors:   {embeddings.shape[0]:,}")
    print(f"   Dimension: {embeddings.shape[1]}")
    print(f"   Time:      {total_time:.1f}s")
    print(f"   Index:     {faiss_file}\n")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="VaaniRAG Ingestion Pipeline")
    parser.add_argument("--force", action="store_true", help="Force re-indexing even if index exists")
    parser.add_argument("--max-records", type=int, default=None, help="Max records to ingest")
    args = parser.parse_args()

    if args.max_records:
        settings.dataset_max_records = args.max_records

    run_ingestion(force=args.force)
