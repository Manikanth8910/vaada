from __future__ import annotations

import logging
from groq import AsyncGroq

from app.config import get_settings
from app.schemas.api import VoiceTranscribeResponse

logger = logging.getLogger(__name__)


async def transcribe_voice_audio(
    file_bytes: bytes,
    filename: str,
    language_hint: str | None = None,
) -> VoiceTranscribeResponse:
    """Transcribe Hindi, Telugu, or English voice audio using Groq Whisper."""
    settings = get_settings()
    if not settings.groq_api_key or settings.groq_api_key == "your_groq_api_key_here":
        raise RuntimeError(
            "GROQ_API_KEY is not configured for server-side Whisper transcription. "
            "Use the browser microphone (Web Speech API) or set GROQ_API_KEY in .env."
        )

    client = AsyncGroq(api_key=settings.groq_api_key, timeout=20.0)
    kwargs: dict = {
        "file": (filename or "voice.webm", file_bytes),
        "model": settings.groq_whisper_model,
        "response_format": "verbose_json",
    }
    if language_hint and language_hint in ("hi", "te", "en"):
        kwargs["language"] = language_hint

    result = await client.audio.transcriptions.create(**kwargs)
    text = (getattr(result, "text", "") or "").strip()
    detected_lang = str(getattr(result, "language", None) or language_hint or "auto")
    return VoiceTranscribeResponse(
        transcript=text,
        language=detected_lang,
        confidence_note="Please confirm or edit the transcribed message before sending.",
        provider=f"groq:{settings.groq_whisper_model}",
    )
