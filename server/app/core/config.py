"""Environment-backed application settings."""

from dataclasses import dataclass, field
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")


def _parse_origins(raw_origins: str) -> list[str]:
    return [origin.strip() for origin in raw_origins.split(",") if origin.strip()]


def _parse_bool(raw_value: str) -> bool:
    return raw_value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_samesite(raw_value: str) -> str:
    value = raw_value.strip().lower()
    if value not in {"lax", "strict", "none"}:
        return "lax"
    return value


def _default_cookie_secure(environment: str) -> bool:
    raw = os.getenv("SESSION_COOKIE_SECURE")
    if raw is not None and raw.strip() != "":
        return _parse_bool(raw)
    return environment.strip().lower() == "production"


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "PlayVision")
    app_version: str = os.getenv("APP_VERSION", "0.1.0")
    environment: str = os.getenv("APP_ENV", "development")
    host: str = os.getenv("BACKEND_HOST", "127.0.0.1")
    port: int = int(os.getenv("BACKEND_PORT", "8000"))
    cors_origins: list[str] = field(
        default_factory=lambda: _parse_origins(
            os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
        )
    )
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./data/playvision.db")
    sqlite_busy_timeout_ms: int = int(os.getenv("SQLITE_BUSY_TIMEOUT_MS", "5000"))
    sqlite_wal_mode: bool = _parse_bool(os.getenv("SQLITE_WAL_MODE", "true"))

    # Authentication & session cookie settings
    session_cookie_name: str = os.getenv("SESSION_COOKIE_NAME", "playvision_session")
    csrf_cookie_name: str = os.getenv("CSRF_COOKIE_NAME", "playvision_csrf")
    csrf_header_name: str = os.getenv("CSRF_HEADER_NAME", "X-CSRF-Token")
    session_ttl_hours: int = int(os.getenv("SESSION_TTL_HOURS", "24"))
    session_cookie_samesite: str = _parse_samesite(
        os.getenv("SESSION_COOKIE_SAMESITE", "lax")
    )
    session_cookie_secure: bool = field(
        default_factory=lambda: _default_cookie_secure(
            os.getenv("APP_ENV", "development")
        )
    )

    # Basic login abuse protection
    login_rate_limit_max_attempts: int = int(
        os.getenv("LOGIN_RATE_LIMIT_MAX_ATTEMPTS", "5")
    )
    login_rate_limit_window_seconds: int = int(
        os.getenv("LOGIN_RATE_LIMIT_WINDOW_SECONDS", "60")
    )


settings = Settings()
