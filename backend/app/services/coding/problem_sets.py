# ===== Yeh file kya karti hai =====
# Har user ke coding SETS. Ek set = 50 problems VERIFIED BANK se: 25 authentic (LeetCode/GfG classics) + 25
# AI-generated originals; har aadhe me 10 easy, 10 medium, 5 hard. Jo problems user ke pichle sets me aa chuki
# hain, woh tab tak dobara nahi aati jab tak naye bache hain. User jab set ki SAARI 50 problems pe kam se kam ek
# baar submit kar deta hai, agle request pe naya set (N+1) ban jaata hai. Purane sets dekhne ke liye bache rehte hain.

"""Per-user coding sets drawn from the shared verified bank: 25 authentic + 25 AI-generated per set."""

import hashlib
import random

from app.db.connection import Database

SET_SIZE = 50
# per origin: 10 easy + 10 medium + 5 hard = 25; two origins = 50
MIX = {"easy": 10, "medium": 10, "hard": 5}
ORIGINS = ("authentic", "ai_generated")
_LOCK_CLASS = 7007  # pg advisory lock namespace for set creation


def _seed(*parts) -> int:
    digest = hashlib.sha256("|".join(map(str, parts)).encode()).digest()
    return int.from_bytes(digest[:8], "big")


def plan_set(db: Database, user_id: int, set_number: int) -> list[int]:
    """Problem ids for the new set. Problems never shown to this user come first, then the ones shown longest ago."""
    rows = db.fetch_all("SELECT id, origin, difficulty FROM coding_problems WHERE published ORDER BY id")
    last_shown = {r["problem_id"]: r["n"] for r in db.fetch_all(
        """
        SELECT problem_id, max(set_number) AS n FROM coding_set_items
        WHERE user_id = %(u)s GROUP BY problem_id
        """,
        {"u": user_id},
    )}
    rng = random.Random(_seed("coding-set", user_id, set_number))
    picks: list[int] = []
    for origin in ORIGINS:
        for difficulty, count in MIX.items():
            pool = [r["id"] for r in rows if r["origin"] == origin and r["difficulty"] == difficulty]
            rng.shuffle(pool)
            pool.sort(key=lambda pid: last_shown.get(pid, 0))  # stable: shuffled within each "last shown" group
            picks += pool[:count]
    rng.shuffle(picks)  # authentic / AI and easy / medium / hard mixed through the list
    return picks


def current_set(db: Database, user_id: int) -> int:
    return db.fetch_value(
        "SELECT coalesce(max(set_number), 0) FROM coding_set_items WHERE user_id = %(u)s", {"u": user_id},
    ) or 0


def set_size(db: Database, user_id: int, set_number: int) -> int:
    return db.fetch_value(
        "SELECT count(*) FROM coding_set_items WHERE user_id = %(u)s AND set_number = %(n)s",
        {"u": user_id, "n": set_number},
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
    for position, problem_id in enumerate(plan_set(db, user_id, set_number)):
        db.execute(
            """
            INSERT INTO coding_set_items (user_id, set_number, position, problem_id)
            VALUES (%(u)s, %(n)s, %(p)s, %(pid)s)
            """,
            {"u": user_id, "n": set_number, "p": position, "pid": problem_id},
        )


def _complete(db: Database, user_id: int, set_number: int) -> bool:
    size = set_size(db, user_id, set_number)
    return size > 0 and submitted_in_set(db, user_id, set_number) >= size


def _missing_authentic(db: Database, user_id: int, set_number: int) -> bool:
    """True when the set has fewer authentic problems than the bank can supply.

    Sets built before the authentic bank was loaded (every problem was then labelled AI-generated) are rebuilt,
    so existing users get the 25 authentic + 25 AI-generated mix too.
    """
    row = db.fetch_one(
        """
        SELECT
          (SELECT count(*) FROM coding_set_items AS i JOIN coding_problems AS p ON p.id = i.problem_id
           WHERE i.user_id = %(u)s AND i.set_number = %(n)s AND p.origin = 'authentic') AS have,
          (SELECT count(*) FROM coding_problems WHERE published AND origin = 'authentic') AS bank
        """,
        {"u": user_id, "n": set_number},
    )
    want = min(sum(MIX.values()), row["bank"])
    return row["have"] < want


def ensure_current_set(db: Database, user_id: int) -> int:
    """Create set 1, or the next set once every problem of the current set has a submission. Returns its number."""
    cur = current_set(db, user_id)
    if cur and not _complete(db, user_id, cur) and not _missing_authentic(db, user_id, cur):
        return cur
    # Serialise per user so two parallel page loads never build the same set twice.
    db.execute("SELECT pg_advisory_xact_lock(%(c)s, %(u)s)", {"c": _LOCK_CLASS, "u": user_id})
    cur = current_set(db, user_id)
    if cur and not _complete(db, user_id, cur) and _missing_authentic(db, user_id, cur):
        # Rebuild the unfinished set in place. Submissions are kept, so solved problems still count.
        db.execute("DELETE FROM coding_set_items WHERE user_id = %(u)s AND set_number = %(n)s", {"u": user_id, "n": cur})
        _create_set(db, user_id, cur)
    elif cur == 0 or _complete(db, user_id, cur):
        cur += 1
        _create_set(db, user_id, cur)
    db.commit()
    return cur
