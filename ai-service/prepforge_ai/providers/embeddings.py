# ===== Yeh file kya karti hai =====
# Embeddings = text ko numbers (vector) me badalna, taaki meaning se search ho sake.
# Mock version asli meaning nahi samajhta - sirf offline testing ke liye.

"""Embedding providers.

MockHashEmbedder is a deterministic *lexical* feature-hashing embedder. It lets
the full retrieval pipeline run offline, but it is NOT semantic - synonyms won't
match. Use EMBEDDING_PROVIDER=nvidia for real semantic search.
"""

import hashlib
import math
from typing import Protocol

from prepforge_ai.config import settings
from prepforge_ai.providers import nvidia
from prepforge_ai.providers.text import content_words


# Interface: har embedder ke paas embed() hona chahiye.
class Embedder(Protocol):
    name: str
    dimensions: int
    is_mock: bool

    def embed(self, texts: list[str], input_type: str) -> list[list[float]]: ...


# Words ko hash karke vector banata hai (fake, but offline chalta hai).
class MockHashEmbedder:
    name = "mockhash"
    is_mock = True

    def __init__(self, dimensions: int = 256) -> None:
        self.dimensions = dimensions

    def _one(self, text: str) -> list[float]:
        vec = [0.0] * self.dimensions
        for word in content_words(text):
            digest = hashlib.blake2b(word.encode(), digest_size=8).digest()
            index = int.from_bytes(digest[:4], "little") % self.dimensions
            sign = 1.0 if digest[4] & 1 else -1.0
            vec[index] += sign
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed(self, texts: list[str], input_type: str) -> list[list[float]]:
        return [self._one(t) for t in texts]


# Asli NVIDIA embedding model.
class NvidiaEmbedder:
    is_mock = False

    def __init__(self) -> None:
        self.name = "nv-" + settings.nvidia_embedding_model.split("/")[-1].replace(".", "_")
        self.dimensions = settings.nvidia_embedding_dimensions

    def embed(self, texts: list[str], input_type: str) -> list[list[float]]:
        out: list[list[float]] = []
        for start in range(0, len(texts), 32):  # small batches
            out.extend(nvidia.embed(texts[start : start + 32], input_type))
        return out


# Settings ke hisaab se mock ya NVIDIA.
def get_embedder() -> Embedder:
    if settings.embedding_provider == "nvidia":
        return NvidiaEmbedder()
    return MockHashEmbedder()
