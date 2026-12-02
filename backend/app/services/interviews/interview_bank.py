# ===== Yeh file kya karti hai =====
# INTERVIEW question bank (MCQ question bank se alag tables: interview_questions / _batches / _uses).
#   - Har category (technical, hr, behavioural, managerial, ui_ux_design) ka apna ACTIVE batch.
#   - Har batch: 60% AI-generated + 40% authentic (source link wale) sawal.
#   - Sawal interview me poocha gaya = "used". Batch ke 90% sawal used -> us category ka NAYA batch:
#       batch ke bina-use wale sawal naye batch me chale jaate hain, used wale "retired" ho jaate hain,
#       authentic: reserve se (khatam ho to sabse purane retired wale wapas),
#       AI: naye GENERATE hote hain (NVIDIA LLM configured ho to LLM se, warna AI-written library / concept
#       templates se), phir bhi kam pade to sabse purane retired AI sawal.
#   - Interview me pehle woh sawal aate hain jo is user ne kabhi nahi dekhe; interview ke andar bhi 60:40 rakha jaata hai.

"""Interview question bank: per-category 60% AI / 40% authentic batches, regenerated at 90% usage."""

from __future__ import annotations

import logging
import random
import re
import threading

from app.db.connection import Database, Jsonb, open_database
from app.services.interviews.interview_bank_data import AI_WRITTEN, AUTHENTIC, SRC, TECH_CONCEPTS, TECH_PATTERNS
from prepforge_ai.providers import nvidia
from prepforge_ai.providers.text import content_words

logger = logging.getLogger("prepforge.interview_bank")

# batch size per category (60% AI, 40% authentic)
BATCH_SIZE = {"technical": 30, "hr": 15, "behavioural": 15, "managerial": 10, "ui_ux_design": 15}
CATEGORIES = tuple(BATCH_SIZE)
AI_RATIO = 0.6
THRESHOLD = 0.9
_LOCK_CLASS = 7011  # pg advisory lock namespace (one lock per category)
ASYNC_REBUILD = True  # tests set False to rebuild in the request


def text_key(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def split(size: int) -> tuple[int, int]:
    """(ai, authentic) counts for a batch of `size`: 60:40."""
    ai = round(size * AI_RATIO)
    return ai, size - ai


# ---------------------------------------------------------------- library

def _insert(db: Database, category: str, topic: str, difficulty: str, text: str, key_points: str, origin: str,
            source: tuple[str, str] | None = None, generated_by: str | None = None, status: str = "reserve") -> int | None:
    return db.fetch_value(
        """
        INSERT INTO interview_questions (category, topic, difficulty, question_text, text_key, key_points, origin,
            source_name, source_url, generated_by, status)
        VALUES (%(c)s, %(t)s, %(d)s, %(q)s, %(k)s, %(kp)s, %(o)s, %(sn)s, %(su)s, %(g)s, %(s)s)
        ON CONFLICT (text_key) DO NOTHING
        RETURNING id
        """,
        {"c": category, "t": topic, "d": difficulty, "q": text, "k": text_key(text), "kp": key_points, "o": origin,
         "sn": source[0] if source else None, "su": source[1] if source else None, "g": generated_by, "s": status},
    )


def seed_library(db: Database) -> dict:
    """Add the authentic library (reserve) and build the first batch of every category. Idempotent."""
    added = 0
    for category, topic, difficulty, text, kp, src in AUTHENTIC:
        if _insert(db, category, topic, difficulty, text, kp, "authentic", SRC[src]):
            added += 1
    built = [c for c in CATEGORIES if ensure_batch(db, c, commit=False)]
    db.commit()
    return {"interview_authentic_added": added, "interview_batches_built": len(built)}


def _existing_keys(db: Database) -> set[str]:
    return {r["text_key"] for r in db.fetch_all("SELECT text_key FROM interview_questions")}


def _generate_llm(category: str, count: int, avoid: list[str]) -> list[dict]:
    """New AI questions from the configured LLM. Raises nvidia.ProviderError when unavailable."""
    label = {"ui_ux_design": "UI/UX designer", "technical": "software engineering (CS fundamentals)"}.get(category, category)
    reply = nvidia.chat(
        [
            {"role": "system", "content": "You write interview questions for campus placement practice in India. "
             "Questions must be original, clear, answerable in 2-3 minutes by speaking (no code to type), and have "
             "one-sentence key points that describe a strong answer. Never ask to predict the output of code, and "
             "never ask anything whose correct answer depends on undefined, unspecified or compiler-specific "
             "behaviour. Every question must have one clearly correct line of answer. Return JSON only."},
            {"role": "user", "content": (
                f"Write {count} NEW {label} interview questions. Mix easy, medium and hard. Do not repeat or "
                f"paraphrase any of these existing questions:\n- " + "\n- ".join(avoid[:60]) +
                '\nReturn JSON: {"questions": [{"question": str, "topic": str, "difficulty": "easy"|"medium"|"hard", '
                '"key_points": str}]}'
            )},
        ],
        max_tokens=3000,
        temperature=0.8,
    )
    items = nvidia.extract_json(reply).get("questions") or []
    out = []
    for it in items:
        if not isinstance(it, dict) or not str(it.get("question", "")).strip():
            continue
        diff = it.get("difficulty") if it.get("difficulty") in ("easy", "medium", "hard") else "medium"
        out.append({"question": str(it["question"]).strip()[:500], "topic": str(it.get("topic") or category)[:80],
                    "difficulty": diff, "key_points": str(it.get("key_points") or "")[:1000]})
    return out


def _generate_offline(category: str, rng: random.Random) -> list[dict]:
    """AI-written material: concept x style templates (technical) or the AI-written library (other categories)."""
    if category == "technical":
        combos = [(t, c, kp, p) for t, c, kp in TECH_CONCEPTS for p in TECH_PATTERNS]
        rng.shuffle(combos)
        return [{"question": p.format(c=c), "topic": t, "difficulty": "medium" if i % 3 else "easy", "key_points": kp}
                for i, (t, c, kp, p) in enumerate(combos)]
    items = [{"question": q, "topic": t, "difficulty": d, "key_points": kp}
             for c, t, d, q, kp in AI_WRITTEN if c == category]
    rng.shuffle(items)
    return items


def _too_similar(text: str, others: list[set[str]]) -> bool:
    words = content_words(text)
    return any(words and o and len(words & o) / min(len(words), len(o)) >= 0.8 for o in others)


def generate_ai(db: Database, category: str, count: int, rng: random.Random) -> tuple[list[int], str]:
    """Create up to `count` NEW AI questions (status reserve). Returns (ids, generator name)."""
    if count <= 0:
        return [], "none"
    keys = _existing_keys(db)
    recent = [r["question_text"] for r in db.fetch_all(
        "SELECT question_text FROM interview_questions WHERE category = %(c)s ORDER BY id DESC LIMIT 200",
        {"c": category},
    )]
    seen_words = [content_words(t) for t in recent]
    candidates: list[dict] = []
    generator = "ai-library"
    try:
        candidates = _generate_llm(category, count + 4, recent)
        generator = "nvidia-llm"
    except (nvidia.ProviderError, ValueError, TypeError, AttributeError):  # no key, network, or bad JSON
        candidates = []
    if len(candidates) < count:  # no LLM (or it returned too few): the offline AI material fills the rest
        candidates += _generate_offline(category, rng)
    ids: list[int] = []
    for c in candidates:
        if len(ids) >= count:
            break
        if text_key(c["question"]) in keys or _too_similar(c["question"], seen_words):
            continue
        new_id = _insert(db, category, c["topic"], c["difficulty"], c["question"], c["key_points"], "ai_generated",
                         generated_by=generator if generator == "nvidia-llm" else "ai-library")
        if new_id:
            ids.append(new_id)
            keys.add(text_key(c["question"]))
            seen_words.append(content_words(c["question"]))
    return ids, generator


# ---------------------------------------------------------------- batches

def active_batch(db: Database, category: str) -> dict | None:
    return db.fetch_one(
        "SELECT * FROM interview_question_batches WHERE category = %(c)s AND status = 'active'", {"c": category},
    )


def batch_usage(db: Database, batch_id: int) -> tuple[int, int]:
    """(used questions, batch size) for a batch: used = asked in at least one interview while in this batch."""
    row = db.fetch_one(
        """
        SELECT (SELECT count(DISTINCT question_id) FROM interview_question_uses WHERE batch_id = %(b)s) AS used,
               size FROM interview_question_batches WHERE id = %(b)s
        """,
        {"b": batch_id},
    )
    return (row["used"] or 0, row["size"] or 0) if row else (0, 0)


def _take(db: Database, category: str, origin: str, status: str, count: int, exclude: set[int],
          order: str = "random()") -> list[int]:
    if count <= 0:
        return []
    rows = db.fetch_all(
        f"""
        SELECT id FROM interview_questions
        WHERE category = %(c)s AND origin = %(o)s AND status = %(s)s AND NOT (id = ANY(%(ex)s::int[]))
        ORDER BY {order} LIMIT %(n)s
        """,
        {"c": category, "o": origin, "s": status, "ex": sorted(exclude), "n": count},
    )
    return [r["id"] for r in rows]


def build_batch(db: Database, category: str, reason: str = "manual") -> dict:
    """Close the active batch of `category` (if any) and activate a new 60:40 batch. Caller commits."""
    db.execute("SELECT pg_advisory_xact_lock(%(k)s, %(c)s)", {"k": _LOCK_CLASS, "c": CATEGORIES.index(category)})
    rng = random.Random()
    old = active_batch(db, category)
    carry: dict[str, list[int]] = {"ai_generated": [], "authentic": []}
    if old:
        used = {r["question_id"] for r in db.fetch_all(
            "SELECT DISTINCT question_id FROM interview_question_uses WHERE batch_id = %(b)s", {"b": old["id"]},
        )}
        for r in db.fetch_all("SELECT id, origin FROM interview_questions WHERE batch_id = %(b)s AND status = 'active'",
                              {"b": old["id"]}):
            if r["id"] not in used:
                carry[r["origin"]].append(r["id"])  # never asked: goes into the next batch
        db.execute(
            "UPDATE interview_questions SET status = 'retired' WHERE batch_id = %(b)s AND id = ANY(%(u)s::int[])",
            {"b": old["id"], "u": sorted(used)},
        )
        db.execute(
            """
            UPDATE interview_question_batches SET status = 'completed', completed_at = now(), used_count = %(u)s
            WHERE id = %(b)s
            """,
            {"b": old["id"], "u": len(used)},
        )

    size = BATCH_SIZE[category]
    want_ai, want_auth = split(size)
    picked: dict[str, list[int]] = {}
    sources: dict[str, dict] = {}
    for origin, want in (("authentic", want_auth), ("ai_generated", want_ai)):
        ids = carry[origin][:want]
        from_carry = len(ids)
        ids += _take(db, category, origin, "reserve", want - len(ids), set(ids))
        from_reserve = len(ids) - from_carry
        generated = 0
        generator = None
        if origin == "ai_generated" and len(ids) < want:
            new, generator = generate_ai(db, category, want - len(ids), rng)
            ids += new
            generated = len(new)
        # authentic cannot be invented; AI that could not be generated: reuse the questions retired longest ago
        recycled = _take(db, category, origin, "retired", want - len(ids), set(ids),
                         order="last_used_at ASC NULLS FIRST, id")
        ids += recycled
        picked[origin] = ids
        sources[origin] = {"carried": from_carry, "reserve": from_reserve, "generated": generated,
                           "generator": generator, "recycled": len(recycled)}
    # carried questions that did not fit go back to the reserve
    leftover = [i for o in carry for i in carry[o] if i not in picked[o]]
    if leftover:
        db.execute("UPDATE interview_questions SET status = 'reserve', batch_id = NULL WHERE id = ANY(%(i)s::int[])",
                   {"i": leftover})

    number = (db.fetch_value("SELECT max(batch_number) FROM interview_question_batches WHERE category = %(c)s",
                             {"c": category}) or 0) + 1
    all_ids = picked["ai_generated"] + picked["authentic"]
    batch_id = db.fetch_value(
        """
        INSERT INTO interview_question_batches (category, batch_number, status, size_target, ai_ratio, threshold, size,
            ai_count, authentic_count, meta)
        VALUES (%(c)s, %(n)s, 'active', %(t)s, %(r)s, %(th)s, %(s)s, %(ai)s, %(au)s, %(m)s)
        RETURNING id
        """,
        {"c": category, "n": number, "t": size, "r": AI_RATIO, "th": THRESHOLD, "s": len(all_ids),
         "ai": len(picked["ai_generated"]), "au": len(picked["authentic"]),
         "m": Jsonb({"reason": reason, "sources": sources})},
    )
    db.execute(
        "UPDATE interview_questions SET status = 'active', batch_id = %(b)s WHERE id = ANY(%(i)s::int[])",
        {"b": batch_id, "i": all_ids},
    )
    logger.info("interview_batch_built", extra={"status": category, "batch_id": batch_id,
                                                "detail": f"#{number} ai={len(picked['ai_generated'])} "
                                                          f"authentic={len(picked['authentic'])} reason={reason}"})
    return {"category": category, "batch_number": number, "batch_id": batch_id, "size": len(all_ids),
            "ai": len(picked["ai_generated"]), "authentic": len(picked["authentic"]), "sources": sources}


def ensure_batch(db: Database, category: str, commit: bool = True) -> dict | None:
    """Build the first batch of a category if it has none. Returns the new batch, or None if one exists."""
    if active_batch(db, category):
        return None
    result = build_batch(db, category, reason="first batch")
    if commit:
        db.commit()
    return result


# ---------------------------------------------------------------- usage + automatic next batch

_running: set[str] = set()
_running_lock = threading.Lock()


def record_use(db: Database, question_id: int, user_id: int, session_id: int | None) -> None:
    """Mark a bank question as asked (caller commits), then start a new batch if this one is 90% used."""
    row = db.fetch_one("SELECT category, batch_id FROM interview_questions WHERE id = %(q)s", {"q": question_id})
    if row is None:
        return
    db.execute(
        """
        INSERT INTO interview_question_uses (question_id, batch_id, user_id, session_id)
        VALUES (%(q)s, %(b)s, %(u)s, %(s)s)
        """,
        {"q": question_id, "b": row["batch_id"], "u": user_id, "s": session_id},
    )
    db.execute(
        "UPDATE interview_questions SET times_used = times_used + 1, last_used_at = now() WHERE id = %(q)s",
        {"q": question_id},
    )
    if row["batch_id"]:
        used, size = batch_usage(db, row["batch_id"])
        if size and used / size >= THRESHOLD:
            _trigger(db, row["category"], row["batch_id"])


def _trigger(db: Database, category: str, batch_id: int) -> None:
    def work(own: Database) -> None:
        current = active_batch(own, category)
        if current and current["id"] == batch_id:  # nobody rebuilt it in the meantime
            build_batch(own, category, reason=f"{int(THRESHOLD * 100)}% of batch used")
        own.commit()

    if not ASYNC_REBUILD:
        db.commit()  # the use that crossed the threshold must be visible to the rebuild
        work(db)
        return
    with _running_lock:
        if category in _running:
            return
        _running.add(category)

    def run() -> None:
        try:
            with open_database() as own:
                work(own)
        except Exception:  # noqa: BLE001
            logger.exception("interview_batch_rebuild_failed")
        finally:
            with _running_lock:
                _running.discard(category)

    # LLM generation can take a while, so it runs in the background and never blocks the interview
    threading.Thread(target=run, name=f"interview-batch-{category}", daemon=True).start()


# ---------------------------------------------------------------- picking questions for an interview

def candidates(db: Database, categories: list[str], user_id: int, exclude: set[int], asked_origins: list[str],
               preferred_topic: str = "", difficulty: str = "medium", limit: int = 8,
               covered_topics: set[str] | None = None) -> list[dict]:
    """Active-batch questions for an interview: unseen by this user first, keeping the interview near 60:40."""
    for c in categories:
        ensure_batch(db, c)
    rows = db.fetch_all(
        """
        SELECT q.id, q.question_text, q.topic, q.difficulty, q.origin, q.source_name, q.source_url,
               (SELECT max(u.used_at) FROM interview_question_uses u
                WHERE u.question_id = q.id AND u.user_id = %(u)s) AS seen_at
        FROM interview_questions q
        WHERE q.category = ANY(%(c)s) AND q.status = 'active' AND NOT (q.id = ANY(%(ex)s::int[]))
        """,
        {"c": categories, "u": user_id, "ex": sorted(exclude)},
    )
    if not rows:
        return []
    # which origin should the next question have so this interview stays close to 60% AI / 40% authentic?
    n = len(asked_origins)
    want = "authentic" if asked_origins.count("authentic") < round((n + 1) * (1 - AI_RATIO)) else "ai_generated"
    random.shuffle(rows)
    unseen = [r for r in rows if r["seen_at"] is None]
    pool = unseen or sorted(rows, key=lambda r: r["seen_at"])  # everything seen: repeat the oldest first
    covered = {t.lower() for t in covered_topics or set()}
    pool.sort(key=lambda r: (
        r["seen_at"] is not None,
        (r["topic"] or "").lower() in covered,  # a topic not yet asked in this interview comes first
        r["origin"] != want,
        (r["topic"] or "").lower() != preferred_topic.lower(),
        r["difficulty"] != difficulty,
    ))
    return [
        {"question_id": r["id"], "question_text": r["question_text"], "topic": r["topic"],
         "difficulty": r["difficulty"], "origin": r["origin"], "source_name": r["source_name"],
         "source_url": r["source_url"]}
        for r in pool[:limit]
    ]


def get_question(db: Database, question_id: int) -> dict | None:
    return db.fetch_one(
        """
        SELECT id, category, topic, origin, source_name, source_url, key_points, batch_id, generated_by
        FROM interview_questions WHERE id = %(q)s
        """,
        {"q": question_id},
    )


# ---------------------------------------------------------------- report (admin)

def report(db: Database) -> list[dict]:
    out = []
    for c in CATEGORIES:
        b = active_batch(db, c)
        counts = db.fetch_one(
            """
            SELECT count(*) FILTER (WHERE status = 'reserve' AND origin = 'authentic') AS reserve_authentic,
                   count(*) FILTER (WHERE status = 'reserve' AND origin = 'ai_generated') AS reserve_ai,
                   count(*) FILTER (WHERE status = 'retired') AS retired,
                   count(*) AS total
            FROM interview_questions WHERE category = %(c)s
            """,
            {"c": c},
        )
        used, size = batch_usage(db, b["id"]) if b else (0, 0)
        out.append({
            "category": c,
            "batch_number": b["batch_number"] if b else None,
            "size": size,
            "ai": b["ai_count"] if b else 0,
            "authentic": b["authentic_count"] if b else 0,
            "used": used,
            "utilization": round(used / size, 3) if size else 0.0,
            "threshold": THRESHOLD,
            "batches_completed": db.fetch_value(
                "SELECT count(*) FROM interview_question_batches WHERE category = %(c)s AND status = 'completed'",
                {"c": c},
            ),
            **counts,
        })
    return out
