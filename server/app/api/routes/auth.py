"""Coach authentication REST API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_coach, verify_csrf
from app.core.config import settings
from app.core.security import LoginRateLimiter, normalize_email
from app.db.session import get_db
from app.models.coach import Coach
from app.schemas.auth import CoachResponse, LoginRequest, MessageResponse, RegisterRequest
from app.services.auth.service import (
    DuplicateEmailError,
    authenticate_coach,
    create_session,
    register_coach,
    revoke_session_by_token,
)

router = APIRouter(prefix="/auth", tags=["auth"])

login_rate_limiter = LoginRateLimiter(
    max_attempts=settings.login_rate_limit_max_attempts,
    window_seconds=settings.login_rate_limit_window_seconds,
)


def _client_rate_limit_key(request: Request, email: str) -> str:
    client_host = request.client.host if request.client else "unknown"
    return f"{client_host}:{normalize_email(email)}"


def _set_auth_cookies(response: Response, raw_token: str, csrf_token: str) -> None:
    max_age_seconds = settings.session_ttl_hours * 3600
    response.set_cookie(
        key=settings.session_cookie_name,
        value=raw_token,
        max_age=max_age_seconds,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite=settings.session_cookie_samesite,
        path="/",
    )
    # Readable by the frontend SPA so it can echo it in the X-CSRF-Token header.
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=csrf_token,
        max_age=max_age_seconds,
        httponly=False,
        secure=settings.session_cookie_secure,
        samesite=settings.session_cookie_samesite,
        path="/",
    )


def _clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite=settings.session_cookie_samesite,
    )
    response.delete_cookie(
        key=settings.csrf_cookie_name,
        path="/",
        httponly=False,
        secure=settings.session_cookie_secure,
        samesite=settings.session_cookie_samesite,
    )


@router.post("/register", response_model=CoachResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
) -> CoachResponse:
    """Register a new coach account."""
    try:
        coach = register_coach(db, payload)
    except DuplicateEmailError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return CoachResponse.model_validate(coach)


@router.post("/login", response_model=CoachResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> CoachResponse:
    """Authenticate a coach and issue an HttpOnly session cookie plus CSRF cookie."""
    rate_key = _client_rate_limit_key(request, str(payload.email))
    if login_rate_limiter.is_limited(rate_key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed login attempts. Please wait and try again.",
        )

    coach = authenticate_coach(db, str(payload.email), payload.password)
    if coach is None:
        login_rate_limiter.record_failure(rate_key)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    login_rate_limiter.reset(rate_key)
    raw_token, csrf_token, _expires_at = create_session(db, coach.id)
    _set_auth_cookies(response, raw_token, csrf_token)
    return CoachResponse.model_validate(coach)


@router.get("/me", response_model=CoachResponse)
def get_me(
    current_coach: Coach = Depends(get_current_coach),
) -> CoachResponse:
    """Return the currently authenticated coach profile."""
    return CoachResponse.model_validate(current_coach)


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    response: Response,
    _csrf: None = Depends(verify_csrf),
    _current_coach: Coach = Depends(get_current_coach),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Revoke the active server-side session and clear auth cookies."""
    raw_token = request.cookies.get(settings.session_cookie_name)
    if raw_token:
        revoke_session_by_token(db, raw_token)
    _clear_auth_cookies(response)
    return MessageResponse(message="Logged out successfully.")
