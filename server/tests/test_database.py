"""Isolated tests for SQLite database foundation and pragma configuration."""

from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.db.session import create_db_engine, get_db


def test_sqlite_connectivity_and_pragmas(tmp_path: Path) -> None:
    """Verify connectivity, foreign_keys, WAL mode, and busy_timeout on file SQLite."""
    db_file = tmp_path / "test_playvision.db"
    test_engine = create_db_engine(
        database_url=f"sqlite:///{db_file.as_posix()}",
        busy_timeout_ms=4321,
        enable_wal=True,
    )
    try:
        with test_engine.connect() as conn:
            assert conn.execute(text("SELECT 1")).scalar_one() == 1
            assert conn.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
            assert conn.execute(text("PRAGMA journal_mode")).scalar_one().lower() == "wal"
            assert conn.execute(text("PRAGMA busy_timeout")).scalar_one() == 4321

        # Verify pragma persists on a brand new connection after pool disposal.
        test_engine.dispose()
        with test_engine.connect() as conn:
            assert conn.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
    finally:
        test_engine.dispose()


def test_sqlite_foreign_key_enforcement(tmp_path: Path) -> None:
    """Verify SQLite rejects orphan child rows when foreign_keys is enabled."""
    db_file = tmp_path / "test_fk.db"
    test_engine = create_db_engine(
        database_url=f"sqlite:///{db_file.as_posix()}",
        busy_timeout_ms=5000,
        enable_wal=True,
    )
    try:
        with test_engine.begin() as conn:
            conn.execute(text("CREATE TABLE parent_tmp (id INTEGER PRIMARY KEY)"))
            conn.execute(
                text(
                    "CREATE TABLE child_tmp ("
                    "id INTEGER PRIMARY KEY, "
                    "parent_id INTEGER NOT NULL REFERENCES parent_tmp(id) ON DELETE CASCADE"
                    ")"
                )
            )
            conn.execute(text("INSERT INTO parent_tmp (id) VALUES (1)"))
            conn.execute(text("INSERT INTO child_tmp (id, parent_id) VALUES (10, 1)"))

        # Orphan insert must fail with IntegrityError.
        with pytest.raises(IntegrityError):
            with test_engine.begin() as conn:
                conn.execute(text("INSERT INTO child_tmp (id, parent_id) VALUES (20, 999)"))

        # Cascade delete should remove valid child row.
        with test_engine.begin() as conn:
            conn.execute(text("DELETE FROM parent_tmp WHERE id = 1"))
            remaining = conn.execute(text("SELECT COUNT(*) FROM child_tmp")).scalar_one()
            assert remaining == 0
    finally:
        test_engine.dispose()


def test_declarative_base_metadata_and_get_db_session(tmp_path: Path) -> None:
    """Verify Base metadata naming conventions and FastAPI get_db() lifecycle."""
    assert Base.metadata.naming_convention["fk"].startswith("fk_")

    db_file = tmp_path / "test_session.db"
    test_engine = create_db_engine(database_url=f"sqlite:///{db_file.as_posix()}")
    TestSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine, future=True)

    try:
        session = TestSession()
        try:
            assert session.execute(text("SELECT 1")).scalar_one() == 1
        finally:
            session.close()

        # Smoke-test the production dependency generator directly.
        gen = get_db()
        db = next(gen)
        try:
            assert db.execute(text("SELECT 1")).scalar_one() == 1
        finally:
            with pytest.raises(StopIteration):
                next(gen)
    finally:
        test_engine.dispose()
