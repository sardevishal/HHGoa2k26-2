"""VaaniRAG — Query Routes (text + voice-to-RAG)"""
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from typing import Optional
from app.schemas.response import RAGResponse, STTResponse
from app.schemas.response import TextQueryRequest
from app.services.retrieval_service import get_orchestrator
from app.services.speech_service import SpeechService
from app.core.logging import get_logger
import time

router = APIRouter()
logger = get_logger("routes_query")
_speech_svc = SpeechService()


@router.post("", response_model=RAGResponse)
async def query_text(request: TextQueryRequest):
    """
    Process a text query through the full RAG pipeline.
    Returns grounded answer with sources and latency breakdown.
    """
    orchestrator = get_orchestrator()
    try:
        result = await orchestrator.query(
            raw_query=request.query,
            top_k=request.top_k,
        )
        return result
    except Exception as e:
        logger.error("query_route_error", error=str(e))
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred. Please try again.",
        )


@router.post("/voice", response_model=RAGResponse)
async def query_voice(
    file: UploadFile = File(...),
    language: str = Form(default="en-IN"),
    top_k: Optional[int] = Form(default=None),
):
    """
    Full voice-to-RAG pipeline:
    Audio → STT → RAG → Grounded Answer
    """
    # STT
    t_stt = time.perf_counter()
    try:
        audio_bytes = await file.read()
        stt_result: STTResponse = await _speech_svc.transcribe(
            audio_bytes=audio_bytes,
            language=language,
            filename=file.filename or "audio.webm",
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        logger.error("voice_stt_error", error=str(e))
        raise HTTPException(status_code=500, detail="Speech recognition failed. Please try again.")

    stt_ms = (time.perf_counter() - t_stt) * 1000

    if not stt_result.transcript or not stt_result.transcript.strip():
        raise HTTPException(
            status_code=422,
            detail="I couldn't understand the audio. Please speak clearly and try again.",
        )

    # RAG
    orchestrator = get_orchestrator()
    try:
        result = await orchestrator.query(
            raw_query=stt_result.transcript,
            top_k=top_k,
            stt_latency_ms=stt_ms,
        )
        return result
    except Exception as e:
        logger.error("voice_rag_error", error=str(e))
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred. Please try again.",
        )
