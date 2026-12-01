# ===== Yeh file kya karti hai =====
# Health check URLs: server zinda hai? database chal raha hai? kaunse AI services on hain?

from fastapi import APIRouter
from fastapi import Response
from app.api.deps import DB
from app.core.config import settings
from app.providers import judge0
from prepforge_ai.providers import stt

router = APIRouter(tags=["health"])


# Sirf batata hai ki server chal raha hai.

@router.get("/health")
def health_check():
    return {"status": "ok"}


@router.head("/health")
def health_head():
    return Response(status_code=200)

# Database check + integrations ka status.
@router.get("/health/ready")
def readiness(db: DB) -> dict:
    """Readiness: database reachable, plus which optional integrations are configured."""
    try:
        db.execute("SELECT 1")
        database = "ok"
    except Exception:  # noqa: BLE001
        database = "unavailable"
    return {
        "status": "ok" if database == "ok" else "degraded",
        "database": database,
        "integrations": integration_status(),
    }


# Kaun sa provider mock hai, kaun asli, kaun unavailable (koi secret nahi dikhate).
def integration_status() -> dict:
    """Honest view of what is real vs mock vs unavailable. No secrets included."""
    nvidia_key = bool(settings.nvidia_api_key)
    return {
        "llm": {
            "provider": settings.llm_provider,
            "model": settings.nvidia_chat_model if settings.llm_provider == "nvidia" else None,
            "configured": settings.llm_provider == "mock" or nvidia_key,
            "is_mock": settings.llm_provider != "nvidia",
        },
        "embeddings": {
            "provider": settings.embedding_provider,
            "is_mock": settings.embedding_provider != "nvidia",
            "configured": settings.embedding_provider == "mock" or nvidia_key,
        },
        "rerank": {
            "provider": settings.rerank_provider,
            "is_mock": settings.rerank_provider != "nvidia",
            "configured": settings.rerank_provider == "mock" or nvidia_key,
        },
        "vector_store": {"mode": "server" if settings.qdrant_url else "embedded-local"},
        "speech_to_text": {
            "provider": settings.stt_provider,
            "available": stt.stt_available(),
            "streaming": False,
        },
        "text_to_speech": {"provider": "browser-speechSynthesis", "available": True},
        "code_execution": {"provider": judge0.provider_name(), "available": judge0.available()},
    }
