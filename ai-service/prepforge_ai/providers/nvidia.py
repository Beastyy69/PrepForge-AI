# ===== Yeh file kya karti hai =====
# NVIDIA API se baat karne ka code: chat (AI), embeddings (vectors), rerank.
# NVIDIA paid/credit based hai - free maan ke nahi chalte. Key .env me hoti hai.

"""NVIDIA API catalog clients (OpenAI-compatible chat + embeddings + rerank).

Verified against docs.api.nvidia.com (Nov 2026):
- Chat:      POST {base}/chat/completions; Nemotron 3 accepts reasoning_effort none|medium|high.
             The hosted schema documents no structured-output field, so we request JSON in the
             prompt and validate it ourselves (see services/interview_ai.py).
- Embedding: POST {base}/embeddings with input_type passage|query, truncate END, dimensions.
- Rerank:    POST https://ai.api.nvidia.com/v1/retrieval/nvidia/<model>/reranking
NVIDIA usage is credit-based; it is NOT assumed to be free.
"""

import json
import re

import httpx

from prepforge_ai.config import settings


# NVIDIA fail ho (network, key, credits) to yeh error.
class ProviderError(Exception):
    """A configured external provider failed (network, auth, quota, bad output)."""


# API key ka header. Key na ho to error.
def _headers() -> dict[str, str]:
    if not settings.nvidia_api_key:
        raise ProviderError("NVIDIA_API_KEY is not configured")
    return {"Authorization": f"Bearer {settings.nvidia_api_key}", "Accept": "application/json"}


# NVIDIA ko request bhejo aur errors (402 credits, 429 limit) samjhao.
def _post(url: str, payload: dict) -> dict:
    try:
        response = httpx.post(url, json=payload, headers=_headers(), timeout=settings.nvidia_timeout_seconds)
    except httpx.HTTPError as exc:
        raise ProviderError(f"NVIDIA request failed: {type(exc).__name__}") from exc
    if response.status_code == 402:
        raise ProviderError("NVIDIA credits exhausted (402)")
    if response.status_code == 429:
        raise ProviderError("NVIDIA rate limit reached (429)")
    if response.status_code >= 400:
        raise ProviderError(f"NVIDIA returned HTTP {response.status_code}")
    return response.json()


# AI model se jawab lo. reasoning_effort none = seedha jawab.
def chat(
    messages: list[dict],
    max_tokens: int = 800,
    temperature: float = 0.4,
    reasoning_effort: str = "none",
    model: str | None = None,
) -> str:
    # reasoning_effort: "none" = seedha jawab (fast). "medium"/"high" = model pehle sochta hai
    # (answer check karne ke liye zyada accurate, thoda slow).
    data = _post(
        f"{settings.nvidia_base_url}/chat/completions",
        {
            "model": model or settings.nvidia_chat_model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False,
            "reasoning_effort": reasoning_effort,
        },
    )
    try:
        return data["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, TypeError) as exc:
        raise ProviderError("Unexpected chat response shape") from exc


# AI ke text me se JSON object nikalo.
def extract_json(text: str) -> dict:
    """Pull the first JSON object out of a model reply (handles ```json fences)."""
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    candidate = fenced.group(1) if fenced else None
    if candidate is None:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise ProviderError("Model reply contained no JSON object")
        candidate = text[start : end + 1]
    try:
        value = json.loads(candidate)
    except json.JSONDecodeError as exc:
        raise ProviderError("Model reply was not valid JSON") from exc
    if not isinstance(value, dict):
        raise ProviderError("Model reply JSON was not an object")
    return value


# Text ko vectors (numbers ki list) me badlo.
def embed(texts: list[str], input_type: str) -> list[list[float]]:
    data = _post(
        f"{settings.nvidia_base_url}/embeddings",
        {
            "model": settings.nvidia_embedding_model,
            "input": texts,
            "input_type": input_type,
            "truncate": "END",
            "encoding_format": "float",
            "dimensions": settings.nvidia_embedding_dimensions,
        },
    )
    try:
        rows = sorted(data["data"], key=lambda r: r["index"])
        return [r["embedding"] for r in rows]
    except (KeyError, TypeError) as exc:
        raise ProviderError("Unexpected embedding response shape") from exc


# Results ko query ke hisaab se dobara order karo.
def rerank(query: str, passages: list[str]) -> list[tuple[int, float]]:
    data = _post(
        settings.nvidia_rerank_url,
        {
            "model": settings.nvidia_rerank_model,
            "query": {"text": query},
            "passages": [{"text": p} for p in passages],
            "truncate": "END",
        },
    )
    try:
        return [(int(r["index"]), float(r["logit"])) for r in data["rankings"]]
    except (KeyError, TypeError, ValueError) as exc:
        raise ProviderError("Unexpected rerank response shape") from exc
