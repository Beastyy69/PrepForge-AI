# ===== Yeh file kya karti hai =====
# Originality check: hamara question kisi source text ki copy to nahi?
#   1) Content words ka Jaccard > 0.5  -> reject (bahut zyada same shabd)
#   2) Numbers ko '#' bana ke dono same (ya ~same) -> "sirf numbers badle" copy -> reject
# Reference text kabhi save nahi hota - sirf memory me compare hota hai.

"""Originality checks against reference text (never stored)."""

import re

from prepforge_ai.providers.text import content_words

JACCARD_LIMIT = 0.5
NUMBER_SWAP_LIMIT = 0.85
_NUM = re.compile(r"\d+(?:[.,/]\d+)*")


def _words(text: str) -> set[str]:
    """Content words without pure numbers (numbers are handled by the number-swap check)."""
    return {w for w in content_words(text) if not _NUM.fullmatch(w)}


def content_jaccard(a: str, b: str) -> float:
    wa, wb = _words(a), _words(b)
    if not wa or not wb:
        return 0.0
    return len(wa & wb) / len(wa | wb)


def _masked_tokens(text: str) -> list[str]:
    return re.findall(r"[a-z]+|#", _NUM.sub("#", text.lower()))


def is_number_swap_copy(a: str, b: str) -> bool:
    """Same sentence with only the numbers changed (or almost: >= 85% of masked tokens shared, in order)."""
    ta, tb = _masked_tokens(a), _masked_tokens(b)
    if len(ta) < 6 or len(tb) < 6 or "#" not in ta:
        return False
    if ta == tb:
        return True
    # order-aware overlap: longest common subsequence ratio
    m, n = len(ta), len(tb)
    prev = [0] * (n + 1)
    for i in range(m):
        cur = [0] * (n + 1)
        for j in range(n):
            cur[j + 1] = prev[j] + 1 if ta[i] == tb[j] else max(prev[j + 1], cur[j])
        prev = cur
    return prev[n] / max(m, n) >= NUMBER_SWAP_LIMIT


def check_originality(text: str, references: list[str]) -> str | None:
    """None = original enough; otherwise the reject reason."""
    for ref in references:
        if not ref:
            continue
        # Lambi page text ko chhote tukdon me compare karo (warna Jaccard hamesha chhota aayega).
        chunks = _chunks(ref, max(8, len(text.split())))
        for chunk in chunks:
            j = content_jaccard(text, chunk)
            if j > JACCARD_LIMIT:
                return f"too similar to reference text (content-word overlap {j:.2f} > {JACCARD_LIMIT})"
            if is_number_swap_copy(text, chunk):
                return "looks like a copy of reference text with only the numbers changed"
    return None


def _chunks(text: str, size: int) -> list[str]:
    words = text.split()
    if len(words) <= size:
        return [text]
    step = max(1, size // 3)
    return [" ".join(words[i:i + size]) for i in range(0, len(words) - size + step, step)]
