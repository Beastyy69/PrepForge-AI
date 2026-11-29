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
- The users table must already exist in the test database (migrations come in a later step).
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
        "LOG_LEVEL": "WARNING",
    }
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.rate_limit import limiter  # noqa: E402
from app.db import connection as pg  # noqa: E402
from app.main import app  # noqa: E402

assert settings.database_name == TEST_DB


# Ek baar: check karo ki sahi (test) database hai aur users table maujood hai.
@pytest.fixture(scope="session", autouse=True)
def prepared_database():
    with pg.open_database() as d:
        assert d.fetch_value("SELECT current_database()") == TEST_DB
        assert d.fetch_value("SELECT to_regclass('public.users')") is not None, "users table missing"
    yield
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
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    limiter.enabled = True


# Test user banao aur uska token header do.
def _register(client, email, password="Passw0rd!", name="Test User"):
    r = client.post("/auth/register", json={"email": email, "password": password, "full_name": name})
    assert r.status_code == 201, r.text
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
