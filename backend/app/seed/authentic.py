# ===== Yeh file kya karti hai =====
# Authentic (source-attributed) questions database me daalta hai - idempotent (same text dobara nahi).
#   source_type = authentic, source_name/source_url = company ka researched public pattern source,
#   source_reference = honest attribution ("Inspired by publicly documented interview themes ...").
# Options ka order stable shuffle hota hai (data file me sahi answer pehle likha hai).

"""Seed the authentic, source-attributed question set."""

import hashlib
import random

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import AUTHENTIC_LABEL
from app.models import Company, PatternSource, Question, QuestionPatternSource
from app.seed.authentic_data import AUTHENTIC
from app.seed.authentic_ux_data import AUTHENTIC_UX
from app.seed.pattern_sources_data import PATTERNS


def shuffled_options(text: str, options: list[str]) -> tuple[list[str], int]:
    """Stable shuffle (seed = hash of the question text). Returns (options, index of the correct one)."""
    order = list(range(len(options)))
    random.Random(int(hashlib.sha256(text.encode()).hexdigest()[:8], 16)).shuffle(order)
    return [options[i] for i in order], order.index(0)


def reference_note(company_name: str, test_name: str, topic: str, source_title: str) -> str:
    return (
        f"{AUTHENTIC_LABEL}: '{topic}' is listed for the {test_name} by {source_title}. Original wording written "
        f"for PrepForge; not a reproduction of a real {company_name} test question and not claimed to have been asked."
    )


def authentic_rows() -> list[dict]:
    """All authentic questions as plain dicts (also used by tests and the validation script)."""
    rows = []
    for slug, items in AUTHENTIC.items():
        pattern = PATTERNS[slug]
        for topic, category, difficulty, src_index, text, options, explanation in items:
            src = pattern["sources"][src_index]
            shown, correct = shuffled_options(text, options)
            rows.append({
                "company": slug, "topic": topic, "category": category, "difficulty": difficulty,
                "question_text": text, "options": shown, "correct_option_index": correct,
                "explanation": explanation, "source_url": src["url"], "source_name": src["title"],
                "source_confidence": src["confidence"], "test_name": pattern["test_name"],
            })
    return rows


UX_TEST_NAME = "UI/UX design interview"


def ux_reference_note(topic: str, source_title: str) -> str:
    return (
        f"{AUTHENTIC_LABEL}: '{topic}' is a common UI/UX design interview topic. The answer is checked against "
        f"{source_title}. Original wording written for PrepForge; not claimed to have been asked by any company."
    )


def authentic_ux_rows() -> list[dict]:
    """UI/UX questions whose answer is stated by the cited public source (answer_check = published_source)."""
    rows = []
    for slug, topic, difficulty, title, url, text, options, explanation in AUTHENTIC_UX:
        shown, correct = shuffled_options(text, options)
        rows.append({
            "company": slug, "topic": topic, "category": "ui_ux_design", "difficulty": difficulty,
            "question_text": text, "options": shown, "correct_option_index": correct, "keyed_option": options[0],
            "explanation": explanation, "source_url": url, "source_name": title, "source_confidence": "high",
            "test_name": UX_TEST_NAME,
        })
    return rows


def seed_authentic(db: Session, batch_id: int | None) -> int:
    existing = set(db.scalars(select(Question.question_text).where(Question.source_type == "authentic")).all())
    companies = {c.slug: c for c in db.scalars(select(Company))}
    added = 0
    for r in authentic_rows():
        if r["question_text"] in existing or r["company"] not in companies:
            continue
        company = companies[r["company"]]
        q = Question(
            question_text=r["question_text"], topic=r["topic"], difficulty=r["difficulty"], category=r["category"],
            question_type="mcq", options=r["options"], correct_option_index=r["correct_option_index"],
            explanation=r["explanation"], company_id=company.id, source_type="authentic",
            source_name=r["source_name"], source_url=r["source_url"],
            source_reference=reference_note(company.name, r["test_name"], r["topic"], r["source_name"]),
            verification_status="reviewed",  # answers checked when the set was written (see tests)
            answer_check=None,  # the source documents the topic, not this exact answer
            license_note=f"{AUTHENTIC_LABEL}. Original paraphrase; source linked for attribution.",
            similar_to=f"{r['test_name']} · {r['topic']}",
            tags=["authentic", f"company:{company.slug}"],
            generation_meta={"origin": "authentic seed", "source_confidence": r["source_confidence"]},
            batch_id=batch_id, is_active=batch_id is not None,
        )
        db.add(q)
        db.flush()
        # Link to the matching pattern-source row (same URL) so the UI shows "Pattern based on: ...".
        ps = db.scalar(select(PatternSource).where(PatternSource.company_id == company.id,
                                                   PatternSource.source_url == r["source_url"]))
        if ps is not None:
            db.add(QuestionPatternSource(question_id=q.id, pattern_source_id=ps.id))
        existing.add(r["question_text"])
        added += 1
    # UI/UX: the source states the answer itself, so the answer check is "published source".
    for r in authentic_ux_rows():
        if r["question_text"] in existing or r["company"] not in companies:
            continue
        company = companies[r["company"]]
        db.add(Question(
            question_text=r["question_text"], topic=r["topic"], difficulty=r["difficulty"], category=r["category"],
            question_type="mcq", options=r["options"], correct_option_index=r["correct_option_index"],
            explanation=r["explanation"], company_id=company.id, source_type="authentic",
            source_name=r["source_name"], source_url=r["source_url"],
            source_reference=ux_reference_note(r["topic"], r["source_name"]),
            verification_status="reviewed",
            answer_check="published_source",
            license_note=f"{AUTHENTIC_LABEL}. Original wording; answer source linked.",
            similar_to=f"{UX_TEST_NAME} · {r['topic']}",
            tags=["authentic", "ui-ux", f"company:{company.slug}"],
            generation_meta={"origin": "authentic ux seed", "source_confidence": r["source_confidence"],
                             "answer_source": {"title": r["source_name"], "url": r["source_url"]}},
            batch_id=batch_id, is_active=batch_id is not None,
        ))
        existing.add(r["question_text"])
        added += 1
    return added
