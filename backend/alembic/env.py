# ===== Yeh file kya karti hai =====
# Alembic setup: migrations kis database pe chalengi.
#   alembic upgrade head            -> dev database
#   alembic -x db=test upgrade head -> test database

"""Alembic environment.

Target database:
  alembic upgrade head              -> DATABASE_NAME (development)
  alembic -x db=test upgrade head   -> TEST_DATABASE_NAME
"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

import app.models  # noqa: F401  (registers all tables)
from app.core.config import settings
from app.db.session import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


# dev ya test - kaunse database ka URL.
def _url() -> str:
    target = context.get_x_argument(as_dictionary=True).get("db", "dev")
    name = settings.test_database_name if target == "test" else settings.database_name
    return settings.database_url(name)


# Bina database connect kiye SQL banana (rarely used).
def run_migrations_offline() -> None:
    context.configure(url=_url(), target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


# Database se connect karke migrations chalao.
def run_migrations_online() -> None:
    engine = create_engine(_url(), poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
