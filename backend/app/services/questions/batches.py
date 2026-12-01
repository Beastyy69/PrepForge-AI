# ===== Yeh file kya karti hai =====
# Question pool ka batch lifecycle.
#   - "Utilized" = question kisi test me mila YA bank/topic practice me answer hua (question_pool.USED_SQL).
#   - Ek time pe ek hi ACTIVE batch. Har question ek-ek karke replace NAHI hota.
#   - Active batch ka utilization >= threshold (default 90%) -> naya batch (default 675 questions, 70% AI / 30% authentic).
#   - Naya batch: (1) purane batch ke kabhi-na-diye questions, (2) reserve (kabhi active nahi hue),
#     (3) AI generator se naye (agar configured), (4) authentic library ke bache hue questions,
#     (5) authentic kam pade to naye authentic (pattern-based, auto-generated; QUESTION_BATCH_GENERATE_AUTHENTIC):
#         sirf woh topics jinhe company ka official / multiple_reports source naam se list kare, aur answer pakka
#         ho (code calculate / code chala ke / published source) - "2 AI solves agree" authentic ke liye kaafi nahi.
#     Pichle batches ke questions (ya unke near-duplicate) dobara nahi aate.
#   - Do generation jobs ek saath nahi chal sakte (PostgreSQL advisory lock).
#   - Har kaam question_pool_audit me log hota hai.

"""Batch-based question pool lifecycle: utilization, rebalancing, next-batch generation, reporting."""

import logging
import math
import re
import threading
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from app.core.config import settings
from app.db.connection import Database, Jsonb, open_database
from app.services.questions.question_pool import USED_SQL
from prepforge_ai.providers.text import content_words

logger = logging.getLogger("prepforge.question_pool")

LOCK_KEY = 675_070_030  # pg advisory lock id for batch generation (any constant bigint)
# Pehle yeh wale AI questions active rehte hain (answer check jitna pakka, utna upar).
CHECK_RANK = {"admin_verified": 0, "code_computed": 1, "code_executed": 1, "published_source": 2, "ai_checked": 3}
MIN_BATCH_FRACTION = 0.2  # naya batch isse chhota bane to activate nahi karte


# ---------------------------------------------------------------- helpers

def audit(db: Database, action: str, status: str, message: str, batch_id: int | None = None,
          details: dict | None = None) -> None:
    db.execute(
        """
        INSERT INTO question_pool_audit (batch_id, action, status, message, details)
        VALUES (%(batch_id)s, %(action)s, %(status)s, %(message)s, %(details)s)
        """,
        {"batch_id": batch_id, "action": action, "status": status, "message": message[:2000],
         "details": Jsonb(details) if details is not None else None},
    )
    logger.info("question_pool_%s", action, extra={"status": status, "batch_id": batch_id, "detail": message[:200]})


def active_batch(db: Database) -> dict | None:
    return db.fetch_one("SELECT * FROM question_batches WHERE status = 'active'")


def ai_target(size: int, ratio: float | None = None) -> int:
    return round(size * (settings.question_pool_ai_ratio if ratio is None else ratio))


def utilization(db: Database, batch_id: int) -> dict:
    """{size, served, utilization}: served = batch questions used anywhere (test, bank or topic practice)."""
    row = db.fetch_one(
        f"""
        SELECT count(*) AS size,
               count(*) FILTER (WHERE {USED_SQL}) AS served
        FROM questions q
        WHERE q.batch_id = %(batch_id)s
          AND q.question_type IN ('mcq', 'numeric')
        """,
        {"batch_id": batch_id},
    )
    size, served = row["size"] or 0, row["served"] or 0
    return {"size": size, "served": served, "utilization": (served / size) if size else 0.0}


def _numbers(text: str) -> list[str]:
    return sorted(re.findall(r"\d+(?:\.\d+)?", text))


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


class NearDuplicateIndex:
    """Exact-normalised or >=80% content-word overlap with the same numbers = near duplicate."""

    def __init__(self, texts: list[str] = ()) -> None:
        self.exact: set[str] = set()
        self.by_numbers: dict[tuple, list[set[str]]] = defaultdict(list)
        for t in texts:
            self.add(t)

    def add(self, text: str) -> None:
        self.exact.add(_norm(text))
        self.by_numbers[tuple(_numbers(text))].append(content_words(text))

    def contains(self, text: str) -> bool:
        if _norm(text) in self.exact:
            return True
        words = content_words(text)
        if not words:
            return False
        for other in self.by_numbers.get(tuple(_numbers(text)), []):
            if other and len(words & other) / len(words | other) >= 0.8:
                return True
        return False


# ---------------------------------------------------------------- rebalance (curate the active batch)

@dataclass
class RebalanceResult:
    batch_id: int
    activated: int = 0
    moved_to_reserve: int = 0
    per_company: dict = field(default_factory=dict)


def _pick_diverse(rows: list[dict], n: int) -> list[dict]:
    """n rows, round-robin over (topic, difficulty) so every company keeps topic diversity."""
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for r in rows:
        groups[(r["topic"].lower(), r["difficulty"])].append(r)
    for g in groups.values():
        # served first (they count towards utilization), then strongest answer check, then oldest
        g.sort(key=lambda r: (not r["served"], CHECK_RANK.get(r["answer_check"] or "", 9), r["id"]))
    order = sorted(groups, key=lambda k: (k[0], k[1]))
    picked: list[dict] = []
    while len(picked) < n and any(groups[k] for k in order):
        for k in order:
            if groups[k] and len(picked) < n:
                picked.append(groups[k].pop(0))
    return picked


def rebalance(db: Database, ratio: float | None = None) -> RebalanceResult:
    """Make the ACTIVE batch ~70% AI / 30% authentic per company. Extra AI questions -> reserve.

    Nothing is deleted. Authentic questions all stay active (they are the scarce part).
    Subjective interview questions always stay active (interview rooms need them).
    Served questions are preferred to stay active, so the reserve only holds never-served questions.
    """
    ratio = settings.question_pool_ai_ratio if ratio is None else ratio
    batch = active_batch(db)
    if batch is None:
        batch = create_batch(db, status="active", origin="rebalance")
    bid = batch["id"]
    # Questions with no batch that are active (e.g. inserted by older code) belong to the active batch.
    db.execute("UPDATE questions SET batch_id = %(b)s WHERE batch_id IS NULL AND is_active", {"b": bid})
    rows = db.fetch_all(
        f"""
        SELECT q.id, q.company_id, q.topic, q.difficulty, q.source_type, q.question_type, q.answer_check,
               q.is_active, q.batch_id,
               {USED_SQL} AS served
        FROM questions q
        WHERE q.verification_status <> 'rejected' AND q.is_hidden = false
          AND (q.batch_id = %(b)s OR (q.batch_id IS NULL AND NOT q.is_active))
        """,
        {"b": bid},
    )
    by_company: dict[int, list[dict]] = defaultdict(list)
    for r in rows:
        by_company[r["company_id"]].append(r)
    keep: set[int] = set()
    result = RebalanceResult(batch_id=bid)
    for company_id, items in by_company.items():
        authentic = [r for r in items if r["source_type"] == "authentic"]
        subjective_ai = [r for r in items if r["source_type"] == "ai_generated" and r["question_type"] == "subjective"]
        objective_ai = [r for r in items if r["source_type"] == "ai_generated" and r["question_type"] != "subjective"]
        keep |= {r["id"] for r in authentic + subjective_ai}
        if authentic:
            want_ai = max(0, math.floor(len(authentic) * ratio / (1 - ratio) + 0.5) - len(subjective_ai))
        else:
            want_ai = len(objective_ai)  # no authentic yet for this company: keep it usable, flag in the report
        chosen = _pick_diverse(objective_ai, want_ai)
        keep |= {r["id"] for r in chosen}
        result.per_company[company_id] = {
            "authentic": len(authentic), "ai": len(subjective_ai) + len(chosen),
            "reserve": len(objective_ai) - len(chosen),
        }
    # Overall 70/30 comes first: if some companies are short of AI questions, top up from other companies'
    # spare AI questions (round-robin across companies) so the whole pool still reaches the target.
    total_auth = sum(1 for r in rows if r["source_type"] == "authentic")
    want_total_ai = math.floor(total_auth * ratio / (1 - ratio) + 0.5)
    have_ai = sum(1 for r in rows if r["id"] in keep and r["source_type"] == "ai_generated")
    if have_ai < want_total_ai:
        spare = defaultdict(list)
        for r in rows:
            if r["id"] not in keep and r["source_type"] == "ai_generated" and r["question_type"] != "subjective":
                spare[r["company_id"]].append(r)
        queues = {cid: _pick_diverse(items, len(items)) for cid, items in spare.items()}
        need = want_total_ai - have_ai
        while need > 0 and any(queues.values()):
            for cid in sorted(queues, key=lambda c: -len(queues[c])):
                if queues[cid] and need > 0:
                    r = queues[cid].pop(0)
                    keep.add(r["id"])
                    result.per_company[cid]["ai"] += 1
                    result.per_company[cid]["reserve"] -= 1
                    need -= 1
    to_reserve = [r["id"] for r in rows if r["id"] not in keep and (r["is_active"] or r["batch_id"] == bid)]
    to_activate = [r["id"] for r in rows if r["id"] in keep and (not r["is_active"] or r["batch_id"] != bid)]
    if to_reserve:
        db.execute("UPDATE questions SET is_active = false, batch_id = NULL WHERE id = ANY(%(ids)s)", {"ids": to_reserve})
    if to_activate:
        db.execute("UPDATE questions SET is_active = true, batch_id = %(b)s WHERE id = ANY(%(ids)s)",
                   {"ids": to_activate, "b": bid})
    result.activated, result.moved_to_reserve = len(to_activate), len(to_reserve)
    _snapshot_counts(db, bid)
    audit(db, "rebalance", "ok", f"Activated {len(to_activate)}, moved {len(to_reserve)} to reserve", bid,
          {"per_company": {str(k): v for k, v in result.per_company.items()}})
    return result


def create_batch(db: Database, status: str = "building", origin: str = "next-batch") -> dict:
    number = (db.fetch_value("SELECT max(batch_number) FROM question_batches") or 0) + 1
    return db.fetch_one(
        """
        INSERT INTO question_batches (batch_number, status, size_target, target_ai_ratio, utilization_threshold,
                                      activated_at, meta)
        VALUES (%(n)s, %(status)s, %(size)s, %(ratio)s, %(threshold)s,
                CASE WHEN %(status)s = 'active' THEN now() END, %(meta)s)
        RETURNING *
        """,
        {"n": number, "status": status, "size": settings.question_batch_size, "ratio": settings.question_pool_ai_ratio,
         "threshold": settings.question_batch_threshold, "meta": Jsonb({"origin": origin})},
    )


def _snapshot_counts(db: Database, batch_id: int) -> None:
    db.execute(
        """
        UPDATE question_batches b SET
            size = s.size, ai_count = s.ai, authentic_count = s.auth
        FROM (
            SELECT count(*) AS size,
                   count(*) FILTER (WHERE source_type = 'ai_generated') AS ai,
                   count(*) FILTER (WHERE source_type = 'authentic') AS auth
            FROM questions WHERE batch_id = %(b)s
        ) s
        WHERE b.id = %(b)s
        """,
        {"b": batch_id},
    )


# ---------------------------------------------------------------- next batch

@dataclass
class NextBatchResult:
    status: str  # skipped | locked | created | failed
    message: str
    batch_id: int | None = None
    details: dict = field(default_factory=dict)


def _try_lock(db: Database) -> bool:
    return bool(db.fetch_value("SELECT pg_try_advisory_lock(%(k)s)", {"k": LOCK_KEY}))


def _unlock(db: Database) -> None:
    db.fetch_value("SELECT pg_advisory_unlock(%(k)s)", {"k": LOCK_KEY})


def should_generate(db: Database) -> tuple[bool, dict]:
    batch = active_batch(db)
    if batch is None:
        return True, {"reason": "no active batch"}
    u = utilization(db, batch["id"])
    u["threshold"] = settings.question_batch_threshold
    u["batch_number"] = batch["batch_number"]
    return u["utilization"] >= settings.question_batch_threshold, u


def _company_targets(db: Database, batch_id: int | None, size: int) -> dict[int, dict]:
    """Per-company AI/authentic targets for the new batch: same company share as the current batch."""
    rows = db.fetch_all(
        """
        SELECT c.id AS company_id, count(q.id) AS n
        FROM companies c LEFT JOIN questions q ON q.company_id = c.id AND q.batch_id = %(b)s
        GROUP BY c.id ORDER BY c.id
        """,
        {"b": batch_id},
    )
    total = sum(r["n"] for r in rows)
    shares = {r["company_id"]: (r["n"] / total if total else 1 / max(1, len(rows))) for r in rows}
    out = {}
    for cid, share in shares.items():
        n = round(size * share)
        out[cid] = {"ai": ai_target(n), "authentic": n - ai_target(n)}
    return out


def next_batch(db: Database, *, force: bool = False, generate_ai: bool | None = None, progress=print) -> NextBatchResult:
    """Create + activate the next batch if the active one reached the utilization threshold.

    Safe to call often: it returns 'skipped' below the threshold and 'locked' while another run is busy.
    """
    if not _try_lock(db):
        return NextBatchResult("locked", "Another batch generation is already running")
    try:
        return _next_batch_locked(db, force=force, progress=progress,
                                  generate_ai=settings.question_batch_generate_ai if generate_ai is None else generate_ai)
    finally:
        _unlock(db)


def _next_batch_locked(db: Database, *, force: bool, generate_ai: bool, progress) -> NextBatchResult:
    ok, info = should_generate(db)
    current = active_batch(db)
    if not ok and not force:
        msg = (f"Batch {info['batch_number']} utilization {info['utilization']:.1%} is below the "
               f"{info['threshold']:.0%} threshold - no new batch")
        audit(db, "evaluate", "skipped", msg, current["id"] if current else None, info)
        db.commit()
        return NextBatchResult("skipped", msg, current["id"] if current else None, info)
    if db.fetch_value("SELECT count(*) FROM question_batches WHERE status = 'building'"):
        return NextBatchResult("locked", "A batch is already being built")

    size = settings.question_batch_size
    new = create_batch(db, status="building")
    bid = new["id"]
    audit(db, "next_batch", "started", f"Building batch {new['batch_number']} (target {size})", bid, info)
    db.commit()
    targets = _company_targets(db, current["id"] if current else None, size)

    # Everything that was ever in a batch and served, plus all earlier batch members -> must not repeat.
    previous = [r["question_text"] for r in db.fetch_all(
        f"""
        SELECT question_text FROM questions q
        WHERE q.batch_id IS NOT NULL AND q.batch_id <> %(new)s
          AND ({USED_SQL}
               OR q.batch_id IN (SELECT id FROM question_batches WHERE status = 'completed'))
        """,
        {"new": bid},
    )]
    seen_index = NearDuplicateIndex(previous)

    # Candidates: never-served questions of the current batch + the reserve (never active).
    candidates = db.fetch_all(
        f"""
        SELECT q.id, q.company_id, q.topic, q.difficulty, q.source_type, q.question_type, q.answer_check,
               q.question_text, false AS served
        FROM questions q
        WHERE q.verification_status <> 'rejected' AND q.is_hidden = false
          AND NOT {USED_SQL}
          AND ((%(cur)s::int IS NOT NULL AND q.batch_id = %(cur)s) OR (q.batch_id IS NULL AND NOT q.is_active))
        ORDER BY q.id
        """,
        {"cur": current["id"] if current else None},
    )
    chosen: list[int] = []
    rejected_dupes = 0
    by_company_source: dict[tuple, list[dict]] = defaultdict(list)
    for r in candidates:
        if seen_index.contains(r["question_text"]):
            rejected_dupes += 1
            continue
        seen_index.add(r["question_text"])
        by_company_source[(r["company_id"], r["source_type"])].append(r)
    have = Counter()
    for cid, t in targets.items():
        for source, key in (("ai_generated", "ai"), ("authentic", "authentic")):
            picked = _pick_diverse(by_company_source.get((cid, source), []), t[key])
            chosen += [p["id"] for p in picked]
            have[(cid, key)] = len(picked)
    # Second pass: spare capacity (a company had too few candidates) is filled from any company's leftovers.
    taken = set(chosen)
    for source, total in (("ai_generated", ai_target(size)), ("authentic", size - ai_target(size))):
        short = total - sum(n for (cid, key), n in have.items() if key == ("ai" if source == "ai_generated" else "authentic"))
        leftovers = [r for (cid, s), rows in by_company_source.items() if s == source for r in rows if r["id"] not in taken]
        extra = _pick_diverse(leftovers, max(0, short))
        chosen += [p["id"] for p in extra]
        taken |= {p["id"] for p in extra}
    if chosen:
        db.execute("UPDATE questions SET batch_id = %(b)s, is_active = false WHERE id = ANY(%(ids)s)",
                   {"b": bid, "ids": chosen})
    db.commit()

    # AI top-up for companies still short of their AI target.
    generated = 0
    generated_tracks = 0
    if generate_ai:
        generated = _generate_ai(db, bid, targets, have, progress)
        # Role tracks (e.g. UI/UX design) are not in company topic maps: keep their share of the pool separately.
        generated_tracks = _generate_tracks(db, bid, current["id"] if current else None, size, progress)

    # Authentic top-up: company ke documented pattern topics se naye (auto-generated, attributed) questions,
    # taaki authentic kam padne se batch chhota na bane.
    generated_authentic = 0
    if generate_ai and settings.question_batch_generate_authentic:
        generated_authentic = _generate_authentic(db, bid, targets, progress)

    # Keep 70/30: if authentic is short, trim AI so the ratio holds (trimmed ones go back to reserve).
    counts = db.fetch_one(
        """
        SELECT count(*) FILTER (WHERE source_type = 'ai_generated') AS ai,
               count(*) FILTER (WHERE source_type = 'authentic') AS auth
        FROM questions WHERE batch_id = %(b)s
        """,
        {"b": bid},
    )
    ratio = settings.question_pool_ai_ratio
    trimmed = 0
    max_ai = math.floor(counts["auth"] * ratio / (1 - ratio) + 0.5) if counts["auth"] else 0
    if counts["ai"] > max_ai:
        extra = db.fetch_all(
            "SELECT id FROM questions WHERE batch_id = %(b)s AND source_type = 'ai_generated' "
            # role-track questions (UI/UX) are trimmed last: nothing else refills that category
            "ORDER BY (category = ANY(%(tracks)s)), id DESC LIMIT %(n)s",
            {"b": bid, "n": counts["ai"] - max_ai, "tracks": list(_track_keys())})
        trimmed = len(extra)
        db.execute("UPDATE questions SET batch_id = NULL, is_active = false WHERE id = ANY(%(ids)s)",
                   {"ids": [e["id"] for e in extra]})
    final = db.fetch_value("SELECT count(*) FROM questions WHERE batch_id = %(b)s", {"b": bid}) or 0
    details = {"target": size, "final_size": final, "reused_unserved_or_reserve": len(chosen),
               "ai_generated_new": generated, "authentic_generated_new": generated_authentic,
               "track_generated_new": generated_tracks,
               "near_duplicates_skipped": rejected_dupes,
               "ai_trimmed_for_ratio": trimmed, "authentic_available": counts["auth"]}
    if final < size * MIN_BATCH_FRACTION:
        db.execute("UPDATE questions SET batch_id = NULL, is_active = false WHERE batch_id = %(b)s", {"b": bid})
        db.execute("UPDATE question_batches SET status = 'failed', meta = meta || %(m)s WHERE id = %(b)s",
                   {"b": bid, "m": Jsonb(details)})
        msg = (f"Batch {new['batch_number']} only reached {final}/{size} questions (need at least "
               f"{int(size * MIN_BATCH_FRACTION)}). Current batch stays active. Add authentic questions "
               "(python -m app.cli import-authentic) and/or enable AI generation, then run next-batch again.")
        audit(db, "next_batch", "failed", msg, bid, details)
        db.commit()
        return NextBatchResult("failed", msg, bid, details)

    # Activate: old batch completed (its served questions retire), new batch live - one transaction.
    if current is not None:
        u = utilization(db, current["id"])
        db.execute(
            """
            UPDATE question_batches SET status = 'completed', completed_at = now(),
                served_count = %(served)s, utilization = %(u)s
            WHERE id = %(id)s
            """,
            {"id": current["id"], "served": u["served"], "u": u["utilization"]},
        )
        db.execute("UPDATE questions SET is_active = false WHERE batch_id = %(id)s", {"id": current["id"]})
    db.execute("UPDATE questions SET is_active = true WHERE batch_id = %(b)s", {"b": bid})
    db.execute("UPDATE question_batches SET status = 'active', activated_at = now(), meta = meta || %(m)s "
               "WHERE id = %(b)s", {"b": bid, "m": Jsonb(details)})
    _snapshot_counts(db, bid)
    msg = f"Batch {new['batch_number']} active with {final} questions"
    if final < size:
        msg += f" (target {size}; short because authentic sources ran out - see details)"
    audit(db, "next_batch", "created", msg, bid, details)
    db.commit()
    details["indexed"] = _index_batch(db, bid)
    return NextBatchResult("created", msg, bid, details)


# Naye batch ke questions vector index (Qdrant) me daalo, taaki interview ka meaning-search unhe dhoondh sake.
def _index_batch(db: Database, batch_id: int) -> int:
    """Upsert the new batch's questions into the vector index (best effort; the batch is already live).

    Without this, freshly generated questions are only reachable by keyword search until a manual reindex.
    """
    from app.repositories.questions import QUESTION_COLUMNS, fetch_questions
    from app.services.search.retrieval import get_retriever

    try:
        questions = fetch_questions(
            db, f"SELECT {QUESTION_COLUMNS} FROM questions AS q WHERE q.batch_id = %(b)s ORDER BY q.id",
            {"b": batch_id})
        retriever = get_retriever()
        indexed = sum(retriever.index_questions(list(questions[i:i + 64])) for i in range(0, len(questions), 64))
    except Exception as exc:  # noqa: BLE001 - search index is secondary; never undo a live batch
        logger.warning("index_batch_failed", extra={"batch_id": batch_id, "error_type": type(exc).__name__})
        audit(db, "index_batch", "error", f"Vector index update failed: {str(exc)[:300]}. Run reindex.", batch_id)
        db.commit()
        return 0
    audit(db, "index_batch", "ok", f"Indexed {indexed} questions for search", batch_id)
    db.commit()
    return indexed


def _generate_ai(db: Database, batch_id: int, targets: dict, have: Counter, progress) -> int:
    from app.repositories.companies import get_company
    from app.services.questions.question_generation import generate_for_topic

    if settings.llm_provider != "nvidia" or not settings.nvidia_api_key:
        audit(db, "generate_ai", "skipped", "AI generation not configured (LLM_PROVIDER/NVIDIA_API_KEY)", batch_id)
        db.commit()
        return 0
    made = 0
    for cid, t in targets.items():
        short = t["ai"] - have[(cid, "ai")]
        if short <= 0:
            continue
        company = get_company(db, cid)
        topics = [tp for s in (company.topic_map or {}).get("sections", []) for tp in s.get("topics", [])]
        if not topics:
            continue
        per_topic = max(1, math.ceil(short / len(topics)))
        for topic in dict.fromkeys(topics):
            if short <= 0:
                break
            try:
                r = generate_for_topic(db, company, topic, "medium", min(per_topic, short),
                                       batch_id=batch_id, is_active=False)
                db.commit()
            except Exception as exc:  # noqa: BLE001 - one topic failing must not stop the batch
                db.rollback()
                audit(db, "generate_ai", "error", f"{company.slug}/{topic}: {str(exc)[:300]}", batch_id)
                db.commit()
                continue
            made += len(r.saved_ids)
            short -= len(r.saved_ids)
            progress(f"[{company.slug}] {topic}: +{len(r.saved_ids)}")
    audit(db, "generate_ai", "ok", f"Generated {made} new AI questions", batch_id)
    db.commit()
    return made


def _track_keys() -> tuple[str, ...]:
    from app.services.questions.question_generation import ROLE_TRACKS

    return tuple(ROLE_TRACKS)


def _generate_tracks(db: Database, batch_id: int, current_id: int | None, size: int, progress) -> int:
    """Role tracks (e.g. UI/UX design): keep each track's share of the objective pool from the current batch.

    Company targets only top up company test-pattern topics, so without this a track would shrink every time used
    questions retire. Only AI questions are generated here (authentic track questions are added by hand)."""
    from app.repositories.companies import get_company_by_slug
    from app.services.questions.question_generation import ROLE_TRACKS, generate_for_topic

    if current_id is None or settings.llm_provider != "nvidia" or not settings.nvidia_api_key:
        return 0
    made = 0
    for key, track in ROLE_TRACKS.items():
        row = db.fetch_one(
            """
            SELECT count(*) FILTER (WHERE category = %(k)s) AS track, count(*) AS total
            FROM questions WHERE batch_id = %(b)s AND question_type IN ('mcq', 'numeric')
            """,
            {"k": key, "b": current_id},
        )
        if not row["total"] or not row["track"]:
            continue
        target = ai_target(round(size * row["track"] / row["total"]))
        have = db.fetch_value(
            "SELECT count(*) FROM questions WHERE batch_id = %(b)s AND category = %(k)s "
            "AND source_type = 'ai_generated' AND question_type IN ('mcq', 'numeric')",
            {"b": batch_id, "k": key},
        ) or 0
        short = target - have
        companies = [c for c in (get_company_by_slug(db, s) for s in track["companies"]) if c is not None]
        if short <= 0 or not companies:
            continue
        per_topic = max(1, math.ceil(short / len(track["topics"])))
        for i, topic in enumerate(track["topics"]):
            if short <= 0:
                break
            company = companies[i % len(companies)]  # spread the track over its companies
            try:
                r = generate_for_topic(db, company, topic, "medium", min(per_topic, short),
                                       batch_id=batch_id, is_active=False)
                db.commit()
            except Exception as exc:  # noqa: BLE001 - one topic failing must not stop the batch
                db.rollback()
                audit(db, "generate_track", "error", f"{key}/{topic}: {str(exc)[:300]}", batch_id)
                db.commit()
                continue
            made += len(r.saved_ids)
            short -= len(r.saved_ids)
            progress(f"[{key}] {topic}: +{len(r.saved_ids)}")
        audit(db, "generate_track", "ok", f"{key}: generated {made} new AI questions (target {target})", batch_id)
        db.commit()
    return made


def _authentic_topics(db: Database, company) -> list[str]:
    """Authentic ke layak topics: company ke official / multiple_reports source ne NAAM se list kiye hon, aur jinka
    answer pakka ho sake - template (code calculate), code-output (sandbox chal raha ho), ya AI topic sirf tab jab
    published-source answer check on ho. Template topics pehle (sabse sasta aur pakka)."""
    from app.providers import judge0
    from app.services.questions.question_generation import STRONG_CONFIDENCE, find_topic, method_for
    from prepforge_ai.providers import answer_search

    names = [r["name"] for r in db.fetch_all(
        """
        SELECT DISTINCT name FROM (
            SELECT topic AS name FROM pattern_sources
            WHERE company_id = %(c)s AND topic IS NOT NULL AND confidence = ANY(%(strong)s)
            UNION ALL
            SELECT jsonb_array_elements_text(COALESCE(observed -> 'documented_topics', '[]'::jsonb))
            FROM pattern_sources WHERE company_id = %(c)s AND confidence = ANY(%(strong)s)
        ) d ORDER BY name
        """,
        {"c": company.id, "strong": list(STRONG_CONFIDENCE)})]
    feasible = {"template": True, "code": judge0.available(), "ai": answer_search.enabled()}
    topics = [found["topic"] for n in names
              if (found := find_topic(company, n)) and feasible[method_for(found["topic"])]]
    order = {"template": 0, "code": 1, "ai": 2}
    return sorted(dict.fromkeys(topics), key=lambda t: order[method_for(t)])


def _generate_authentic(db: Database, batch_id: int, targets: dict, progress) -> int:
    """Har company ka authentic target poora karo: documented topics pe generate + verify, phir source ke
    saath 'authentic' (pattern-based, auto-generated) save. Wording/options/explanation generator ke apne."""
    from app.repositories.companies import get_company
    from app.services.questions.question_generation import generate_for_topic

    if settings.llm_provider != "nvidia" or not settings.nvidia_api_key:
        audit(db, "generate_authentic", "skipped", "AI generation not configured (LLM_PROVIDER/NVIDIA_API_KEY)",
              batch_id)
        db.commit()
        return 0
    have = {r["company_id"]: r["n"] for r in db.fetch_all(
        "SELECT company_id, count(*) AS n FROM questions WHERE batch_id = %(b)s AND source_type = 'authentic' "
        "GROUP BY company_id", {"b": batch_id})}
    made = 0
    for cid, t in targets.items():
        short = t["authentic"] - have.get(cid, 0)
        if short <= 0:
            continue
        company = get_company(db, cid)
        topics = _authentic_topics(db, company)
        if not topics:
            audit(db, "generate_authentic", "skipped",
                  f"{company.slug}: no topic is both documented by a strong source and answer-checkable", batch_id)
            db.commit()
            continue
        per_topic = max(1, math.ceil(short / len(topics)))
        for topic in topics:
            if short <= 0:
                break
            try:
                r = generate_for_topic(db, company, topic, "medium", min(per_topic, short),
                                       batch_id=batch_id, is_active=False, source_type="authentic")
                db.commit()
            except Exception as exc:  # noqa: BLE001 - one topic failing must not stop the batch
                db.rollback()
                audit(db, "generate_authentic", "error", f"{company.slug}/{topic}: {str(exc)[:300]}", batch_id)
                db.commit()
                continue
            made += len(r.saved_ids)
            short -= len(r.saved_ids)
            progress(f"[{company.slug}] authentic {topic}: +{len(r.saved_ids)}")
    audit(db, "generate_authentic", "ok", f"Generated {made} new authentic (pattern-based) questions", batch_id)
    db.commit()
    return made


# ---------------------------------------------------------------- auto trigger (after an attempt)

_trigger_lock = threading.Lock()
_running = False


def maybe_trigger(db: Database) -> bool:
    """Cheap check after each attempt; starts a background next-batch run when the threshold is reached."""
    global _running
    if not settings.question_batch_auto_generate:
        return False
    batch = active_batch(db)
    if batch is None:
        return False
    if utilization(db, batch["id"])["utilization"] < settings.question_batch_threshold:
        return False
    with _trigger_lock:
        if _running:
            return False
        _running = True

    def work() -> None:
        global _running
        try:
            with open_database() as own:
                result = next_batch(own, progress=lambda m: None)
                logger.info("auto_next_batch", extra={"status": result.status, "detail": result.message})
        except Exception:  # noqa: BLE001
            logger.exception("auto_next_batch_failed")
        finally:
            _running = False

    threading.Thread(target=work, name="next-batch", daemon=True).start()
    return True


# ---------------------------------------------------------------- report

def report(db: Database) -> dict:
    active = "q.is_active AND q.verification_status <> 'rejected'"
    total = db.fetch_value(f"SELECT count(*) FROM questions q WHERE {active}") or 0
    by_company = db.fetch_all(
        f"""
        SELECT c.slug, c.name,
               count(q.id) AS total,
               count(q.id) FILTER (WHERE q.source_type = 'ai_generated') AS ai,
               count(q.id) FILTER (WHERE q.source_type = 'authentic') AS authentic,
               count(DISTINCT lower(q.topic)) AS topics
        FROM companies c LEFT JOIN questions q ON q.company_id = c.id AND {active}
        GROUP BY c.slug, c.name ORDER BY count(q.id) DESC, c.slug
        """
    )
    for r in by_company:
        r["ai_ratio"] = round(r["ai"] / r["total"], 3) if r["total"] else None
    ai = sum(r["ai"] for r in by_company)
    auth = sum(r["authentic"] for r in by_company)
    batch = active_batch(db)
    return {
        "total_active": total,
        "ai_generated": ai,
        "authentic": auth,
        "ai_ratio": round(ai / total, 3) if total else None,
        "authentic_ratio": round(auth / total, 3) if total else None,
        "target_ai_ratio": settings.question_pool_ai_ratio,
        "blank_company_active": db.fetch_value(f"SELECT count(*) FROM questions q WHERE {active} AND q.company_id IS NULL"),
        "by_company": by_company,
        "by_topic": db.fetch_all(f"SELECT q.topic, count(*) AS n FROM questions q WHERE {active} GROUP BY 1 ORDER BY 2 DESC, 1"),
        "by_difficulty": db.fetch_all(f"SELECT q.difficulty, count(*) AS n FROM questions q WHERE {active} GROUP BY 1 ORDER BY 1"),
        "by_type": db.fetch_all(f"SELECT q.question_type, count(*) AS n FROM questions q WHERE {active} GROUP BY 1 ORDER BY 1"),
        "verification_status": db.fetch_all("SELECT verification_status, count(*) AS n FROM questions GROUP BY 1 ORDER BY 1"),
        "reserve": db.fetch_value("SELECT count(*) FROM questions WHERE batch_id IS NULL AND NOT is_active "
                                  "AND verification_status <> 'rejected'"),
        "active_batch": ({**{k: batch[k] for k in ("id", "batch_number", "status", "size_target", "activated_at")},
                          **utilization(db, batch["id"]), "threshold": settings.question_batch_threshold}
                         if batch else None),
        "batches": list_batches(db),
    }


def list_batches(db: Database) -> list[dict]:
    rows = db.fetch_all(
        """
        SELECT id, batch_number, status, size_target, size, ai_count, authentic_count, served_count, utilization,
               created_at, activated_at, completed_at, meta
        FROM question_batches ORDER BY batch_number
        """
    )
    for r in rows:
        if r["status"] == "active":
            r.update({k: v for k, v in utilization(db, r["id"]).items() if k != "size"})
            r["served_count"] = r.pop("served")
    return rows


def recent_audit(db: Database, limit: int = 30) -> list[dict]:
    return db.fetch_all(
        "SELECT id, batch_id, action, status, message, details, created_at FROM question_pool_audit "
        "ORDER BY id DESC LIMIT %(n)s", {"n": limit})
