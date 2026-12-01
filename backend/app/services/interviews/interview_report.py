# ===== Yeh file kya karti hai =====
# Interview report banana - simple Python se gina jaata hai.
# Report ke hisse alag hain: technical feedback, communication, improvement plan. Camera alag table me.

"""Builds interview reports. Aggregation is deterministic Python.

The report has three strictly separate parts:
- technical      : per-question rubric feedback (AI practice feedback)
- communication  : observable speech metrics (descriptive only, not scored)
- camera         : observable setup conditions (stored separately, never scored)
"""

from collections import defaultdict

from prepforge_ai.interview.interview_ai import DISCLAIMER, RUBRIC, overall

# Kis interview type ke liye kaunsi practice category suggest karein.
CATEGORY_LINKS = {
    "technical": "cs_fundamentals",
    "behavioural": "behavioural",
    "hr": "hr",
    "managerial": "managerial",
    "ui_ux": "ui_ux_design",
}

# Har weak point ke liye ek simple tip.
DIMENSION_TIPS = {
    "relevance": "Answer the exact question in your first sentence, then expand.",
    "correctness": "Revise the core concepts for weak topics and check definitions against a textbook.",
    "depth": "Explain why and how, include trade-offs and edge cases, not just definitions.",
    "structure": "Use a structure: STAR for behavioural answers; definition -> example -> trade-off for technical ones.",
    "clarity": "Use shorter sentences and pause between ideas. Practise answering aloud in about 90 seconds.",
    "examples": "Prepare 3-4 project stories with concrete numbers you can reuse across questions.",
}


# Saare jawabon ke scores ka average, strong/weak topics aur improvement plan.
def build(session, turns: list) -> dict:
    answered = [t for t in turns if t.answer_text is not None and t.evaluation]
    per_question = []
    dim_values: dict[str, list[int]] = defaultdict(list)
    topic_scores: dict[str, list[float]] = defaultdict(list)
    for t in answered:
        scores = t.evaluation.get("scores", {})
        score = overall(scores)
        for dim, value in scores.items():
            if isinstance(value, int):
                dim_values[dim].append(value)
        topic_scores[t.topic or "General"].append(score)
        per_question.append(
            {
                "position": t.position,
                "kind": t.kind,
                "topic": t.topic,
                "question": t.question_text,
                "answer": t.answer_text,
                "skipped": t.evaluation.get("skipped", False),
                "scores": scores,
                "overall": score,
                "strengths": t.evaluation.get("strengths", []),
                "improvements": t.evaluation.get("improvements", []),
                "suggested_answer": t.evaluation.get("suggested_answer"),
                "generated_by": t.generated_by,
            }
        )

    dim_avg = {d: round(sum(v) / len(v), 2) for d, v in dim_values.items() if v}
    topic_avg = {t: round(sum(v) / len(v), 2) for t, v in topic_scores.items()}
    strong = sorted([t for t, s in topic_avg.items() if s >= 3.5], key=lambda t: -topic_avg[t])
    weak = sorted([t for t, s in topic_avg.items() if s < 3.0], key=lambda t: topic_avg[t])

    plan = []
    for dim, avg in sorted(dim_avg.items(), key=lambda x: x[1]):
        if avg < 3.5:
            plan.append({"area": dim, "current_average": avg, "action": DIMENSION_TIPS.get(dim, "Practise more.")})
    for topic in weak[:3]:
        plan.append(
            {
                "area": f"Topic: {topic}",
                "current_average": topic_avg[topic],
                "action": f"Review {topic} in the question bank and retry a {session.interview_type} interview.",
                "practice_category": CATEGORY_LINKS.get(session.interview_type),
            }
        )
    if not plan and answered:
        plan.append({"area": "general", "action": "Good consistency. Try realistic mode or a harder difficulty next."})

    # Bolne ke numbers (WPM, filler words) - sirf jaankari, score me nahi.
    # Communication: aggregate speech metrics from voice answers only.
    voice = [t.speech_metrics for t in turns if t.speech_metrics]
    wpms = [m["approx_words_per_minute"] for m in voice if m.get("approx_words_per_minute")]
    fillers: dict[str, int] = defaultdict(int)
    for m in voice:
        for word, count in (m.get("filler_words") or {}).items():
            fillers[word] += count
    communication = {
        "voice_answers": len(voice),
        "text_answers": sum(1 for t in turns if t.answer_source == "text"),
        "average_words_per_minute": round(sum(wpms) / len(wpms)) if wpms else None,
        "filler_words": dict(fillers),
        "average_answer_words": round(
            sum(len((t.answer_text or "").split()) for t in answered) / len(answered)
        ) if answered else 0,
        "note": "Descriptive only and not part of any score. Speech-to-text errors, accents and speech "
        "differences are not penalised.",
    }

    technical = {
        "disclaimer": DISCLAIMER,
        "rubric": RUBRIC,
        "questions_answered": len(answered),
        "overall_practice_score": round(sum(q["overall"] for q in per_question) / len(per_question), 2)
        if per_question
        else None,
        "dimension_averages": dim_avg,
        "topic_averages": topic_avg,
        "strong_topics": strong,
        "weak_topics": weak,
        "per_question": per_question,
        "generated_by": sorted({t.generated_by for t in answered if t.generated_by}),
    }
    return {"technical": technical, "communication": communication, "improvement_plan": plan}
