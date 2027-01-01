# PlayVision Local Setup Guide

## Prerequisites

- **Node.js** 18+ (tested with v24.14.0) and **npm**
- **Python** 3.11+ (tested with 3.13.5)
- **Git**

## 1. Environment Variables

Copy the example environment files if local `.env` files are not already present:

```powershell
Copy-Item server\.env.example server\.env
Copy-Item client\.env.example client\.env
```

Default URLs:
- Frontend: `http://localhost:5173`
- Backend: `http://127.0.0.1:8000`
- Health endpoint: `http://127.0.0.1:8000/api/health`

## 2. Backend Setup (`server/`)

```powershell
# Create virtual environment (first time only)
python -m venv server\.venv

# Activate virtual environment
server\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r server\requirements.txt

# Start the FastAPI server
cd server
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Interactive API documentation is available at `http://127.0.0.1:8000/docs`.

## 3. Frontend Setup (`client/`)

Open a second terminal:

```powershell
cd client
npm install
npm run dev
```

## 4. Production Build Check

```powershell
cd client
npm run build
```

## 5. Database Setup & Verification (SQLite + Alembic)

PlayVision uses SQLite configured via `server/.env`:

```env
DATABASE_URL=sqlite:///./data/playvision.db
SQLITE_BUSY_TIMEOUT_MS=5000
SQLITE_WAL_MODE=true
```

Relative SQLite paths resolve inside `server/` (`server/data/playvision.db`), and the directory is created automatically. Local database files and WAL sidecars (`*.db`, `*.db-wal`, `*.db-shm`, `server/data/`) are excluded from Git.

Every SQLite connection enables:
- `PRAGMA foreign_keys = ON`
- `PRAGMA busy_timeout = <SQLITE_BUSY_TIMEOUT_MS>`
- `PRAGMA journal_mode = WAL` and `PRAGMA synchronous = NORMAL` (for persistent file-based databases when `SQLITE_WAL_MODE=true`)

Run Alembic status and backend tests from `server/`:

```powershell
cd server
.\.venv\Scripts\alembic.exe current
.\.venv\Scripts\pytest.exe -v
```

Future migrations can be created and applied with:

```powershell
.\.venv\Scripts\alembic.exe revision --autogenerate -m "describe_change"
.\.venv\Scripts\alembic.exe upgrade head
```

## 6. Coach Authentication & Localhost Cookie Configuration

PlayVision uses **`HttpOnly` cookie-based revocable server-side sessions** (`coach_sessions`) with Argon2id password hashing and double-submit CSRF protection:

- `POST /api/auth/register` — Register a coach account (normalized email, Argon2id hash).
- `POST /api/auth/login` — Authenticate, set `playvision_session` (`HttpOnly`) and `playvision_csrf` cookies.
- `GET /api/auth/me` — Return the authenticated coach profile.
- `POST /api/auth/logout` — Requires matching `X-CSRF-Token` header; revokes session server-side and clears cookies.

### Consistent Localhost Hostname Rule (Important for Cookies)

Browsers scope cookies by hostname (`localhost` and `127.0.0.1` are treated as **different** hosts for `SameSite` cookies). For future cookie-based frontend integration, use **one consistent hostname** across both apps:

- Frontend: `http://localhost:5173`
- Backend: `http://localhost:8000`
- `CORS_ORIGINS=http://localhost:5173` (in `server/.env`)
- `VITE_API_BASE_URL=http://localhost:8000` (in `client/.env`)

Key auth environment variables in `server/.env`:
- `SESSION_TTL_HOURS=24`
- `SESSION_COOKIE_SAMESITE=lax`
- `SESSION_COOKIE_SECURE=false` (set `true` or `APP_ENV=production` behind HTTPS)
- `LOGIN_RATE_LIMIT_MAX_ATTEMPTS=5` / `LOGIN_RATE_LIMIT_WINDOW_SECONDS=60`

## Troubleshooting

- **CORS errors:** Confirm `CORS_ORIGINS` in `server/.env` includes the exact origin shown by Vite (default: `http://localhost:5173,http://127.0.0.1:5173`).
- **Connection offline in UI:** Confirm the backend server is running and `VITE_API_BASE_URL` in `client/.env` matches the backend host and port.
