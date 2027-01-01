"""Business logic for coach registration, authentication, and revocable sessions."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    compute_session_expiry,
    format_utc_iso,
    generate_token,
    hash_password,
    hash_token,
    normalize_email,
    parse_utc_iso,
    utc_now,
    verify_password,
    verify_password_dummy,
)
from app.models.coach import Coach, CoachSession
from app.schemas.auth import RegisterRequest


class DuplicateEmailError(Exception):
    """Raised when registering with an email that already exists."""


def register_coach(db: Session, payload: RegisterRequest) -> Coach:
    """Create a new coach account using normalized email and Argon2id password hash."""
    email = normalize_email(str(payload.email))
    existing = db.execute(select(Coach).where(Coach.email == email)).scalar_one_or_none()
    if existing is not None:
        raise DuplicateEmailError("An account with this email already exists.")

    now = format_utc_iso(utc_now())
    coach = Coach(
        email=email,
        display_name=payload.display_name,
        password_hash=hash_password(payload.password),
        created_at=now,
        updated_at=now,
    )
    db.add(coach)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateEmailError("An account with this email already exists.") from exc

    db.refresh(coach)
    return coach


def authenticate_coach(db: Session, email: str, password: str) -> Coach | None:
    """Verify coach credentials. Returns Coach on success or None on failure."""
    normalized = normalize_email(email)
    coach = db.execute(
        select(Coach).where(Coach.email == normalized)
    ).scalar_one_or_none()
    if coach is None:
        verify_password_dummy(password)
        return None
    if not verify_password(coach.password_hash, password):
        return None
    return coach


def create_session(db: Session, coach_id: int) -> tuple[str, str, str]:
    """Create a revocable server-side session storing only the SHA-256 token hash.

    Returns (raw_session_token, csrf_token, expires_at_iso).
    """
    raw_token = generate_token(32)
    csrf_token = generate_token(24)
    expires_at = compute_session_expiry(settings.session_ttl_hours)

    session_row = CoachSession(
        coach_id=coach_id,
        token_hash=hash_token(raw_token),
        expires_at=expires_at,
        created_at=format_utc_iso(utc_now()),
    )
    db.add(session_row)
    db.commit()
    return raw_token, csrf_token, expires_at


def get_active_coach_by_token(db: Session, raw_token: str) -> Coach | None:
    """Return the owning Coach for a valid, non-expired, non-revoked session token."""
    if not raw_token:
        return None

    token_hash = hash_token(raw_token)
    session_row = db.execute(
        select(CoachSession).where(CoachSession.token_hash == token_hash)
    ).scalar_one_or_none()

    if session_row is None:
        return None
    if session_row.revoked_at is not None:
        return None
    if parse_utc_iso(session_row.expires_at) <= utc_now():
        return None

    return db.execute(
        select(Coach).where(Coach.id == session_row.coach_id)
    ).scalar_one_or_none()


def revoke_session_by_token(db: Session, raw_token: str) -> None:
    """Revoke a server-side session row if present and not already revoked."""
    if not raw_token:
        return

    token_hash = hash_token(raw_token)
    session_row = db.execute(
        select(CoachSession).where(CoachSession.token_hash == token_hash)
    ).scalar_one_or_none()
    if session_row is not None and session_row.revoked_at is None:
        session_row.revoked_at = format_utc_iso(utc_now())
        db.commit()
