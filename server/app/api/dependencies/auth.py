"""FastAPI authentication and CSRF protection dependencies."""

from fastapi import Depends, HTTPException, Request, Security, status
from fastapi.security import APIKeyHeader
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import tokens_match
from app.db.session import get_db
from app.models.coach import Coach
from app.services.auth.service import get_active_coach_by_token

csrf_header_scheme = APIKeyHeader(
    name=settings.csrf_header_name,
    auto_error=False,
    description="CSRF token matching the playvision_csrf cookie (required on state-changing requests).",
)


def get_current_coach(
    request: Request,
    db: Session = Depends(get_db),
) -> Coach:
    """Resolve and verify the authenticated coach from the HttpOnly session cookie."""
    raw_token = request.cookies.get(settings.session_cookie_name)
    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    coach = get_active_coach_by_token(db, raw_token)
    if coach is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session.",
        )
    return coach


def verify_csrf(
    request: Request,
    csrf_header: str | None = Security(csrf_header_scheme),
) -> None:
    """Verify double-submit CSRF cookie matches request header on state-changing routes."""
    csrf_cookie = request.cookies.get(settings.csrf_cookie_name)
    if not csrf_cookie or not csrf_header or not tokens_match(csrf_cookie, csrf_header):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF verification failed.",
        )
