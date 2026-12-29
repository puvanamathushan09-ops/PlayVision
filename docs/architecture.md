# PlayVision Architecture

## Overview

PlayVision is an AI-assisted basketball video analysis platform structured as a decoupled full-stack application with a React/TypeScript frontend and a FastAPI backend.

```text
PlayVision/
├── client/          # React + TypeScript + Vite SPA
├── server/          # FastAPI + Uvicorn REST API
└── docs/            # Architecture, MVP scope, and setup documentation
```

## Frontend (`client/`)

- **Framework:** React with TypeScript, bundled via Vite.
- **Configuration:** Environment variables are exposed with the `VITE_` prefix and centralized in `src/config/env.ts`.
- **API layer:** HTTP requests are isolated in `src/services/api.ts`, keeping components decoupled from transport details.
- **Types:** Shared API contracts live in `src/types/`.
- **Components:** Reusable UI units live in `src/components/`.

## Backend (`server/`)

- **Framework:** FastAPI served by Uvicorn inside an isolated virtual environment (`server/.venv`).
- **Configuration:** Centralized in `app/core/config.py`, loaded from `server/.env` via `python-dotenv`.
- **Routing:** `app/api/router.py` mounts feature routers under the `/api` prefix. Phase 1 includes `GET /api/health`.
- **Schemas:** Pydantic models under `app/schemas/` define API request and response contracts.
- **Domain services (`app/services/`):** Placeholder packages prepared for future phases without premature implementation:
  - `video/` — upload validation, metadata extraction, and frame sampling.
  - `detection/` — player, referee, and basketball detection pipelines.
  - `tracking/` — multi-object tracking across frames.
  - `analytics/` — basketball metrics, movement stats, and play summaries.
- **Database (`app/db/`):** Reserved for SQLite persistence introduced in a later phase.

## Request Flow (Phase 1)

1. The browser loads the Vite/React app (`http://localhost:5173`).
2. `HealthStatusCard` invokes `fetchHealthStatus()` from `src/services/api.ts`.
3. A `GET` request is sent to `${VITE_API_BASE_URL}/api/health`.
4. FastAPI validates CORS against `CORS_ORIGINS` and returns:

```json
{
  "app": "PlayVision",
  "status": "ok",
  "version": "0.1.0",
  "environment": "development"
}
```
