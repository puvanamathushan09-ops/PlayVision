"""Automated tests for coach-scoped Team CRUD API endpoints."""

from pathlib import Path

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy.orm import sessionmaker

from app.api.routes import auth as auth_routes
from app.core.config import BASE_DIR, settings
from app.db.session import create_db_engine, get_db
from app.main import app
from tests.test_auth import _parse_cookies, _request


@pytest.fixture()
def isolated_team_api_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "teams_api_test.db"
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


def _register_and_login(email: str, display_name: str, password: str = "Password123"):
    reg_status, _, _, _ = _request(
        "POST",
        "/api/auth/register",
        json_body={"email": email, "display_name": display_name, "password": password},
    )
    assert reg_status == 201
    login_status, _, _, set_cookies = _request(
        "POST",
        "/api/auth/login",
        json_body={"email": email, "password": password},
    )
    assert login_status == 200
    parsed = _parse_cookies(set_cookies)
    session_token = parsed[settings.session_cookie_name][settings.session_cookie_name].value
    csrf_token = parsed[settings.csrf_cookie_name][settings.csrf_cookie_name].value
    cookies = {
        settings.session_cookie_name: session_token,
        settings.csrf_cookie_name: csrf_token,
    }
    headers = {settings.csrf_header_name: csrf_token}
    return cookies, headers


def test_team_crud_lifecycle_and_validation(isolated_team_api_db) -> None:
    cookies, csrf_headers = _register_and_login("coach.a@playvision.example", "Coach A")

    # Unauthenticated list must return 401.
    unauth_status, _, _, _ = _request("GET", "/api/teams")
    assert unauth_status == 401

    # Create without CSRF header must return 403.
    csrf_fail, _, _, _ = _request(
        "POST",
        "/api/teams",
        json_body={"name": "Varsity Boys"},
        cookies=cookies,
    )
    assert csrf_fail == 403

    # Blank name must fail validation (422).
    bad_status, _, _, _ = _request(
        "POST",
        "/api/teams",
        json_body={"name": "   "},
        cookies=cookies,
        headers=csrf_headers,
    )
    assert bad_status == 422

    # Valid create returns 201.
    create_status, created, _, _ = _request(
        "POST",
        "/api/teams",
        json_body={"name": "  Varsity Boys  ", "season": "2026-27", "notes": "Main squad"},
        cookies=cookies,
        headers=csrf_headers,
    )
    assert create_status == 201
    assert created["name"] == "Varsity Boys"
    assert created["season"] == "2026-27"
    assert created["notes"] == "Main squad"
    team_id = created["id"]

    # List returns created team.
    list_status, teams, _, _ = _request("GET", "/api/teams", cookies=cookies)
    assert list_status == 200
    assert len(teams) == 1
    assert teams[0]["id"] == team_id

    # Retrieve single team.
    get_status, fetched, _, _ = _request("GET", f"/api/teams/{team_id}", cookies=cookies)
    assert get_status == 200
    assert fetched["id"] == team_id

    # Update without CSRF must fail (403).
    upd_csrf_fail, _, _, _ = _request(
        "PATCH",
        f"/api/teams/{team_id}",
        json_body={"name": "Updated"},
        cookies=cookies,
    )
    assert upd_csrf_fail == 403

    # Valid partial update.
    upd_status, updated, _, _ = _request(
        "PATCH",
        f"/api/teams/{team_id}",
        json_body={"name": "Varsity Senior", "notes": "Updated notes"},
        cookies=cookies,
        headers=csrf_headers,
    )
    assert upd_status == 200
    assert updated["name"] == "Varsity Senior"
    assert updated["season"] == "2026-27"
    assert updated["notes"] == "Updated notes"

    # Delete without CSRF must fail (403).
    del_csrf_fail, _, _, _ = _request("DELETE", f"/api/teams/{team_id}", cookies=cookies)
    assert del_csrf_fail == 403

    # Valid delete returns 204.
    del_status, _, _, _ = _request(
        "DELETE",
        f"/api/teams/{team_id}",
        cookies=cookies,
        headers=csrf_headers,
    )
    assert del_status == 204

    # Retrieving deleted team returns 404.
    after_del, _, _, _ = _request("GET", f"/api/teams/{team_id}", cookies=cookies)
    assert after_del == 404


def test_cross_coach_team_isolation(isolated_team_api_db) -> None:
    cookies_a, headers_a = _register_and_login("owner.a@playvision.example", "Owner A")
    cookies_b, headers_b = _register_and_login("owner.b@playvision.example", "Owner B")

    status_a, team_a, _, _ = _request(
        "POST",
        "/api/teams",
        json_body={"name": "Coach A Team"},
        cookies=cookies_a,
        headers=headers_a,
    )
    assert status_a == 201
    team_a_id = team_a["id"]

    # Coach B cannot see Coach A's team in list.
    list_b_status, teams_b, _, _ = _request("GET", "/api/teams", cookies=cookies_b)
    assert list_b_status == 200
    assert teams_b == []

    # Coach B cannot GET, PATCH, or DELETE Coach A's team.
    get_b, _, _, _ = _request("GET", f"/api/teams/{team_a_id}", cookies=cookies_b)
    assert get_b == 404

    patch_b, _, _, _ = _request(
        "PATCH",
        f"/api/teams/{team_a_id}",
        json_body={"name": "Hijacked"},
        cookies=cookies_b,
        headers=headers_b,
    )
    assert patch_b == 404

    del_b, _, _, _ = _request(
        "DELETE",
        f"/api/teams/{team_a_id}",
        cookies=cookies_b,
        headers=headers_b,
    )
    assert del_b == 404
