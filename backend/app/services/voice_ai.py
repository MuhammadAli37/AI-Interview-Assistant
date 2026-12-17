from math import exp
from pathlib import Path

from app.core.config import settings


class VoiceAIError(Exception):
    pass


def _client():
    if not settings.openai_api_key:
        raise VoiceAIError("Voice AI is not configured. Set OPENAI_API_KEY and try again.")
    try:
        from openai import OpenAI
        return OpenAI(api_key=settings.openai_api_key)
    except Exception as exc:
        raise VoiceAIError("The OpenAI audio client could not be initialized.") from exc


def synthesize_question(text: str, output_path: Path, voice: str, speed: float) -> None:
    if len(text) > 4096:
        text = text[:4093] + "..."
    try:
        response = _client().audio.speech.create(model=settings.openai_tts_model, voice=voice, input=text, response_format="mp3", speed=speed)
        if hasattr(response, "stream_to_file"):
            response.stream_to_file(str(output_path))
        else:
            output_path.write_bytes(response.content)
    except VoiceAIError:
        raise
    except Exception as exc:
        raise VoiceAIError("Text-to-speech generation failed.") from exc


def transcribe_audio(audio_path: Path, language: str) -> tuple[str, float | None]:
    try:
        with audio_path.open("rb") as audio_file:
            result = _client().audio.transcriptions.create(model=settings.openai_stt_model, file=audio_file, language=language, response_format="json", include=["logprobs"], prompt="Interview answer with technical terms, automatic punctuation, and capitalization.")
        text = getattr(result, "text", "") or ""
        if not text.strip():
            raise VoiceAIError("No speech was detected in the recording.")
        values = []
        for item in getattr(result, "logprobs", None) or []:
            value = getattr(item, "logprob", item.get("logprob") if isinstance(item, dict) else None)
            if value is not None:
                values.append(exp(float(value)))
        confidence = sum(values) / len(values) if values else None
        return text.strip(), confidence
    except VoiceAIError:
        raise
    except Exception as exc:
        raise VoiceAIError("Speech-to-text transcription failed.") from exc
