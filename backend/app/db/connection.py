# ===== Yeh file kya karti hai =====
# PostgreSQL se seedha baat (psycopg driver). API ka har request ek connection + ek transaction leta hai.
#   - SQL me values hamesha %(naam)s placeholder se jaati hain - kabhi string jodkar nahi.
#   - Request khatam: commit() na hua ho to sab rollback.

"""Direct PostgreSQL access for the API using psycopg.

How a request uses the database:
1. `get_db()` borrows a connection from a small pool and wraps it in `Database`.
2. Route code runs SQL with `db.fetch_one/fetch_all/fetch_value/execute`.
   Values are ALWAYS passed separately as parameters (`%(name)s` placeholders),
   so user input never becomes part of the SQL text.
3. The route calls `db.commit()` when its work should be saved.
4. When the request ends, anything not committed is rolled back and the
   connection goes back to the pool.
"""

import queue
import threading
from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.core.config import settings

__all__ = ["Database", "Jsonb", "connect", "get_db", "open_database", "pool"]


def connect(dbname: str | None = None) -> psycopg.Connection:
    """Open one new connection. connect_timeout: fail after 5 s instead of hanging if PostgreSQL is down."""
    return psycopg.connect(
        host=settings.database_host,
        port=settings.database_port,
        dbname=dbname or settings.database_name,
        user=settings.database_user,
        password=settings.database_password,
        connect_timeout=5,
    )


class ConnectionPool:
    """A very small connection pool: keeps up to `max_idle` open connections for reuse.

    Opening a PostgreSQL connection is slow (network + login), so finished requests hand
    their connection back instead of closing it. Before reuse a connection is "pinged"
    with SELECT 1 so a connection killed by a database restart is replaced, not used.
    """

    def __init__(self, max_idle: int = 5) -> None:
        self._idle: queue.LifoQueue[psycopg.Connection] = queue.LifoQueue()
        self._max_idle = max_idle
        self._lock = threading.Lock()

    def get(self) -> psycopg.Connection:
        while True:
            try:
                conn = self._idle.get_nowait()
            except queue.Empty:
                return connect()
            try:
                conn.execute("SELECT 1")  # ping
                conn.rollback()  # end the tiny transaction the ping started
                return conn
            except psycopg.Error:
                conn.close()  # dead connection: drop it and try the next one

    def put(self, conn: psycopg.Connection) -> None:
        if conn.closed or conn.broken:
            return
        try:
            conn.rollback()  # never hand out a connection with an open transaction
        except psycopg.Error:
            conn.close()
            return
        with self._lock:
            if self._idle.qsize() < self._max_idle:
                self._idle.put(conn)
                return
        conn.close()

    def close_all(self) -> None:
        while True:
            try:
                self._idle.get_nowait().close()
            except queue.Empty:
                return


pool = ConnectionPool()


class Database:
    """One request's view of the database: a connection plus helper methods.

    Every method takes the SQL text and a dict of parameters, for example:

        db.fetch_one("SELECT id, email FROM users WHERE id = %(id)s", {"id": 7})

    Rows come back as dicts ({"id": 7, "email": "..."}).
    psycopg starts a transaction automatically on the first statement; nothing is
    saved until commit().
    """

    def __init__(self, conn: psycopg.Connection | None = None, source: "ConnectionPool | None" = None) -> None:
        self._conn = conn
        self._source = source

    @property
    def conn(self) -> psycopg.Connection:
        # The connection is borrowed on first use (like SQLAlchemy's session), so a route that
        # never runs SQL never connects, and a connection error happens inside the route's own code.
        if self._conn is None:
            self._conn = self._source.get()
        return self._conn

    def release(self) -> None:
        """Give the connection back to the pool (uncommitted work is rolled back there)."""
        if self._conn is not None and self._source is not None:
            self._source.put(self._conn)
        self._conn = None

    def _before_statement(self) -> None:
        """Hook for the test suite (keeps its rollback-only transaction in sync)."""

    def execute(self, sql: str, params: dict | None = None) -> psycopg.Cursor:
        """Run any statement. Returns the cursor (use .rowcount, or fetch RETURNING rows)."""
        self._before_statement()
        cur = self.conn.cursor(row_factory=dict_row)
        cur.execute(sql, params or {})
        return cur

    def fetch_one(self, sql: str, params: dict | None = None) -> dict | None:
        """First row as a dict, or None when the query returns no rows."""
        with self.execute(sql, params) as cur:
            return cur.fetchone()

    def fetch_all(self, sql: str, params: dict | None = None) -> list[dict]:
        with self.execute(sql, params) as cur:
            return cur.fetchall()

    def fetch_value(self, sql: str, params: dict | None = None):
        """First column of the first row (e.g. a COUNT), or None when there is no row."""
        row = self.fetch_one(sql, params)
        return None if row is None else next(iter(row.values()))

    def commit(self) -> None:
        self.conn.commit()

    def rollback(self) -> None:
        self.conn.rollback()


@contextmanager
def open_database() -> Iterator[Database]:
    """For code outside a request (background jobs, CLI): borrow a pooled connection."""
    db = Database(source=pool)
    try:
        yield db
    finally:
        db.release()  # rolls back anything that was not committed


def get_db() -> Iterator[Database]:
    """FastAPI dependency: one Database per request, always returned to the pool afterwards."""
    with open_database() as db:
        yield db
