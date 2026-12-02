# ===== Yeh file kya karti hai =====
# Search, coding (fake Judge0) aur analytics ke tests.

from prepforge_ai.providers.embeddings import MockHashEmbedder
from app.providers.judge0 import normalise_output
from prepforge_ai.providers.rerank import LexicalReranker
from app.services.search import retrieval
from app.services.search.retrieval import SearchFilters


# ---------- retrieval ----------

def test_hybrid_search_with_attribution(client, candidate):
    r = client.get("/retrieval/search", params={"q": "train speed km/h", "limit": 3}, headers=candidate)
    assert r.status_code == 200
    body = r.json()
    top = body["results"][0]
    assert "train" in top["question_text"].lower()
    assert top["source"]["source_type"] == "ai_generated"
    assert set(top["matched_by"]) <= {"keyword", "semantic"}
    assert body["meta"]["embedder_is_mock"] is True


def test_metadata_filters(client, candidate):
    r = client.get(
        "/retrieval/search", params={"q": "process thread memory", "category": "technical"}, headers=candidate
    )
    assert r.json()["results"] and all(x["category"] == "technical" for x in r.json()["results"])


def test_semantic_failure_degrades_to_keyword(db, monkeypatch):
    class Broken(MockHashEmbedder):
        def embed(self, texts, input_type):
            raise RuntimeError("embedding service down")

    real = retrieval.get_retriever()
    broken = retrieval.Retriever(real.client, Broken(), LexicalReranker())
    broken.collection = real.collection
    out = broken.search(db, "simple interest", SearchFilters())
    assert out["meta"]["degraded"] is True
    assert out["results"], "keyword results still returned"


def test_reindex_admin_only(client, candidate, admin):
    assert client.post("/retrieval/reindex", headers=candidate).status_code == 403
    r = client.post("/retrieval/reindex", headers=admin)
    assert r.status_code == 200 and r.json()["indexed"] > 50


# ---------- coding ----------

def test_problem_hides_hidden_tests(client, candidate):
    p = client.get("/coding/problems/missing-number", headers=candidate).json()
    assert p["hidden_test_count"] == 100 and len(p["examples"]) == 3 and len(p["sample_tests"]) == 6
    assert p["origin"] == "authentic" and p["source_url"].startswith("https://leetcode.com/")
    assert p["examples"][0]["explanation"]
    assert set(p["starter_code"]) == {"python", "c", "cpp", "java"}


def test_execution_unavailable_without_judge0(client, candidate):
    assert client.get("/coding/status").json()["execution_available"] is False
    r = client.post(
        "/coding/problems/missing-number/run", json={"language": "python", "source_code": "print(1)"}, headers=candidate
    )
    assert r.status_code == 503 and r.json()["error"]["code"] == "code_execution_unavailable"


def _fake_missing(language, source, stdin, time_limit, memory_limit_kb):
    v = list(map(int, stdin.split()))
    n = v[0]
    return {"status_id": 3, "status": "accepted", "stdout": f"{n * (n + 1) // 2 - sum(v[1:])}\n",
            "stderr": "", "compile_output": "", "time": "0.01", "memory": 1000}


def test_submission_with_fake_judge0_hides_hidden_cases(client, candidate, monkeypatch):
    from app.providers import judge0

    monkeypatch.setattr(judge0, "run", _fake_missing)
    r = client.post(
        "/coding/problems/missing-number/submit", json={"language": "python", "source_code": "..."}, headers=candidate
    ).json()
    assert r["status"] == "accepted" and r["passed"] == r["total"] == 106
    hidden = [x for x in r["results"] if x["hidden"]]
    assert hidden and all("input" not in x and "expected_output" not in x for x in hidden)
    lib = client.get("/coding/problems", headers=candidate).json()["library"]
    assert next(p for p in lib if p["slug"] == "missing-number")["solved"] is True


def test_failing_small_hidden_case_is_shown(client, candidate, monkeypatch):
    from app.coding_bank import REGISTRY, build_tests
    from app.providers import judge0

    first_hidden, expected, _ = next(t for t in build_tests(REGISTRY["missing-number"]) if t[2])

    def wrong_on_first_hidden(language, source, stdin, *a):
        r = _fake_missing(language, source, stdin, *a)
        if stdin == first_hidden:
            r["stdout"] = "-1\n"
        return r

    monkeypatch.setattr(judge0, "run", wrong_on_first_hidden)
    r = client.post(
        "/coding/problems/missing-number/submit", json={"language": "python", "source_code": "..."}, headers=candidate
    ).json()
    failed = r["results"][-1]
    assert r["status"] == "wrong_answer" and failed["hidden"] is True
    assert failed["input"] == first_hidden and failed["expected_output"] == expected and failed["stdout"] == "-1\n"


def test_run_with_custom_cases_uses_reference_solution(client, candidate, monkeypatch):
    from app.providers import judge0

    monkeypatch.setattr(judge0, "run", _fake_missing)
    r = client.post(
        "/coding/problems/missing-number/run",
        json={"language": "python", "source_code": "...", "custom_inputs": ["4\r\n0 1 2 4  \r\n", "1\n1\n"]},
        headers=candidate,
    ).json()
    assert r["status"] == "accepted" and r["passed"] == 2
    assert [c["expected_output"] for c in r["results"]] == ["3", "0"]
    bad = client.post(
        "/coding/problems/missing-number/run",
        json={"language": "python", "source_code": "...", "custom_inputs": ["3\n1 1 2\n"]},
        headers=candidate,
    ).json()
    assert bad["status"] == "invalid_input" and "distinct" in bad["invalid"][0]["message"]


def test_feedback_complexity_heuristic(client, candidate):
    code = "for i in range(n):\n    for j in range(n):\n        pass\n"
    r = client.post("/coding/problems/two-sum/feedback", json={"language": "python", "source_code": code}, headers=candidate)
    assert r.json()["complexity"]["max_loop_nesting"] == 2
    assert "hash map" in r.json()["hint"]  # the problem's own hints when no AI provider is configured
    java = "for(int i=0;i<n;i++){\n  for(int j=0;j<n;j++){\n  }\n}\nfor(int k=0;k<n;k++){\n}\n"
    r = client.post("/coding/problems/two-sum/feedback", json={"language": "java", "source_code": java}, headers=candidate)
    assert r.json()["complexity"]["max_loop_nesting"] == 2


def test_output_normalisation():
    assert normalise_output("1 2 \n3\n\n") == normalise_output("1 2\n3")


# ---------- analytics ----------

def test_analytics_separates_objective_and_ai(client, candidate):
    body = {"sections": [{"name": "Q", "category": "quantitative_aptitude", "num_questions": 3, "duration_seconds": 60}]}
    a = client.post("/assessments/attempts", json=body, headers=candidate).json()
    client.post(f"/assessments/attempts/{a['id']}/submit", headers=candidate)
    data = client.get("/analytics/overview", headers=candidate).json()
    assert data["objective_assessments"]["attempts"] == 1
    assert data["objective_assessments"]["topic_accuracy"]
    assert "Not an objective score" in data["ai_practice_feedback"]["label"]
    assert "camera" not in str(data).lower()


def test_missing_vector_index_is_reported_as_degraded(db):
    from qdrant_client import QdrantClient

    empty = retrieval.Retriever(QdrantClient(location=":memory:"), MockHashEmbedder(), LexicalReranker())
    res = empty.search(db, "process thread", SearchFilters(question_types=["subjective"]), limit=5)
    assert res["meta"]["degraded"] is True  # used to be a silent [] with degraded=False
    assert res["results"]  # keyword search still answers
