"""Admin generators: AI coding problems (sandbox-verified drafts) and AI interview questions."""

import subprocess
import sys

import pytest

from app.core.config import settings
from app.providers import judge0
from app.services.coding import ai_generator

SOLUTION = "import sys\nv = list(map(int, sys.stdin.read().split()))\nprint(max(v[1:]) - min(v[1:]))\n"
BRUTE = ("import sys\nv = list(map(int, sys.stdin.read().split()))\na = v[1:]\n"
         "print(max(abs(x - y) for x in a for y in a))\n")
WRONG_BRUTE = "import sys\nprint(0)\n"
GENERATOR = ("import random\nseed, size = map(int, input().split())\nrandom.seed(seed)\n"
             "n = random.randint(1, size)\nprint(n)\nprint(*[random.randint(-50, 50) for _ in range(n)])\n")


def _spec(brute=BRUTE):
    return {
        "title": "Temperature Spread", "statement": "Print the largest minus the smallest reading.",
        "input_format": "Line 1: n. Line 2: n integers.", "output_format": "One integer.",
        "constraints": ["1 <= n <= 100", "-50 <= value <= 50"],
        "examples": [{"input": "3\n1 5 2\n", "explanation": "5 - 1"}, {"input": "1\n7\n", "explanation": "one value"}],
        "hints": ["Track the minimum and maximum."], "tags": ["Array"],
        "solution": SOLUTION, "brute": brute, "generator": GENERATOR,
    }


def _local_python(language, source, inputs, *a, **k):
    """Test stand-in for the sandbox: runs the test's own tiny programs."""
    out = []
    for text in inputs:
        p = subprocess.run([sys.executable, "-c", source], input=text, capture_output=True, text=True, timeout=20)
        out.append({"status": "accepted" if p.returncode == 0 else "runtime_error", "stdout": p.stdout,
                    "stderr": p.stderr, "compile_output": "", "time": "0.01", "memory": 1})
    return out


@pytest.fixture()
def coding_gen(monkeypatch):
    monkeypatch.setattr(settings, "llm_provider", "nvidia")
    monkeypatch.setattr(settings, "nvidia_api_key", "test")
    monkeypatch.setattr(judge0, "available", lambda: True)
    monkeypatch.setattr(judge0, "run_many", _local_python)
    monkeypatch.setattr(ai_generator, "run_inline", True)
    monkeypatch.setattr(ai_generator, "SMALL_TESTS", 30)
    monkeypatch.setattr(ai_generator, "LARGE_TESTS", 20)
    monkeypatch.setattr(ai_generator, "MIN_TESTS", 30)
    return monkeypatch


def test_coding_generator_saves_verified_draft_then_publishes(client, admin, candidate, coding_gen):
    coding_gen.setattr(ai_generator, "ask_llm", lambda *a: _spec())
    job = client.post("/admin/generators/coding/jobs", json={"topic": "Arrays", "count": 1}, headers=admin).json()
    assert job["status"] == "finished" and len(job["saved"]) == 1, job
    slug = job["saved"][0]

    draft = client.get(f"/coding/problems/{slug}", headers=admin).json()
    assert draft["published"] is False and draft["origin"] == "ai_generated"
    assert draft["examples"][0]["output"] == "4"  # computed by the solution, not written by the AI
    assert len(draft["sample_tests"]) == 5 and draft["hidden_test_count"] >= 25
    assert client.get(f"/coding/problems/{slug}", headers=candidate).status_code == 404  # drafts are hidden
    lib = client.get("/coding/problems", headers=candidate).json()["library"]
    assert slug not in {p["slug"] for p in lib}

    drafts = client.get("/admin/generators/coding/drafts", headers=admin).json()
    assert drafts[0]["slug"] == slug and drafts[0]["checks"]["brute_force_compared"] >= 20
    assert client.post(f"/admin/generators/coding/problems/{slug}/publish", headers=admin).status_code == 200
    lib = client.get("/coding/problems", headers=candidate).json()["library"]
    assert slug in {p["slug"] for p in lib}


def test_coding_generator_rejects_when_brute_force_disagrees(client, admin, coding_gen):
    coding_gen.setattr(ai_generator, "ask_llm", lambda *a: _spec(brute=WRONG_BRUTE))
    job = client.post("/admin/generators/coding/jobs", json={"topic": "Arrays", "count": 1}, headers=admin).json()
    assert job["status"] == "finished" and job["saved"] == []
    assert any("disagree" in r for r in job["rejected"])


def test_coding_generator_needs_admin(client, candidate):
    assert client.get("/admin/generators/coding", headers=candidate).status_code == 403


def test_interview_generator_adds_to_reserve_and_removes(client, admin, db):
    r = client.post("/admin/generators/interview", json={"category": "hr", "count": 3}, headers=admin).json()
    assert r["generator"] == "ai-library" and len(r["created"]) == 3  # no LLM key in tests: AI-written library
    assert all(q["status"] == "reserve" for q in r["created"])
    reserve = client.get("/admin/generators/interview/questions", params={"category": "hr"}, headers=admin).json()
    assert {q["id"] for q in r["created"]} <= {q["id"] for q in reserve}
    qid = r["created"][0]["id"]
    assert client.delete(f"/admin/generators/interview/questions/{qid}", headers=admin).json()["result"] == "deleted"
