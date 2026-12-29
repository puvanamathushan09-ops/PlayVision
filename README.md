# PlayVision

AI-assisted basketball video analysis platform.

> **Current status:** Phase 1 — Project Setup and Foundation.

## Project Structure

```text
.
├── client/          # React + TypeScript + Vite frontend
├── server/          # FastAPI + Uvicorn backend (with isolated .venv)
├── docs/            # Architecture, MVP scope, and setup guides
├── .env.example     # Reference environment variables
├── .gitignore
└── README.md
```

## Quick Start

### Backend

```powershell
cd server
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Verify the API at `http://127.0.0.1:8000/api/health`.

### Frontend

```powershell
cd client
npm run dev
```

Open `http://localhost:5173` to verify live backend connectivity.

## Documentation

- [Architecture](docs/architecture.md)
- [MVP Scope](docs/mvp-scope.md)
- [Setup Guide](docs/setup.md)
