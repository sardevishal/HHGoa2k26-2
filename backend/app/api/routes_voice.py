"""VaaniRAG — Voice/STT Route"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from app.services.speech_service import SpeechService
from app.schemas.response import STTResponse
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger("routes_voice")
_speech_svc = SpeechService()


@router.post("/transcribe", response_model=STTResponse)
async def transcribe_audio(
    file: UploadFile = File(..., description="Audio file (webm/wav/mp3)"),
    language: str = Form(default="en-IN"),
):
    """
    Transcribe uploaded audio to text using Sarvam AI Saarika v2.
    Audio should be recorded from browser MediaRecorder API.
    """
    if not file.content_type or not any(
        t in file.content_type for t in ["audio", "video", "octet-stream"]
    ):
        logger.warning("invalid_audio_content_type", content_type=file.content_type)

    try:
        audio_bytes = await file.read()
        if len(audio_bytes) < 100:
            raise HTTPException(status_code=400, detail="Audio file is too small or empty.")
        if len(audio_bytes) > 10 * 1024 * 1024:  # 10MB limit
            raise HTTPException(status_code=413, detail="Audio file exceeds 10MB limit.")

        result = await _speech_svc.transcribe(
            audio_bytes=audio_bytes,
            language=language,
            filename=file.filename or "audio.webm",
        )
        return result

    except HTTPException:
        raise
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        logger.error("transcribe_unexpected", error=str(e))
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during transcription.",
        )
