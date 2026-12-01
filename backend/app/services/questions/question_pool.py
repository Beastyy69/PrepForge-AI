# ===== Yeh file kya karti hai =====
# Har user ko ALAG questions:
#   - Template topics: har attempt ke liye naya variant (naye numbers/naam). Seed = user_id + attempt_id + position,
#     isliye baad me review ke liye wahi variant dobara ban sakta hai.
#   - AI pool topics: user ko pehle woh questions jo usne nahi dekhe (user_seen_questions). Poora pool dekh liya
#     tabhi repeat. Options ka order har user/attempt ke liye shuffle.

"""Per-user question variants, unseen-first pool selection and option shuffling."""

import hashlib
import logging
import random
from fractions import Fraction

from app.core.constants import ANSWER_CHECK_LABELS, OBJECTIVE_TYPES
from app.db.connection import Database
from app.db.records import QuestionRecord, Record
from app.repositories.companies import get_company
from app.repositories.questions import QUESTION_COLUMNS, fetch_questions
from app.core.config import settings
from app.services.questions.question_templates import TEMPLATES, generate_from_template, style_for

logger = logging.getLogger("prepforge.question_pool")


def make_seed(*parts) -> int:
    """Stable 31-bit seed from any parts (user id, attempt id, position...)."""
    digest = hashlib.sha256("|".join(str(p) for p in parts).encode()).digest()
    return int.from_bytes(digest[:4], "big") & 0x7FFFFFFF


def variant_seed(user_id: int, attempt_id: int | str, position: int) -> int:
    return make_seed("variant", user_id, attempt_id, position)


def is_template_topic(topic: str) -> bool:
    return topic in TEMPLATES


# ---------- template variants ----------

def build_variant(company_slug: str | None, topic: str, difficulty: str, seed: int) -> dict:
    """Seed se variant banao. Same seed => same question (review ke liye dobara ban sakta hai)."""
    rng = random.Random(seed)
    style = style_for(company_slug)
    g = generate_from_template(topic, difficulty, rng, style)
    snap = {
        "question_text": g.question_text,
        "topic": g.topic,
        "category": g.category,
        "difficulty": g.difficulty,
        "question_type": "mcq",
        "options": g.options,
        "correct_option_index": g.correct_option_index,
        "numeric_answer": None,
        "numeric_tolerance": None,
        "explanation": g.explanation,
        "source_type": "ai_generated",  # code-template variant (machine-generated)
        "source_url": None,
        "answer_check": "code_computed",
        "answer_check_label": ANSWER_CHECK_LABELS["code_computed"],
        "variant": {"template": topic, "seed": seed, "company": company_slug, "difficulty": difficulty},
    }
    # TCS NQT style: kuch answers type karke (numeric entry) - sirf jab answer poora number ho.
    if style.numeric_entry and isinstance(g.answer_value, Fraction) and g.answer_value.denominator == 1 \
            and rng.random() < 0.3:
        snap.update(question_type="numeric", options=None, correct_option_index=None,
                    numeric_answer=float(g.answer_value), numeric_tolerance=0.001)
        snap["question_text"] += "\n(Type the numeric answer.)"
    return snap


def rebuild_variant(variant: dict) -> dict:
    return build_variant(variant.get("company"), variant["template"], variant["difficulty"], variant["seed"])


# ---------- option shuffling ----------

def shuffled(options: list[str], correct: int | None, seed: int) -> tuple[list[str], int | None, list[int]]:
    """shown[i] = options[order[i]]. Lautata hai (shown options, shown correct index, order)."""
    order = list(range(len(options)))
    random.Random(seed).shuffle(order)
    shown = [options[i] for i in order]
    return shown, (order.index(correct) if correct is not None else None), order


def bank_option_seed(user_id: int, question_id: int, shuffle: int | None = None) -> int:
    """Option-order seed for the question bank / practice. `shuffle` = the bank's per-visit shuffle seed."""
    if shuffle is None:
        return make_seed("bank", user_id, question_id)
    return make_seed("bank", user_id, question_id, shuffle)


def user_order(user_id: int, question_id: int, n: int, shuffle: int | None = None) -> list[int]:
    """Question bank ke liye user ka option order (same user + same shuffle seed => same order)."""
    order = list(range(n))
    random.Random(bank_option_seed(user_id, question_id, shuffle)).shuffle(order)
    return order


BANK_SIZE = 50  # a candidate sees at most this many questions in the question bank


def bank_selection(rows: list[dict], user_id: int, size: int = BANK_SIZE, shuffle: int | None = None,
                   seen: set[int] | None = None) -> list[int]:
    """Question bank ke liye har user ka apna scrambled set (max `size`).

    rows: matching questions as {"id", "source_type"}. Authentic and AI-generated questions are shuffled separately
    with a per-user seed and then interleaved (authentic, AI, authentic, ...), so every user gets a different mix of
    both. When one kind runs out the other fills the rest. Same user + same filters + same `shuffle` => same order
    (stable paging). The client sends a new `shuffle` seed on every visit / "Shuffle" click, so the bank reshuffles.
    `seen`: questions this user already saw or answered anywhere (bank, practice, tests) - they go to the back.
    """
    seen = seen or set()
    rng = random.Random(make_seed("bank-list", user_id) if shuffle is None else make_seed("bank-list", user_id, shuffle))
    groups: dict[str, list[int]] = {"authentic": [], "ai_generated": []}
    for r in sorted(rows, key=lambda r: r["id"]):  # sort first so the shuffle does not depend on DB row order
        groups.setdefault(r["source_type"], []).append(r["id"])
    for ids in groups.values():
        rng.shuffle(ids)
        ids.sort(key=lambda i: i in seen)  # stable: unseen first (still shuffled), already-seen at the back
    lanes = [ids for ids in groups.values() if ids]
    rng.shuffle(lanes)  # some users start with an authentic question, some with an AI one
    out: list[int] = []
    fresh = [[i for i in ids if i not in seen] for ids in lanes]
    old = [[i for i in ids if i in seen] for ids in lanes]
    for part in (fresh, old):  # interleave unseen questions first, then the seen ones
        pos = [0] * len(part)
        while len(out) < size and any(pos[k] < len(ids) for k, ids in enumerate(part)):
            for k, ids in enumerate(part):
                if pos[k] < len(ids) and len(out) < size:
                    out.append(ids[pos[k]])
                    pos[k] += 1
    return out


def question_snapshot(q: QuestionRecord, seed: int) -> dict:
    """Pool question ki attempt copy - options shuffled, order saved (admin fix ke baad rescore ke liye)."""
    snap = {
        "question_id": q.id,
        "question_text": q.question_text,
        "topic": q.topic,
        "category": q.category,
        "difficulty": q.difficulty,
        "question_type": q.question_type,
        "options": q.options,
        "correct_option_index": q.correct_option_index,
        "numeric_answer": q.numeric_answer,
        "numeric_tolerance": q.numeric_tolerance,
        "explanation": q.explanation,
        "source_type": q.source_type,
        "source_url": q.source_url,
        "answer_check": q.answer_check,
        "answer_check_label": q.answer_check_label,
        "answer_source": q.answer_source,
        "pattern_basis": q.pattern_basis,
    }
    if q.question_type == "mcq" and q.options:
        shown, idx, order = shuffled(q.options, q.correct_option_index, seed)
        snap.update(options=shown, correct_option_index=idx, option_order=order)
    return snap


# ---------- unseen-first selection ----------

# Questions that may be given in tests/practice: objective (mcq/numeric), in the ACTIVE batch
# (is_active), with a company, not rejected, not hidden.
VISIBLE_POOL_WHERE = """
    q.question_type = ANY(%(objective_types)s)
    AND q.is_active
    AND q.company_id IS NOT NULL
    AND q.verification_status <> 'rejected'
    AND q.is_hidden = false
"""


def seen_ids(db: Database, user_id: int, ids: list[int]) -> set[int]:
    if not ids:
        return set()
    rows = db.fetch_all(
        "SELECT question_id FROM user_seen_questions WHERE user_id = %(user_id)s AND question_id = ANY(%(ids)s)",
        {"user_id": user_id, "ids": list(ids)},
    )
    return {r["question_id"] for r in rows}


# "Used" (batch utilization): question kisi test me diya gaya YA bank/topic practice me kisi ne answer kiya.
# Batches aur selection dono isi ek definition ko use karte hain (q = questions table ka alias).
USED_SQL = """(EXISTS (SELECT 1 FROM attempt_items ai WHERE ai.question_id = q.id)
               OR EXISTS (SELECT 1 FROM practice_answers pa WHERE pa.question_id = q.id))"""


def served_ids(db: Database, ids: list[int]) -> set[int]:
    """Questions already used by ANY user: given in an attempt or answered in bank/practice (batch utilization)."""
    if not ids:
        return set()
    rows = db.fetch_all(
        f"SELECT q.id FROM questions AS q WHERE q.id = ANY(%(ids)s) AND {USED_SQL}", {"ids": list(ids)}
    )
    return {r["id"] for r in rows}


def record_practice_answer(db: Database, user_id: int, question_id: int | None, context: str, topic: str,
                           category: str, is_correct: bool) -> None:
    """Bank / topic practice answer save karo (analytics + 'used'). Pool question ho to seen bhi mark karo."""
    db.execute(
        """
        INSERT INTO practice_answers (user_id, question_id, context, topic, category, is_correct)
        VALUES (%(u)s, %(q)s, %(c)s, %(t)s, %(cat)s, %(ok)s)
        """,
        {"u": user_id, "q": question_id, "c": context, "t": topic, "cat": category, "ok": is_correct},
    )
    if question_id is not None:
        mark_seen(db, user_id, [question_id], context)


def my_practice_state(db: Database, user_id: int, ids: list[int]) -> dict[int, dict]:
    """{question_id: {"seen": bool, "last_result": bool | None}} for the question bank cards."""
    if not ids:
        return {}
    out = {i: {"seen": False, "last_result": None} for i in ids}
    for i in seen_ids(db, user_id, ids):
        out[i]["seen"] = True
    rows = db.fetch_all(
        """
        SELECT DISTINCT ON (question_id) question_id, is_correct
        FROM practice_answers
        WHERE user_id = %(u)s AND question_id = ANY(%(ids)s)
        ORDER BY question_id, answered_at DESC, id DESC
        """,
        {"u": user_id, "ids": list(ids)},
    )
    for r in rows:
        out[r["question_id"]].update(seen=True, last_result=r["is_correct"])
    return out


def _unused_first(db: Database, items: list[QuestionRecord], rng: random.Random) -> list[QuestionRecord]:
    """Shuffle, then globally-unused questions of the batch before already-served ones."""
    items = list(items)
    rng.shuffle(items)
    used = served_ids(db, [q.id for q in items])
    return [q for q in items if q.id not in used] + [q for q in items if q.id in used]


def pick_unseen(db: Database, user_id: int, pool: list[QuestionRecord], n: int, rng: random.Random,
                exclude: set[int]) -> list[QuestionRecord]:
    """Order: not seen by this user AND unused by everyone -> not seen by this user -> (pool exhausted) seen.

    Poora pool dekh liya ho tabhi us pool ka 'seen' reset karke repeat - aur woh fallback log hota hai.
    """
    pool = [q for q in dict.fromkeys(pool) if q.id not in exclude]  # dict.fromkeys: no duplicates
    if not pool or n <= 0:
        return []
    seen = seen_ids(db, user_id, [q.id for q in pool])
    unseen = _unused_first(db, [q for q in pool if q.id not in seen], rng)
    picked = unseen[:n]
    if len(picked) < n:
        logger.info("pool_fallback_seen", extra={"user_id": user_id, "wanted": n, "unseen": len(picked),
                                                 "pool": len(pool)})
        # Pool khatam - is pool ke seen rows hatao (naya round), baaki dekhe hue me se do.
        db.execute(
            "DELETE FROM user_seen_questions WHERE user_id = %(user_id)s AND question_id = ANY(%(ids)s)",
            {"user_id": user_id, "ids": [q.id for q in pool]},
        )
        rest = _unused_first(db, [q for q in pool if q not in picked], rng)
        picked += rest[: n - len(picked)]
    return picked


def authentic_target(n: int) -> int:
    """How many of n questions should be authentic (30% by default)."""
    return round(n * (1 - settings.question_pool_ai_ratio))


def pick_mixed(db: Database, user_id: int, pool: list[QuestionRecord], n: int, rng: random.Random,
               exclude: set[int], authentic_wanted: int | None = None) -> list[QuestionRecord]:
    """Pick n with ~30% authentic / ~70% AI (unseen-first inside each). A short side is filled by the other."""
    pool = [q for q in dict.fromkeys(pool) if q.id not in exclude]
    authentic = [q for q in pool if q.source_type == "authentic"]
    ai = [q for q in pool if q.source_type != "authentic"]
    want_auth = authentic_target(n) if authentic_wanted is None else authentic_wanted
    picked = pick_unseen(db, user_id, authentic, min(want_auth, n), rng, exclude)
    taken = exclude | {q.id for q in picked}
    picked += pick_unseen(db, user_id, ai, n - len(picked), rng, taken)
    if len(picked) < n:  # AI side short -> more authentic
        taken = exclude | {q.id for q in picked}
        picked += pick_unseen(db, user_id, authentic, n - len(picked), rng, taken)
    if len(picked) < n:
        logger.info("pool_fallback_short", extra={"user_id": user_id, "wanted": n, "got": len(picked)})
    return picked


def mark_seen(db: Database, user_id: int, question_ids: list[int], context: str) -> None:
    if not question_ids:
        return
    # "Upsert": insert one row per question; if the (user, question) row already exists
    # (ON CONFLICT on the primary key), update its seen_at and context instead.
    # unnest(list) turns the Python list into rows, so all questions are saved in one statement.
    db.execute(
        """
        INSERT INTO user_seen_questions (user_id, question_id, context)
        SELECT %(user_id)s, question_id, %(context)s
        FROM unnest(%(ids)s::int[]) AS question_id
        ON CONFLICT (user_id, question_id)
        DO UPDATE SET seen_at = now(), context = EXCLUDED.context
        """,
        {"user_id": user_id, "context": context, "ids": sorted(set(question_ids))},
    )


def topic_pool(db: Database, topic: str, company_id: int | None, category: str | None = None) -> list[QuestionRecord]:
    # "%(x)s IS NULL OR ..." = optional filter: when no value is given, the condition is simply true.
    return fetch_questions(
        db,
        f"""
        SELECT {QUESTION_COLUMNS}
        FROM questions AS q
        WHERE {VISIBLE_POOL_WHERE}
          AND lower(q.topic) = %(topic)s
          AND (%(company_id)s::int IS NULL OR q.company_id = %(company_id)s)
          AND (%(category)s::text IS NULL OR q.category = %(category)s)
        ORDER BY q.id
        """,
        {"objective_types": list(OBJECTIVE_TYPES), "topic": topic.lower(), "company_id": company_id,
         "category": category or None},
    )


def category_pool(db: Database, category: str, difficulty: str | None) -> list[QuestionRecord]:
    """Visible objective questions of one category (optionally one difficulty), ordered by id."""
    return fetch_questions(
        db,
        f"""
        SELECT {QUESTION_COLUMNS}
        FROM questions AS q
        WHERE {VISIBLE_POOL_WHERE}
          AND q.category = %(category)s
          AND (%(difficulty)s::text IS NULL OR q.difficulty = %(difficulty)s)
        ORDER BY q.id
        """,
        {"objective_types": list(OBJECTIVE_TYPES), "category": category, "difficulty": difficulty or None},
    )


def company_by_id(db: Database, company_id: int | None) -> Record | None:
    return get_company(db, company_id) if company_id else None
