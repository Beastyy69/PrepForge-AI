# ===== Yeh file kya karti hai =====
# Question bank API ke tests: permission, validation, filters, pagination.

"""Question bank API: auth, authorization, validation, filters, pagination."""

import pytest

MCQ = {
    "question_text": "What is 2 + 2?",
    "topic": "Arithmetic",
    "difficulty": "easy",
    "source_type": "original_practice",
    "category": "numerical_ability",
    "question_type": "mcq",
    "options": ["3", "4", "5"],
    "correct_option_index": 1,
    "explanation": "2 + 2 = 4",
}


@pytest.fixture(autouse=True)
def _mcq_company(db):
    # Migration 0005: every question needs a company.
    MCQ["company_id"] = db.fetch_value("SELECT id FROM companies WHERE slug = 'tcs'")


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_reports_integrations(client):
    body = client.get("/health/ready").json()
    assert body["database"] == "ok"
    assert body["integrations"]["llm"]["is_mock"] is True
    assert body["integrations"]["code_execution"]["available"] is False
    assert "nvidia_api_key" not in str(body).lower()


def test_questions_require_login(client):
    r = client.get("/questions")
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "unauthorized"


def test_candidate_cannot_create_question(client, candidate):
    r = client.post("/questions", json=MCQ, headers=candidate)
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "forbidden"


def test_admin_crud(client, admin):
    r = client.post("/questions", json=MCQ, headers=admin)
    assert r.status_code == 201, r.text
    qid = r.json()["id"]
    assert r.json()["correct_option_index"] == 1

    r = client.put(f"/questions/{qid}", json={**MCQ, "difficulty": "medium"}, headers=admin)
    assert r.status_code == 200 and r.json()["difficulty"] == "medium"

    r = client.delete(f"/questions/{qid}", headers=admin)
    assert r.status_code == 200
    assert client.get(f"/questions/{qid}", headers=admin).status_code == 404


def test_create_question_rejects_invalid_difficulty(client, admin):
    r = client.post("/questions", json={**MCQ, "difficulty": "expert"}, headers=admin)
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"


def test_mcq_needs_valid_answer_index(client, admin):
    r = client.post("/questions", json={**MCQ, "correct_option_index": 7}, headers=admin)
    assert r.status_code == 422


def test_official_sample_with_source_url_is_accepted(client, admin):
    r = client.post(
        "/questions",
        json={**MCQ, "source_type": "official_sample", "source_url": "https://example.com/sample", "year": 2024},
        headers=admin,
    )
    assert r.status_code == 201


def test_generated_question_cannot_claim_recruitment_year(client, admin):
    r = client.post("/questions", json={**MCQ, "source_type": "ai_generated", "year": 2024}, headers=admin)
    assert r.status_code == 422


def test_candidate_listing_hides_answers(client, candidate):
    r = client.get("/questions", params={"category": "numerical_ability"}, headers=candidate)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] >= 8
    first = body["items"][0]
    assert "correct_option_index" not in first and "explanation" not in first
    assert first["source_type"] == "ai_generated"  # seed questions are AI-written


def test_filters_search_and_pagination(client, candidate):
    r = client.get("/questions", params={"q": "train speed", "page_size": 5}, headers=candidate)
    assert r.status_code == 200
    assert any("train" in i["question_text"].lower() for i in r.json()["items"])

    page1 = client.get("/questions", params={"page_size": 3, "page": 1}, headers=candidate).json()
    page2 = client.get("/questions", params={"page_size": 3, "page": 2}, headers=candidate).json()
    assert len(page1["items"]) == 3
    assert {i["id"] for i in page1["items"]}.isdisjoint({i["id"] for i in page2["items"]})

    tcs = client.get("/questions", params={"company": "tcs"}, headers=candidate).json()
    assert tcs["total"] > 0 and all(i["company"]["slug"] == "tcs" for i in tcs["items"])

    assert client.get("/questions", params={"page_size": 500}, headers=candidate).status_code == 422


def test_practice_check_is_deterministic(client, candidate):
    item = client.get("/questions", params={"q": "15% of 240"}, headers=candidate).json()["items"][0]
    # Options come in this user's own (stable) order, so look the answer up by text.
    right_idx = item["options"].index("36")
    wrong_idx = (right_idx + 1) % 4
    wrong = client.post(f"/questions/{item['id']}/check", json={"selected_option": wrong_idx}, headers=candidate).json()
    right = client.post(f"/questions/{item['id']}/check", json={"selected_option": right_idx}, headers=candidate).json()
    assert wrong["is_correct"] is False and right["is_correct"] is True
    assert right["correct_option_index"] == right_idx
    again = client.get(f"/questions/{item['id']}", headers=candidate).json()
    assert again["options"] == item["options"]  # same user -> same order every time


def test_companies(client, candidate):
    slugs = {c["slug"] for c in client.get("/companies", headers=candidate).json()}
    assert {"tcs", "infosys", "accenture"} <= slugs
    detail = client.get("/companies/tcs", headers=candidate).json()
    # TCS's section pattern is confirmed by its own TCS iON page -> verified, with the official source listed.
    assert detail["pattern_verified"] is True
    assert any(s["confidence"] == "official" and "tcsion.com" in s["source_url"] for s in detail["pattern_sources"])
    infosys = client.get("/companies/infosys", headers=candidate).json()
    assert infosys["pattern_verified"] is False  # only prep-site reports, no official page
    assert infosys["pattern_sources"] and all(s["confidence"] != "official" for s in infosys["pattern_sources"])
    assert detail["question_count"] > 0
    assert client.get("/companies/nope", headers=candidate).status_code == 404


def test_admin_question_list_includes_answers_but_candidate_list_does_not(client, admin, candidate):
    admin_items = client.get("/questions", params={"page_size": 5}, headers=admin).json()["items"]
    mcq = next(q for q in admin_items if q["question_type"] == "mcq")
    assert mcq["correct_option_index"] is not None and "explanation" in mcq and "answer_check" in mcq
    cand_items = client.get("/questions", params={"page_size": 5}, headers=candidate).json()["items"]
    assert cand_items and all("correct_option_index" not in q and "explanation" not in q for q in cand_items)
