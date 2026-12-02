"""Per-user coding sets over the API (needs the test database)."""

from collections import Counter


def test_each_set_is_25_authentic_and_25_ai_generated(client, candidate, other_candidate):
    mine = client.get("/coding/problems", headers=candidate).json()
    theirs = client.get("/coding/problems", headers=other_candidate).json()
    assert mine["set_number"] == mine["current_set"] == 1 and len(mine["problems"]) == 50
    assert len({p["slug"] for p in mine["problems"]}) == 50
    mix = Counter((p["origin"], p["difficulty"]) for p in mine["problems"])
    for origin in ("authentic", "ai_generated"):
        assert (mix[(origin, "easy")], mix[(origin, "medium")], mix[(origin, "hard")]) == (10, 10, 5)
    # every user gets their own order/selection from the shared bank
    assert [p["slug"] for p in mine["problems"]] != [p["slug"] for p in theirs["problems"]]
    assert len(mine["library"]) == 100
    # same set on reload, not a new one
    assert client.get("/coding/problems", headers=candidate).json()["problems"] == mine["problems"]

    slug = mine["problems"][0]["slug"]
    detail = client.get(f"/coding/problems/{slug}", headers=candidate).json()
    assert len(detail["sample_tests"]) >= 2 and detail["hidden_test_count"] >= 58
    # bank problems are shared, so another user can open them too
    assert client.get(f"/coding/problems/{slug}", headers=other_candidate).status_code == 200


def test_next_set_after_all_50_submitted_has_new_problems(client, candidate, monkeypatch):
    from app.providers import judge0

    monkeypatch.setattr(judge0, "available", lambda: True)
    monkeypatch.setattr(judge0, "run_many", lambda language, source, inputs, *a, **k: [
        {"status_id": 3, "status": "accepted", "stdout": "", "stderr": "", "compile_output": "", "time": None,
         "memory": None}] + [None] * (len(inputs) - 1))
    first = client.get("/coding/problems", headers=candidate).json()
    for p in first["problems"]:
        r = client.post(f"/coding/problems/{p['slug']}/submit", json={"language": "python", "source_code": "x"},
                        headers=candidate)
        assert r.status_code == 200
    nxt = client.get("/coding/problems", headers=candidate).json()
    assert nxt["current_set"] == 2 and nxt["submitted_in_current_set"] == 0
    # the bank has exactly 100 problems: set 2 is the other 50
    assert {p["slug"] for p in nxt["problems"]}.isdisjoint({p["slug"] for p in first["problems"]})
    old = client.get("/coding/problems", params={"set": 1}, headers=candidate).json()
    assert old["set_number"] == 1 and all(p["submitted"] for p in old["problems"])
