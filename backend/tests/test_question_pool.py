# ===== Yeh file kya karti hai =====
# Question pool (migration 0005) ke tests: company zaroori, 70/30 ratio, batch sirf threshold pe,
# naye batch me purane ka duplicate nahi, unseen-first selection, attempt me duplicate nahi,
# Google/Amazon/Microsoft/NVIDIA coverage, authentic source metadata.

"""Question pool: provenance, 70/30 mix, batch lifecycle, selection."""

import random

import psycopg
import pytest

from app.core.config import settings
from app.core.constants import AUTHENTIC_LABEL
from app.repositories.companies import get_company_by_slug
from app.repositories.questions import fetch_questions, insert_question, QUESTION_COLUMNS
from app.repositories.users import get_user_by_email
from app.seed.authentic import authentic_rows
from app.seed.authentic_data import AUTHENTIC
from app.services.assessments import assessment_engine as engine
from app.services.questions import batches
from app.services.questions import question_pool as pool


def _company(db, slug):
    c = get_company_by_slug(db, slug)
    assert c is not None
    return c


def _add_ai(db, slug, n, active=True, topic="Percentages", tag="syn"):
    """n distinct objective AI questions for one company (different numbers => not near-duplicates)."""
    c = _company(db, slug)
    ids = []
    for i in range(n):
        values = dict(
            question_text=f"[{tag}] {slug}: what is {i + 3} percent of {100 * (i + 7)} rupees?", topic=topic,
            difficulty="medium", category="quantitative_aptitude", question_type="mcq",
            options=[str((i + 3) * (i + 7)), str((i + 3) * (i + 7) + 1), str((i + 3) * (i + 7) + 2),
                     str((i + 3) * (i + 7) + 3)],
            correct_option_index=0, explanation="Percent times base.", company_id=c.id,
            source_type="ai_generated", source_name="test", answer_check="code_computed", tags=[tag])
        if not active:
            values.update(is_active=False, batch_id=None)
        ids.append(insert_question(db, values))
    return ids


def _serve(db, question_ids):
    """Pretend these questions were given in an attempt (that is what 'utilized' means)."""
    from datetime import UTC, datetime, timedelta

    from app.repositories import attempts as repo

    user = get_user_by_email(db, "candidate@example.com")
    now = datetime.now(UTC)
    attempt = repo.insert_attempt(db, user_id=user.id, template_id=None, title="t", marks_correct=1, negative_marks=0,
                                  selection_seed=1, started_at=now, deadline_at=now + timedelta(hours=1))
    section = repo.insert_section(db, attempt, position=0, name="s", category="quantitative_aptitude",
                                  duration_seconds=60, started_at=now)
    for pos, qid in enumerate(question_ids):
        repo.insert_item(db, attempt, section, question_id=qid, position=pos, snapshot={})


# ---------- provenance ----------

def test_no_active_question_has_blank_company(db):
    assert db.fetch_value("SELECT count(*) FROM questions WHERE is_active AND company_id IS NULL") == 0
    assert batches.report(db)["blank_company_active"] == 0
    with pytest.raises(ValueError):
        insert_question(db, dict(question_text="No company?", topic="x", difficulty="easy", source_type="ai_generated",
                                 company_id=None))


def test_database_rejects_blank_company(db):
    with pytest.raises(psycopg.errors.NotNullViolation):
        db.execute("INSERT INTO questions (question_text, topic, difficulty, source_type) "
                   "VALUES ('x', 'y', 'easy', 'ai_generated')")


def test_authentic_questions_always_have_source_metadata(db):
    rows = fetch_questions(db, f"SELECT {QUESTION_COLUMNS} FROM questions q WHERE q.source_type = 'authentic'")
    assert len(rows) >= len(authentic_rows())
    for q in rows:
        assert q.source_url and q.source_url.startswith("https://"), q.id
        assert q.source_name and q.source_reference and AUTHENTIC_LABEL in q.source_reference
        assert q.company_id is not None and q.topic and q.difficulty and q.explanation
        assert q.options and 0 <= q.correct_option_index < len(q.options)
    with pytest.raises(psycopg.errors.CheckViolation):  # DB enforces attribution too
        db.execute("INSERT INTO questions (question_text, topic, difficulty, source_type, company_id) "
                   "VALUES ('x', 'y', 'easy', 'authentic', %(c)s)", {"c": _company(db, "tcs").id})


def test_authentic_set_is_clean():
    rows = authentic_rows()
    texts = [r["question_text"] for r in rows]
    assert len(texts) == len(set(texts))
    index = batches.NearDuplicateIndex()
    for t in texts:
        assert not index.contains(t), t[:60]
        index.add(t)
    for r in rows:
        assert len(r["options"]) == 4 and len({o.lower() for o in r["options"]}) == 4
        assert r["options"][r["correct_option_index"]] == next(
            item[5][0] for item in AUTHENTIC[r["company"]] if item[4] == r["question_text"])


def test_big_four_tech_coverage():
    # Each of Google/Amazon/Microsoft/NVIDIA has enough authentic questions that the 70/30 pool reaches 50+.
    for slug in ("google", "amazon", "microsoft", "nvidia"):
        n_auth = len(AUTHENTIC[slug])
        assert n_auth / (1 - settings.question_pool_ai_ratio) >= 50, slug
        topics = {item[0] for item in AUTHENTIC[slug]}
        assert len(topics) >= 4, slug  # topic diversity
    assert set(AUTHENTIC) >= {"accenture", "tcs", "cognizant", "deloitte", "infosys", "hcltech", "capgemini",
                              "godrej", "wipro", "nvidia", "google", "amazon", "microsoft"}


def test_documented_topics_are_real_topic_map_names_and_seeded(db):
    from app.seed.pattern_sources_data import PATTERNS, documented_topics

    for slug, p in PATTERNS.items():
        topic_map = {t for s in p["sections"] for t in s["topics"]}
        assert documented_topics(slug), f"{slug}: no topic listed by an official / multiple-reports source"
        for s in p["sources"]:
            assert set(s["topics"]) <= topic_map, (slug, s["url"], set(s["topics"]) - topic_map)
    # seeded into pattern_sources.observed, and the new official Amazon topics page exists
    observed = db.fetch_value(
        "SELECT observed FROM pattern_sources WHERE source_url = %(u)s",
        {"u": "https://faceprep.in/article/hcl-recruitment-test-2026-pattern-and-cutoff/"})
    assert "Time and work" in observed["documented_topics"]
    assert db.fetch_value(
        "SELECT confidence FROM pattern_sources WHERE source_url LIKE 'https://atoz.amazon/%%'") == "official"


# ---------- 70 / 30 ----------

def test_rebalance_gives_about_70_30_per_company(db):
    for slug in AUTHENTIC:
        _add_ai(db, slug, 60)
    result = batches.rebalance(db)
    assert result.moved_to_reserve > 0  # extra AI questions wait in the reserve, nothing deleted
    report = batches.report(db)
    assert 0.66 <= report["ai_ratio"] <= 0.74
    for c in report["by_company"]:
        if c["authentic"]:
            assert 0.6 <= c["ai_ratio"] <= 0.8, c
    for slug in ("google", "amazon", "microsoft", "nvidia"):
        row = next(c for c in report["by_company"] if c["slug"] == slug)
        assert row["total"] >= 50, row
    assert db.fetch_value("SELECT count(*) FROM questions WHERE batch_id IS NULL AND NOT is_active") >= \
        result.moved_to_reserve


# ---------- batch lifecycle ----------

def test_batch_generation_only_triggers_at_threshold(db, monkeypatch):
    monkeypatch.setattr(settings, "question_batch_size", 40)
    batch = batches.active_batch(db)
    monkeypatch.setattr(batches, "utilization", lambda d, b: {"size": 100, "served": 89, "utilization": 0.89})
    res = batches.next_batch(db, generate_ai=False)
    assert res.status == "skipped"
    assert batches.active_batch(db)["id"] == batch["id"]
    assert db.fetch_value("SELECT status FROM question_pool_audit ORDER BY id DESC LIMIT 1") == "skipped"
    due, _ = batches.should_generate(db)
    assert due is False
    monkeypatch.setattr(batches, "utilization", lambda d, b: {"size": 100, "served": 90, "utilization": 0.90})
    assert batches.should_generate(db)[0] is True


def test_new_batch_has_no_duplicates_of_previous_batches(db, client, candidate, monkeypatch):
    monkeypatch.setattr(settings, "question_batch_size", 40)
    old = batches.active_batch(db)
    served_ids = [r["id"] for r in db.fetch_all(
        "SELECT id FROM questions WHERE batch_id = %(b)s AND question_type = 'mcq' ORDER BY id", {"b": old["id"]})]
    _serve(db, served_ids)  # 100% utilization
    served_text = db.fetch_value("SELECT question_text FROM questions WHERE id = %(i)s", {"i": served_ids[0]})
    # Reserve: fresh AI + one near-duplicate (same words/numbers, different punctuation) of a served question.
    _add_ai(db, "tcs", 30, active=False, tag="fresh")
    for i in range(12):  # fresh authentic questions in the reserve
        insert_question(db, dict(
            question_text=f"[auth] A train covers {120 + 7 * i} km in {2 + i % 3} hours; what is its speed?",
            topic="Time, speed and distance", difficulty="medium", category="quantitative_aptitude",
            question_type="mcq", options=["a", "b", "c", "d"], correct_option_index=0, explanation="d / t",
            company_id=_company(db, "tcs").id, source_type="authentic", source_name="Test source",
            source_url="https://example.com/pattern", is_active=False, batch_id=None))
    dup_id = insert_question(db, dict(
        question_text=served_text.upper() + " !", topic="Percentages", difficulty="easy",
        category="quantitative_aptitude", question_type="mcq", options=["1", "2", "3", "4"], correct_option_index=0,
        explanation="x", company_id=_company(db, "tcs").id, source_type="ai_generated", is_active=False,
        batch_id=None))
    res = batches.next_batch(db, generate_ai=False)
    assert res.status == "created", res.message
    new = batches.active_batch(db)
    assert new["id"] != old["id"] and new["batch_number"] == old["batch_number"] + 1
    assert db.fetch_value("SELECT status FROM question_batches WHERE id = %(i)s", {"i": old["id"]}) == "completed"
    members = [r["question_text"] for r in db.fetch_all(
        "SELECT question_text FROM questions WHERE batch_id = %(b)s", {"b": new["id"]})]
    assert members and dup_id not in [r["id"] for r in db.fetch_all(
        "SELECT id FROM questions WHERE batch_id = %(b)s", {"b": new["id"]})]
    previous = batches.NearDuplicateIndex(
        [r["question_text"] for r in db.fetch_all("SELECT question_text FROM questions WHERE id = ANY(%(i)s)",
                                                  {"i": served_ids})])
    assert not any(previous.contains(t) for t in members)
    # served questions of the old batch are retired; only the new batch is live
    assert db.fetch_value("SELECT count(*) FROM questions WHERE is_active AND batch_id <> %(b)s",
                          {"b": new["id"]}) == 0
    # 70/30 kept even though authentic supply is limited (AI is trimmed, not the ratio)
    counts = db.fetch_one("SELECT count(*) FILTER (WHERE source_type='ai_generated') ai, count(*) total "
                          "FROM questions WHERE batch_id = %(b)s", {"b": new["id"]})
    assert counts["ai"] / counts["total"] <= 0.75
    # every new-batch question is in the vector index, so interview semantic search can find it
    from app.services.search.retrieval import get_retriever

    retriever = get_retriever()
    new_ids = [r["id"] for r in db.fetch_all("SELECT id FROM questions WHERE batch_id = %(b)s", {"b": new["id"]})]
    assert res.details["indexed"] == len(new_ids)
    found = {p.id for p in retriever.client.retrieve(retriever.collection, ids=new_ids)}
    assert found == set(new_ids)
    assert db.fetch_value("SELECT status FROM question_pool_audit WHERE action = 'index_batch' "
                          "AND batch_id = %(b)s", {"b": new["id"]}) == "ok"


def test_next_batch_generates_missing_authentic(db, client, candidate, monkeypatch):
    """Old batch fully used (no unused authentic left) -> next-batch generates pattern-based authentic."""
    from app.services.questions import question_generation as qg

    monkeypatch.setattr(settings, "question_batch_size", 40)
    monkeypatch.setattr(settings, "llm_provider", "nvidia")
    monkeypatch.setattr(settings, "nvidia_api_key", "test-key-not-real")
    old = batches.active_batch(db)
    _serve(db, [r["id"] for r in db.fetch_all("SELECT id FROM questions WHERE batch_id = %(b)s", {"b": old["id"]})])
    _add_ai(db, "tcs", 30, active=False, tag="fresh")
    monkeypatch.setattr(batches, "_generate_ai", lambda *a, **k: 0)  # only the authentic path is under test
    monkeypatch.setattr(batches, "_generate_tracks", lambda *a, **k: 0)  # UI/UX track top-up: own test
    calls = []

    def fake_generate(db, company, topic, difficulty, count, progress=None, batch_id=None, is_active=True,
                      source_type="ai_generated"):
        calls.append((company.slug, topic, source_type, is_active))
        ids = [insert_question(db, dict(
            question_text=f"[gen-auth] {company.slug} {topic} variant {len(calls)}-{i}: what is {i + 11} x {len(calls)}?",
            topic=topic, difficulty=difficulty, category="quantitative_aptitude", question_type="mcq",
            options=["a", "b", "c", "d"], correct_option_index=0, explanation="x", company_id=company.id,
            source_type="authentic", source_name="Pattern source", source_url="https://example.com/pattern",
            tags=[qg.PATTERN_GENERATED_TAG], batch_id=batch_id, is_active=is_active)) for i in range(count)]
        return qg.GenerationResult(method="ai", saved_ids=ids)

    monkeypatch.setattr(qg, "generate_for_topic", fake_generate)
    res = batches.next_batch(db, generate_ai=True)
    assert res.status == "created", res.message
    assert calls and all(st == "authentic" and active is False for _, _, st, active in calls)
    new = batches.active_batch(db)
    counts = db.fetch_one(
        "SELECT count(*) FILTER (WHERE source_type = 'authentic') auth, "
        "count(*) FILTER (WHERE %(tag)s = ANY(tags)) gen, count(*) total FROM questions WHERE batch_id = %(b)s",
        {"b": new["id"], "tag": qg.PATTERN_GENERATED_TAG})
    assert counts["gen"] == res.details["authentic_generated_new"] > 0
    assert counts["auth"] == counts["gen"]  # every old authentic was used, so all authentic here are generated
    assert counts["auth"] / counts["total"] >= 0.25  # ~30% authentic kept
    assert db.fetch_value("SELECT status FROM question_pool_audit WHERE action = 'generate_authentic' "
                          "AND batch_id = %(b)s ORDER BY id DESC LIMIT 1", {"b": new["id"]}) == "ok"


def test_next_batch_skips_authentic_generation_when_disabled(db, client, candidate, monkeypatch):
    from app.services.questions import question_generation as qg

    monkeypatch.setattr(settings, "question_batch_generate_authentic", False)
    monkeypatch.setattr(settings, "llm_provider", "nvidia")
    monkeypatch.setattr(settings, "nvidia_api_key", "test-key-not-real")
    monkeypatch.setattr(batches, "_generate_ai", lambda *a, **k: 0)
    monkeypatch.setattr(batches, "_generate_tracks", lambda *a, **k: 0)  # UI/UX track top-up: own test
    monkeypatch.setattr(qg, "generate_for_topic", lambda *a, **k: pytest.fail("must not generate"))
    old = batches.active_batch(db)
    _serve(db, [r["id"] for r in db.fetch_all("SELECT id FROM questions WHERE batch_id = %(b)s", {"b": old["id"]})])
    batches.next_batch(db, generate_ai=True)
    assert db.fetch_value("SELECT count(*) FROM question_pool_audit WHERE action = 'generate_authentic'") == 0


def test_second_generation_job_is_blocked_by_lock(db):
    from app.db.connection import open_database

    with open_database() as other:
        assert other.fetch_value("SELECT pg_try_advisory_lock(%(k)s)", {"k": batches.LOCK_KEY})
        try:
            res = batches.next_batch(db, force=True, generate_ai=False)
            assert res.status == "locked"
        finally:
            other.fetch_value("SELECT pg_advisory_unlock(%(k)s)", {"k": batches.LOCK_KEY})


# ---------- selection ----------

def test_selection_prefers_unseen_then_globally_unused(db, client, candidate, other_candidate):
    ids = _add_ai(db, "wipro", 6, topic="Profit and loss", tag="sel")
    questions = fetch_questions(db, f"SELECT {QUESTION_COLUMNS} FROM questions q WHERE q.id = ANY(%(i)s)", {"i": ids})
    me = get_user_by_email(db, "candidate@example.com")
    pool.mark_seen(db, me.id, ids[:3], "assessment")
    picked = pool.pick_unseen(db, me.id, questions, 3, random.Random(1), set())
    assert {q.id for q in picked} == set(ids[3:])
    # Another user has seen nothing: the questions nobody was served yet come first.
    _serve(db, ids[:4])
    other = get_user_by_email(db, "other@example.com")
    picked = pool.pick_unseen(db, other.id, questions, 2, random.Random(2), set())
    assert {q.id for q in picked} == set(ids[4:])


def test_attempt_has_no_duplicates_and_mixes_sources(db, client, candidate):
    tcs = _company(db, "tcs")
    me = get_user_by_email(db, "candidate@example.com")
    _add_ai(db, "tcs", 12, tag="mix")
    spec = [engine.SectionSpec("Quant", "quantitative_aptitude", 10, 600)]
    attempt = engine.create_attempt(db, me, "t", spec, 1, 0, company_id=tcs.id)
    qids = [i.question_id for i in attempt.items if i.question_id]
    assert len(qids) == len(set(qids)) == 10
    rows = db.fetch_all("SELECT company_id, source_type FROM questions WHERE id = ANY(%(i)s)", {"i": qids})
    assert all(r["company_id"] == tcs.id for r in rows)
    authentic = sum(r["source_type"] == "authentic" for r in rows)
    available = db.fetch_value("SELECT count(*) FROM questions WHERE company_id = %(c)s AND is_active AND "
                               "source_type = 'authentic' AND category = 'quantitative_aptitude'", {"c": tcs.id})
    assert authentic == min(3, available)  # 30% of 10


def test_company_template_attempt_has_unique_items(client, candidate, db):
    templates = client.get("/assessments/templates", headers=candidate).json()
    t = next(t for t in templates if t["name"] == "Google-style Practice Test") if any(
        t["name"] == "Google-style Practice Test" for t in templates) else next(
        t for t in templates if t["name"] == "TCS-style Practice Test")
    r = client.post("/assessments/attempts", json={"template_id": t["id"]}, headers=candidate)
    assert r.status_code == 201, r.text
    ids = db.fetch_all("SELECT question_id FROM attempt_items WHERE attempt_id = %(a)s AND question_id IS NOT NULL",
                       {"a": r.json()["id"]})
    assert len(ids) == len({i["question_id"] for i in ids})


def test_inactive_questions_are_never_served(db):
    ids = _add_ai(db, "godrej", 3, active=False, tag="inactive")
    got = pool.topic_pool(db, "Percentages", _company(db, "godrej").id)
    assert not set(ids) & {q.id for q in got}


# ---------- report API ----------

def test_pool_report_api(client, admin, candidate):
    assert client.get("/admin/question-pool/report", headers=candidate).status_code == 403
    body = client.get("/admin/question-pool/report", headers=admin).json()
    for key in ("total_active", "by_company", "by_topic", "by_difficulty", "ai_ratio", "blank_company_active",
                "active_batch", "verification_status", "batches"):
        assert key in body
    assert body["blank_company_active"] == 0
    batches_body = client.get("/admin/question-pool/batches", headers=admin).json()
    assert batches_body["batches"] and "next_batch_due" in batches_body


# ---------- answers only after an attempt; hints never contain the answer ----------

def test_answer_locked_until_checked_and_hint_has_no_answer(client, candidate, admin, db):
    from app.services.questions.hints import build_hint

    qid = db.fetch_value("SELECT id FROM questions WHERE source_type = 'authentic' AND is_active "
                         "AND question_text LIKE 'Choose the word that best completes the sentence: The committee%%'")
    r = client.get(f"/questions/{qid}/answer", headers=candidate)
    assert r.status_code == 403 and r.json()["error"]["code"] == "answer_locked"
    hint = client.get(f"/questions/{qid}/hint", headers=candidate).json()["hint"]
    assert "announce " not in hint.lower() + " " and hint
    # an empty check reveals nothing and does not unlock
    assert client.post(f"/questions/{qid}/check", json={}, headers=candidate).status_code == 422
    assert client.get(f"/questions/{qid}/answer", headers=candidate).status_code == 403
    assert client.post(f"/questions/{qid}/check", json={"selected_option": 0}, headers=candidate).status_code == 200
    body = client.get(f"/questions/{qid}/answer", headers=candidate).json()
    assert body["explanation"] and body["correct_option_index"] is not None
    assert client.get(f"/questions/{qid}/answer", headers=admin).status_code == 200  # admins always
    # no authentic question's hint contains its keyed option (as a whole word)
    import re

    for q in fetch_questions(db, f"SELECT {QUESTION_COLUMNS} FROM questions q WHERE q.source_type = 'authentic'"):
        key = q.options[q.correct_option_index]
        assert not re.search(r"(?<![\w.])" + re.escape(key) + r"(?![\w])", build_hint(q), re.IGNORECASE), (q.id, key)


def test_practice_check_without_answer_reveals_nothing(client, candidate, db):
    qid = db.fetch_value("SELECT id FROM questions WHERE source_type = 'authentic' AND is_active LIMIT 1")
    r = client.post("/practice/check", json={"question_id": qid}, headers=candidate)
    assert r.status_code == 422 and "correct_option_index" not in r.text


def test_template_attempts_randomise_negative_marking(client, candidate, monkeypatch):
    import random as _r

    from app.api.routes import assessments as routes

    assert routes.pick_negative_marks(0.0, _r.Random(1)) in (0.0, settings.practice_negative_marks)
    seen = {routes.pick_negative_marks(0.0, _r.Random(i)) for i in range(40)}
    assert seen == {0.0, settings.practice_negative_marks}  # sometimes on, sometimes off
    assert {routes.pick_negative_marks(0.5, _r.Random(i)) for i in range(40)} == {0.0, 0.5}
    monkeypatch.setattr(settings, "practice_random_negative_marking", False)
    assert routes.pick_negative_marks(0.5) == 0.5
    monkeypatch.setattr(settings, "practice_random_negative_marking", True)
    t = next(t for t in client.get("/assessments/templates", headers=candidate).json() if t["name"] == "TCS-style Practice Test")
    assert t["negative_marks_random"] is True and t["negative_marks_if_on"] == settings.practice_negative_marks
    state = client.post("/assessments/attempts", json={"template_id": t["id"]}, headers=candidate).json()
    assert state["negative_marks"] in (0.0, settings.practice_negative_marks)


def test_bank_and_practice_answers_count_as_seen_used_and_analytics(client, candidate, db):
    ids = _add_ai(db, "wipro", 3, topic="Profit and loss", tag="bankused")
    me = get_user_by_email(db, "candidate@example.com")
    assert pool.served_ids(db, ids) == set()
    # Question bank check -> seen for this user, saved result, and "used" for the batch.
    r = client.post(f"/questions/{ids[0]}/check", json={"selected_option": 0, "shuffle": 5}, headers=candidate)
    assert r.status_code == 200
    assert pool.seen_ids(db, me.id, ids) == {ids[0]}
    assert pool.served_ids(db, ids) == {ids[0]}
    state = pool.my_practice_state(db, me.id, ids)
    assert state[ids[0]]["seen"] and state[ids[0]]["last_result"] is not None
    assert state[ids[1]] == {"seen": False, "last_result": None}
    # Topic practice check -> also saved and used.
    client.post("/practice/check", json={"question_id": ids[1], "selected_option": 0}, headers=candidate)
    assert pool.served_ids(db, ids) == {ids[0], ids[1]}
    # Bank list: the answered questions carry their state.
    page = client.get("/questions", params={"topic": "Profit and loss", "company": "wipro", "page_size": 100},
                      headers=candidate).json()
    by_id = {q["id"]: q for q in page["items"]}
    assert by_id[ids[0]]["seen"] and by_id[ids[0]]["last_result"] is not None
    # Analytics: practice block counts both answers.
    practice = client.get("/analytics/overview", headers=candidate).json()["practice"]
    assert practice["answered"] >= 2 and {"bank", "practice"} <= {s["context"] for s in practice["by_source"]}


def test_ui_ux_authentic_questions_cite_the_answer_source(db):
    from app.seed.authentic import authentic_ux_rows

    rows = authentic_ux_rows()
    assert len(rows) >= 15 and len({r["question_text"] for r in rows}) == len(rows)
    for r in rows:
        assert r["options"][r["correct_option_index"]] == r["keyed_option"]
        assert r["source_url"].startswith("https://") and r["source_name"]
    seeded = fetch_questions(db, f"SELECT {QUESTION_COLUMNS} FROM questions q "
                                 "WHERE q.source_type = 'authentic' AND q.category = 'ui_ux_design'")
    assert len(seeded) == len(rows)
    for q in seeded:
        assert q.answer_check == "published_source" and q.answer_source["url"] == q.source_url
