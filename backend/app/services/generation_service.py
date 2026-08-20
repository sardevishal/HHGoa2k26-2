"""
VaaniRAG — LLM Generation Service
Uses Google Gemini via the new google-genai SDK.
Structured context-only generation with retry and mock fallback.
"""
import time
import json
import re
import asyncio
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("generation")
settings = get_settings()

SYSTEM_INSTRUCTION = """You are VaaniRAG, an intelligent question-answering assistant.
Answer ONLY using the retrieved context passages provided. Do NOT use external knowledge.
If the context is insufficient, say so clearly.
Do NOT fabricate facts, sources, or citations.
Return a JSON object with: answer, grounded (bool), confidence (0.0-1.0), reason."""

CONTEXT_TEMPLATE = """RETRIEVED CONTEXT:
{context}

USER QUESTION: {query}

Return valid JSON only:
{{
  "answer": "<your answer>",
  "grounded": true,
  "confidence": 0.85,
  "reason": "<brief explanation>"
}}"""


@dataclass
class GenerationResult:
    answer: str
    grounded: bool
    confidence: float
    reason: str
    is_mock: bool = False


class GenerationService:
    """Gemini generation via google-genai SDK. Singleton."""
    _instance = None
    _client = None
    _available = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def _init_client(self):
        if self._available is not None:
            return
        key = settings.gemini_api_key
        if not key or key.startswith("your_"):
            logger.warning("gemini_key_missing_using_mock")
            self._available = False
            return
        try:
            from google import genai
            self._client = genai.Client(api_key=key)
            self._available = True
            logger.info("gemini_client_ready", model=settings.gemini_model)
        except Exception as e:
            logger.error("gemini_init_failed", error=str(e))
            self._available = False

    def _parse_json(self, text: str) -> Dict[str, Any]:
        """Extract JSON from model response (handles markdown fences)."""
        # Strip markdown code fences
        match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if match:
            text = match.group(1)
        else:
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                text = match.group(0)
        try:
            return json.loads(text)
        except Exception:
            return {}

    def _mock_generate(self, query: str, context_docs: List[Dict]) -> GenerationResult:
        """Dev fallback when API key not configured."""
        if not context_docs:
            return GenerationResult(
                answer="[DEV MODE] No relevant context found. Configure GEMINI_API_KEY.",
                grounded=False, confidence=0.0, reason="No context", is_mock=True,
            )
        top = context_docs[0]
        text = top.get("text", "")[:500]
        score = top.get("rerank_score", top.get("score", 0.5))
        return GenerationResult(
            answer=f"[DEV MODE — Add GEMINI_API_KEY for real answers]\n\nBased on retrieved context:\n\n{text}{'...' if len(top.get('text',''))>500 else ''}",
            grounded=True,
            confidence=min(0.9, float(score)),
            reason="Mock: top retrieved passage",
            is_mock=True,
        )

    async def generate(
        self,
        query: str,
        context_docs: List[Dict[str, Any]],
        max_retries: int = 2,
    ) -> GenerationResult:
        self._init_client()
        if not self._available:
            return self._mock_generate(query, context_docs)

        # Build context string
        parts = []
        for i, doc in enumerate(context_docs, 1):
            parts.append(f"[Passage {i} | {doc.get('doc_id','doc')}]\n{doc.get('text','')}")
        context_str = "\n\n---\n\n".join(parts)
        prompt = CONTEXT_TEMPLATE.format(context=context_str, query=query)

        t = time.perf_counter()
        for attempt in range(max_retries + 1):
            try:
                from google import genai
                # Run sync SDK in thread pool to not block event loop
                loop = asyncio.get_event_loop()
                def _generate():
                    return self._client.models.generate_content(
                        model=settings.gemini_model,
                        contents=prompt,
                        config=genai.types.GenerateContentConfig(
                            system_instruction=SYSTEM_INSTRUCTION,
                            temperature=0.2,
                            max_output_tokens=512,
                            automatic_function_calling=genai.types.AutomaticFunctionCallingConfig(disable=True),
                        ),
                    )
                response = await loop.run_in_executor(None, _generate)
                elapsed_ms = (time.perf_counter() - t) * 1000
                response_text = response.text

                parsed = self._parse_json(response_text)
                if parsed and "answer" in parsed:
                    result = GenerationResult(
                        answer=str(parsed.get("answer", "")),
                        grounded=bool(parsed.get("grounded", True)),
                        confidence=min(1.0, max(0.0, float(parsed.get("confidence", 0.7)))),
                        reason=str(parsed.get("reason", "")),
                    )
                else:
                    result = GenerationResult(
                        answer=response_text.strip(),
                        grounded=True,
                        confidence=0.6,
                        reason="Raw response (JSON parse failed)",
                    )

                logger.info(
                    "generation_complete",
                    grounded=result.grounded,
                    confidence=result.confidence,
                    elapsed_ms=round(elapsed_ms, 2),
                )
                return result

            except Exception as e:
                logger.warning("generation_attempt_failed", attempt=attempt, error=str(e))
                if attempt < max_retries:
                    await asyncio.sleep(0.5 * (attempt + 1))
                else:
                    logger.error("generation_all_retries_failed", error=str(e))
                    return GenerationResult(
                        answer="I couldn't generate an answer right now. Please try again.",
                        grounded=False, confidence=0.0, reason=f"Error: {str(e)[:80]}",
                    )

        return GenerationResult(
            answer="An unexpected error occurred.", grounded=False, confidence=0.0, reason="Unexpected"
        )
