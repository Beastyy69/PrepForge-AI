# ===== Yeh file kya karti hai =====
# AI wali settings (provider, API keys, models). Values environment variables se aati hain.
# Backend apni Settings isi class se banata hai aur use_settings() se share kar deta hai,
# taaki poore app me ek hi settings object ho.

"""AI settings, read from environment variables.

The backend's Settings class extends AISettings and registers its instance with
use_settings(), so the backend and this package always read the same object.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class AISettings(BaseSettings):
    """Settings for AI/ML providers. "mock" providers work without credentials."""

    # --- LLM ---
    llm_provider: str = "mock"  # mock | nvidia
    nvidia_api_key: str = ""
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"
    nvidia_chat_model: str = "nvidia/nemotron-3-ultra-550b-a55b"
    nvidia_timeout_seconds: float = 90.0
    # Answer check ke liye doosra (alag) model - khaali ho to sirf 2 solves main model se.
    nvidia_verifier_model: str = ""

    # --- Embeddings + rerank ---
    embedding_provider: str = "mock"  # mock | nvidia
    nvidia_embedding_model: str = "nvidia/nemotron-3.5-embed-1b"
    nvidia_embedding_dimensions: int = 1024

    rerank_provider: str = "mock"  # mock | nvidia
    # Purane rerank models (llama-3.2-nv-rerankqa-1b-v2 ...) ab HTTP 404/410 dete hain (checked 29 Nov 2026).
    nvidia_rerank_url: str = "https://ai.api.nvidia.com/v1/retrieval/nvidia/nemotron-3.5-rerank-8b/reranking"
    nvidia_rerank_model: str = "nvidia/nemotron-3.5-rerank-8b"

    # --- Speech-to-text ---
    stt_provider: str = "none"  # none | openai_compatible
    stt_base_url: str = ""  # server exposing /v1/audio/transcriptions (e.g. local faster-whisper)
    stt_api_key: str = ""
    stt_model: str = "whisper-1"  # Groq: whisper-large-v3-turbo
    stt_language: str = "en"  # ISO code sent to Whisper; empty = auto-detect

    # --- Published-answer lookup (question generation) ---
    # none = skip (AI-only check) | wikipedia = free Wikipedia API | brave = Brave Search API (needs key)
    answer_source_provider: str = "none"
    brave_search_api_key: str = ""
    answer_source_max_docs: int = 3

    model_config = SettingsConfigDict(extra="ignore")


_settings: AISettings | None = None


def use_settings(instance: AISettings) -> None:
    """Make every module in this package read `instance` (the backend calls this at startup)."""
    global _settings
    _settings = instance


def get_settings() -> AISettings:
    global _settings
    if _settings is None:
        _settings = AISettings()
    return _settings


class _SettingsProxy:
    """`settings.x` always reads the currently registered settings object."""

    def __getattr__(self, name):
        return getattr(get_settings(), name)

    def __setattr__(self, name, value):
        setattr(get_settings(), name, value)


settings = _SettingsProxy()
