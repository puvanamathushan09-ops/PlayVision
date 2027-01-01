"""Tests for the existing GET /api/health endpoint without extra test dependencies."""

import asyncio
import json

from app.main import app


async def _asgi_get(path: str) -> tuple[int, dict]:
    """Execute a minimal ASGI GET request directly against the FastAPI app."""
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("ascii"),
        "query_string": b"",
        "headers": [(b"host", b"testserver")],
    }
    sent = False
    status_code = 500
    body_parts: list[bytes] = []

    async def receive() -> dict:
        nonlocal sent
        if not sent:
            sent = True
            return {"type": "http.request", "body": b"", "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message: dict) -> None:
        nonlocal status_code
        if message["type"] == "http.response.start":
            status_code = message["status"]
        elif message["type"] == "http.response.body":
            body_parts.append(message.get("body", b""))

    await app(scope, receive, send)
    payload = json.loads(b"".join(body_parts).decode("utf-8"))
    return status_code, payload


def test_health_endpoint_returns_ok() -> None:
    """Verify GET /api/health returns HTTP 200 and expected PlayVision payload."""
    status_code, payload = asyncio.run(_asgi_get("/api/health"))
    assert status_code == 200
    assert payload["app"] == "PlayVision"
    assert payload["status"] == "ok"
    assert "version" in payload
    assert "environment" in payload
