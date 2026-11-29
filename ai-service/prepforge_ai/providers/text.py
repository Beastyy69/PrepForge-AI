# ===== Yeh file kya karti hai =====
# Text ke chhote helpers: words me todna aur faltu words (the, is, a...) hatana.

"""Tiny text utilities shared by mock providers (tokenising, stop words)."""

import re

# Common words jo search me kaam ke nahi.
STOP_WORDS = {
    "a", "an", "the", "and", "or", "but", "if", "then", "of", "to", "in", "on", "for", "with", "at", "by",
    "from", "is", "are", "was", "were", "be", "been", "it", "its", "this", "that", "these", "those", "as",
    "i", "you", "we", "they", "he", "she", "my", "your", "our", "their", "me", "us", "what", "which", "who",
    "how", "why", "when", "where", "do", "does", "did", "can", "could", "would", "should", "will", "so",
    "about", "into", "than", "also", "not", "no", "yes", "have", "has", "had", "there", "here", "all", "any",
    "each", "some", "more", "most", "very", "just", "explain", "describe", "tell", "time", "use", "used",
}

_TOKEN = re.compile(r"[a-z0-9][a-z0-9+#.]*")


# Text ko chhote words me todo.
def tokens(text: str) -> list[str]:
    return [t.strip(".") for t in _TOKEN.findall(text.lower()) if t.strip(".")]


# Sirf kaam ke words (stop words ke bina).
def content_words(text: str) -> set[str]:
    return {t for t in tokens(text) if t not in STOP_WORDS and len(t) > 2}
