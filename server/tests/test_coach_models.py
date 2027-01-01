"""Isolated tests for Coach and CoachSession models and initial Alembic migration."""

from datetime import datetime, timedelta, timezone
import hashlib
import os
from pathlib import Path
import secrets

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.core.config import BASE_DIR
from app.db.session import create_db_engine
from app.models import Coach, CoachSession


def _sha256_hex(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _future_utc_iso(hours: int = 24) -> str:
    dt = datetime.now(timezone.utc) + timedelta(hours=hours)
    return dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def test_alembic_upgrade_and_downgrade_isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify Alembic migration cleanly creates and drops coaches and coach_sessions."""
    db_file = tmp_path / "migration_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    # Ensure alembic/env.py resolves settings.database_url to the isolated temp DB.
    from app.core import config as app_config

    monkeypatch.setattr(app_config, "settings", app_config.Settings(database_url=db_url))

    alembic_cfg = Config(str(BASE_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BASE_DIR / "alembic"))

    command.upgrade(alembic_cfg, "head")

    check_engine = create_db_engine(database_url=db_url)
    try:
        tables = set(inspect(check_engine).get_table_names())
        assert "coaches" in tables
        assert "coach_sessions" in tables
    finally:
        check_engine.dispose()

    command.downgrade(alembic_cfg, "base")

    check_engine = create_db_engine(database_url=db_url)
    try:
        tables_after = set(inspect(check_engine).get_table_names())
        assert "coaches" not in tables_after
        assert "coach_sessions" not in tables_after
    finally:
        check_engine.dispose()


def test_coach_and_session_persistence_constraints_and_cascade(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify persistence, unique email/token_hash, relationships, and FK cascade."""
    db_file = tmp_path / "models_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    from app.core import config as app_config

    monkeypatch.setattr(app_config, "settings", app_config.Settings(database_url=db_url))
    alembic_cfg = Config(str(BASE_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BASE_DIR / "alembic"))
    command.upgrade(alembic_cfg, "head")

    test_engine = create_db_engine(database_url=db_url)
    Session = sessionmaker(bind=test_engine, autocommit=False, autoflush=False, future=True)

    try:
        raw_token = secrets.token_urlsafe(32)
        token_hash = _sha256_hex(raw_token)
        # Simulated hash string only — never a plain-text password.
        fake_password_hash = "$argon2id$v=19$m=65536,t=3,p=4$simulated$hashvalue"

        with Session() as db:
            coach = Coach(
                email="coach@playvision.example",
                display_name="Coach Carter",
                password_hash=fake_password_hash,
            )
            session_row = CoachSession(
                coach=coach,
                token_hash=token_hash,
                expires_at=_future_utc_iso(24),
            )
            db.add(coach)
            db.commit()
            db.refresh(coach)
            db.refresh(session_row)

            assert coach.id is not None
            assert coach.created_at.endswith("Z")
            assert coach.updated_at.endswith("Z")
            assert session_row.coach_id == coach.id
            assert session_row.revoked_at is None
            assert session_row.token_hash != raw_token
            assert coach.sessions[0].id == session_row.id

            # Revoking session records UTC timestamp.
            revoked_ts = _future_utc_iso(0)
            session_row.revoked_at = revoked_ts
            db.commit()
            db.refresh(session_row)
            assert session_row.revoked_at == revoked_ts

        # Duplicate email must fail.
        with Session() as db:
            db.add(
                Coach(
                    email="coach@playvision.example",
                    display_name="Duplicate",
                    password_hash=fake_password_hash,
                )
            )
            with pytest.raises(IntegrityError):
                db.commit()

        # Duplicate token_hash must fail.
        with Session() as db:
            existing_coach = db.query(Coach).first()
            assert existing_coach is not None
            db.add(
                CoachSession(
                    coach_id=existing_coach.id,
                    token_hash=token_hash,
                    expires_at=_future_utc_iso(24),
                )
            )
            with pytest.raises(IntegrityError):
                db.commit()

        # Orphan coach_id FK must fail.
        with Session() as db:
            db.add(
                CoachSession(
                    coach_id=999999,
                    token_hash=_sha256_hex("another-token"),
                    expires_at=_future_utc_iso(24),
                )
            )
            with pytest.raises(IntegrityError):
                db.commit()

        # Deleting coach cascades to delete associated coach_sessions.
        with Session() as db:
            existing_coach = db.query(Coach).first()
            assert existing_coach is not None
            db.delete(existing_coach)
            db.commit()

        with test_engine.connect() as conn:
            remaining_sessions = conn.execute(text("SELECT COUNT(*) FROM coach_sessions")).scalar_one()
            assert remaining_sessions == 0
    finally:
        test_engine.dispose()
        assert os.path.exists(db_file)
