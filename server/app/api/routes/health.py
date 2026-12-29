"""Health check endpoint."""

from fastapi import APIRouter

from app.core.config import settings
from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Return application metadata and current service health."""
    return HealthResponse(
        app=settings.app_name,
        status="ok",
        version=settings.app_version,
        environment=settings.environment,
    )
