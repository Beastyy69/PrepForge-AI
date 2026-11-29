# ===== Yeh file kya karti hai =====
# Objective scoring: sahi/galat/blank aur marks. Simple Python - koi AI nahi.

"""Deterministic objective scoring. No AI involved here."""

import math
from dataclasses import dataclass


# Sahi answer ki details.
@dataclass(frozen=True)
class AnswerKey:
    question_type: str
    correct_option_index: int | None = None
    numeric_answer: float | None = None
    numeric_tolerance: float | None = None


# Question se answer key banao.
def answer_key(question) -> AnswerKey:
    return AnswerKey(
        question_type=question.question_type,
        correct_option_index=question.correct_option_index,
        numeric_answer=question.numeric_answer,
        numeric_tolerance=question.numeric_tolerance,
    )


# Attempt ki saved copy (snapshot) se answer key banao.
def key_from_snapshot(snapshot: dict) -> AnswerKey:
    return AnswerKey(
        question_type=snapshot["question_type"],
        correct_option_index=snapshot.get("correct_option_index"),
        numeric_answer=snapshot.get("numeric_answer"),
        numeric_tolerance=snapshot.get("numeric_tolerance"),
    )


# User ne kuch answer diya ya nahi.
def is_answered(selected_option: int | None, numeric_response: float | None) -> bool:
    return selected_option is not None or numeric_response is not None


# True = sahi, False = galat, None = answer nahi diya.
def is_correct(key: AnswerKey, selected_option: int | None, numeric_response: float | None) -> bool | None:
    """True/False for an attempted answer, None when unanswered."""
    if key.question_type == "mcq":
        if selected_option is None:
            return None
        return selected_option == key.correct_option_index
    if key.question_type == "numeric":
        if numeric_response is None or key.numeric_answer is None:
            return None
        if not math.isfinite(numeric_response):
            return False
        tolerance = key.numeric_tolerance if key.numeric_tolerance is not None else 1e-9
        return abs(numeric_response - key.numeric_answer) <= tolerance
    return None


# Sahi = +marks, galat = -negative marks, blank = 0.
def marks_for(correct: bool | None, marks_correct: float, negative_marks: float) -> float:
    """Correct = +marks_correct, wrong = -negative_marks, unanswered = 0."""
    if correct is None:
        return 0.0
    return marks_correct if correct else -abs(negative_marks)
