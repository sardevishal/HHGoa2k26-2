"""
VaaniRAG — Speech-to-Text Service
Primary: Sarvam AI Saarika v2
Fallback: Returns mock transcript for development if API key not configured.
"""
import time
import httpx
import base64
from typing import Optional, Tuple
from app.core.config import get_settings
from app.core.logging import get_logger
from app.schemas.response import STTResponse

logger = get_logger("speech")
settings = get_settings()


class SpeechService:
    """
    Speech-to-Text using Sarvam AI Saarika v2.
    Falls back gracefully if API key not configured.
    """

    def __init__(self):
        self._available = bool(
            settings.sarvam_api_key
            and not settings.sarvam_api_key.startswith("your_")
        )
        if not self._available:
            logger.warning("sarvam_key_not_configured_using_mock")

    async def transcribe(
        self,
        audio_bytes: bytes,
        language: str = "en-IN",
        filename: str = "audio.webm",
    ) -> STTResponse:
        """
        Transcribe audio bytes using Sarvam AI API.
        """
        if not self._available:
            return await self._mock_transcribe(audio_bytes)

        t = time.perf_counter()

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    settings.sarvam_api_url,
                    headers={
                        "api-subscription-key": settings.sarvam_api_key,
                    },
                    files={
                        "file": (filename, audio_bytes, "audio/webm"),
                    },
                    data={
                        "language_code": language,
                        "model": "saarika:v2",
                        "with_timestamps": "false",
                    },
                )
                response.raise_for_status()
                data = response.json()

            elapsed_ms = (time.perf_counter() - t) * 1000
            transcript = data.get("transcript", data.get("text", ""))

            logger.info(
                "stt_complete",
                transcript_len=len(transcript),
                elapsed_ms=round(elapsed_ms, 2),
            )

            return STTResponse(
                transcript=transcript,
                language=data.get("language_code", language),
                confidence=data.get("confidence"),
                latency_ms=round(elapsed_ms, 2),
                is_mock=False,
            )

        except httpx.HTTPStatusError as e:
            logger.error(
                "stt_api_error",
                status_code=e.response.status_code,
                error=str(e)[:200],
            )
            raise RuntimeError(
                f"Speech recognition failed (HTTP {e.response.status_code}). "
                "Please check your Sarvam API key and try again."
            )
        except httpx.TimeoutException:
            logger.error("stt_timeout")
            raise RuntimeError(
                "Speech recognition timed out. Please try again with a shorter recording."
            )
        except Exception as e:
            logger.error("stt_unexpected_error", error=str(e))
            raise RuntimeError(f"Speech recognition failed: {str(e)[:100]}")

    async def _mock_transcribe(self, audio_bytes: bytes) -> STTResponse:
        """
        Development mock STT. Returns a placeholder transcript.
        Clearly labeled as DEV MODE.
        """
        await __import__("asyncio").sleep(0.3)  # Simulate latency

        logger.info("stt_mock_used", audio_bytes=len(audio_bytes))
        return STTResponse(
            transcript="What is the capital of France?",
            language="en-IN",
            confidence=1.0,
            latency_ms=300.0,
            is_mock=True,
        )
