"""Health check response schema."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    app: str
    status: str
    version: str
    environment: str
