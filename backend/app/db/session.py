# ===== Yeh file kya karti hai =====
# SQLAlchemy setup jo ab SIRF Alembic migrations (Base = models ka schema) aur seed script ke liye hai.
# API ab yeh use nahi karta - API ka database code app/db/connection.py (psycopg, seedha SQL) me hai.

"""SQLAlchemy engine/session for Alembic (Base metadata) and the seed script only.

The API does not use this module; see app/db/connection.py (psycopg + plain SQL).
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings


# Saare tables (models) is Base class se bante hain.
class Base(DeclarativeBase):
    pass


# Engine = database se connection ka pool.
# connect_timeout: database band ho to 5 second me error do, hamesha ke liye atko mat.
engine = create_engine(settings.database_url(), pool_pre_ping=True, connect_args={"connect_timeout": 5})
# Session = database se baat karne ka ek 'conversation'.
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
