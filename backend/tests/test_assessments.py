# ===== Yeh file kya karti hai =====
# Timed test engine ke tests. Clock ko fake karke time aage badhate hain.

"""Assessment engine: server timers, navigation, auto-submit, scoring, ownership."""

from datetime import UTC, datetime, timedelta

import pytest

from app.repositories import attempts as attempts_repo
from app.services.assessments import assessment_engine
from app.services.assessments import scoring
from app.services.assessments.scoring import AnswerKey


class Clock:
    def __init__(self):
        self.now = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)

    def advance(self, seconds):
        self.now += timedelta(seconds=seconds)


@pytest.fixture()
def clock(monkeypatch):
    c = Clock()
    monkeypatch.setattr(assessment_engine, "utcnow", lambda: c.now)
    return c


CUSTOM = {
    "title": "Timer test",
    "sections": [
        {"name": "Quant", "category": "quantitative_aptitude", "num_questions": 3, "duration_seconds": 60},
        {"name": "Logic", "category": "logical_reasoning", "num_questions": 2, "duration_seconds": 60},
    ],
    "marks_correct": 1,
    "negative_marks": 0.25,
}


def _correct_answer(db, item_id):
    snap = attempts_repo.get_item(db, item_id).snapshot
    if snap["question_type"] == "mcq":
        return {"selected_option": snap["correct_option_index"]}
    return {"numeric_response": snap["numeric_answer"]}


def _wrong_answer(db, item_id):
    snap = attempts_repo.get_item(db, item_id).snapshot
    if snap["question_type"] == "mcq":
        return {"selected_option": (snap["correct_option_index"] + 1) % len(snap["options"])}
    return {"numeric_response": snap["numeric_answer"] + 1000}


# ---------- pure scoring ----------

def test_scoring_rules():
    mcq = AnswerKey("mcq", correct_option_index=2)
    assert scoring.is_correct(mcq, 2, None) is True
    assert scoring.is_correct(mcq, 1, None) is False
    assert scoring.is_correct(mcq, None, None) is None
    num = AnswerKey("numeric", numeric_answer=7.2, numeric_tolerance=0.01)
    assert scoring.is_correct(num, None, 7.205) is True
    assert scoring.is_correct(num, None, 7.3) is False
    assert scoring.is_correct(num, None, float("nan")) is False
    assert scoring.marks_for(True, 1, 0.25) == 1
    assert scoring.marks_for(False, 1, 0.25) == -0.25
    assert scoring.marks_for(None, 1, 0.25) == 0


# ---------- API flow ----------

def test_templates_are_labelled_practice(client, candidate):
    templates = client.get("/assessments/templates", headers=candidate).json()
    assert len(templates) >= 4
    # Only companies whose own published page confirms the sections are verified (TCS iON, amazon.jobs).
    verified = {t["company"]["slug"] for t in templates if t["pattern_verified"]}
    assert verified == {"tcs", "amazon"}
    for t in templates:
        if t["pattern_verified"]:
            assert "company's own published test page" in t["pattern_label"]
            assert "not past papers" in t["pattern_label"]
        else:
            assert "Practice pattern" in t["pattern_label"]


def test_attempt_hides_answers_and_scores_deterministically(client, candidate, db, clock):
    r = client.post("/assessments/attempts", json=CUSTOM, headers=candidate)
    assert r.status_code == 201, r.text
    state = r.json()
    assert state["current_section"]["name"] == "Quant"
    assert state["overall_remaining_seconds"] == 120
    items = state["items"]
    assert len(items) == 3
    assert all("correct_option_index" not in i and "explanation" not in i for i in items)

    aid = state["id"]
    # 1 correct, 1 wrong, 1 unanswered (marked for review)
    client.post(f"/assessments/attempts/{aid}/items/{items[0]['id']}/view", headers=candidate)
    clock.advance(10)
    client.put(f"/assessments/attempts/{aid}/items/{items[0]['id']}", json=_correct_answer(db, items[0]["id"]), headers=candidate)
    client.put(f"/assessments/attempts/{aid}/items/{items[1]['id']}", json=_wrong_answer(db, items[1]["id"]), headers=candidate)
    clock.advance(5)
    r = client.put(f"/assessments/attempts/{aid}/items/{items[2]['id']}", json={"marked_for_review": True}, headers=candidate)
    assert next(i for i in r.json()["items"] if i["id"] == items[2]["id"])["marked_for_review"] is True

    # Results not available yet
    assert client.get(f"/assessments/attempts/{aid}/result", headers=candidate).status_code == 409

    r = client.post(f"/assessments/attempts/{aid}/submit", headers=candidate)
    assert r.json()["status"] == "submitted"
    result = client.get(f"/assessments/attempts/{aid}/result", headers=candidate).json()
    assert result["correct_count"] == 1
    assert result["wrong_count"] == 1
    assert result["unanswered_count"] == 3  # 1 in Quant + 2 in Logic
    assert result["score"] == pytest.approx(0.75)
    assert result["max_score"] == 5
    first = next(i for i in result["items"] if i["id"] == items[0]["id"])
    assert first["time_spent_seconds"] == pytest.approx(10.0)
    assert first["explanation"]

    # Submitting again is idempotent; answering after submit is rejected
    assert client.post(f"/assessments/attempts/{aid}/submit", headers=candidate).status_code == 200
    r = client.put(f"/assessments/attempts/{aid}/items/{items[0]['id']}", json={"selected_option": 0}, headers=candidate)
    assert r.status_code == 409


def test_section_timer_advances_and_locks_previous_section(client, candidate, clock):
    state = client.post("/assessments/attempts", json=CUSTOM, headers=candidate).json()
    aid, quant_item = state["id"], state["items"][0]["id"]
    clock.advance(61)  # Quant section (60 s) expired on the server
    state = client.get(f"/assessments/attempts/{aid}", headers=candidate).json()
    assert state["current_section"]["name"] == "Logic"
    assert state["current_section"]["remaining_seconds"] == 59
    assert state["sections"][0]["status"] == "closed"
    r = client.put(f"/assessments/attempts/{aid}/items/{quant_item}", json={"selected_option": 0}, headers=candidate)
    assert r.status_code == 409 and r.json()["error"]["code"] == "section_closed"


def test_auto_submit_on_expiry_even_if_browser_closed(client, candidate, clock):
    state = client.post("/assessments/attempts", json=CUSTOM, headers=candidate).json()
    clock.advance(500)  # long after both timers
    state = client.get(f"/assessments/attempts/{state['id']}", headers=candidate).json()
    assert state["status"] == "auto_submitted"
    result = client.get(f"/assessments/attempts/{state['id']}/result", headers=candidate).json()
    # exactly at the deadline (compared as a moment in time: the database may return it in its own time zone)
    assert datetime.fromisoformat(result["submitted_at"]) == datetime(2026, 1, 1, 10, 2, tzinfo=UTC)


def test_finish_section_early(client, candidate, clock):
    state = client.post("/assessments/attempts", json=CUSTOM, headers=candidate).json()
    clock.advance(20)
    state = client.post(f"/assessments/attempts/{state['id']}/next-section", headers=candidate).json()
    assert state["current_section"]["name"] == "Logic"
    assert state["current_section"]["remaining_seconds"] == 60
    state = client.post(f"/assessments/attempts/{state['id']}/next-section", headers=candidate).json()
    assert state["status"] == "submitted"


def test_invalid_option_rejected(client, candidate, clock):
    state = client.post("/assessments/attempts", json=CUSTOM, headers=candidate).json()
    mcq = next((i for i in state["items"] if i["question_type"] == "mcq"), None)
    r = client.put(f"/assessments/attempts/{state['id']}/items/{mcq['id']}", json={"selected_option": 9}, headers=candidate)
    assert r.status_code == 422


def test_template_attempt_and_history(client, candidate, clock):
    tid = client.get("/assessments/templates", headers=candidate).json()[0]["id"]
    state = client.post("/assessments/attempts", json={"template_id": tid}, headers=candidate).json()
    client.post(f"/assessments/attempts/{state['id']}/submit", headers=candidate)
    history = client.get("/assessments/attempts", headers=candidate).json()
    assert history["total"] == 1 and history["items"][0]["percentage"] == 0.0


def test_other_users_cannot_see_attempt(client, candidate, other_candidate, clock):
    state = client.post("/assessments/attempts", json=CUSTOM, headers=candidate).json()
    assert client.get(f"/assessments/attempts/{state['id']}", headers=other_candidate).status_code == 404
    assert client.post(f"/assessments/attempts/{state['id']}/submit", headers=other_candidate).status_code == 404


def test_empty_category_gives_clear_error(client, candidate):
    body = {"sections": [{"name": "HR", "category": "hr", "num_questions": 2, "duration_seconds": 60}]}
    r = client.post("/assessments/attempts", json=body, headers=candidate)
    assert r.status_code == 422 and r.json()["error"]["code"] == "not_enough_questions"


def test_admin_template_creation_requires_admin(client, candidate, admin):
    body = {"name": "T", "sections": [{"name": "Q", "category": "quantitative_aptitude", "num_questions": 2, "duration_seconds": 60}]}
    assert client.post("/assessments/templates", json=body, headers=candidate).status_code == 403
    assert client.post("/assessments/templates", json=body, headers=admin).status_code == 201
