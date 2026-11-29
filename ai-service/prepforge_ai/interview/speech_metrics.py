# ===== Yeh file kya karti hai =====
# Bolne ke simple numbers: kitne words, words per minute, filler words (um, uh...).
# Sirf jaankari ke liye - score me kabhi nahi jaate (accent ya speech difference ki saza nahi).

"""Observable speech characteristics from a transcript + recording duration.

These are descriptive only. They are NOT used in any score because
transcription errors, accents, disabilities and speech differences all affect
them. Words-per-minute is approximate.
"""

import re

# Filler words ki list.
FILLERS = ["um", "uh", "er", "ah", "hmm", "you know", "i mean", "basically", "actually", "literally", "like"]

NOTE = (
    "Approximate, based on an automatic transcript. Transcription can be wrong, and accents or speech "
    "differences are not penalised. These numbers are not part of any score."
)


# Transcript aur recording time se numbers nikalo.
def compute(transcript: str, duration_seconds: float | None) -> dict:
    text = transcript.lower()
    words = re.findall(r"[a-z0-9']+", text)
    filler_counts = {}
    for filler in FILLERS:
        count = len(re.findall(r"(?<![a-z'])" + re.escape(filler) + r"(?![a-z'])", text))
        if count:
            filler_counts[filler] = count
    wpm = None
    if duration_seconds and duration_seconds >= 3:
        wpm = round(len(words) / (duration_seconds / 60.0))
    return {
        "word_count": len(words),
        "duration_seconds": round(duration_seconds, 1) if duration_seconds else None,
        "approx_words_per_minute": wpm,
        "filler_words": filler_counts,
        "filler_total": sum(filler_counts.values()),
        "note": NOTE,
    }
