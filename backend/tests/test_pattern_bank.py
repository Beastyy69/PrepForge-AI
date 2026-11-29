# ===== Yeh file kya karti hai =====
# Company-pattern question bank ke tests:
#   - originality check (copy / sirf numbers badle -> reject)
#   - answer verification: published source wins, sources disagree -> admin queue, code output wins (sandbox)
#   - har user ko alag + unseen questions (pool khatam hone tak repeat nahi)
#   - "report a wrong answer" flow: queue, 3 users -> hidden, admin fix -> rescore + notifications

import json
import re

import pytest

from app.core.config import settings
from app.repositories import attempts as attempts_repo
from app.repositories.companies import get_company_by_slug
from app.repositories.questions import get_question, insert_question
from app.repositories.users import get_user_by_email
from app.providers import judge0
from prepforge_ai.providers import answer_search, nvidia
from app.services.assessments import assessment_engine as engine
from app.services.questions import question_generation as qg
from prepforge_ai.originality import check_originality, content_jaccard, is_number_swap_copy
from tests.conftest import _register

# ---------- originality ----------


def test_originality_rejects_copies_and_number_swaps():
    src = "A shopkeeper buys an article for Rs 450 and sells it for Rs 540. What is his profit percentage?"
    swapped = "A shopkeeper buys an article for Rs 800 and sells it for Rs 1000. What is his profit percentage?"
    ours = "Meena purchased a lamp and later sold it, gaining one fifth of her cost. Which gain percent did she earn?"
    assert is_number_swap_copy(swapped, src)
    assert check_originality(swapped, [src]) is not None
    assert content_jaccard(src, src) == 1.0 and check_originality(src, ["intro text. " + src + " more text"]) is not None
    assert check_originality(ours, [src]) is None
    assert not is_number_swap_copy(ours, src)


# ---------- fake AI / search / sandbox ----------

AI_Q = {
    "question": "Which data structure follows First In First Out order?",
    "options": ["Stack", "Queue", "Tree", "Graph"],
    "correct_index": 1,
    "explanation": "A queue removes elements in the order they were added.",
    "numeric_answer": None,
}


def _fake(monkeypatch, generated, judge_picks=None, code_batch=None):
    """generated: AI questions; judge_picks: {source title: option text}; code_batch: code questions."""
    calls = {"explain": 0}

    def fake_chat(messages, max_tokens=800, temperature=0.4, reasoning_effort="none", model=None):
        prompt = messages[-1]["content"]
        if "what is the output of this code" in prompt:
            return json.dumps({"questions": code_batch})
        if prompt.startswith("Write ") and "multiple-choice questions" in prompt:
            return json.dumps({"questions": generated})
        if prompt.startswith("You are checking"):
            title = re.search(r"SOURCE \((.+?)\):", prompt)[1]
            lines = dict(re.findall(r"^([ABCD])\. (.*)$", prompt, re.M))
            want = judge_picks[title]
            return json.dumps({"answer": next(k for k, v in lines.items() if v == want)})
        if prompt.startswith("Write a short step-by-step explanation"):
            calls["explain"] += 1
            return json.dumps({"explanation": "Rewritten explanation for the corrected answer."})
        # independent solve: pick the keyed option
        q = next(g for g in generated if g["question"] in prompt)
        lines = dict(re.findall(r"^([ABCD])\. (.*)$", prompt, re.M))
        return json.dumps({"answer": next(k for k, v in lines.items() if v == q["options"][q["correct_index"]])})

    monkeypatch.setattr(nvidia, "chat", fake_chat)
    monkeypatch.setattr(settings, "llm_provider", "nvidia")
    monkeypatch.setattr(settings, "nvidia_api_key", "test-key-not-real")
    return calls


def _sources(monkeypatch, docs):
    monkeypatch.setattr(answer_search, "enabled", lambda: True)
    monkeypatch.setattr(answer_search, "search", lambda query, limit=None: docs)


def _company(db, slug="hcltech"):
    company = get_company_by_slug(db, slug)
    assert company is not None
    return company


def test_published_source_overrides_ai_key_and_is_cited(db, monkeypatch):
    calls = _fake(monkeypatch, [AI_Q], judge_picks={"Queue (Wikipedia)": "Stack", "Stack (GfG)": "Stack"})
    # Pretend both sources say "Stack" (to prove the source wins over the AI's key "Queue").
    _sources(monkeypatch, [answer_search.SourceDoc("https://en.wikipedia.org/wiki/Queue", "Queue (Wikipedia)", "text a"),
                           answer_search.SourceDoc("https://www.geeksforgeeks.org/stack", "Stack (GfG)", "text b")])
    result = qg.generate_for_topic(db, _company(db), "Data structures basics", "medium", 1)
    q = get_question(db, result.saved_ids[0])
    assert q.options[q.correct_option_index] == "Stack"
    assert q.answer_check == "published_source" and q.answer_check_label == "Matches published source"
    assert q.answer_source == {"title": "Queue (Wikipedia)", "url": "https://en.wikipedia.org/wiki/Queue"}
    assert q.generation_meta["disagreement"]["resolution"] == "published source wins"
    assert calls["explain"] == 1 and q.explanation.startswith("Rewritten")
    # linked to researched pattern evidence, shown as "Pattern based on"
    assert q.pattern_sources and q.pattern_basis[0]["test_name"] == "HCLTech online assessment"
    assert all(p["source_url"].startswith("https://") for p in q.pattern_basis)


def test_sources_disagree_question_held_for_admin(db, monkeypatch, client, admin):
    _fake(monkeypatch, [AI_Q], judge_picks={"A": "Queue", "B": "Stack"})
    _sources(monkeypatch, [answer_search.SourceDoc("https://en.wikipedia.org/wiki/A", "A", "x"),
                           answer_search.SourceDoc("https://www.geeksforgeeks.org/b", "B", "y")])
    result = qg.generate_for_topic(db, _company(db), "Data structures basics", "medium", 1)
    assert result.saved_ids == [] and len(result.held_for_admin) == 1
    q = get_question(db, result.held_for_admin[0])
    assert q.is_hidden
    queue = client.get("/admin/reports", headers=admin).json()
    group = next(g for g in queue if g["question_id"] == q.id)
    assert group["kinds"] == ["source_conflict"]


def test_originality_rejects_copy_of_fetched_source(db, monkeypatch):
    copied = {**AI_Q, "question": "Which data structure follows First In First Out order of elements?"}
    _fake(monkeypatch, [copied], judge_picks={"Q": "Queue"})
    _sources(monkeypatch, [answer_search.SourceDoc("https://en.wikipedia.org/wiki/Q", "Q",
                                                   "Quiz: which data structure follows first in first out order?")])
    result = qg.generate_for_topic(db, _company(db), "Data structures basics", "medium", 1)
    assert result.saved_ids == [] and "published source" in result.rejected[0]["reason"]


def test_no_source_falls_back_to_ai_solves(db, monkeypatch):
    _fake(monkeypatch, [AI_Q])
    result = qg.generate_for_topic(db, _company(db), "Data structures basics", "medium", 1)
    q = get_question(db, result.saved_ids[0])
    assert q.answer_check == "ai_checked" and q.answer_check_label == "Checked by AI"
    assert q.answer_source is None


CODE_Q = {"language": "c", "code": '#include <stdio.h>\nint main(){int a=2,b=3;printf("%d", a*b);return 0;}',
          "options": ["5", "6", "8", "23"], "correct_index": 0, "explanation": "It adds 2 and 3, giving 5."}


def test_code_output_is_verified_by_running_it(db, monkeypatch):
    _fake(monkeypatch, [], code_batch=[CODE_Q])
    monkeypatch.setattr(judge0, "available", lambda: True)
    ran = []

    def fake_run(language, source, stdin, time_limit, memory_limit_kb):
        ran.append((language, source))
        return {"status": "accepted", "stdout": "6\n", "stderr": "", "compile_output": ""}

    monkeypatch.setattr(judge0, "run", fake_run)
    result = qg.generate_for_topic(db, _company(db), "C programming output", "medium", 1)
    assert result.method == "code" and ran and ran[0][0] == "c"
    q = get_question(db, result.saved_ids[0])
    assert q.options[q.correct_option_index] == "6"  # real output wins over the AI's "5"
    assert q.answer_check == "code_executed" and q.answer_check_label == "Verified by running code"
    assert q.generation_meta["disagreement"]["code_output"] == "6"
    assert "```c" in q.question_text


def test_code_that_fails_to_run_is_rejected(db, monkeypatch):
    _fake(monkeypatch, [], code_batch=[CODE_Q])
    monkeypatch.setattr(judge0, "available", lambda: True)
    monkeypatch.setattr(judge0, "run", lambda *a: {"status": "compilation_error", "stdout": "", "stderr": "",
                                                   "compile_output": "error: expected ';'"})
    result = qg.generate_for_topic(db, _company(db), "C programming output", "medium", 1)
    assert result.saved_ids == [] and "compilation_error" in result.rejected[0]["reason"]


def test_code_topic_without_sandbox_is_unavailable(client, admin):
    r = client.post("/admin/generation/jobs", json={"company": "nvidia", "topic": "C programming output"}, headers=admin)
    assert r.status_code == 503


# ---------- per-user pools: no repeats until the pool is used up ----------

def _pool(db, n=6, topic="OOP concepts", slug="hcltech"):
    c = _company(db, slug)
    ids = []
    for i in range(n):
        ids.append(insert_question(db, dict(
            question_text=f"Pool question {i}: which OOP idea is shown by example {i}?", topic=topic,
            difficulty="medium", category="cs_fundamentals", question_type="mcq",
            options=[f"Encapsulation {i}", f"Inheritance {i}", f"Polymorphism {i}", f"Abstraction {i}"],
            correct_option_index=i % 4, explanation="Because of the example.", company_id=c.id,
            source_type="ai_generated", answer_check="ai_checked", tags=[])))
    return ids


def test_practice_never_repeats_until_pool_used_up(client, candidate, other_candidate, db):
    ids = _pool(db)
    # Only this test's 6 questions in the topic pool (seeded authentic OOP questions go out of the active batch).
    db.execute("UPDATE questions SET is_active = false WHERE lower(topic) = 'oop concepts' AND NOT (id = ANY(%(ids)s))",
               {"ids": ids})
    params = {"company": "hcltech", "topic": "OOP concepts"}
    got = [client.get("/practice/next", params=params, headers=candidate).json() for _ in range(6)]
    assert sorted(g["id"] if "id" in g else g["question_id"] for g in got) == sorted(ids)
    assert got[-1]["unseen_left"] == 0
    assert all("correct_option_index" not in g for g in got)
    # 7th request: pool used up -> a new round starts (repeat allowed now)
    seventh = client.get("/practice/next", params=params, headers=candidate).json()
    assert seventh["question_id"] in ids and seventh["unseen_left"] == 5
    # the other user has a fresh pool and (very likely) different option orders
    other = {g["question_id"]: g["options"] for g in
             (client.get("/practice/next", params=params, headers=other_candidate).json() for _ in range(6))}
    mine = {g["question_id"]: g["options"] for g in got}
    assert any(other[i] != mine[i] for i in ids)
    # checking uses the user's own option order
    first = got[0]
    good = None
    for idx in range(4):
        r = client.post("/practice/check", json={"question_id": first["question_id"], "selected_option": idx},
                        headers=candidate).json()
        if r["is_correct"]:
            good = idx
    assert good is not None and first["options"][good].startswith(
        ["Encapsulation", "Inheritance", "Polymorphism", "Abstraction"][ids.index(first["question_id"]) % 4])


def test_practice_template_topic_gives_fresh_checkable_variants(client, candidate):
    params = {"company": "infosys", "topic": "Time and work"}  # (TCS style may ask for a typed number)
    a = client.get("/practice/next", params=params, headers=candidate).json()
    b = client.get("/practice/next", params=params, headers=candidate).json()
    assert a["kind"] == "variant" and a["question_text"] != b["question_text"]
    assert a["pattern_basis"] and a["answer_check_label"] == "Calculated by code"
    results = [client.post("/practice/check", json={"variant": a["variant"], "selected_option": i}, headers=candidate).json()
               for i in range(4)]
    assert sum(r["is_correct"] for r in results) == 1


def _user(db, email):
    user = get_user_by_email(db, email)
    assert user is not None
    return user


def test_assessment_uses_per_user_variants_and_unseen_pool(db, client, candidate, other_candidate):
    ids = _pool(db, n=10)
    c = _company(db)
    spec = [engine.SectionSpec("Technical", "cs_fundamentals", 5, 600, topics=["OOP concepts"]),
            engine.SectionSpec("Quant", "quantitative_aptitude", 4, 600, topics=["Time and work", "Percentages"])]
    u1, u2 = _user(db, "candidate@example.com"), _user(db, "other@example.com")
    a1 = engine.create_attempt(db, u1, "t", spec, 1, 0, company_id=c.id)
    a2 = engine.create_attempt(db, u1, "t", spec, 1, 0, company_id=c.id)
    b1 = engine.create_attempt(db, u2, "t", spec, 1, 0, company_id=c.id)
    def pool_ids(a, source="ai_generated"):
        return [i.question_id for i in a.items if i.question_id and i.snapshot["source_type"] == source]

    # Technical (5 slots): ~30% authentic (2) + 3 from the AI topic pool; the 2nd attempt only gets unseen ones.
    assert len(pool_ids(a1)) == len(pool_ids(a2)) == 3
    assert not set(pool_ids(a1)) & set(pool_ids(a2))
    assert set(pool_ids(a1)) | set(pool_ids(a2)) <= set(ids)
    # authentic: 2 of 5 in Technical + 1 of 4 in Quant
    assert len(pool_ids(a1, "authentic")) == 3 and not set(pool_ids(a1, "authentic")) & set(pool_ids(a2, "authentic"))
    variants = lambda a: [i.snapshot["question_text"] for i in a.items if i.snapshot.get("variant")]  # noqa: E731
    assert len(variants(a1)) == 3 and set(variants(a1)) != set(variants(a2)) and set(variants(a1)) != set(variants(b1))
    for item in a1.items:  # every variant can be rebuilt exactly from its stored seed
        if item.snapshot.get("variant"):
            from app.services.questions.reports import rebuild_check

            assert rebuild_check(item.snapshot)
        else:
            q = get_question(db, item.question_id)
            order = item.snapshot["option_order"]
            assert item.snapshot["options"] == [q.options[k] for k in order]
            assert item.snapshot["options"][item.snapshot["correct_option_index"]] == q.options[q.correct_option_index]


def test_company_template_attempt_via_api_has_only_company_questions(client, candidate, db):
    templates = client.get("/assessments/templates", headers=candidate).json()
    t = next(t for t in templates if t["name"] == "TCS-style Practice Test")
    assert all("topics" in s for s in t["sections"])
    r = client.post("/assessments/attempts", json={"template_id": t["id"]}, headers=candidate)
    assert r.status_code == 201, r.text
    attempt = attempts_repo.load_attempt(db, r.json()["id"])
    tcs = _company(db, "tcs")
    for item in attempt.items:
        if item.question_id:
            assert get_question(db, item.question_id).company_id in (tcs.id, None)
        else:
            assert item.snapshot["variant"]["company"] == "tcs"


# ---------- report a wrong answer ----------

def test_report_flow_hide_fix_rescore_notify(client, db, candidate, other_candidate, admin):
    (qid,) = _pool(db, n=1, topic="DBMS")
    q = get_question(db, qid)  # keyed answer index 0 ("Encapsulation 0") - pretend that's wrong
    u1 = _user(db, "candidate@example.com")
    attempt = engine.create_attempt(db, u1, "t", [engine.SectionSpec("T", "cs_fundamentals", 1, 600, topics=["DBMS"])],
                                    1, 0, company_id=q.company_id)
    item = attempt.items[0]
    shown = item.snapshot["options"]
    engine.save_answer(attempt, item.id, selected_option=shown.index("Inheritance 0"))
    engine.submit(attempt)
    attempts_repo.save_attempt(db, attempt)  # plain SQL: changes are saved explicitly
    db.commit()
    assert attempt.score == 0

    third = _register(client, "third@example.com")
    body = {"reason": "The correct answer should be Inheritance", "suggested_answer": "Inheritance 0"}
    r = client.post(f"/assessments/attempts/{attempt.id}/items/{item.id}/report", json=body, headers=candidate)
    assert r.status_code == 201 and r.json() == {"report_id": r.json()["report_id"], "open_reports": 1, "question_hidden": False}
    assert client.post(f"/questions/{qid}/report", json=body, headers=candidate).status_code == 409  # one per user
    queue = client.get("/admin/reports", headers=admin).json()
    assert next(g for g in queue if g["question_id"] == qid)["report_count"] == 1
    assert client.get(f"/questions/{qid}", headers=other_candidate).status_code == 200  # still live

    client.post(f"/questions/{qid}/report", json=body, headers=other_candidate)
    r = client.post(f"/questions/{qid}/report", json=body, headers=third).json()
    assert r["open_reports"] == 3 and r["question_hidden"] is True
    assert client.get(f"/questions/{qid}", headers=other_candidate).status_code == 404  # hidden until review
    assert queue == sorted(queue, key=lambda g: -g["report_count"])
    top = client.get("/admin/reports", headers=admin).json()[0]
    assert top["question_id"] == qid and top["report_count"] == 3 and top["is_hidden"]

    assert client.post(f"/admin/reports/questions/{qid}/resolve", json={"action": "fix", "correct_option_index": 1},
                       headers=candidate).status_code == 403
    out = client.post(f"/admin/reports/questions/{qid}/resolve",
                      json={"action": "fix", "correct_option_index": 1, "note": "Key was wrong"}, headers=admin).json()
    assert out == {"question_id": qid, "action": "fix", "reports_closed": 3, "attempts_rescored": 1, "notified": 3}
    q = get_question(db, qid)
    attempt = attempts_repo.load_attempt(db, attempt.id)
    assert q.correct_option_index == 1 and q.verification_status == "verified" and q.answer_check == "admin_verified"
    assert not q.is_hidden and attempt.score == 1 and attempt.correct_count == 1  # past attempt rescored
    note = client.get("/notifications", headers=other_candidate).json()
    assert note["unread"] == 1 and "corrected the answer" in note["items"][0]["message"]
    assert client.post(f"/notifications/{note['items'][0]['id']}/read", headers=other_candidate).json()["read"]
    assert client.get("/admin/reports", headers=admin).json() == [] or all(
        g["question_id"] != qid for g in client.get("/admin/reports", headers=admin).json())


def test_dismissed_report_keeps_answer_and_notifies(client, db, candidate, admin):
    (qid,) = _pool(db, n=1, topic="Operating systems")
    client.post(f"/questions/{qid}/report", json={"reason": "I think this is wrong"}, headers=candidate)
    out = client.post(f"/admin/reports/questions/{qid}/resolve", json={"action": "dismiss", "note": "Key is right"},
                      headers=admin).json()
    assert out["reports_closed"] == 1 and get_question(db, qid).correct_option_index == 0
    assert "answer is correct" in client.get("/notifications", headers=candidate).json()["items"][0]["message"]


def test_variant_item_report_and_fix(client, db, candidate, admin):
    u1 = _user(db, "candidate@example.com")
    attempt = engine.create_attempt(db, u1, "t", [engine.SectionSpec("Q", "quantitative_aptitude", 1, 600,
                                                                     topics=["Averages"])], 1, 0,
                                    company_id=_company(db, "infosys").id)
    item = attempt.items[0]
    assert item.question_id is None and item.snapshot["variant"]
    right = item.snapshot["correct_option_index"]
    engine.save_answer(attempt, item.id, selected_option=(right + 1) % 4)
    engine.submit(attempt)
    attempts_repo.save_attempt(db, attempt)
    db.commit()
    r = client.post(f"/assessments/attempts/{attempt.id}/items/{item.id}/report",
                    json={"reason": "Please double check"}, headers=candidate)
    assert r.status_code == 201
    group = next(g for g in client.get("/admin/reports", headers=admin).json() if g["is_variant"])
    rid = group["reports"][0]["id"]
    out = client.post(f"/admin/reports/{rid}/resolve", json={"action": "fix", "correct_option_index": (right + 1) % 4},
                      headers=admin).json()
    assert out["attempts_rescored"] == 1
    attempt = attempts_repo.load_attempt(db, attempt.id)
    assert attempt.score == 1
    assert db.fetch_value("SELECT status FROM question_reports WHERE id = %(id)s", {"id": rid}) == "resolved"


@pytest.mark.parametrize("path", ["/questions", "/assessments/templates"])
def test_report_requires_login(client, path):
    assert client.get(path).status_code == 401
