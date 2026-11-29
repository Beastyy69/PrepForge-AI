# ===== Yeh file kya karti hai =====
# Purana simple psycopg connection helper (test.py jaisi chhoti scripts ke liye).
# API ka code app/db/connection.py (psycopg + connection pool + seedha SQL) use karta hai.

"""Legacy psycopg helper kept for small scripts (e.g. test.py).

API code uses app.db.connection (psycopg, pooled). This helper reads the database
name from settings (DATABASE_NAME) instead of the hardcoded "prepforge".
"""

import psycopg

from app.core.config import settings


# Database se direct connection kholta hai. Naam na do to .env wala DATABASE_NAME use hoga.
def connect_to_database(dbname: str | None = None) -> psycopg.Connection:
    return psycopg.connect(
        host=settings.database_host,
        port=settings.database_port,
        dbname=dbname or settings.database_name,
        user=settings.database_user,
        password=settings.database_password,
    )
