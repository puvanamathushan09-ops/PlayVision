"""Comprehensive automated tests for PlayVision coach authentication endpoints."""

import asyncio
from datetime import datetime, timedelta, timezone
from http.cookies import SimpleCookie
import json
from pathlib import Path

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.api.routes import auth as auth_routes
from app.core.config import BASE_DIR, settings
from app.core.security import format_utc_iso, hash_token, verify_password
from app.db.session import create_db_engine, get_db
from app.main import app
from app.models.coach import Coach, CoachSession


async def _asgi_request(
    method: str,
    path: str,
    json_body: dict | None = None,
    cookies: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
    client_host: str = "127.0.0.1",
) -> tuple[int, dict, dict[str, list[str]], list[str]]:
    """Send an ASGI HTTP request directly to the FastAPI app without httpx."""
    body_bytes = json.dumps(json_body).encode("utf-8") if json_body is not None else b""
    req_headers: list[tuple[bytes, bytes]] = [(b"host", b"testserver")]
    if json_body is not None:
        req_headers.append((b"content-type", b"application/json"))
        req_headers.append((b"content-length", str(len(body_bytes)).encode("ascii")))
    if cookies:
        cookie_header = "; ".join(f"{k}={v}" for k, v in cookies.items())
        req_headers.append((b"cookie", cookie_header.encode("latin-1")))
    if headers:
        for k, v in headers.items():
            req_headers.append((k.lower().encode("latin-1"), v.encode("latin-1")))

    path_only, _, query_str = path.partition("?")
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method.upper(),
        "scheme": "http",
        "path": path_only,
        "raw_path": path_only.encode("ascii"),
        "query_string": query_str.encode("ascii"),
        "headers": req_headers,
        "client": (client_host, 12345),
    }

    sent = False
    status_code = 500
    response_headers: dict[str, list[str]] = {}
    body_parts: list[bytes] = []

    async def receive() -> dict:
        nonlocal sent
        if not sent:
            sent = True
            return {"type": "http.request", "body": body_bytes, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message: dict) -> None:
        nonlocal status_code
        if message["type"] == "http.response.start":
            status_code = message["status"]
            for k, v in message.get("headers", []):
                key = k.decode("latin-1").lower()
                response_headers.setdefault(key, []).append(v.decode("latin-1"))
        elif message["type"] == "http.response.body":
            body_parts.append(message.get("body", b""))

    await app(scope, receive, send)
    raw = b"".join(body_parts).decode("utf-8")
    data = json.loads(raw) if raw else {}
    set_cookies = response_headers.get("set-cookie", [])
    return status_code, data, response_headers, set_cookies


def _request(*args, **kwargs):
    return asyncio.run(_asgi_request(*args, **kwargs))


def _parse_cookies(set_cookies: list[str]) -> dict[str, SimpleCookie]:
    parsed: dict[str, SimpleCookie] = {}
    for header in set_cookies:
        jar = SimpleCookie()
        jar.load(header)
        for name in jar:
            parsed[name] = jar
    return parsed


@pytest.fixture()
def isolated_auth_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Provide an isolated migrated SQLite DB and override FastAPI's get_db."""
    db_file = tmp_path / "auth_test.db"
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


def test_register_normalizes_email_hashes_password_and_rejects_duplicate(
    isolated_auth_db,
) -> None:
    status, data, _, _ = _request(
        "POST",
        "/api/auth/register",
        json_body={
            "email": "  Coach.One@PlayVision.Example  ",
            "display_name": "  Coach One  ",
            "password": "Password123",
        },
    )
    assert status == 201
    assert data["email"] == "coach.one@playvision.example"
    assert data["display_name"] == "Coach One"
    assert "password_hash" not in data
    assert "password" not in data

    # Verify Argon2id hash stored (never plaintext).
    with isolated_auth_db() as db:
        coach = db.execute(select(Coach)).scalar_one()
        assert coach.password_hash != "Password123"
        assert coach.password_hash.startswith("$argon2id$")
        assert verify_password(coach.password_hash, "Password123")

    # Duplicate email with different casing must return 409 Conflict.
    dup_status, _, _, _ = _request(
        "POST",
        "/api/auth/register",
        json_body={
            "email": "COACH.ONE@playvision.example",
            "display_name": "Duplicate Coach",
            "password": "Password123",
        },
    )
    assert dup_status == 409


def test_login_cookie_settings_me_csrf_and_logout_revocation(
    isolated_auth_db,
) -> None:
    _request(
        "POST",
        "/api/auth/register",
        json_body={
            "email": "coach@playvision.example",
            "display_name": "Coach Two",
            "password": "Password123",
        },
    )

    # Unauthenticated access to /api/auth/me must return 401.
    me_unauth, _, _, _ = _request("GET", "/api/auth/me")
    assert me_unauth == 401

    # Invalid credentials must return 401.
    bad_status, _, _, _ = _request(
        "POST",
        "/api/auth/login",
        json_body={"email": "coach@playvision.example", "password": "WrongPassword1"},
    )
    assert bad_status == 401

    # Valid login returns profile without exposing tokens and sets expected cookies.
    login_status, login_body, _, set_cookies = _request(
        "POST",
        "/api/auth/login",
        json_body={"email": "COACH@playvision.example", "password": "Password123"},
    )
    assert login_status == 200
    assert login_body["email"] == "coach@playvision.example"
    assert "token" not in login_body
    assert "password_hash" not in login_body

    cookies_map = _parse_cookies(set_cookies)
    session_morsel = cookies_map[settings.session_cookie_name][settings.session_cookie_name]
    csrf_morsel = cookies_map[settings.csrf_cookie_name][settings.csrf_cookie_name]

    assert session_morsel["httponly"] is True
    assert session_morsel["samesite"].lower() == settings.session_cookie_samesite
    assert session_morsel["path"] == "/"
    assert csrf_morsel["httponly"] in ("", False)

    raw_session_token = session_morsel.value
    csrf_token = csrf_morsel.value

    # Only SHA-256 hash stored in coach_sessions (never raw token).
    with isolated_auth_db() as db:
        session_row = db.execute(select(CoachSession)).scalar_one()
        assert session_row.token_hash != raw_session_token
        assert session_row.token_hash == hash_token(raw_session_token)
        assert session_row.revoked_at is None

    # Authenticated GET /api/auth/me succeeds.
    auth_cookies = {
        settings.session_cookie_name: raw_session_token,
        settings.csrf_cookie_name: csrf_token,
    }
    me_status, me_body, _, _ = _request("GET", "/api/auth/me", cookies=auth_cookies)
    assert me_status == 200
    assert me_body["email"] == "coach@playvision.example"

    # Logout without CSRF header must fail with 403.
    csrf_fail_status, _, _, _ = _request("POST", "/api/auth/logout", cookies=auth_cookies)
    assert csrf_fail_status == 403

    # Logout with wrong CSRF header must fail with 403.
    csrf_bad_status, _, _, _ = _request(
        "POST",
        "/api/auth/logout",
        cookies=auth_cookies,
        headers={settings.csrf_header_name: "wrong-csrf-token"},
    )
    assert csrf_bad_status == 403

    # Logout with valid CSRF header succeeds and revokes session server-side.
    logout_status, _, _, _ = _request(
        "POST",
        "/api/auth/logout",
        cookies=auth_cookies,
        headers={settings.csrf_header_name: csrf_token},
    )
    assert logout_status == 200

    with isolated_auth_db() as db:
        session_row = db.execute(select(CoachSession)).scalar_one()
        assert session_row.revoked_at is not None

    # Reusing revoked session token must fail with 401.
    me_after_logout, _, _, _ = _request("GET", "/api/auth/me", cookies=auth_cookies)
    assert me_after_logout == 401


def test_expired_session_is_rejected(isolated_auth_db) -> None:
    _request(
        "POST",
        "/api/auth/register",
        json_body={
            "email": "expired@playvision.example",
            "display_name": "Expired Coach",
            "password": "Password123",
        },
    )
    _, _, _, set_cookies = _request(
        "POST",
        "/api/auth/login",
        json_body={"email": "expired@playvision.example", "password": "Password123"},
    )
    cookies_map = _parse_cookies(set_cookies)
    raw_token = cookies_map[settings.session_cookie_name][settings.session_cookie_name].value

    # Force expiry in the past.
    past_iso = format_utc_iso(datetime.now(timezone.utc) - timedelta(hours=1))
    with isolated_auth_db() as db:
        session_row = db.execute(select(CoachSession)).scalar_one()
        session_row.expires_at = past_iso
        db.commit()

    me_status, _, _, _ = _request(
        "GET",
        "/api/auth/me",
        cookies={settings.session_cookie_name: raw_token},
    )
    assert me_status == 401


def test_login_rate_limiting_blocks_repeated_failures(isolated_auth_db) -> None:
    _request(
        "POST",
        "/api/auth/register",
        json_body={
            "email": "ratelimit@playvision.example",
            "display_name": "Rate Limited Coach",
            "password": "Password123",
        },
    )

    for _ in range(settings.login_rate_limit_max_attempts):
        status, _, _, _ = _request(
            "POST",
            "/api/auth/login",
            json_body={"email": "ratelimit@playvision.example", "password": "WrongPassword1"},
            client_host="10.0.0.99",
        )
        assert status == 401

    limited_status, _, _, _ = _request(
        "POST",
        "/api/auth/login",
        json_body={"email": "ratelimit@playvision.example", "password": "Password123"},
        client_host="10.0.0.99",
    )
    assert limited_status == 429


def test_production_cookie_secure_default() -> None:
    from app.core.config import _default_cookie_secure

    assert _default_cookie_secure("production") is True


def test_openapi_exposes_csrf_header_for_logout() -> None:
    status, schema, _, _ = _request("GET", "/openapi.json")
    assert status == 200
    security_schemes = schema.get("components", {}).get("securitySchemes", {})
    api_key_scheme = security_schemes.get("APIKeyHeader", {})
    assert api_key_scheme.get("type") == "apiKey"
    assert api_key_scheme.get("in") == "header"
    assert api_key_scheme.get("name") == settings.csrf_header_name

    logout_security = schema["paths"]["/api/auth/logout"]["post"].get("security", [])
    assert {"APIKeyHeader": []} in logout_security
