"""Isolated tests for Team and Player models, constraints, and migration."""

from pathlib import Path

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.core.config import BASE_DIR
from app.db.session import create_db_engine
from app.models import Coach, Player, Team


def _setup_migrated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str):
    db_file = tmp_path / name
    db_url = f"sqlite:///{db_file.as_posix()}"

    from app.core import config as app_config

    monkeypatch.setattr(app_config, "settings", app_config.Settings(database_url=db_url))
    alembic_cfg = Config(str(BASE_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BASE_DIR / "alembic"))
    command.upgrade(alembic_cfg, "head")
    return db_url, alembic_cfg


def test_teams_and_players_migration_upgrade_and_downgrade(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_url, alembic_cfg = _setup_migrated_db(tmp_path, monkeypatch, "team_mig.db")
    check_engine = create_db_engine(database_url=db_url)
    try:
        tables = set(inspect(check_engine).get_table_names())
        assert {"coaches", "coach_sessions", "teams", "players"}.issubset(tables)
    finally:
        check_engine.dispose()

    # Downgrade one step: teams and players removed, coaches preserved.
    command.downgrade(alembic_cfg, "bed918661b23")
    check_engine = create_db_engine(database_url=db_url)
    try:
        tables = set(inspect(check_engine).get_table_names())
        assert "teams" not in tables
        assert "players" not in tables
        assert "coaches" in tables
    finally:
        check_engine.dispose()


def test_team_player_persistence_relationships_and_cascade(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_url, _ = _setup_migrated_db(tmp_path, monkeypatch, "team_rel.db")
    test_engine = create_db_engine(database_url=db_url)
    Session = sessionmaker(bind=test_engine, autocommit=False, autoflush=False, future=True)

    try:
        with Session() as db:
            coach = Coach(
                email="coach.team@playvision.example",
                display_name="Coach A",
                password_hash="$argon2id$v=19$m=65536,t=3,p=4$simulated$hash",
            )
            team = Team(
                coach=coach,
                name="Varsity Boys",
                season="2026-2027",
                notes="Main squad",
            )
            player = Player(
                team=team,
                full_name="A. Perera",
                jersey_number=4,
                position="PG",
                is_active=1,
            )
            db.add(coach)
            db.commit()
            db.refresh(coach)
            db.refresh(team)
            db.refresh(player)

            assert team.coach_id == coach.id
            assert team.created_at.endswith("Z")
            assert team.updated_at.endswith("Z")
            assert player.team_id == team.id
            assert player.created_at.endswith("Z")
            assert coach.teams[0].id == team.id
            assert team.players[0].id == player.id

        # Orphan team FK rejected.
        with Session() as db:
            db.add(Team(coach_id=999999, name="Orphan Team"))
            with pytest.raises(IntegrityError):
                db.commit()

        # Orphan player FK rejected.
        with Session() as db:
            db.add(Player(team_id=999999, full_name="Orphan Player", jersey_number=7))
            with pytest.raises(IntegrityError):
                db.commit()

        # Deleting coach cascades to teams and players.
        with Session() as db:
            coach = db.query(Coach).first()
            assert coach is not None
            db.delete(coach)
            db.commit()

        with test_engine.connect() as conn:
            assert conn.execute(text("SELECT COUNT(*) FROM teams")).scalar_one() == 0
            assert conn.execute(text("SELECT COUNT(*) FROM players")).scalar_one() == 0
    finally:
        test_engine.dispose()


def test_active_jersey_uniqueness_and_check_constraints(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_url, _ = _setup_migrated_db(tmp_path, monkeypatch, "team_constraints.db")
    test_engine = create_db_engine(database_url=db_url)
    Session = sessionmaker(bind=test_engine, autocommit=False, autoflush=False, future=True)

    try:
        with Session() as db:
            coach = Coach(
                email="coach.jersey@playvision.example",
                display_name="Coach B",
                password_hash="$argon2id$v=19$m=65536,t=3,p=4$simulated$hash",
            )
            team1 = Team(coach=coach, name="Team One")
            team2 = Team(coach=coach, name="Team Two")
            db.add_all([coach, team1, team2])
            db.commit()
            db.refresh(team1)
            db.refresh(team2)
            t1_id, t2_id = team1.id, team2.id

        # Active player #12 in Team One.
        with Session() as db:
            db.add(Player(team_id=t1_id, full_name="Player One", jersey_number=12, is_active=1))
            db.commit()

        # Duplicate active #12 in Team One must fail.
        with Session() as db:
            db.add(Player(team_id=t1_id, full_name="Player Dup", jersey_number=12, is_active=1))
            with pytest.raises(IntegrityError):
                db.commit()

        # Same active #12 in Team Two is allowed.
        with Session() as db:
            db.add(Player(team_id=t2_id, full_name="Player T2", jersey_number=12, is_active=1))
            db.commit()

        # Inactive player reusing #12 in Team One is allowed.
        with Session() as db:
            db.add(Player(team_id=t1_id, full_name="Former Player", jersey_number=12, is_active=0))
            db.commit()

        # Jersey number out of range (100) must fail.
        with Session() as db:
            db.add(Player(team_id=t1_id, full_name="Bad Jersey", jersey_number=100))
            with pytest.raises(IntegrityError):
                db.commit()

        # Invalid position must fail.
        with Session() as db:
            db.add(Player(team_id=t1_id, full_name="Bad Pos", jersey_number=5, position="GK"))
            with pytest.raises(IntegrityError):
                db.commit()

        # Invalid is_active value must fail.
        with Session() as db:
            db.add(Player(team_id=t1_id, full_name="Bad Active", jersey_number=6, is_active=2))
            with pytest.raises(IntegrityError):
                db.commit()
    finally:
        test_engine.dispose()
