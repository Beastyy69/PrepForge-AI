# ===== Yeh file kya karti hai =====
# Har user ke coding SETS. Ek set = 50 generated problems (20 easy, 20 medium, 10 hard), user + set number
# ke seed se - isliye har user ka set alag. User jab set ki SAARI 50 problems pe kam se kam ek baar submit kar
# deta hai, agle request pe naya set (N+1) ban jaata hai. Purane sets dekhne ke liye bache rehte hain.

"""Per-user coding problem sets: 50 generated problems each; the next set unlocks after all 50 are submitted."""

import hashlib
import random
import re

from app.db.connection import Database, Jsonb
from app.seed.data import STARTER
from app.services.coding.generator import FAMILIES, GENERATOR_VERSION, problem_meta, spec_for

SET_SIZE = 50
MIX = {"easy": 20, "medium": 20, "hard": 10}  # adds up to SET_SIZE
_LOCK_CLASS = 7007  # pg advisory lock namespace for set creation


def _seed(*parts) -> int:
    digest = hashlib.sha256("|".join(map(str, parts)).encode()).digest()
    return int.from_bytes(digest[:4], "big") & 0x7FFFFFFF


def plan_set(user_id: int, set_number: int) -> list[tuple[str, int]]:
    """(family, seed) for each of the 50 positions. Pure function: same user + set => same plan."""
    rng = random.Random(_seed("coding-set", user_id, set_number))
    picks: list[tuple[str, int]] = []
    for difficulty, count in MIX.items():
        fams = [f for f, (d, _) in FAMILIES.items() if d == difficulty]
        rng.shuffle(fams)
        chosen = (fams * (count // len(fams) + 1))[:count]
        titles: set[str] = set()
        for i, fam in enumerate(chosen):
            # a family used twice in one set gets a different twist (different title) when possible
            for attempt in range(12):
                seed = _seed("coding-problem", user_id, set_number, difficulty, i, attempt)
                title = spec_for(fam, seed).title
                if title not in titles:
                    break
            titles.add(title)
            picks.append((fam, seed))
    rng.shuffle(picks)  # easy/medium/hard mixed through the list
    return picks


def _slug(title: str, user_id: int, set_number: int, position: int) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60]
    tag = hashlib.sha256(f"slug|{user_id}|{set_number}|{position}".encode()).hexdigest()[:10]
    return f"{base}-{tag}"


def current_set(db: Database, user_id: int) -> int:
    return db.fetch_value(
        "SELECT coalesce(max(set_number), 0) FROM coding_set_items WHERE user_id = %(u)s", {"u": user_id},
    ) or 0


def submitted_in_set(db: Database, user_id: int, set_number: int) -> int:
    return db.fetch_value(
        """
        SELECT count(DISTINCT s.problem_id)
        FROM coding_set_items AS i
        JOIN coding_submissions AS s ON s.problem_id = i.problem_id AND s.user_id = i.user_id AND s.kind = 'submit'
        WHERE i.user_id = %(u)s AND i.set_number = %(n)s
        """,
        {"u": user_id, "n": set_number},
    ) or 0


def _create_set(db: Database, user_id: int, set_number: int) -> None:
    for position, (family, seed) in enumerate(plan_set(user_id, set_number)):
        meta = problem_meta(family, seed)
        problem_id = db.fetch_value(
            """
            INSERT INTO coding_problems (slug, title, statement, input_format, output_format, constraints, difficulty,
                topic, company_id, source_type, starter_code, time_limit_seconds, memory_limit_kb, owner_user_id,
                generator)
            VALUES (%(slug)s, %(title)s, %(statement)s, %(input_format)s, %(output_format)s, %(constraints)s,
                %(difficulty)s, %(topic)s, NULL, 'generated', %(starter)s, %(time_limit)s, 128000, %(user)s, %(gen)s)
            RETURNING id
            """,
            {**meta, "slug": _slug(meta["title"], user_id, set_number, position), "starter": Jsonb(dict(STARTER)),
             "user": user_id, "gen": Jsonb({"family": family, "seed": seed, "version": GENERATOR_VERSION})},
        )
        db.execute(
            """
            INSERT INTO coding_set_items (user_id, set_number, position, problem_id)
            VALUES (%(u)s, %(n)s, %(p)s, %(pid)s)
            """,
            {"u": user_id, "n": set_number, "p": position, "pid": problem_id},
        )


def ensure_current_set(db: Database, user_id: int) -> int:
    """Create set 1, or the next set once every problem of the current set has a submission. Returns its number."""
    cur = current_set(db, user_id)
    if cur and submitted_in_set(db, user_id, cur) < SET_SIZE:
        return cur
    # Serialise per user so two parallel page loads never build the same set twice.
    db.execute("SELECT pg_advisory_xact_lock(%(c)s, %(u)s)", {"c": _LOCK_CLASS, "u": user_id})
    cur = current_set(db, user_id)
    if cur == 0 or submitted_in_set(db, user_id, cur) >= SET_SIZE:
        cur += 1
        _create_set(db, user_id, cur)
    db.commit()
    return cur
