# Judge0 RapidAPI mode, STT availability rules, submit early-stop, company problem data.

import httpx


from app.core.config import settings
from app.providers import judge0
from app.seed.coding_data import COMPANY_CODING_PROBLEMS
from prepforge_ai.providers import stt


def test_judge0_rapidapi_sends_rapidapi_headers(monkeypatch):
    monkeypatch.setattr(settings, "judge0_url", "")
    monkeypatch.setattr(settings, "judge0_rapidapi_key", "test-key")
    seen = {}

    def fake_post(url, **kw):
        seen["url"], seen["headers"] = url, kw["headers"]
        return httpx.Response(200, json={"status": {"id": 3}, "stdout": judge0._b64("ok\n")},
                              request=httpx.Request("POST", url))

    monkeypatch.setattr(judge0.httpx, "post", fake_post)
    assert judge0.available() and judge0.provider_name() == "judge0-rapidapi"
    r = judge0.run("python", "print('ok')", "", 2.0, 128000)
    assert r["status"] == "accepted" and r["stdout"] == "ok\n"
    assert seen["url"] == "https://judge0-ce.p.rapidapi.com/submissions"
    assert seen["headers"]["X-RapidAPI-Key"] == "test-key"
    assert seen["headers"]["X-RapidAPI-Host"] == "judge0-ce.p.rapidapi.com"


def test_judge0_quota_and_bad_key_are_clear(monkeypatch):
    monkeypatch.setattr(settings, "judge0_rapidapi_key", "k")
    for code, expected in ((429, "code_execution_quota"), (403, "code_execution_unavailable")):
        monkeypatch.setattr(judge0.httpx, "post", lambda url, code=code, **kw: httpx.Response(code))
        try:
            judge0.run("python", "x", "", 2.0, 128000)
        except Exception as exc:  # AppError
            assert exc.code == expected
        else:
            raise AssertionError("expected an error")


def test_hosted_stt_needs_a_key_local_does_not(monkeypatch):
    s = settings  # prepforge_ai reads this same object (use_settings)
    monkeypatch.setattr(s, "stt_provider", "openai_compatible")
    monkeypatch.setattr(s, "stt_base_url", "https://api.groq.com/openai")
    monkeypatch.setattr(s, "stt_api_key", "")
    assert stt.stt_available() is False
    monkeypatch.setattr(s, "stt_api_key", "gsk_test")
    assert stt.stt_available() is True
    monkeypatch.setattr(s, "stt_api_key", "")
    monkeypatch.setattr(s, "stt_base_url", "http://localhost:8001")
    assert stt.stt_available() is True


def test_stt_sends_language_to_whisper(monkeypatch):
    s = settings  # prepforge_ai reads this same object (use_settings)
    monkeypatch.setattr(s, "stt_provider", "openai_compatible")
    monkeypatch.setattr(s, "stt_base_url", "https://api.groq.com/openai")
    monkeypatch.setattr(s, "stt_api_key", "gsk_test")
    monkeypatch.setattr(s, "stt_model", "whisper-large-v3-turbo")
    seen = {}

    def fake_post(url, **kw):
        seen["url"], seen["data"] = url, kw["data"]
        return httpx.Response(200, json={"text": " hello "}, request=httpx.Request("POST", url))

    monkeypatch.setattr(stt.httpx, "post", fake_post)
    assert stt.transcribe(b"audio", "a.webm", "audio/webm")["text"] == "hello"
    assert seen["url"] == "https://api.groq.com/openai/v1/audio/transcriptions"
    assert seen["data"]["model"] == "whisper-large-v3-turbo" and seen["data"]["language"] == "en"


def test_submit_stops_at_first_failure(client, candidate, monkeypatch):
    calls = []

    def fake_run(language, source, stdin, time_limit, memory_limit_kb):
        calls.append(stdin)
        return {"status_id": 3, "status": "accepted", "stdout": "wrong", "stderr": "", "compile_output": "",
                "time": "0.01", "memory": 1000}

    monkeypatch.setattr(judge0, "available", lambda: True)
    monkeypatch.setattr(judge0, "run", fake_run)
    r = client.post("/coding/problems/count-vowels/submit", json={"language": "python", "source_code": "x"},
                    headers=candidate).json()
    assert r["status"] == "wrong_answer" and r["passed"] == 0 and r["total"] == 102
    assert len(calls) <= 3 and len(r["results"]) == 1  # one parallel batch at most, report stops at test 1


def test_problem_list_has_company_and_attempted(client, candidate):
    rows = client.get("/coding/problems", headers=candidate).json()["classics"]
    assert len(rows) >= 40
    tcs = next(p for p in rows if p["slug"] == "move-zeros-to-end")
    assert tcs["company"] == {"slug": "tcs", "name": "TCS"} and tcs["attempted"] is False
    detail = client.get("/coding/problems/move-zeros-to-end", headers=candidate).json()
    assert detail["company"]["name"] == "TCS" and len(detail["sample_tests"]) == 2


def test_company_problem_data_is_well_formed():
    slugs = set()
    for p in COMPANY_CODING_PROBLEMS:
        assert p["slug"] not in slugs
        slugs.add(p["slug"])
        assert p["difficulty"] in {"easy", "medium", "hard"}
        visible = [t for t in p["tests"] if not t[2]]
        hidden = [t for t in p["tests"] if t[2]]
        # Every problem needs 100+ hidden tests; Tower of Hanoi (n = 1..12) tests every possible input instead.
        min_hidden = 10 if p["slug"] == "tower-of-hanoi-moves" else 100
        assert len(visible) >= 2 and len(hidden) >= min_hidden, (p["slug"], len(hidden))
        assert len({t[0] for t in p["tests"]}) == len(p["tests"]), f"{p['slug']}: duplicate test input"
        assert all(out.strip() for _, out, _ in p["tests"]), p["slug"]
    assert {"reverse-words", "count-primes", "move-zeros-to-end"} <= slugs




def test_seeded_database_has_every_json_test(db):
    # seed_all refreshes test cases of problems that were seeded before more tests were added
    for p in COMPANY_CODING_PROBLEMS:
        count = db.fetch_value(
            "SELECT count(*) FROM coding_test_cases t JOIN coding_problems c ON c.id = t.problem_id "
            "WHERE c.slug = %(slug)s",
            {"slug": p["slug"]},
        )
        assert count == len(p["tests"]), p["slug"]
