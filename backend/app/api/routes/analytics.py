# ===== Yeh file kya karti hai =====
# Analytics: user ki progress ke numbers aur charts ka data.
# Objective test score aur AI feedback alag rakhe hain. Camera data yahan use hi nahi hota.

"""Personal analytics.

Objective assessment scores and AI practice feedback are reported in separate
blocks. Camera observations are intentionally NOT used anywhere here.
"""

from collections import defaultdict

from fastapi import APIRouter

from app.api.deps import CurrentUser
from app.api.deps import DB
from app.db.records import Record

router = APIRouter(prefix="/analytics", tags=["analytics"])

# 60% se kam accuracy (kam se kam 3 answers) = weak topic.
WEAK_THRESHOLD = 60.0  # % accuracy
MIN_ATTEMPTS = 3  # need at least this many answered questions before calling a topic weak


# Dashboard/analytics ka poora data ek saath.
@router.get("/overview")
def overview(db: DB, user: CurrentUser):
    params = {"user_id": user.id}
    # Finished attempts (submitted by the user or by the timer), oldest first.
    attempts = [Record(r) for r in db.fetch_all(
        """
        SELECT id, title, submitted_at, score, max_score
        FROM assessment_attempts
        WHERE user_id = %(user_id)s AND status <> 'in_progress'
        ORDER BY submitted_at
        """,
        params,
    )]
    history = [
        {
            "id": a.id,
            "title": a.title,
            "date": a.submitted_at,
            "score": a.score,
            "max_score": a.max_score,
            "percentage": round(100 * a.score / a.max_score, 1) if a.max_score else None,
        }
        for a in attempts
    ]

    # Saare answered questions lao aur topic-wise gino.
    # JOIN: every question (item) of those finished attempts. (No ORDER BY, same as before.)
    items = [Record(r) for r in db.fetch_all(
        """
        SELECT i.snapshot, i.time_spent_seconds, i.is_correct
        FROM attempt_items AS i
        JOIN assessment_attempts AS a ON a.id = i.attempt_id
        WHERE a.user_id = %(user_id)s AND a.status <> 'in_progress'
        """,
        params,
    )]
    topics: dict[str, dict] = defaultdict(lambda: {"answered": 0, "correct": 0, "seen": 0, "time": 0.0, "category": ""})
    categories: dict[str, dict] = defaultdict(lambda: {"answered": 0, "correct": 0})
    for i in items:
        t = topics[i.snapshot["topic"]]
        t["category"] = i.snapshot["category"]
        t["seen"] += 1
        t["time"] += i.time_spent_seconds
        c = categories[i.snapshot["category"]]
        if i.is_correct is not None:
            t["answered"] += 1
            c["answered"] += 1
        if i.is_correct:
            t["correct"] += 1
            c["correct"] += 1

    def pct(correct, answered):
        return round(100 * correct / answered, 1) if answered else None

    topic_rows = [
        {
            "topic": name,
            "category": v["category"],
            "questions_seen": v["seen"],
            "answered": v["answered"],
            "correct": v["correct"],
            "accuracy": pct(v["correct"], v["answered"]),
            "avg_time_seconds": round(v["time"] / v["seen"], 1) if v["seen"] else None,
        }
        for name, v in sorted(topics.items())
    ]
    weak = [
        r for r in topic_rows if r["answered"] >= MIN_ATTEMPTS and r["accuracy"] is not None and r["accuracy"] < WEAK_THRESHOLD
    ]
    weak.sort(key=lambda r: r["accuracy"])

    # Interview feedback ka trend (alag block me).
    # AI practice feedback trend (separate from objective scores)
    # Completed interviews that have a report (inner JOIN skips interviews without one).
    sessions = db.fetch_all(
        """
        SELECT s.id, s.ended_at, s.interview_type, r.technical
        FROM interview_sessions AS s
        JOIN interview_reports AS r ON r.session_id = s.id
        WHERE s.user_id = %(user_id)s AND s.status = 'completed'
        ORDER BY s.ended_at
        """,
        params,
    )
    interview_trend = []
    interview_dims: dict[str, list[float]] = defaultdict(list)
    for s in sessions:
        technical = s["technical"]
        interview_trend.append(
            {
                "id": s["id"],
                "date": s["ended_at"],
                "interview_type": s["interview_type"],
                "overall_practice_score": technical.get("overall_practice_score"),
            }
        )
        for dim, value in (technical.get("dimension_averages") or {}).items():
            interview_dims[dim].append(value)

    # Question bank + company topic practice ke answers (practice_answers, migration 0009). Test score se alag.
    practice_rows = db.fetch_all(
        """
        SELECT context, category, topic, count(*) AS answered, count(*) FILTER (WHERE is_correct) AS correct
        FROM practice_answers
        WHERE user_id = %(user_id)s
        GROUP BY context, category, topic
        """,
        params,
    )
    p_cat: dict[str, dict] = defaultdict(lambda: {"answered": 0, "correct": 0})
    p_src: dict[str, dict] = defaultdict(lambda: {"answered": 0, "correct": 0})
    p_topic: dict[str, dict] = defaultdict(lambda: {"answered": 0, "correct": 0, "category": ""})
    for r in practice_rows:
        for bucket in (p_cat[r["category"]], p_src[r["context"]], p_topic[r["topic"]]):
            bucket["answered"] += r["answered"]
            bucket["correct"] += r["correct"]
        p_topic[r["topic"]]["category"] = r["category"]
    p_answered = sum(v["answered"] for v in p_src.values())
    p_correct = sum(v["correct"] for v in p_src.values())

    # Coding submissions ke numbers.
    subs = [Record(r) for r in db.fetch_all(
        "SELECT problem_id, status FROM coding_submissions WHERE user_id = %(user_id)s AND kind = 'submit'", params
    )]
    solved = {s.problem_id for s in subs if s.status == "accepted"}

    return {
        "objective_assessments": {
            "label": "Objective scores from deterministic auto-grading.",
            "attempts": len(attempts),
            "average_percentage": round(sum(h["percentage"] or 0 for h in history) / len(history), 1) if history else None,
            "history": history,
            "category_accuracy": [
                {"category": k, **v, "accuracy": pct(v["correct"], v["answered"])} for k, v in sorted(categories.items())
            ],
            "topic_accuracy": topic_rows,
            "weak_topics": weak,
            "weak_topic_rule": f"Accuracy below {WEAK_THRESHOLD:.0f}% with at least {MIN_ATTEMPTS} answered questions.",
        },
        "practice": {
            "label": "Question bank and company topic practice. Separate from timed test scores.",
            "answered": p_answered,
            "correct": p_correct,
            "accuracy": pct(p_correct, p_answered),
            "by_source": [{"context": k, **v, "accuracy": pct(v["correct"], v["answered"])} for k, v in sorted(p_src.items())],
            "category_accuracy": [
                {"category": k, **v, "accuracy": pct(v["correct"], v["answered"])} for k, v in sorted(p_cat.items())
            ],
            "topic_accuracy": [
                {"topic": k, **v, "accuracy": pct(v["correct"], v["answered"])} for k, v in sorted(p_topic.items())
            ],
        },
        "ai_practice_feedback": {
            "label": "AI-generated practice feedback (1-5 rubric). Not an objective score and not a hiring prediction.",
            "completed_interviews": len(interview_trend),
            "trend": interview_trend,
            "dimension_averages": {k: round(sum(v) / len(v), 2) for k, v in interview_dims.items()},
        },
        "coding": {
            "submissions": len(subs),
            "problems_solved": len(solved),
        },
    }
