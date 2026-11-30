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
    p = client.get("/coding/problems/count-primes", headers=candidate).json()
    assert p["hidden_test_count"] == 100
    assert "78498" not in str(p)  # hidden expected output never exposed
    assert set(p["starter_code"]) == {"python", "c", "cpp", "java"}


def test_execution_unavailable_without_judge0(client, candidate):
    assert client.get("/coding/status").json()["execution_available"] is False
    r = client.post(
        "/coding/problems/count-vowels/run", json={"language": "python", "source_code": "print(1)"}, headers=candidate
    )
    assert r.status_code == 503 and r.json()["error"]["code"] == "code_execution_unavailable"


def test_submission_with_fake_judge0_hides_hidden_cases(client, candidate, monkeypatch):
    from app.providers import judge0

    def fake_run(language, source, stdin, time_limit, memory_limit_kb):
        text = stdin.lower()
        return {"status_id": 3, "status": "accepted", "stdout": str(sum(text.count(v) for v in "aeiou")),
                "stderr": "", "compile_output": "", "time": "0.01", "memory": 1000}

    monkeypatch.setattr(judge0, "run", fake_run)
    r = client.post(
        "/coding/problems/count-vowels/submit", json={"language": "python", "source_code": "..."}, headers=candidate
    ).json()
    assert r["status"] == "accepted" and r["passed"] == r["total"] == 102
    hidden = [x for x in r["results"] if x["hidden"]]
    assert hidden and all("input" not in x and "expected_output" not in x for x in hidden)
    assert client.get("/coding/problems", headers=candidate).json()["classics"][2]["solved"] is True


def test_feedback_complexity_heuristic(client, candidate):
    code = "for i in range(n):\n    for j in range(n):\n        pass\n"
    r = client.post("/coding/problems/count-primes/feedback", json={"language": "python", "source_code": code}, headers=candidate)
    assert r.json()["complexity"]["max_loop_nesting"] == 2
    java = "for(int i=0;i<n;i++){\n  for(int j=0;j<n;j++){\n  }\n}\nfor(int k=0;k<n;k++){\n}\n"
    r = client.post("/coding/problems/count-primes/feedback", json={"language": "java", "source_code": java}, headers=candidate)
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
