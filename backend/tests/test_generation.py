# ===== Yeh file kya karti hai =====
# Question generation ke tests. Sabse zaroori: template answers ko ALAG formula se dobara
# calculate karke check karna (har topic ke 300 random questions), aur AI path ke checks.

import json
import random
import re
from fractions import Fraction

import pytest

from app.core.config import settings
from app.repositories.companies import get_company_by_slug
from app.repositories.questions import get_question
from prepforge_ai.providers import nvidia
from app.services.questions import generation_jobs
from app.services.questions import question_generation as qg
from app.services.questions.question_templates import TEMPLATES, generate_from_template
from app.services.questions.templates_more import MORE_TEMPLATES


def _value(option: str) -> Fraction:
    """Option text -> number ('Rs 1,050.25' -> 1050.25, '5/36' -> 5/36, '8 days' -> 8)."""
    m = re.search(r"-?\d[\d,]*(?:\.\d+)?(?:/\d+)?", option)
    return Fraction(m.group(0).replace(",", ""))


def _nums(text: str) -> list[Fraction]:
    return [Fraction(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text)]


def _independent_answer(topic: str, q: str) -> Fraction | set:
    """Question text padh ke APNE formula se answer nikalo (template ka code use nahi karte)."""
    n = _nums(q)
    if topic == "Percentages":
        return n[0] * n[1] / 100
    if topic == "Profit and loss":
        cp, r = n[0], n[1]
        return cp * (100 + r) / 100 if "profit" in q else cp * (100 - r) / 100
    if topic == "Simple interest":
        return n[0] * n[1] * n[2] / 100
    if topic == "Compound interest":
        p, r, t = n[0], n[1], int(n[2])
        return p * (1 + r / 100) ** t - p
    if topic == "Time and work":
        a, b = n[0], n[1]
        return 1 / (1 / a + 1 / b)
    if topic == "Time, speed and distance":
        return n[0] / n[1] * Fraction(18, 5)
    if topic == "Ratio and proportion":
        a, b, total = n[0], n[1], n[2]
        return max(a, b) * total / (a + b)
    if topic == "Averages":
        cnt, avg, x = n[0], n[1], n[2]
        return (cnt * avg - x) / (cnt - 1)
    if topic == "Boats and streams":
        return (n[0] + n[1]) / 2
    if topic == "Pipes and cisterns":
        a, b = n[0], n[1]
        return 1 / (1 / a - 1 / b)
    if topic == "Clocks":
        h, m = n[0], n[1]
        angle = abs((h % 12) * 30 + m / 2 - m * 6)
        return min(angle, 360 - angle)
    if topic == "Probability":
        if "dice" in q:
            target = int(n[-1])
            return Fraction(sum(1 for x in range(1, 7) for y in range(1, 7) if x + y == target), 36)
        if "coins" in q:  # brute force over all toss outcomes
            coins, k = int(n[0]), int(n[1])
            from itertools import product

            outcomes = list(product("HT", repeat=coins))
            return Fraction(sum(1 for o in outcomes if o.count("H") == k), len(outcomes))
        if "bag" in q:
            r, b, g = n[0], n[1], n[2]
            colour = re.search(r"that it is (\w+)\?", q).group(1)
            return {"red": r, "blue": b, "green": g}[colour] / (r + b + g)
        if "deck" in q:  # build a real deck and count
            ranks = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
            deck = [(r_, s) for r_ in ranks for s in ["hearts", "diamonds", "clubs", "spades"]]
            red = lambda c: c[1] in ("hearts", "diamonds")  # noqa: E731
            face = lambda c: c[0] in ("J", "Q", "K")  # noqa: E731
            event = re.search(r"that it is (.+)\?", q).group(1)
            tests = {
                "a king": lambda c: c[0] == "K",
                "a heart": lambda c: c[1] == "hearts",
                "a face card (jack, queen or king)": face,
                "a red card": red,
                "a red king": lambda c: c[0] == "K" and red(c),
                "an ace or a king": lambda c: c[0] in ("A", "K"),
                "a black face card": lambda c: face(c) and not red(c),
                "a spade or an ace": lambda c: c[1] == "spades" or c[0] == "A",
            }
            return Fraction(sum(1 for c in deck if tests[event](c)), 52)
    if topic == "Number series":
        t = n[:5]
        d = [t[i + 1] - t[i] for i in range(4)]
        dd = [d[i + 1] - d[i] for i in range(3)]
        options = set()
        if len(set(d)) == 1:
            options.add(t[-1] + d[0])
        if all(x != 0 for x in t[:4]) and len({t[i + 1] / t[i] for i in range(4)}) == 1:
            options.add(t[-1] * (t[1] / t[0]))
        if len(set(dd)) == 1:
            options.add(t[-1] + d[-1] + dd[0])
        return options
    raise AssertionError(f"no independent solver for {topic}")


# New templates have their own independent solvers in test_templates_more.py
@pytest.mark.parametrize("topic", sorted(set(TEMPLATES) - set(MORE_TEMPLATES)))
def test_template_answers_are_independently_correct(topic):
    rng = random.Random(1234)
    for i in range(300):
        difficulty = ["easy", "medium", "hard"][i % 3]
        g = generate_from_template(topic, difficulty, rng)
        assert len(g.options) == 4 and len(set(g.options)) == 4, g.options
        assert 0 <= g.correct_option_index < 4
        keyed = _value(g.options[g.correct_option_index])
        expected = _independent_answer(topic, g.question_text)
        exact = all(re.fullmatch(r"\d+/\d+", o) for o in g.options)  # fraction answers compare exactly
        if exact:
            assert keyed == expected, (g.question_text, g.options)
            assert sum(_value(o) == expected for o in g.options) == 1
        elif isinstance(expected, set):
            assert keyed in expected, (g.question_text, g.options)
        else:
            # options are rounded to 2 decimals at most
            assert abs(keyed - expected) <= Fraction(1, 200), (g.question_text, g.options, float(expected))
        # no other option may also be correct (fractions were already compared exactly above)
        for j, opt in enumerate(g.options):
            if j != g.correct_option_index and not exact:
                other = _value(opt)
                if isinstance(expected, set):
                    assert other not in expected
                else:
                    assert abs(other - expected) > Fraction(1, 200), (g.question_text, g.options)
        if topic == "Probability":
            assert all(0 < _value(o) < 1 for o in g.options)


# ---------- structure / numeric checks ----------

def test_structure_rejects_bad_questions():
    good = qg.Candidate("What is the capital of India? Pick one.", ["Delhi", "Mumbai", "Pune", "Agra"], 0, "Delhi is the capital.")
    assert qg.check_structure(good) is None
    assert qg.check_structure(qg.Candidate(good.question_text, ["A", "A", "B", "C"], 0, good.explanation)) == "duplicate options"
    assert "all/none" in qg.check_structure(
        qg.Candidate(good.question_text, ["Delhi", "Mumbai", "Pune", "None of the above"], 0, good.explanation)
    )
    assert qg.check_structure(qg.Candidate(good.question_text, ["a", "b", "c", "d"], 0, "")) == "missing explanation"


def test_numeric_check_catches_wrong_key():
    c = qg.Candidate("A train covers 120 km in 2 hours. Speed?", ["40 km/h", "60 km/h", "80 km/h", "90 km/h"], 0,
                     "120/2 = 60", numeric_answer=60)
    assert qg.check_numeric(c) is not None  # keyed 40 but numeric answer says 60
    c.correct_option_index = 1
    assert qg.check_numeric(c) is None


# ---------- AI path with a fake model ----------

def _fake_nvidia(monkeypatch, generated: list[dict], solver_picks_correct=True):
    """Generator returns `generated`; solver answers with the letter of the keyed option (or a wrong one)."""
    keyed_text = {q["question"]: q["options"][q["correct_index"]] for q in generated}

    def fake_chat(messages, max_tokens=800, temperature=0.4, reasoning_effort="none"):
        prompt = messages[-1]["content"]
        if prompt.startswith("Write "):
            return json.dumps({"questions": generated})
        question = next(q for q in keyed_text if q in prompt)
        lines = dict(re.findall(r"^([ABCD])\. (.*)$", prompt, re.M))
        right = next(letter for letter, text in lines.items() if text == keyed_text[question])
        wrong = next(letter for letter in "ABCD" if letter != right)
        return json.dumps({"answer": right if solver_picks_correct else wrong})

    monkeypatch.setattr(nvidia, "chat", fake_chat)
    monkeypatch.setattr(settings, "llm_provider", "nvidia")
    monkeypatch.setattr(settings, "nvidia_api_key", "test-key-not-real")


AI_Q = {
    "question": "Which data structure follows First In First Out order?",
    "options": ["Stack", "Queue", "Tree", "Graph"],
    "correct_index": 1,
    "explanation": "A queue removes elements in the order they were added.",
    "numeric_answer": None,
}


def _company(db, slug="hcltech"):
    company = get_company_by_slug(db, slug)
    assert company is not None
    return company


def test_ai_question_saved_only_when_both_solves_agree(db, monkeypatch):
    _fake_nvidia(monkeypatch, [AI_Q])
    result = qg.generate_for_topic(db, _company(db), "Data structures basics", "medium", 1)
    assert result.method == "ai" and len(result.saved_ids) == 1
    q = get_question(db, result.saved_ids[0])
    assert q.source_type == "ai_generated" and q.verification_status == "unverified"
    assert q.similar_to == "HCLTech online assessment · Data structures basics"
    checks = q.generation_meta["checks"]
    assert checks["independent_solve_1"] == checks["independent_solve_2"] == "pass"
    assert "2 independent AI solves agreed" in q.check_summary


def test_ai_question_rejected_when_solver_disagrees(db, monkeypatch):
    _fake_nvidia(monkeypatch, [AI_Q], solver_picks_correct=False)
    result = qg.generate_for_topic(db, _company(db), "Data structures basics", "medium", 1)
    assert result.saved_ids == []
    assert result.rejected and "independent_solve" in result.rejected[0]["reason"]


def test_ai_question_rejected_on_numeric_mismatch(db, monkeypatch):
    bad = {**AI_Q, "question": "A train covers 120 km in 2 hours. What is its speed?",
           "options": ["40 km/h", "60 km/h", "80 km/h", "90 km/h"], "correct_index": 0,
           "explanation": "Speed = 120 / 2 = 60 km/h.", "numeric_answer": 60}
    _fake_nvidia(monkeypatch, [bad])
    result = qg.generate_for_topic(db, _company(db), "Data structures basics", "medium", 1)
    assert result.saved_ids == [] and "numeric_answer" in result.rejected[0]["reason"]


# ---------- authentic (pattern-based) generation: stricter than AI ----------

HCL_FACEPREP = "https://faceprep.in/article/hcl-recruitment-test-2026-pattern-and-cutoff/"


def _published(monkeypatch, status: str, answer_index: int | None = None):
    """Fake published-answer lookup (no network): found / none / conflict."""
    from app.services.questions.answer_verification import SourceVerdict

    sources = [] if status == "none" else [
        {"title": "Queue (abstract data type) - Wikipedia", "url": "https://en.wikipedia.org/wiki/Queue",
         "answer_index": answer_index}]
    if status == "conflict":
        sources.append({"title": "Other source", "url": "https://example.org", "answer_index": (answer_index + 1) % 4})
    verdict = SourceVerdict(status, answer_index if status == "found" else None, sources, [], "test verdict")
    monkeypatch.setattr(settings, "answer_source_provider", "wikipedia")
    monkeypatch.setattr(qg.av, "lookup_published_answer", lambda *a, **k: verdict)


def _prompts(monkeypatch) -> list[str]:
    """Record every prompt sent to the (fake) model."""
    seen: list[str] = []
    inner = nvidia.chat

    def spy(messages, **kw):
        seen.append(messages[-1]["content"])
        return inner(messages, **kw)

    monkeypatch.setattr(nvidia, "chat", spy)
    return seen


def test_authentic_ai_topic_saved_with_published_answer_and_own_prompt(db, monkeypatch):
    from app.core.constants import AUTHENTIC_LABEL

    _fake_nvidia(monkeypatch, [AI_Q])
    prompts = _prompts(monkeypatch)
    _published(monkeypatch, "found", answer_index=1)
    result = qg.generate_for_topic(db, _company(db), "Data structures basics", "medium", 1, source_type="authentic")
    assert len(result.saved_ids) == 1, result.rejected
    q = get_question(db, result.saved_ids[0])
    assert q.source_type == "authentic" and q.answer_check == "published_source"
    assert q.source_url == HCL_FACEPREP and q.source_name  # attributed to the source that lists the topic
    assert AUTHENTIC_LABEL in q.source_reference and "Auto-generated" in q.source_reference
    assert qg.PATTERN_GENERATED_TAG in q.tags and q.generation_meta["origin"] == "authentic auto-generated"
    assert HCL_FACEPREP in [p["source_url"] for p in q.pattern_basis]
    # the authentic prompt (not the AI one) was used, built from the documented sources
    gen = next(p for p in prompts if p.startswith("Write "))
    assert 'These public sources list "Data structures basics"' in gen and "HCL Recruitment Test" in gen


def test_authentic_rejected_when_only_ai_solves_agree(db, monkeypatch):
    _fake_nvidia(monkeypatch, [AI_Q])  # both AI solves would agree...
    _published(monkeypatch, "none")  # ...but no published source confirms the answer
    result = qg.generate_for_topic(db, _company(db), "Data structures basics", "medium", 1, source_type="authentic")
    assert result.saved_ids == [] and "published-source" in result.rejected[0]["reason"]


def test_authentic_rejected_when_published_sources_disagree(db, monkeypatch):
    _fake_nvidia(monkeypatch, [AI_Q])
    _published(monkeypatch, "conflict", answer_index=1)
    before = db.fetch_value("SELECT count(*) FROM questions")
    result = qg.generate_for_topic(db, _company(db), "Data structures basics", "medium", 1, source_type="authentic")
    assert result.saved_ids == [] and result.held_for_admin == []
    assert db.fetch_value("SELECT count(*) FROM questions") == before  # nothing saved, not even hidden


def test_authentic_ai_topic_needs_answer_search(db, monkeypatch):
    _fake_nvidia(monkeypatch, [AI_Q])
    monkeypatch.setattr(settings, "answer_source_provider", "none")
    with pytest.raises(ValueError, match="published-source"):
        qg.generate_for_topic(db, _company(db), "Data structures basics", "medium", 1, source_type="authentic")


def test_authentic_template_topic_answer_calculated_by_code(db):
    result = qg.generate_for_topic(db, _company(db), "Time and work", "medium", 2, source_type="authentic")
    assert result.method == "template" and len(result.saved_ids) == 2
    for qid in result.saved_ids:
        q = get_question(db, qid)
        assert q.source_type == "authentic" and q.answer_check == "code_computed"
        assert q.source_url and q.source_url != "None"


def test_authentic_needs_topic_listed_by_a_strong_source(db, monkeypatch):
    company = _company(db)
    # Logarithms is in HCLTech's topic map, but no fetched source lists it
    with pytest.raises(ValueError, match="not listed"):
        qg.generate_for_topic(db, company, "Logarithms", "medium", 1, source_type="authentic")
    # a single candidate report is not enough either
    db.execute("UPDATE pattern_sources SET confidence = 'single_report' WHERE company_id = %(c)s", {"c": company.id})
    with pytest.raises(ValueError, match="not listed"):
        qg.generate_for_topic(db, company, "Time and work", "medium", 1, source_type="authentic")


# ---------- API ----------

@pytest.fixture()
def inline_jobs(monkeypatch):
    monkeypatch.setattr(generation_jobs, "run_inline", True)


def test_generation_api_requires_admin(client, candidate):
    assert client.get("/admin/generation/topics", params={"company": "tcs"}, headers=candidate).status_code == 403
    body = {"company": "tcs", "topic": "Time and work", "count": 2}
    assert client.post("/admin/generation/jobs", json=body, headers=candidate).status_code == 403


def test_template_job_saves_labelled_questions(client, admin, candidate, inline_jobs):
    topics = client.get("/admin/generation/topics", params={"company": "tcs"}, headers=admin).json()
    assert topics["test_name"] == "TCS NQT"
    tw = next(t for s in topics["sections"] for t in s["topics"] if t["topic"] == "Time and work")
    assert tw["method"] == "template" and tw["available"] is True

    job = client.post("/admin/generation/jobs", json={"company": "tcs", "topic": "Time and work", "count": 3}, headers=admin).json()
    assert job["status"] == "finished" and len(job["saved_ids"]) == 3

    listed = client.get("/questions", params={"company": "tcs", "topic": "Time and work"}, headers=candidate).json()
    generated = [q for q in listed["items"] if q["similar_to"] and q["source_type"] == "ai_generated"]
    assert len(generated) >= 3
    assert all(q["similar_to"] == "TCS NQT · Time and work" for q in generated)
    assert all(q["check_summary"] == "Answer calculated exactly by code" for q in generated)
    assert all("generation_meta" not in q for q in generated)  # check details stay admin-only


def test_unknown_topic_and_ai_unavailable(client, admin, inline_jobs):
    r = client.post("/admin/generation/jobs", json={"company": "tcs", "topic": "Astrology"}, headers=admin)
    assert r.status_code == 422
    r = client.post("/admin/generation/jobs", json={"company": "tcs", "topic": "Syllogism"}, headers=admin)
    assert r.status_code == 503  # tests run with the mock provider


def test_ai_job_via_api(client, admin, inline_jobs, monkeypatch):
    _fake_nvidia(monkeypatch, [AI_Q])
    job = client.post(
        "/admin/generation/jobs", json={"company": "hcltech", "topic": "Data structures basics", "count": 1}, headers=admin
    ).json()
    assert job["status"] == "finished" and job["method"] == "ai" and len(job["saved_ids"]) == 1


def test_review_approve_and_reject(client, admin, candidate, inline_jobs):
    job = client.post("/admin/generation/jobs", json={"company": "tcs", "topic": "Percentages", "count": 1}, headers=admin).json()
    qid = job["saved_ids"][0]
    assert client.patch(f"/questions/{qid}/review", json={"verification_status": "verified"}, headers=candidate).status_code == 403
    r = client.patch(f"/questions/{qid}/review", json={"verification_status": "verified"}, headers=admin)
    assert r.json()["verification_status"] == "verified"
    client.patch(f"/questions/{qid}/review", json={"verification_status": "rejected"}, headers=admin)
    ids = {q["id"] for q in client.get("/questions", params={"page_size": 100, "topic": "Percentages"}, headers=candidate).json()["items"]}
    assert qid not in ids  # rejected questions are hidden from candidates


def test_new_companies_have_topic_maps_and_tests(client, candidate):
    slugs = {c["slug"] for c in client.get("/companies", headers=candidate).json()}
    assert {"tcs", "infosys", "accenture", "cognizant", "wipro", "capgemini", "deloitte", "hcltech", "nvidia", "godrej"} <= slugs
    nvidia_page = client.get("/companies/nvidia", headers=candidate).json()
    assert nvidia_page["topic_map"]["sources_note"].startswith("Topics compiled from publicly available")
    assert nvidia_page["templates"]  # practice test created from its sections


def test_admin_can_edit_topic_map(client, admin):
    new_map = {"test_name": "TCS NQT", "sources_note": "Updated by admin", "sections": [
        {"name": "Numerical Ability", "category": "quantitative_aptitude", "topics": ["Percentages", "Clocks"]}]}
    r = client.put("/companies/tcs/topic-map", json=new_map, headers=admin)
    assert r.status_code == 200 and r.json()["topic_map"]["sections"][0]["topics"] == ["Percentages", "Clocks"]


# ---------- role track: UI/UX design ----------

UX_Q = {
    "question": "A team checks normal-size body text against WCAG 2.1 level AA. What minimum contrast ratio applies "
                "to the text and its background in this new dashboard design?",
    "options": ["4.5:1", "3:1", "7:1", "2:1"],
    "correct_index": 0,
    "explanation": "WCAG 2.1 success criterion 1.4.3 (AA) requires 4.5:1 for normal text.",
    "numeric_answer": None,
}


def test_ui_ux_track_topics_only_for_track_companies(db):
    google, tcs = _company(db, "google"), _company(db, "tcs")
    found = qg.find_topic(google, "Accessibility")
    assert found == {"section": "UI/UX design", "category": "ui_ux_design", "topic": "Accessibility",
                     "track": "ui_ux_design"}
    assert qg.find_topic(tcs, "Accessibility") is None
    assert "ui_ux_design" not in {s["category"] for s in (google.topic_map or {}).get("sections", [])}  # map untouched


def test_ui_ux_track_generates_labelled_ai_questions(db, monkeypatch):
    _fake_nvidia(monkeypatch, [UX_Q])
    prompts = []
    real_chat = nvidia.chat
    monkeypatch.setattr(nvidia, "chat", lambda messages, **kw: (prompts.append(messages[-1]["content"]),
                                                                  real_chat(messages, **kw))[1])
    result = qg.generate_for_topic(db, _company(db, "microsoft"), "Accessibility", "medium", 1)
    assert result.method == "ai" and len(result.saved_ids) == 1, result.rejected
    q = get_question(db, result.saved_ids[0])
    assert q.category == "ui_ux_design" and q.source_type == "ai_generated"
    assert q.similar_to == "UI/UX design interview · Accessibility"
    assert "track:ui_ux_design" in q.tags and q.license_note == qg.TRACK_LICENSE_NOTE
    assert q.pattern_sources == []  # not attributed to Microsoft's test pattern
    assert "UI/UX design interview" in prompts[0] and "WCAG" in prompts[0]


def test_ui_ux_track_never_auto_generates_authentic(db):
    with pytest.raises(ValueError, match="role-track"):
        qg.generate_for_topic(db, _company(db, "google"), "Accessibility", "medium", 1, source_type="authentic")


def test_admin_topics_list_the_ui_ux_track(client, admin):
    data = client.get("/admin/generation/topics", params={"company": "amazon"}, headers=admin).json()
    ux = [s for s in data["sections"] if s.get("track") == "ui_ux_design"]
    assert ux and ux[0]["name"] == "UI/UX design" and len(ux[0]["topics"]) == 8
    tcs = client.get("/admin/generation/topics", params={"company": "tcs"}, headers=admin).json()
    assert not any(s.get("track") for s in tcs["sections"])


def test_batch_top_up_keeps_the_ui_ux_share(db, monkeypatch):
    from app.services.questions import batches

    monkeypatch.setattr(settings, "llm_provider", "nvidia")
    monkeypatch.setattr(settings, "nvidia_api_key", "test-key-not-real")
    calls = []

    def fake_generate(db_, company, topic, difficulty, count, **kw):
        calls.append((company.slug, topic, count, kw.get("batch_id")))
        return qg.GenerationResult(method="ai", saved_ids=list(range(count)))

    monkeypatch.setattr(qg, "generate_for_topic", fake_generate)
    current = batches.active_batch(db)
    new = batches.create_batch(db, status="building")
    row = db.fetch_one("SELECT count(*) FILTER (WHERE category = 'ui_ux_design') AS ux, count(*) AS total "
                       "FROM questions WHERE batch_id = %(b)s AND question_type IN ('mcq', 'numeric')",
                       {"b": current["id"]})
    assert row["ux"] > 0
    target = batches.ai_target(round(675 * row["ux"] / row["total"]))
    made = batches._generate_tracks(db, new["id"], current["id"], 675, progress=lambda m: None)
    assert made == target and calls
    assert {c[0] for c in calls} <= {"google", "microsoft", "amazon"} and all(c[3] == new["id"] for c in calls)
    assert {c[1] for c in calls} <= set(qg.ROLE_TRACKS["ui_ux_design"]["topics"])
