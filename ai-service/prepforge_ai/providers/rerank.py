# ===== Yeh file kya karti hai =====
# Reranker: search results ko query ke hisaab se sabse relevant pehle laata hai.

"""Rerankers: reorder candidate passages for a query."""

from typing import Protocol

from prepforge_ai.config import settings
from prepforge_ai.providers import nvidia
from prepforge_ai.providers.text import content_words


# Interface: rerank() function chahiye.
class Reranker(Protocol):
    name: str
    is_mock: bool

    def rerank(self, query: str, passages: list[str]) -> list[tuple[int, float]]: ...


# Mock: jitne common words, utna upar.
class LexicalReranker:
    """Deterministic overlap score (mock). Not a learned relevance model."""

    name = "lexical-overlap"
    is_mock = True

    def rerank(self, query: str, passages: list[str]) -> list[tuple[int, float]]:
        q = content_words(query)
        scored = []
        for i, p in enumerate(passages):
            words = content_words(p)
            overlap = len(q & words)
            score = overlap / (len(q) ** 0.5 * (len(words) or 1) ** 0.5) if q else 0.0
            scored.append((i, round(score, 6)))
        return sorted(scored, key=lambda x: (-x[1], x[0]))


# Asli NVIDIA rerank model.
class NvidiaReranker:
    is_mock = False

    def __init__(self) -> None:
        self.name = settings.nvidia_rerank_model

    def rerank(self, query: str, passages: list[str]) -> list[tuple[int, float]]:
        return sorted(nvidia.rerank(query, passages), key=lambda x: -x[1])


# Settings ke hisaab se mock ya NVIDIA.
def get_reranker() -> Reranker:
    if settings.rerank_provider == "nvidia":
        return NvidiaReranker()
    return LexicalReranker()
