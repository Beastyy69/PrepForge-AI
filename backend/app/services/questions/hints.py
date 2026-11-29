# ===== Yeh file kya karti hai =====
# Hint: answer bataye bina madad. Explanation ka pehla step lete hain aur usme se sahi option / final
# number ko "___" se chhupa dete hain. Kuch na bache to topic ke hisaab se general tip.
# Answer aur poori explanation sirf tab jab student apna answer check kar le (questions.py dekho).

"""Answer-free hints and the 'answer unlocked after an attempt' rule."""

import re

from app.db.connection import Database
from app.db.records import QuestionRecord

BLANK = "___"


def _first_step(text: str) -> str:
    # First sentence (or line) only, so the hint never walks through the whole solution.
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip(), maxsplit=1)
    return parts[0].strip() if parts else ""


def _mask(text: str, secrets: list[str]) -> str:
    for secret in sorted({s.strip() for s in secrets if s and s.strip()}, key=len, reverse=True):
        # whole words / numbers only, so masking "is" does not break "this"
        pattern = r"(?<![\w.])" + re.escape(secret) + r"(?![\w])"
        text = re.sub(pattern, BLANK, text, flags=re.IGNORECASE)
    return text


def _number_forms(value: float | None) -> list[str]:
    if value is None:
        return []
    forms = {f"{value:g}", f"{value:,.0f}" if float(value).is_integer() else f"{value:g}"}
    if float(value).is_integer():
        forms.add(str(int(value)))
    return list(forms)


def build_hint(q: QuestionRecord) -> str:
    """A nudge that never contains the keyed answer."""
    generic = f"Think about the rules and formulas used in '{q.topic}'. Work it out before checking."
    if not q.explanation:
        return generic
    secrets: list[str] = []
    if q.question_type == "mcq" and q.options and q.correct_option_index is not None:
        key = q.options[q.correct_option_index]
        secrets.append(key)
        secrets += re.findall(r"-?\d[\d,]*(?:\.\d+)?", key)  # numbers inside the keyed option
    secrets += _number_forms(q.numeric_answer)
    hint = _mask(_first_step(q.explanation), secrets)
    # Still leaks? (e.g. a long option text written differently) -> generic tip instead.
    if q.question_type == "mcq" and q.options and q.correct_option_index is not None:
        key = q.options[q.correct_option_index].strip().lower()
        if len(key) > 3 and key in hint.lower():
            return generic
    if len(hint.replace(BLANK, "").strip()) < 8:
        return generic
    return hint


def unlock(db: Database, user_id: int, question_id: int) -> None:
    db.execute(
        """
        INSERT INTO question_answer_unlocks (user_id, question_id) VALUES (%(u)s, %(q)s)
        ON CONFLICT (user_id, question_id) DO NOTHING
        """,
        {"u": user_id, "q": question_id},
    )


def is_unlocked(db: Database, user_id: int, question_id: int) -> bool:
    return bool(db.fetch_value(
        "SELECT 1 FROM question_answer_unlocks WHERE user_id = %(u)s AND question_id = %(q)s",
        {"u": user_id, "q": question_id},
    ))
