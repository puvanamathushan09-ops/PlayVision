"""Alembic migration environment configured for PlayVision."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool

from app.core.config import settings
from app.db.base import Base
from app.db.session import create_db_engine
import app.models  # noqa: F401 - register ORM models with Base.metadata

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_url() -> str:
    return settings.database_url


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    context.configure(
        url=get_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = create_db_engine(database_url=get_url())
    if connectable.url.drivername.startswith("sqlite"):
        # Ensure pool connections are not held open across CLI migration runs.
        connectable.dispose()
        from sqlalchemy import create_engine, event
        from app.db.session import _normalize_sqlite_url

        resolved_url, is_memory = _normalize_sqlite_url(get_url())
        connectable = create_engine(
            resolved_url,
            poolclass=pool.NullPool,
            connect_args={"check_same_thread": False},
            future=True,
        )

        @event.listens_for(connectable, "connect")
        def _configure_sqlite_migration(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            try:
                cursor.execute("PRAGMA foreign_keys = ON")
                cursor.execute(f"PRAGMA busy_timeout = {int(settings.sqlite_busy_timeout_ms)}")
                if settings.sqlite_wal_mode and not is_memory:
                    cursor.execute("PRAGMA journal_mode = WAL")
            finally:
                cursor.close()

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
