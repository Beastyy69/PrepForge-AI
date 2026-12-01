# ===== Yeh file kya karti hai =====
# Company + topic practice: "agla question do".
#   - Template topic -> naya variant (seed client ko milta hai; check ke waqt server dobara banata hai)
#   - Baaki topics  -> user ka UNSEEN pool question (options user ke liye shuffled), dekha hua mark hota hai
#   GET  /practice/next?company=tcs&topic=Percentages
#   POST /practice/check

"""Per-user practice: fresh template variants and unseen pool questions."""

import random
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field, model_validator

from app.api.deps import CurrentUser
from app.api.deps import DB
from app.core.errors import AppError, not_found
from app.db.records import Record
from app.repositories.companies import get_company_by_slug
from app.repositories.questions import get_question
from app.services.questions import hints
from app.services.questions import question_pool as pool
from app.services.assessments import scoring
from app.services.questions.question_generation import find_topic

router = APIRouter(prefix="/practice", tags=["practice"])


def _company(db, slug: str) -> Record:
    c = get_company_by_slug(db, slug)
    if c is None:
        raise not_found("Company")
    return c


def _public_snapshot(snap: dict) -> dict:
    hidden = {"correct_option_index", "numeric_answer", "numeric_tolerance", "explanation", "option_order"}
    return {k: v for k, v in snap.items() if k not in hidden}


@router.get("/next")
def next_question(
    company: str, topic: str, db: DB, user: CurrentUser,
    difficulty: Literal["easy", "medium", "hard"] = "medium",
):
    c = _company(db, company)
    found = find_topic(c, topic)
    if found is None:
        raise AppError(422, "unknown_topic", f"'{topic}' is not in {c.name}'s topic map")
    test = (c.topic_map or {}).get("test_name") or c.name
    if pool.is_template_topic(found["topic"]):
        seed = random.SystemRandom().randint(1, 2**31 - 1)
        snap = pool.build_variant(c.slug, found["topic"], difficulty, seed)
        from app.services.questions.question_generation import pattern_sources_for

        basis = [{"source_title": p.source_title, "source_url": p.source_url, "confidence": p.confidence,
                  "test_name": test, "topic": p.topic or found["topic"]}
                 for p in pattern_sources_for(db, c, found["topic"], found["section"])]
        return {"kind": "variant", "variant": snap["variant"], "pattern_basis": basis, **_public_snapshot(snap)}
    candidates = pool.topic_pool(db, found["topic"], c.id)
    picked = pool.pick_unseen(db, user.id, candidates, 1, random.Random(), set())
    if not picked:
        raise AppError(404, "pool_empty", f"No questions for {found['topic']} yet. Ask an admin to generate the pool.")
    q = picked[0]
    pool.mark_seen(db, user.id, [q.id], "practice")
    db.commit()
    snap = pool.question_snapshot(q, pool.make_seed("bank", user.id, q.id))
    unseen_left = len([x for x in candidates if x.id not in pool.seen_ids(db, user.id, [y.id for y in candidates])])
    return {"kind": "pool", "pool_size": len(candidates), "unseen_left": unseen_left, **_public_snapshot(snap)}


class CheckIn(BaseModel):
    question_id: int | None = None
    variant: dict | None = None  # {"template", "seed", "company", "difficulty"} from /practice/next
    selected_option: int | None = Field(default=None, ge=0)
    numeric_response: float | None = Field(default=None, allow_inf_nan=False)

    @model_validator(mode="after")
    def one(self):
        if (self.question_id is None) == (self.variant is None):
            raise ValueError("Provide either question_id or variant")
        return self


@router.post("/check")
def check(body: CheckIn, db: DB, user: CurrentUser):
    if body.variant is not None:
        v = body.variant
        try:
            snap = pool.build_variant(v.get("company"), str(v["template"]), str(v["difficulty"]), int(v["seed"]))
        except (KeyError, ValueError, TypeError) as exc:
            raise AppError(422, "validation_error", "Invalid variant") from exc
    else:
        q = get_question(db, body.question_id)
        if q is None or q.is_hidden or q.verification_status == "rejected":
            raise not_found("Question")
        snap = pool.question_snapshot(q, pool.make_seed("bank", user.id, q.id))
    correct = scoring.is_correct(scoring.key_from_snapshot(snap), body.selected_option, body.numeric_response)
    if correct is None:  # no answer given -> never reveal the key
        raise AppError(422, "validation_error", "Choose an option or enter an answer first")
    if body.variant is None:
        hints.unlock(db, user.id, q.id)
    # Har answer save: analytics ka "Practice" block + pool question "used" (batch utilization).
    pool.record_practice_answer(db, user.id, None if body.variant is not None else q.id, "practice",
                                snap["topic"], snap["category"], bool(correct))
    db.commit()
    if body.variant is None:
        from app.services.questions import batches

        try:
            batches.maybe_trigger(db)
        except Exception:  # noqa: BLE001 - pool bookkeeping must never break answering
            pool.logger.exception("batch_trigger_failed")
    return {
        "is_correct": bool(correct),
        "correct_option_index": snap.get("correct_option_index"),
        "numeric_answer": snap.get("numeric_answer"),
        "explanation": snap.get("explanation"),
        "answer_check_label": snap.get("answer_check_label"),
        "answer_source": snap.get("answer_source"),
    }
