"""Separate interview question bank: 60% AI / 40% authentic batches per category, new batch at 90% usage."""

from collections import Counter

from app.services.interviews import interview_bank as bank
from app.services.interviews.interview_bank_data import AUTHENTIC, SRC


def _batch_mix(db, category):
    b = bank.active_batch(db, category)
    rows = db.fetch_all("SELECT id, origin, status FROM interview_questions WHERE batch_id = %(b)s", {"b": b["id"]})
    return b, Counter(r["origin"] for r in rows), [r["id"] for r in rows]


def test_every_category_has_an_active_60_40_batch(db):
    for category, size in bank.BATCH_SIZE.items():
        b, mix, _ = _batch_mix(db, category)
        ai, authentic = bank.split(size)
        assert b["size"] == size and (mix["ai_generated"], mix["authentic"]) == (ai, authentic), category
        assert ai / size == 0.6


def test_authentic_questions_have_sources_and_live_in_their_own_table(db):
    assert all(src in SRC for *_, src in AUTHENTIC)
    rows = db.fetch_all("SELECT source_url FROM interview_questions WHERE origin = 'authentic'")
    assert len(rows) == len(AUTHENTIC) and all(r["source_url"].startswith("https://") for r in rows)
    # nothing was added to the MCQ question bank
    assert db.fetch_value(
        "SELECT count(*) FROM questions q JOIN interview_questions i ON lower(i.question_text) = lower(q.question_text)"
        " WHERE i.origin = 'ai_generated'"
    ) == 0


def test_new_batch_when_90_percent_used(db, candidate_user):
    b1, _, ids = _batch_mix(db, "managerial")
    size = b1["size"]  # 10 -> the 9th distinct question crosses 90%
    for qid in ids[: size - 2]:
        bank.record_use(db, qid, candidate_user, None)
    assert bank.active_batch(db, "managerial")["id"] == b1["id"]  # 80%: same batch
    bank.record_use(db, ids[size - 2], candidate_user, None)  # 90%
    b2, mix, new_ids = _batch_mix(db, "managerial")
    assert b2["id"] != b1["id"] and b2["batch_number"] == b1["batch_number"] + 1
    assert (mix["ai_generated"], mix["authentic"]) == bank.split(bank.BATCH_SIZE["managerial"])
    old = db.fetch_one("SELECT status, used_count FROM interview_question_batches WHERE id = %(b)s", {"b": b1["id"]})
    assert old["status"] == "completed" and old["used_count"] == size - 1
    # the 9 used questions are retired; the one never asked moves into the new batch
    assert ids[size - 1] in new_ids and not set(ids[: size - 1]) & set(new_ids)
    meta = b2["meta"]["sources"]["ai_generated"]
    assert meta["generated"] > 0  # fresh AI questions were created for the new batch


def test_candidates_put_unseen_first_and_keep_60_40(db, candidate_user):
    first = bank.candidates(db, ["hr"], candidate_user, set(), [])
    assert first and first[0]["origin"] == "ai_generated"
    bank.record_use(db, first[0]["question_id"], candidate_user, None)
    nxt = bank.candidates(db, ["hr"], candidate_user, set(), ["ai_generated"])
    assert nxt[0]["question_id"] != first[0]["question_id"]
    assert nxt[0]["origin"] == "authentic"  # 1 AI asked: the 2nd question should be authentic (40%)


def test_interview_records_bank_use(client, candidate, db):
    s = client.post("/interviews", json={"interview_type": "behavioural", "max_questions": 1}, headers=candidate).json()
    src = s["turns"][0]["sources"][0]
    assert src["interview_question_id"] and src["origin"] in ("ai_generated", "authentic")
    assert db.fetch_value(
        "SELECT count(*) FROM interview_question_uses WHERE session_id = %(s)s", {"s": s["id"]}
    ) == 1


def test_admin_report(client, admin):
    rows = client.get("/admin/interview-bank", headers=admin).json()
    assert {r["category"] for r in rows} == set(bank.CATEGORIES)
    assert all(r["ai"] / r["size"] == 0.6 for r in rows)
