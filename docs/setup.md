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

## Troubleshooting

- **CORS errors:** Confirm `CORS_ORIGINS` in `server/.env` includes the exact origin shown by Vite (default: `http://localhost:5173,http://127.0.0.1:5173`).
- **Connection offline in UI:** Confirm the backend server is running and `VITE_API_BASE_URL` in `client/.env` matches the backend host and port.
