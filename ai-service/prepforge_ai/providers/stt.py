# ===== Yeh file kya karti hai =====
# Speech-to-text: awaaz ko text me badalna (batch - recording khatam hone ke baad, live nahi).
# Configure na ho to saaf message: 'please type your answer'.

"""Speech-to-text providers (batch, not streaming).

- none: STT disabled -> the UI asks the candidate to type their answer.
- openai_compatible: any server exposing POST /v1/audio/transcriptions, for example
  Groq (STT_BASE_URL=https://api.groq.com/openai, STT_MODEL=whisper-large-v3-turbo),
  OpenAI Whisper, or a self-hosted faster-whisper server.
NVIDIA Riva needs a gRPC deployment; it is documented but not wired up here.
Audio is processed in memory and never written to disk.
"""

from urllib.parse import urlparse

import httpx

from prepforge_ai.config import settings
from prepforge_ai.errors import ServiceError


_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


# STT server set hai ya nahi. Hosted server (Groq/OpenAI) ho to API key bhi chahiye.
def stt_available() -> bool:
    if settings.stt_provider != "openai_compatible" or not settings.stt_base_url:
        return False
    local = (urlparse(settings.stt_base_url).hostname or "") in _LOCAL_HOSTS
    return local or bool(settings.stt_api_key)


# Audio bhejo aur text wapas lo. Audio save nahi hota.
def transcribe(audio: bytes, filename: str, content_type: str) -> dict:
    if not stt_available():
        raise ServiceError(
            503,
            "stt_unavailable",
            "Speech-to-text is not configured on this server. Please type your answer instead.",
        )
    headers = {"Authorization": f"Bearer {settings.stt_api_key}"} if settings.stt_api_key else {}
    try:
        response = httpx.post(
            f"{settings.stt_base_url.rstrip('/')}/v1/audio/transcriptions",
            files={"file": (filename, audio, content_type)},
            data={"model": settings.stt_model, "response_format": "json",
                  **({"language": settings.stt_language} if settings.stt_language else {})},
            headers=headers,
            timeout=120,
        )
    except httpx.HTTPError as exc:
        raise ServiceError(503, "stt_unavailable", "Speech-to-text service is unreachable. Please type your answer.") from exc
    if response.status_code == 429:
        raise ServiceError(503, "stt_rate_limited", "Speech-to-text limit reached for now. Please type your answer.")
    if response.status_code >= 400:
        raise ServiceError(502, "stt_failed", "Transcription failed. Please try again or type your answer.")
    text = (response.json().get("text") or "").strip()
    return {"text": text, "provider": f"openai_compatible:{settings.stt_model}", "streaming": False}
