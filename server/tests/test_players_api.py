"""Automated tests for coach-scoped Player CRUD API endpoints."""

from pathlib import Path

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy.orm import sessionmaker

from app.api.routes import auth as auth_routes
from app.core.config import BASE_DIR
from app.db.session import create_db_engine, get_db
from app.main import app
from tests.test_auth import _request
from tests.test_teams_api import _register_and_login


@pytest.fixture()
def isolated_player_api_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "players_api_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    from app.core import config as app_config

    monkeypatch.setattr(app_config, "settings", app_config.Settings(database_url=db_url))
    alembic_cfg = Config(str(BASE_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BASE_DIR / "alembic"))
    command.upgrade(alembic_cfg, "head")

    test_engine = create_db_engine(database_url=db_url)
    TestSession = sessionmaker(bind=test_engine, autocommit=False, autoflush=False, future=True)

    def _override_get_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    auth_routes.login_rate_limiter.reset()
    try:
        yield TestSession
    finally:
        app.dependency_overrides.pop(get_db, None)
        auth_routes.login_rate_limiter.reset()
        test_engine.dispose()


def _create_team(name: str, cookies, headers) -> int:
    status, data, _, _ = _request(
        "POST",
        "/api/teams",
        json_body={"name": name},
        cookies=cookies,
        headers=headers,
    )
    assert status == 201
    return data["id"]


def test_player_crud_validation_duplicate_jersey_and_inactive(isolated_player_api_db) -> None:
    cookies, csrf_headers = _register_and_login("coach.p@playvision.example", "Coach P")
    team_id = _create_team("Varsity", cookies, csrf_headers)

    # Unauthenticated list must return 401.
    unauth, _, _, _ = _request("GET", f"/api/teams/{team_id}/players")
    assert unauth == 401

    # Missing CSRF on create must return 403.
    csrf_fail, _, _, _ = _request(
        "POST",
        f"/api/teams/{team_id}/players",
        json_body={"full_name": "A. Perera", "jersey_number": 4, "position": "PG"},
        cookies=cookies,
    )
    assert csrf_fail == 403

    # Invalid jersey (>99) and invalid position must return 422.
    bad_jersey, _, _, _ = _request(
        "POST",
        f"/api/teams/{team_id}/players",
        json_body={"full_name": "Bad Jersey", "jersey_number": 100},
        cookies=cookies,
        headers=csrf_headers,
    )
    assert bad_jersey == 422

    bad_pos, _, _, _ = _request(
        "POST",
        f"/api/teams/{team_id}/players",
        json_body={"full_name": "Bad Pos", "jersey_number": 5, "position": "GK"},
        cookies=cookies,
        headers=csrf_headers,
    )
    assert bad_pos == 422

    # Valid create returns 201.
    create_status, p1, _, _ = _request(
        "POST",
        f"/api/teams/{team_id}/players",
        json_body={"full_name": "  A. Perera  ", "jersey_number": 4, "position": "PG"},
        cookies=cookies,
        headers=csrf_headers,
    )
    assert create_status == 201
    assert p1["full_name"] == "A. Perera"
    assert p1["jersey_number"] == 4
    assert p1["position"] == "PG"
    assert p1["is_active"] is True
    p1_id = p1["id"]

    # Duplicate active jersey on same team returns 409 Conflict.
    dup_status, _, _, _ = _request(
        "POST",
        f"/api/teams/{team_id}/players",
        json_body={"full_name": "Duplicate Four", "jersey_number": 4, "position": "SG"},
        cookies=cookies,
        headers=csrf_headers,
    )
    assert dup_status == 409

    # Deactivate p1, then reuse jersey #4 with a new active player.
    deact_status, p1_upd, _, _ = _request(
        "PATCH",
        f"/api/players/{p1_id}",
        json_body={"is_active": False},
        cookies=cookies,
        headers=csrf_headers,
    )
    assert deact_status == 200
    assert p1_upd["is_active"] is False

    reuse_status, p2, _, _ = _request(
        "POST",
        f"/api/teams/{team_id}/players",
        json_body={"full_name": "New Four", "jersey_number": 4, "position": "SG"},
        cookies=cookies,
        headers=csrf_headers,
    )
    assert reuse_status == 201
    p2_id = p2["id"]

    # Reactivating p1 while p2 holds #4 must return 409 Conflict.
    react_conflict, _, _, _ = _request(
        "PATCH",
        f"/api/players/{p1_id}",
        json_body={"is_active": True},
        cookies=cookies,
        headers=csrf_headers,
    )
    assert react_conflict == 409

    # List all vs active_only=true.
    all_status, all_players, _, _ = _request("GET", f"/api/teams/{team_id}/players", cookies=cookies)
    assert all_status == 200
    assert len(all_players) == 2

    act_status, active_players, _, _ = _request(
        "GET", f"/api/teams/{team_id}/players?active_only=true", cookies=cookies
    )
    assert act_status == 200
    assert len(active_players) == 1
    assert active_players[0]["id"] == p2_id

    # Retrieve single player.
    get_status, fetched, _, _ = _request("GET", f"/api/players/{p2_id}", cookies=cookies)
    assert get_status == 200
    assert fetched["full_name"] == "New Four"

    # Delete without CSRF returns 403; with CSRF returns 204.
    del_csrf, _, _, _ = _request("DELETE", f"/api/players/{p2_id}", cookies=cookies)
    assert del_csrf == 403

    del_status, _, _, _ = _request(
        "DELETE", f"/api/players/{p2_id}", cookies=cookies, headers=csrf_headers
    )
    assert del_status == 204

    after_del, _, _, _ = _request("GET", f"/api/players/{p2_id}", cookies=cookies)
    assert after_del == 404


def test_cross_coach_player_isolation(isolated_player_api_db) -> None:
    cookies_a, headers_a = _register_and_login("p.owner.a@playvision.example", "Owner A")
    cookies_b, headers_b = _register_and_login("p.owner.b@playvision.example", "Owner B")

    team_a_id = _create_team("Team A", cookies_a, headers_a)
    p_status, player_a, _, _ = _request(
        "POST",
        f"/api/teams/{team_a_id}/players",
        json_body={"full_name": "Player A", "jersey_number": 10, "position": "SF"},
        cookies=cookies_a,
        headers=headers_a,
    )
    assert p_status == 201
    player_a_id = player_a["id"]

    # Coach B cannot add or list players on Coach A's team.
    b_create, _, _, _ = _request(
        "POST",
        f"/api/teams/{team_a_id}/players",
        json_body={"full_name": "Intruder", "jersey_number": 99},
        cookies=cookies_b,
        headers=headers_b,
    )
    assert b_create == 404

    b_list, _, _, _ = _request("GET", f"/api/teams/{team_a_id}/players", cookies=cookies_b)
    assert b_list == 404

    # Coach B cannot GET, PATCH, or DELETE Coach A's player.
    assert _request("GET", f"/api/players/{player_a_id}", cookies=cookies_b)[0] == 404
    assert (
        _request(
            "PATCH",
            f"/api/players/{player_a_id}",
            json_body={"full_name": "Hijacked"},
            cookies=cookies_b,
            headers=headers_b,
        )[0]
        == 404
    )
    assert (
        _request(
            "DELETE",
            f"/api/players/{player_a_id}",
            cookies=cookies_b,
            headers=headers_b,
        )[0]
        == 404
    )
