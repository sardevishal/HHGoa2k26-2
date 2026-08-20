"""
VaaniRAG — Intelligent Chunking System
Supports 5 distinct strategies: sentence, token, overlap, metadata, hybrid.
Configurable via CHUNKING_STRATEGY, CHUNK_SIZE, CHUNK_OVERLAP env vars.
"""
import re
import uuid
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("chunking")
settings = get_settings()

# Try to import NLTK sentence tokenizer
try:
    import nltk
    nltk.download("punkt_tab", quiet=True)
    nltk.download("punkt", quiet=True)
    from nltk.tokenize import sent_tokenize
    NLTK_AVAILABLE = True
except Exception:
    NLTK_AVAILABLE = False


@dataclass
class Chunk:
    chunk_id: str
    text: str
    doc_id: str
    source: str
    strategy: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    token_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "text": self.text,
            "doc_id": self.doc_id,
            "source": self.source,
            "strategy": self.strategy,
            "metadata": self.metadata,
            "token_count": self.token_count,
        }


def _estimate_tokens(text: str) -> int:
    """Rough token estimation: ~4 chars per token for English text."""
    return max(1, len(text) // 4)


def _split_sentences(text: str) -> List[str]:
    """Split text into sentences using NLTK or simple regex fallback."""
    if NLTK_AVAILABLE:
        try:
            return sent_tokenize(text)
        except Exception:
            pass
    # Regex fallback
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    return [s.strip() for s in sentences if s.strip()]


# ── Strategy A: Sentence-aware chunking ──────────────────────

def chunk_sentence_aware(
    text: str,
    doc_id: str,
    source: str,
    metadata: Dict,
    chunk_size: int = 256,
) -> List[Chunk]:
    """
    Split content around sentence boundaries.
    Groups sentences until approaching chunk_size tokens.
    """
    sentences = _split_sentences(text)
    chunks = []
    current_sentences = []
    current_tokens = 0

    for sentence in sentences:
        sent_tokens = _estimate_tokens(sentence)
        if current_tokens + sent_tokens > chunk_size and current_sentences:
            chunk_text = " ".join(current_sentences)
            chunks.append(Chunk(
                chunk_id=f"{doc_id}_sa_{len(chunks)}",
                text=chunk_text,
                doc_id=doc_id,
                source=source,
                strategy="sentence",
                metadata={**metadata, "chunk_index": len(chunks)},
                token_count=current_tokens,
            ))
            current_sentences = []
            current_tokens = 0
        current_sentences.append(sentence)
        current_tokens += sent_tokens

    if current_sentences:
        chunk_text = " ".join(current_sentences)
        chunks.append(Chunk(
            chunk_id=f"{doc_id}_sa_{len(chunks)}",
            text=chunk_text,
            doc_id=doc_id,
            source=source,
            strategy="sentence",
            metadata={**metadata, "chunk_index": len(chunks)},
            token_count=current_tokens,
        ))

    return chunks if chunks else [Chunk(
        chunk_id=f"{doc_id}_sa_0",
        text=text[:chunk_size * 4],
        doc_id=doc_id,
        source=source,
        strategy="sentence",
        metadata=metadata,
        token_count=_estimate_tokens(text),
    )]


# ── Strategy B: Token-aware chunking ─────────────────────────

def chunk_token_aware(
    text: str,
    doc_id: str,
    source: str,
    metadata: Dict,
    chunk_size: int = 256,
) -> List[Chunk]:
    """
    Split content at ~chunk_size token boundaries.
    More predictable chunk sizes, always fits within token budget.
    """
    words = text.split()
    # ~4 chars per token, estimate words per chunk (avg 5 chars/word)
    words_per_chunk = max(10, chunk_size)
    chunks = []

    for i in range(0, len(words), words_per_chunk):
        chunk_words = words[i: i + words_per_chunk]
        chunk_text = " ".join(chunk_words)
        chunks.append(Chunk(
            chunk_id=f"{doc_id}_ta_{len(chunks)}",
            text=chunk_text,
            doc_id=doc_id,
            source=source,
            strategy="token",
            metadata={**metadata, "chunk_index": len(chunks)},
            token_count=_estimate_tokens(chunk_text),
        ))

    return chunks or [Chunk(
        chunk_id=f"{doc_id}_ta_0",
        text=text,
        doc_id=doc_id,
        source=source,
        strategy="token",
        metadata=metadata,
        token_count=_estimate_tokens(text),
    )]


# ── Strategy C: Overlapping chunks ───────────────────────────

def chunk_overlapping(
    text: str,
    doc_id: str,
    source: str,
    metadata: Dict,
    chunk_size: int = 256,
    overlap: int = 32,
) -> List[Chunk]:
    """
    Sliding window with controlled overlap.
    Prevents important information from being lost at chunk boundaries.
    """
    words = text.split()
    step = max(1, chunk_size - overlap)
    chunks = []
    i = 0

    while i < len(words):
        chunk_words = words[i: i + chunk_size]
        if not chunk_words:
            break
        chunk_text = " ".join(chunk_words)
        chunks.append(Chunk(
            chunk_id=f"{doc_id}_ov_{len(chunks)}",
            text=chunk_text,
            doc_id=doc_id,
            source=source,
            strategy="overlap",
            metadata={
                **metadata,
                "chunk_index": len(chunks),
                "word_start": i,
                "word_end": i + len(chunk_words),
                "overlap_size": overlap,
            },
            token_count=_estimate_tokens(chunk_text),
        ))
        i += step
        if i + chunk_size > len(words) and i < len(words):
            # last partial chunk
            chunk_words = words[i:]
            if chunk_words:
                chunk_text = " ".join(chunk_words)
                chunks.append(Chunk(
                    chunk_id=f"{doc_id}_ov_{len(chunks)}",
                    text=chunk_text,
                    doc_id=doc_id,
                    source=source,
                    strategy="overlap",
                    metadata={**metadata, "chunk_index": len(chunks)},
                    token_count=_estimate_tokens(chunk_text),
                ))
            break

    return chunks or [Chunk(
        chunk_id=f"{doc_id}_ov_0",
        text=text,
        doc_id=doc_id,
        source=source,
        strategy="overlap",
        metadata=metadata,
        token_count=_estimate_tokens(text),
    )]


# ── Strategy D: Metadata-aware chunks ────────────────────────

def chunk_metadata_aware(
    text: str,
    doc_id: str,
    source: str,
    metadata: Dict,
    chunk_size: int = 256,
) -> List[Chunk]:
    """
    Full document as one chunk, but with rich attached metadata.
    Best for short passages where the whole passage is meaningful.
    Truncates if text exceeds chunk_size * 6 chars.
    """
    max_chars = chunk_size * 6
    truncated = text[:max_chars] if len(text) > max_chars else text

    return [Chunk(
        chunk_id=f"{doc_id}_md_0",
        text=truncated,
        doc_id=doc_id,
        source=source,
        strategy="metadata",
        metadata={
            **metadata,
            "chunk_index": 0,
            "original_length": len(text),
            "truncated": len(text) > max_chars,
        },
        token_count=_estimate_tokens(truncated),
    )]


# ── Strategy E: Hybrid chunking ──────────────────────────────

def chunk_hybrid(
    text: str,
    doc_id: str,
    source: str,
    metadata: Dict,
    chunk_size: int = 256,
    overlap: int = 32,
) -> List[Chunk]:
    """
    Hybrid strategy: sentence-aware splitting + overlapping windows.
    First splits into sentences, then applies overlapping window over sentences.
    Provides the best balance of semantic coherence + boundary coverage.
    """
    sentences = _split_sentences(text)
    if not sentences:
        return chunk_overlapping(text, doc_id, source, metadata, chunk_size, overlap)

    chunks = []
    current_sents = []
    current_tokens = 0
    step_sents = []
    step_tokens = 0

    for i, sent in enumerate(sentences):
        sent_tokens = _estimate_tokens(sent)
        if current_tokens + sent_tokens > chunk_size and current_sents:
            chunk_text = " ".join(current_sents)
            chunks.append(Chunk(
                chunk_id=f"{doc_id}_hy_{len(chunks)}",
                text=chunk_text,
                doc_id=doc_id,
                source=source,
                strategy="hybrid",
                metadata={
                    **metadata,
                    "chunk_index": len(chunks),
                    "sentence_start": i - len(current_sents),
                    "sentence_end": i,
                },
                token_count=current_tokens,
            ))
            # Keep overlap: retain last `overlap` tokens worth of sentences
            overlap_sents = []
            overlap_tokens = 0
            for s in reversed(current_sents):
                s_tok = _estimate_tokens(s)
                if overlap_tokens + s_tok <= overlap:
                    overlap_sents.insert(0, s)
                    overlap_tokens += s_tok
                else:
                    break
            current_sents = overlap_sents + [sent]
            current_tokens = overlap_tokens + sent_tokens
        else:
            current_sents.append(sent)
            current_tokens += sent_tokens

    if current_sents:
        chunk_text = " ".join(current_sents)
        chunks.append(Chunk(
            chunk_id=f"{doc_id}_hy_{len(chunks)}",
            text=chunk_text,
            doc_id=doc_id,
            source=source,
            strategy="hybrid",
            metadata={**metadata, "chunk_index": len(chunks)},
            token_count=current_tokens,
        ))

    return chunks or [Chunk(
        chunk_id=f"{doc_id}_hy_0",
        text=text,
        doc_id=doc_id,
        source=source,
        strategy="hybrid",
        metadata=metadata,
        token_count=_estimate_tokens(text),
    )]


# ── Main Chunker ──────────────────────────────────────────────

class DocumentChunker:
    """
    Entry point for chunking. Selects strategy based on configuration.
    """

    STRATEGIES = {
        "sentence": chunk_sentence_aware,
        "token": chunk_token_aware,
        "overlap": chunk_overlapping,
        "metadata": chunk_metadata_aware,
        "hybrid": chunk_hybrid,
    }

    def __init__(
        self,
        strategy: Optional[str] = None,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
    ):
        self.strategy = strategy or settings.chunking_strategy
        self.chunk_size = chunk_size or settings.chunk_size
        self.chunk_overlap = chunk_overlap or settings.chunk_overlap

        if self.strategy not in self.STRATEGIES:
            raise ValueError(f"Unknown chunking strategy: {self.strategy}. "
                             f"Choose from: {list(self.STRATEGIES.keys())}")

        logger.info(
            "chunker_initialized",
            strategy=self.strategy,
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
        )

    def chunk_document(
        self,
        text: str,
        doc_id: str,
        source: str = "msmarco",
        metadata: Optional[Dict] = None,
    ) -> List[Chunk]:
        """Chunk a single document using the configured strategy."""
        if not text or not text.strip():
            return []

        meta = metadata or {}
        fn = self.STRATEGIES[self.strategy]

        # Overlap-aware strategies
        if self.strategy in ("overlap", "hybrid"):
            chunks = fn(
                text, doc_id, source, meta,
                chunk_size=self.chunk_size,
                overlap=self.chunk_overlap,
            )
        else:
            chunks = fn(text, doc_id, source, meta, chunk_size=self.chunk_size)

        return chunks

    def chunk_batch(
        self,
        documents: List[Dict[str, Any]],
    ) -> List[Chunk]:
        """
        Chunk a batch of documents.
        Each document dict should have: id, text, source, metadata.
        """
        all_chunks = []
        for doc in documents:
            chunks = self.chunk_document(
                text=doc.get("text", ""),
                doc_id=doc.get("id", str(uuid.uuid4())),
                source=doc.get("source", "unknown"),
                metadata=doc.get("metadata", {}),
            )
            all_chunks.extend(chunks)
        logger.info("batch_chunked", documents=len(documents), chunks=len(all_chunks))
        return all_chunks
