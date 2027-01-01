"""SQLite-ready SQLAlchemy engine, session factory, and FastAPI dependency."""

from collections.abc import Generator
from pathlib import Path

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import BASE_DIR, settings


def _normalize_sqlite_url(database_url: str) -> tuple[str, bool]:
    """Resolve relative SQLite file paths against server/ and ensure directory exists.

    Returns a tuple of (resolved_url, is_memory_db).
    """
    parsed = make_url(database_url)
    if not parsed.drivername.startswith("sqlite"):
        return database_url, False

    db_path = parsed.database
    if not db_path or db_path == ":memory:":
        return database_url, True

    path_obj = Path(db_path)
    if not path_obj.is_absolute():
        path_obj = (BASE_DIR / path_obj).resolve()

    path_obj.parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{path_obj.as_posix()}", False


def create_db_engine(
    database_url: str | None = None,
    busy_timeout_ms: int | None = None,
    enable_wal: bool | None = None,
) -> Engine:
    """Create a SQLAlchemy engine configured for PlayVision."""
    raw_url = database_url if database_url is not None else settings.database_url
    timeout_ms = (
        busy_timeout_ms
        if busy_timeout_ms is not None
        else settings.sqlite_busy_timeout_ms
    )
    use_wal = enable_wal if enable_wal is not None else settings.sqlite_wal_mode

    resolved_url, is_memory = _normalize_sqlite_url(raw_url)
    is_sqlite = resolved_url.startswith("sqlite")

    connect_args: dict[str, object] = {}
    if is_sqlite:
        connect_args = {
            "check_same_thread": False,
            "timeout": timeout_ms / 1000.0,
        }

    db_engine = create_engine(
        resolved_url,
        connect_args=connect_args,
        future=True,
        pool_pre_ping=True,
    )

    if is_sqlite:

        @event.listens_for(db_engine, "connect")
        def _configure_sqlite_connection(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            try:
                cursor.execute("PRAGMA foreign_keys = ON")
                cursor.execute(f"PRAGMA busy_timeout = {int(timeout_ms)}")
                if use_wal and not is_memory:
                    cursor.execute("PRAGMA journal_mode = WAL")
                    cursor.execute("PRAGMA synchronous = NORMAL")
            finally:
                cursor.close()

    return db_engine


engine = create_db_engine()
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    future=True,
)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session per FastAPI request and close it cleanly."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
