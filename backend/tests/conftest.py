# ===== Yeh file kya karti hai =====
# Tests ka setup. Tests SIRF test database (_test) pe chalte hain.
# Har test ek transaction me chalta hai jo end me rollback hota hai - koi data nahi bachta.
# Har API request apne SAVEPOINT me: commit na kiya kaam request ke end pe rollback (production jaisa).

"""Test setup. Tests ONLY ever touch the test database (TEST_DATABASE_NAME).

- Before any app import, DATABASE_NAME is pointed at the test database.
- A guard refuses to run unless the database name ends with "_test".
- Each test runs inside one psycopg transaction that is rolled back afterwards, so tests never
  leave data behind. Every API request inside a test runs in its own SAVEPOINT: a route's
  commit() keeps its work (for the rest of the test), and work a request did NOT commit is
  rolled back when the request ends - the same as production, where an unfinished
  transaction is rolled back when the connection goes back to the pool.
- Migrations (Alembic) and the seed script still use SQLAlchemy; the API code does not.
- External providers are forced to mock / unavailable.
"""

import os
from pathlib import Path

from dotenv import dotenv_values

_env = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
TEST_DB = os.environ.get("TEST_DATABASE_NAME") or _env.get("TEST_DATABASE_NAME") or "prepforge_ai_test"
# Safety: naam '_test' se khatam na ho to tests chalne hi nahi denge.
if not TEST_DB.endswith("_test"):
    raise RuntimeError(f"Refusing to run tests against '{TEST_DB}': test DB name must end with '_test'")

os.environ.update(
    {
        "DATABASE_NAME": TEST_DB,
        "ENVIRONMENT": "test",
        "LLM_PROVIDER": "mock",
        "EMBEDDING_PROVIDER": "mock",
        "RERANK_PROVIDER": "mock",
        "QDRANT_URL": "",
        "QDRANT_PATH": ":memory:",
        "STT_PROVIDER": "none",
        "JUDGE0_URL": "",
        "JUDGE0_RAPIDAPI_KEY": "",
        "CODE_RUNNER": "judge0",  # never call the public Wandbox service from tests
        "NVIDIA_API_KEY": "",
        "LOG_LEVEL": "WARNING",
        "QUESTION_BATCH_AUTO_GENERATE": "false",  # no background batch threads during tests
        "EMAIL_PROVIDER": "memory",  # verification emails go to app.core.email.outbox
    }
)

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from qdrant_client import QdrantClient  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402  (seed script only)

from app.core.config import settings  # noqa: E402
from app.core.rate_limit import limiter  # noqa: E402
from app.db import connection as pg  # noqa: E402
from app.db.session import engine  # noqa: E402  (seed script only)
from app.main import app  # noqa: E402
from prepforge_ai.providers.embeddings import MockHashEmbedder  # noqa: E402
from prepforge_ai.providers.rerank import LexicalReranker  # noqa: E402
from app.seed.seed import seed_all  # noqa: E402
from app.services.search.retrieval import Retriever, set_retriever  # noqa: E402

assert settings.database_name == TEST_DB and engine.url.database == TEST_DB


# Ek baar: migrations + seed data + search index.
@pytest.fixture(scope="session", autouse=True)
def prepared_database():
    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(cfg, "head")
    with Session(engine) as s:
        seed_all(s)  # idempotent; committed once into the TEST database only
    retriever = Retriever(QdrantClient(location=":memory:"), MockHashEmbedder(), LexicalReranker())
    with pg.open_database() as d:
        assert d.fetch_value("SELECT current_database()") == TEST_DB
        retriever.reindex_all(d)
    set_retriever(retriever)
    yield
    set_retriever(None)
    pg.pool.close_all()


class _TestDatabase(pg.Database):
    """psycopg Database for one test: everything is rolled back when the test ends."""

    def __init__(self, conn):
        super().__init__(conn)
        self._in_request = False
        conn.execute("SAVEPOINT test_start")

    def begin_request(self) -> None:
        self.conn.execute("SAVEPOINT request")
        self._in_request = True

    def end_request(self) -> None:
        # Like production: whatever the request did not commit is thrown away.
        self.conn.execute("ROLLBACK TO SAVEPOINT request")
        self.conn.execute("RELEASE SAVEPOINT request")
        self._in_request = False

    def commit(self) -> None:
        if self._in_request:  # keep the request's work, start a fresh savepoint for what follows
            self.conn.execute("RELEASE SAVEPOINT request")
            self.conn.execute("SAVEPOINT request")
        # outside a request (test code itself): the data simply stays in the test transaction

    def rollback(self) -> None:
        self.conn.execute("ROLLBACK TO SAVEPOINT request" if self._in_request else "ROLLBACK TO SAVEPOINT test_start")


# Har test ke liye ek connection + transaction jo baad me rollback hota hai.
@pytest.fixture()
def db():
    conn = pg.connect()  # DATABASE_NAME was switched to the test database above
    try:
        yield _TestDatabase(conn)
    finally:
        conn.rollback()
        conn.close()


# Fake browser jaisa client jo API call karta hai.
@pytest.fixture()
def client(db):
    def request_db():
        db.begin_request()
        try:
            yield db
        finally:
            db.end_request()

    app.dependency_overrides[pg.get_db] = request_db
    limiter.enabled = False
    limiter.reset()
    from app.core.email import outbox

    outbox.clear()
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    limiter.enabled = True


# Outbox me is email pe gaya sabse naya verification code.
def last_code(email: str) -> str:
    from app.core.email import outbox

    mail = next(m for m in reversed(outbox) if m["to"] == email.lower())
    return mail["subject"].split()[0]


# Test user banao (register + email code verify) aur uska token header do.
def _register(client, email, password="Passw0rd!", name="Test User"):
    r = client.post("/auth/register", json={"email": email, "password": password, "full_name": name})
    assert r.status_code == 201, r.text
    r = client.post("/auth/verify-email", json={"email": email, "code": last_code(email)})
    assert r.status_code == 200, r.text
    client.cookies.clear()  # use explicit headers in tests
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture()
def candidate(client):
    return _register(client, "candidate@example.com")


@pytest.fixture()
def other_candidate(client):
    return _register(client, "other@example.com")


# Admin test user.
@pytest.fixture()
def admin(client, db):
    headers = _register(client, "admin@example.com")
    db.execute("UPDATE users SET role = 'admin' WHERE email = %(email)s", {"email": "admin@example.com"})
    return headers
