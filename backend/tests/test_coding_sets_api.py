"""Per-user coding sets over the API (needs the test database)."""


def test_each_user_gets_own_50_problem_set(client, candidate, other_candidate):
    mine = client.get("/coding/problems", headers=candidate).json()
    theirs = client.get("/coding/problems", headers=other_candidate).json()
    assert mine["set_number"] == mine["current_set"] == 1 and len(mine["problems"]) == 50
    assert {p["slug"] for p in mine["problems"]}.isdisjoint({p["slug"] for p in theirs["problems"]})
    assert len(mine["classics"]) >= 40
    # same set on reload, not a new one
    assert client.get("/coding/problems", headers=candidate).json()["problems"] == mine["problems"]

    slug = mine["problems"][0]["slug"]
    detail = client.get(f"/coding/problems/{slug}", headers=candidate).json()
    assert detail["generated"] is True and len(detail["sample_tests"]) == 2 and detail["hidden_test_count"] == 100
    # another user's generated problem is private
    assert client.get(f"/coding/problems/{slug}", headers=other_candidate).status_code == 404


def test_next_set_after_all_50_submitted(client, candidate, monkeypatch):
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
    assert {p["slug"] for p in nxt["problems"]}.isdisjoint({p["slug"] for p in first["problems"]})
    old = client.get("/coding/problems", params={"set": 1}, headers=candidate).json()
    assert old["set_number"] == 1 and all(p["submitted"] for p in old["problems"])
