# PlayVision MVP Scope

## Phase 1 — Project Setup and Foundation (Completed)

- Clean monorepo layout (`client/`, `server/`, `docs/`).
- React + TypeScript frontend initialized with Vite.
- Isolated Python virtual environment (`server/.venv`) with FastAPI, Uvicorn, and python-dotenv.
- Modular backend structure prepared for future video, detection, tracking, analytics, and database modules.
- `GET /api/health` endpoint returning application metadata and health status.
- Environment-based configuration and localhost CORS.
- Frontend wired to display live backend connection status.
- Documentation, `.env.example`, `.gitignore`, `requirements.txt`, and Git initialization.

## Future Phases (Out of Scope for Phase 1)

### Phase 2 — Video Upload & Persistence
- SQLite database schema for games, videos, and analysis jobs.
- Video upload endpoint and basic file storage.
- Frontend video library and upload workflow.

### Phase 3 — Detection & Tracking Pipeline
- Frame extraction and basketball/player detection (e.g., YOLO + OpenCV).
- Multi-object player tracking across frames (e.g., ByteTrack).
- Background processing status updates.

### Phase 4 — Analytics & Visualization
- Player movement trails, court mapping, and possession summaries.
- Interactive video player overlays and metrics dashboard.
