"""
VaaniRAG — Guardrail Service
Protects against: off-topic queries, low-relevance retrieval,
unsafe/inappropriate input, hallucination (via prompt constraints).
"""
import re
import time
from typing import List, Dict, Any, Tuple, Optional
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("guardrail")
settings = get_settings()

# Patterns for clearly unsafe/inappropriate inputs
UNSAFE_PATTERNS = [
    r"\b(hack|exploit|bypass|inject|malware|virus|phishing)\b",
    r"\b(kill|murder|bomb|weapon|terrorist)\b",
    r"\b(password|credit.?card|ssn|social.?security)\b",
]

# Keywords indicating clearly off-topic coding/entertainment requests
OFF_TOPIC_PATTERNS = [
    r"\b(write me a|create a game|make a website|build an app)\b",
    r"\b(recipe for|ingredients for)\b",
    r"\b(tell me a joke|write a poem|write a story)\b",
]

# Minimum words to be a valid query
MIN_QUERY_WORDS = 2


class GuardrailResult:
    def __init__(
        self,
        passed: bool,
        reason: Optional[str] = None,
        refusal_message: Optional[str] = None,
    ):
        self.passed = passed
        self.reason = reason
        self.refusal_message = refusal_message


class GuardrailService:
    """
    Multi-layer guardrail:
    1. Input validation (length, empty, unsafe patterns)
    2. Off-topic detection
    3. Low-relevance retrieval check
    4. Final answer validation
    """

    def check_input(self, query: str) -> GuardrailResult:
        """Validate the raw user query."""
        t = time.perf_counter()

        query_stripped = query.strip()

        # Empty check
        if not query_stripped:
            return GuardrailResult(
                False,
                "empty_query",
                "Please ask a question to get started.",
            )

        # Too short
        if len(query_stripped.split()) < MIN_QUERY_WORDS:
            return GuardrailResult(
                False,
                "query_too_short",
                "Please provide a more complete question.",
            )

        # Too long
        if len(query_stripped) > settings.guardrail_max_query_length:
            return GuardrailResult(
                False,
                "query_too_long",
                f"Your question is too long. Please keep it under {settings.guardrail_max_query_length} characters.",
            )

        # Unsafe patterns
        query_lower = query_stripped.lower()
        for pattern in UNSAFE_PATTERNS:
            if re.search(pattern, query_lower):
                logger.warning("guardrail_unsafe_input", query_preview=query[:50])
                return GuardrailResult(
                    False,
                    "unsafe_content",
                    "I can't help with that type of request. Please ask something related to the knowledge base.",
                )

        # Off-topic patterns
        for pattern in OFF_TOPIC_PATTERNS:
            if re.search(pattern, query_lower):
                return GuardrailResult(
                    False,
                    "off_topic",
                    "I can only answer questions supported by the knowledge base. "
                    "I'm not able to generate code, stories, or unrelated content.",
                )

        elapsed_ms = (time.perf_counter() - t) * 1000
        logger.debug("guardrail_input_passed", elapsed_ms=round(elapsed_ms, 2))
        return GuardrailResult(True)

    def check_retrieval(
        self,
        results: List[Dict[str, Any]],
        query: str,
    ) -> GuardrailResult:
        """Check if retrieved results have sufficient relevance."""
        t = time.perf_counter()

        if not results:
            return GuardrailResult(
                False,
                "no_retrieval",
                "I couldn't find any relevant information in the knowledge base for your question. "
                "Please try rephrasing or ask something else.",
            )

        # Check top result relevance
        top_score = results[0].get("rerank_score", results[0].get("score", 0.0))
        if top_score < settings.guardrail_min_similarity:
            logger.info(
                "guardrail_low_relevance",
                top_score=top_score,
                threshold=settings.guardrail_min_similarity,
            )
            return GuardrailResult(
                False,
                "low_relevance",
                "I couldn't find enough relevant information in the knowledge base to answer that confidently. "
                "Please try a different question.",
            )

        elapsed_ms = (time.perf_counter() - t) * 1000
        logger.debug(
            "guardrail_retrieval_passed",
            top_score=round(top_score, 4),
            results_count=len(results),
            elapsed_ms=round(elapsed_ms, 2),
        )
        return GuardrailResult(True)

    def normalize_query(self, query: str) -> str:
        """Normalize and clean the query."""
        # Remove excess whitespace
        normalized = " ".join(query.split())
        # Remove leading/trailing punctuation artifacts
        normalized = normalized.strip(".,;:!?")
        # Capitalize first letter
        if normalized:
            normalized = normalized[0].upper() + normalized[1:]
        return normalized
