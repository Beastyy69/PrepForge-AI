# ===== Yeh file kya karti hai =====
# SQLAlchemy -> seedha SQL conversion ke "behaviour lock" tests.
# Yeh tests conversion se PEHLE purane (ORM) code pe bhi chalaye gaye the, taaki pata rahe ki
# behaviour wahi hai: auth, hidden questions, option order, filters/pagination, writes, row lock.

"""Characterisation tests for the SQLAlchemy -> direct SQL conversion."""

import pytest

import psycopg
from psycopg.rows import dict_row

from tests.conftest import last_code

MCQ = {
    "question_text": "Conversion check: what is 6 times 7?",
    "topic": "Conversion Topic",
    "difficulty": "easy",
    "source_type": "original_practice",
    "category": "numerical_ability",
    "question_type": "mcq",
    "options": ["40", "41", "42", "43", "44"],
    "correct_option_index": 2,
    "explanation": "6 x 7 = 42",
}


@pytest.fixture(autouse=True)
def _mcq_company(db):
    # Migration 0005: every question needs a company.
    MCQ["company_id"] = db.fetch_value("SELECT id FROM companies WHERE slug = 'tcs'")


def _raw(db):
    """The psycopg connection behind the test transaction.

    (Written so the same tests also ran against the old SQLAlchemy session before the conversion.)
    """
    if hasattr(db, "fetch_one"):  # psycopg Database
        return db.conn
    db.flush()  # old SQLAlchemy Session
    return db.connection().connection.driver_connection


def _sql(db, query, params=None):
    with _raw(db).cursor(row_factory=dict_row) as cur:
        cur.execute(query, params or {})
        return cur.fetchall() if cur.description else []


def _create(client, admin, **changes):
    r = client.post("/questions", json={**MCQ, **changes}, headers=admin)
    assert r.status_code == 201, r.text
    return r.json()


# ---------- auth ----------

def test_email_is_case_insensitive_and_hash_never_returned(client):
    r = client.post("/auth/register", json={"email": "Mixed@Example.com", "password": "Passw0rd!", "full_name": "M"})
    assert r.status_code == 201 and r.json()["email"] == "mixed@example.com"
    assert "password_hash" not in r.text
    r = client.post("/auth/verify-email", json={"email": "MIXED@example.com", "code": last_code("mixed@example.com")})
    assert r.status_code == 200 and r.json()["user"]["email"] == "mixed@example.com"
    dup = client.post("/auth/register", json={"email": "MIXED@example.com", "password": "Passw0rd!", "full_name": "M"})
    assert dup.status_code == 409 and dup.json()["error"]["code"] == "email_taken"
    login = client.post("/auth/login", json={"email": "MiXeD@EXAMPLE.com", "password": "Passw0rd!"})
    assert login.status_code == 200 and "password_hash" not in login.text
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {login.json()['access_token']}"})
    assert set(me.json()) == {"id", "email", "full_name", "role", "created_at"}


def test_profile_update_and_inactive_user(client, candidate, db):
    r = client.patch("/auth/me", json={"full_name": "  New Name  "}, headers=candidate)
    assert r.status_code == 200 and r.json()["full_name"] == "New Name"
    assert client.get("/auth/me", headers=candidate).json()["full_name"] == "New Name"
    _sql(db, "UPDATE users SET is_active = false WHERE email = 'candidate@example.com'")
    r = client.get("/auth/me", headers=candidate)
    assert r.status_code == 401 and r.json()["error"]["code"] == "unauthorized"
    r = client.post("/auth/login", json={"email": "candidate@example.com", "password": "Passw0rd!"})
    assert r.status_code == 401


def test_wrong_current_password_keeps_old_password(client, candidate):
    r = client.post("/auth/me/password", json={"current_password": "Wrong123!", "new_password": "NewPassw0rd!"},
                    headers=candidate)
    assert r.status_code == 400 and r.json()["error"]["code"] == "invalid_password"
    assert client.post("/auth/login", json={"email": "candidate@example.com", "password": "Passw0rd!"}).status_code == 200


# ---------- question visibility, filters, pagination, option order ----------

def test_hidden_question_is_invisible_to_candidates_only(client, admin, candidate, db):
    q = _create(client, admin)
    _sql(db, "UPDATE questions SET is_hidden = true WHERE id = %(id)s", {"id": q["id"]})
    for path in (f"/questions/{q['id']}", f"/questions/{q['id']}/answer"):
        assert client.get(path, headers=candidate).status_code == 404
        assert client.get(path, headers=admin).status_code == 200
    assert client.post(f"/questions/{q['id']}/check", json={"selected_option": 0}, headers=candidate).status_code == 404
    cand = client.get("/questions", params={"topic": "conversion topic"}, headers=candidate).json()
    adm = client.get("/questions", params={"topic": "conversion topic"}, headers=admin).json()
    assert cand["total"] == 0 and adm["total"] == 1
    # admin-only details: generation_meta and is_hidden on the answer view
    assert client.get(f"/questions/{q['id']}/answer", headers=admin).json()["is_hidden"] is True


def test_rejected_questions_only_listed_when_asked(client, admin, candidate):
    q = _create(client, admin)
    client.patch(f"/questions/{q['id']}/review", json={"verification_status": "rejected"}, headers=admin)
    base = {"topic": "Conversion Topic"}
    assert client.get("/questions", params=base, headers=candidate).json()["total"] == 0
    r = client.get("/questions", params={**base, "verification_status": "rejected"}, headers=candidate).json()
    assert [i["id"] for i in r["items"]] == [q["id"]]


def test_filters_pagination_order_and_search(client, admin, candidate):
    ids = [_create(client, admin, question_text=f"Conversion paging question number {n}")["id"] for n in range(5)]
    _create(client, admin, topic="Other Conversion Topic", difficulty="hard")
    for who, ordered in ((candidate, False), (admin, True)):
        seen = []
        for page in (1, 2, 3):
            r = client.get("/questions", params={"topic": "CONVERSION TOPIC", "page": page, "page_size": 2},
                           headers=who).json()
            assert r["total"] == 5 and r["page"] == page and r["page_size"] == 2
            seen += [i["id"] for i in r["items"]]
        # admin: ordered by id; candidate: a personal scrambled order. Either way no duplicates across pages.
        assert (seen == ids) if ordered else (sorted(seen) == ids)
    r = client.get("/questions", params={"topic": "conversion topic", "page": 9, "page_size": 2}, headers=candidate)
    assert r.json()["items"] == [] and r.json()["total"] == 5
    r = client.get("/questions", params={"q": "paging question number 3", "difficulty": "easy"}, headers=candidate)
    assert ids[3] in [i["id"] for i in r.json()["items"]]
    r = client.get("/questions", params={"q": "aging questio"}, headers=candidate)  # ILIKE fallback (substring)
    assert set(ids) <= {i["id"] for i in r.json()["items"]}
    assert client.get("/questions", params={"difficulty": "hard", "topic": "other conversion topic"},
                      headers=candidate).json()["total"] == 1
    assert client.get("/questions", params={"page_size": 101}, headers=candidate).status_code == 422


def test_company_filter_and_company_brief(client, admin, candidate):
    company = client.get("/companies", headers=candidate).json()[0]
    q = _create(client, admin, company_id=company["id"])
    r = client.get("/questions", params={"company": company["slug"], "topic": "Conversion Topic"}, headers=candidate)
    item = r.json()["items"][0]
    assert item["id"] == q["id"]
    assert item["company"] == {"id": company["id"], "slug": company["slug"], "name": company["name"]}
    assert client.get("/questions", params={"company": "no-such-co", "topic": "Conversion Topic"},
                      headers=candidate).json()["total"] == 0
    r = client.post("/questions", json={**MCQ, "company_id": 999999}, headers=admin)
    assert r.status_code == 422


def test_option_order_is_per_user_stable_and_checkable(client, admin, candidate, other_candidate):
    q = _create(client, admin)
    a1 = client.get(f"/questions/{q['id']}", headers=candidate).json()["options"]
    a2 = client.get(f"/questions/{q['id']}", headers=candidate).json()["options"]
    b = client.get(f"/questions/{q['id']}", headers=other_candidate).json()["options"]
    adm = client.get(f"/questions/{q['id']}", headers=admin).json()["options"]
    assert a1 == a2 and sorted(a1) == sorted(MCQ["options"]) and sorted(b) == sorted(MCQ["options"])
    assert adm == MCQ["options"]
    listed = client.get("/questions", params={"topic": "Conversion Topic"}, headers=candidate).json()["items"][0]
    assert listed["options"] == a1
    shown = a1.index("42")
    r = client.post(f"/questions/{q['id']}/check", json={"selected_option": shown}, headers=candidate).json()
    assert r["is_correct"] is True and r["correct_option_index"] == shown
    reveal = client.get(f"/questions/{q['id']}/answer", headers=candidate).json()
    assert reveal["correct_option_index"] == shown and reveal["generation_meta"] is None
    assert "correct_option_index" not in client.get(f"/questions/{q['id']}", headers=candidate).json()


# ---------- writes ----------

def test_update_only_touches_updated_at_when_something_changed(client, admin, db):
    q = _create(client, admin, tags=["a", "b"])
    _sql(db, "UPDATE questions SET updated_at = '2020-01-01T00:00:00Z' WHERE id = %(id)s", {"id": q["id"]})
    r = client.put(f"/questions/{q['id']}", json={**MCQ, "tags": ["a", "b"]}, headers=admin)
    assert r.status_code == 200
    row = _sql(db, "SELECT updated_at, tags, options FROM questions WHERE id = %(id)s", {"id": q["id"]})[0]
    assert row["updated_at"].year == 2020  # identical body -> no UPDATE
    assert row["tags"] == ["a", "b"] and row["options"] == MCQ["options"]
    r = client.put(f"/questions/{q['id']}", json={**MCQ, "explanation": "changed"}, headers=admin)
    assert r.json()["explanation"] == "changed"
    assert _sql(db, "SELECT updated_at FROM questions WHERE id = %(id)s", {"id": q["id"]})[0]["updated_at"].year > 2020


def test_subjective_question_options_stored_as_json_null(client, admin, db):
    q = _create(client, admin, question_type="subjective", options=None, correct_option_index=None)
    row = _sql(db, "SELECT options IS NULL AS sql_null, jsonb_typeof(options) AS t FROM questions WHERE id = %(id)s",
               {"id": q["id"]})[0]
    assert row == {"sql_null": False, "t": "null"}  # SQLAlchemy stored Python None as JSON null


def test_delete_question_removes_pattern_links(client, admin, db):
    q = _create(client, admin)
    ps = _sql(db, "SELECT id FROM pattern_sources ORDER BY id LIMIT 1")[0]["id"]
    _sql(db, "INSERT INTO question_pattern_sources (question_id, pattern_source_id) VALUES (%(q)s, %(p)s)",
         {"q": q["id"], "p": ps})
    shown = client.get(f"/questions/{q['id']}", headers=admin).json()
    assert len(shown["pattern_basis"]) == 1
    assert client.delete(f"/questions/{q['id']}", headers=admin).status_code == 200
    assert _sql(db, "SELECT count(*) AS n FROM question_pattern_sources WHERE question_id = %(q)s", {"q": q["id"]})[0]["n"] == 0
    assert client.delete(f"/questions/{q['id']}", headers=admin).status_code == 404


def test_notifications_are_private(client, candidate, other_candidate, db):
    uid = _sql(db, "SELECT id FROM users WHERE email = 'candidate@example.com'")[0]["id"]
    oid = _sql(db, "SELECT id FROM users WHERE email = 'other@example.com'")[0]["id"]
    nid = _sql(db, "INSERT INTO notifications (user_id, message) VALUES (%(u)s, 'hello') RETURNING id", {"u": uid})[0]["id"]
    _sql(db, "INSERT INTO notifications (user_id, message) VALUES (%(u)s, 'other')", {"u": oid})
    assert client.post(f"/notifications/{nid}/read", headers=other_candidate).status_code == 404
    assert client.get("/notifications", headers=candidate).json()["unread"] == 1
    assert client.post("/notifications/read-all", headers=candidate).json() == {"ok": True}
    assert client.get("/notifications", headers=candidate).json()["unread"] == 0
    assert client.get("/notifications", headers=other_candidate).json()["unread"] == 1


# ---------- assessments: persistence + row lock ----------

CUSTOM = {
    "title": "Lock test",
    "sections": [{"name": "Quant", "category": "quantitative_aptitude", "num_questions": 2, "duration_seconds": 600}],
}


def test_answers_persist_between_requests(client, candidate):
    a = client.post("/assessments/attempts", json=CUSTOM, headers=candidate).json()
    item = a["items"][0]
    body = {"selected_option": 0} if item["question_type"] == "mcq" else {"numeric_response": 1.5}
    client.put(f"/assessments/attempts/{a['id']}/items/{item['id']}", json={**body, "marked_for_review": True},
               headers=candidate)
    again = client.get(f"/assessments/attempts/{a['id']}", headers=candidate).json()
    saved = next(i for i in again["items"] if i["id"] == item["id"])
    assert saved["marked_for_review"] is True and saved["visited"] is True
    assert (saved["selected_option"], saved["numeric_response"]) == (body.get("selected_option"), body.get("numeric_response"))
    listing = client.get("/assessments/attempts", params={"page_size": 1}, headers=candidate).json()
    assert listing["total"] == 1 and listing["items"][0]["id"] == a["id"]


def test_attempt_requests_lock_the_attempt_row(client, candidate, monkeypatch):
    """Attempt-changing routes read the attempt with SELECT ... FOR UPDATE (a row lock), so two
    simultaneous requests for the same attempt run one after the other. The history list does not lock.

    Both the old SQLAlchemy code and the new code send SQL through psycopg's Cursor.execute,
    so we record the SQL there.
    """
    import psycopg

    a = client.post("/assessments/attempts", json=CUSTOM, headers=candidate).json()
    sent: list[str] = []
    original = psycopg.Cursor.execute

    def spy(self, query, *args, **kwargs):
        sent.append(str(query))
        return original(self, query, *args, **kwargs)

    monkeypatch.setattr(psycopg.Cursor, "execute", spy)

    def locked() -> bool:
        return any("FOR UPDATE" in q.upper() and "ASSESSMENT_ATTEMPTS" in q.upper() for q in sent)

    client.get("/assessments/attempts", headers=candidate)
    assert not locked()
    item = a["items"][0]["id"]
    for method, path in (("get", ""), ("post", f"/items/{item}/view"), ("post", "/submit"), ("get", "/result")):
        sent.clear()
        getattr(client, method)(f"/assessments/attempts/{a['id']}{path}", headers=candidate)
        assert locked(), path


def test_interview_list_pagination(client, candidate):
    for _ in range(3):
        assert client.post("/interviews", json={"interview_type": "technical"}, headers=candidate).status_code == 201
    r = client.get("/interviews", params={"page": 2, "page_size": 2}, headers=candidate).json()
    assert r["total"] == 3 and len(r["items"]) == 1


# ---------- added after the conversion (these use the new psycopg layer directly) ----------

def test_failed_request_leaves_no_partial_rows(client, candidate, db):
    """create_attempt inserts the attempt and sections, then finds an empty section and raises 422.
    The route never commits, so nothing of that attempt may remain."""
    before = db.fetch_value("SELECT count(*) FROM assessment_attempts")
    bad = {"title": "x", "sections": [{"name": "HR", "category": "hr", "num_questions": 1, "duration_seconds": 60}]}
    r = client.post("/assessments/attempts", json=bad, headers=candidate)
    assert r.status_code == 422 and r.json()["error"]["code"] == "not_enough_questions"
    assert db.fetch_value("SELECT count(*) FROM assessment_attempts") == before


def test_readiness_reports_degraded_when_database_is_down(client):
    from app.db import connection as pg

    class BrokenPool:
        def get(self):
            raise psycopg.OperationalError("database is down")

        def put(self, conn):
            raise AssertionError("never connected, nothing to return")

    def broken_db():
        yield pg.Database(source=BrokenPool())

    from app.main import app

    app.dependency_overrides[pg.get_db] = broken_db
    body = client.get("/health/ready").json()
    assert body["status"] == "degraded" and body["database"] == "unavailable"


def test_pool_rolls_back_unfinished_work_before_reuse(db):
    from app.db import connection as pg

    conn = pg.connect()
    conn.execute("SELECT 1")  # opens a transaction
    pool = pg.ConnectionPool(max_idle=1)
    pool.put(conn)
    assert conn.info.transaction_status == psycopg.pq.TransactionStatus.IDLE
    assert pool.get() is conn  # reused after a successful ping
    pool.put(conn)
    pool.close_all()
    assert conn.closed


def test_user_input_is_data_not_sql(client, admin, candidate):
    q = _create(client, admin, question_text="Quote ' and percent % and underscore _ inside")
    for text in ("' OR 1=1 --", "%' ; DROP TABLE questions; --", "\\\\", "_"):
        r = client.get("/questions", params={"q": text, "topic": text}, headers=candidate)
        assert r.status_code == 200 and r.json()["total"] == 0
    r = client.get("/questions", params={"q": "percent % and", "topic": "Conversion Topic"}, headers=candidate)
    assert [i["id"] for i in r.json()["items"]] == [q["id"]]
    assert client.get("/companies/x' OR '1'='1", headers=candidate).status_code == 404
    assert client.get("/retrieval/search", params={"q": "'); DROP TABLE questions; --"},
                      headers=candidate).status_code == 200
    assert client.get(f"/questions/{q['id']}", headers=candidate).status_code == 200  # table still there
