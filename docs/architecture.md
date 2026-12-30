# PlayVision — Modular System Architecture

**Document Version:** 1.0  
**Status:** Draft for Review (`docs/planning` branch)  
**Aligned With:** [requirements.md](requirements.md), [mvp-scope.md](mvp-scope.md), [user-flow.md](user-flow.md)  
**Architectural Style:** Modular Monolith (decoupled React SPA + FastAPI backend)  
**Baseline:** Phase 1 — Project Setup and Foundation (`bde037a`)

---

## 1. Architectural Principles

PlayVision uses a **simple, maintainable modular monolith** rather than microservices. This fits a single-coach/local MVP while preserving clear domain boundaries so individual modules (AI pipeline, background worker, database, storage) can be scaled or replaced later without rewriting the application.

- **Single deployable backend:** FastAPI serves REST endpoints and coordinates background processing jobs within one structured codebase (`server/app/`).
- **Decoupled frontend:** React + TypeScript (`client/`) communicates strictly over documented HTTP/JSON REST APIs.
- **Human-in-the-loop data integrity:** Automated detections and tracks are stored separately from coach-reviewed player mappings and manually tagged events.
- **Honest engineering:** No untested accuracy claims or guaranteed real-time FPS targets are assumed.

---

## 2. High-Level Component Architecture

```mermaid
flowchart TB
    Coach(["Basketball Coach (Browser)"])

    subgraph Client["Frontend — React + TypeScript + Vite (client/)"]
        UI["Pages & Components"]
        AuthState["Auth Session State"]
        APIClient["REST API Client (src/services/)"]
        Viz["Video Player, Trails & Approx. Heatmap Canvas"]
    end

    subgraph Server["Backend — FastAPI Modular Monolith (server/app/)"]
        API["REST API Layer (api/routes/)"]
        AuthGuard["Auth & Ownership Middleware / Dependencies"]
        Domain["Domain Services (teams, matches, events, reviews)"]
        JobMgr["Background Job Manager (queued / processing / completed / failed)"]
        Reports["Report Generator (CSV & PDF)"]

        subgraph Pipeline["Offline AI Video Pipeline (services/)"]
            FFmpeg["FFmpeg / Media Probe"]
            OpenCV["OpenCV Frame Extractor"]
            YOLO["YOLO Player Detector"]
            ByteTrack["ByteTrack Tracker"]
            Analytics["Analytics & Aggregation"]
        end
    end

    subgraph Storage["Private Local Persistence"]
        SQLite[("SQLite Database (app/db/)")]
        Files["Private Storage (UUID MP4s, Previews, Reports)"]
    end

    Coach --> UI
    UI --> AuthState
    UI --> APIClient
    UI --> Viz
    APIClient -->|"HTTPS/HTTP JSON + Auth Token"| API
    API --> AuthGuard
    AuthGuard --> Domain
    AuthGuard --> JobMgr
    AuthGuard --> Reports
    Domain --> SQLite
    Domain --> Files
    JobMgr --> SQLite
    JobMgr --> FFmpeg
    FFmpeg --> OpenCV
    OpenCV --> YOLO
    YOLO --> ByteTrack
    ByteTrack --> Analytics
    Analytics --> SQLite
    FFmpeg --> Files
    Reports --> SQLite
    Reports --> Files
```

---

## 3. Frontend Architecture (`client/`)

The frontend is a React + TypeScript single-page application built with Vite.

```text
client/src/
├── config/          # Environment variables (VITE_API_BASE_URL)
├── types/           # Shared TypeScript API contracts
├── services/        # Centralized fetch wrappers and auth header injection
├── components/      # Reusable UI components, forms, badges, overlays
├── pages/           # Planned route views (auth, dashboard, teams, matches, videos, analysis, reports, live)
├── App.tsx          # Route definitions and auth guards
└── main.tsx         # Application entrypoint
```

- **Auth handling:** Tracks active coach session state, attaches auth credentials to API requests, redirects unauthenticated users to `/login`, and clears stale tokens on HTTP `401`.
- **Media & visualization:** Plays authorized MP4 recordings, synchronizes playback time with manual event tags, and renders bounding-box/track overlays, movement trails, and approximate heatmaps on a canvas layer.
- **UI resilience:** Every data-fetching view implements explicit loading, empty, and error states (see [user-flow.md](user-flow.md)).

---

## 4. Backend Architecture (`server/`)

The backend preserves and extends the Phase 1 modular layout:

```text
server/app/
├── main.py              # FastAPI app factory, CORS middleware, router mounting
├── core/                # Settings (.env), security helpers, password hashing, token logic
├── db/                  # SQLite connection/session management, models, migrations
├── schemas/             # Pydantic request/response contracts
├── api/
│   ├── router.py        # Top-level /api router
│   └── routes/          # Feature route modules (health, auth, teams, players, matches, videos, jobs, reviews, events, analytics, reports)
└── services/
    ├── auth/            # Registration, login, logout, token verification (planned)
    ├── video/           # Safe MP4 storage, FFmpeg metadata probing, OpenCV frame extraction
    ├── detection/       # YOLO player detection wrapper
    ├── tracking/        # ByteTrack multi-object tracking wrapper
    ├── analytics/       # Trail points, approximate heatmaps, event-based stats aggregation
    ├── jobs/            # Background job scheduling, progress tracking, retries (planned)
    └── reports/         # CSV & PDF report builders (planned)
```

### 4.1 Authentication & Authorization

- **Authentication:** Passwords hashed with a modern salted adaptive algorithm (`Argon2` or `bcrypt`). Login creates a **revocable server-side session** (hash stored in `coach_sessions`) delivered via an **`HttpOnly` cookie** (`SameSite=Lax`/`Strict` + CSRF protection on state-changing requests; `Secure` flag required in HTTPS production deployments). Logout revokes the server-side session row and clears the cookie (`FR-01`–`FR-04`, `SEC-01`–`SEC-02`).
- **Authorization:** Every protected route resolves the authenticated `coach_id` via a FastAPI dependency and verifies resource ownership before reading, modifying, processing, streaming, exporting, or deleting records (`FR-05`–`FR-06`, `SEC-03`).

### 4.2 Modular REST API Design

All endpoints are mounted under `/api` with consistent JSON payloads and standard HTTP status codes (`200`, `201`, `204`, `400`, `401`, `403`, `404`, `409`, `413`, `422`, `500`).

| Group | Example Endpoints | Auth Required | Purpose |
|---|---|---|---|
| **Health** | `GET /api/health` | No | Service status (implemented in Phase 1). |
| **Auth** | `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` | Register/Login: No; others: Yes | Coach account lifecycle. |
| **Dashboard** | `GET /api/dashboard/summary` | Yes | Coach-scoped counts, recent matches, job statuses. |
| **Teams & Players** | `/api/teams`, `/api/teams/{team_id}/players`, `/api/players/{player_id}` | Yes | Team and roster CRUD with duplicate jersey checks. |
| **Matches** | `/api/matches`, `/api/matches/{match_id}` | Yes | Match CRUD and linked video listing. |
| **Videos** | `POST /api/videos/upload`, `GET /api/videos`, `GET /api/videos/{id}/stream`, `DELETE /api/videos/{id}` | Yes | Validated MP4 upload, metadata, authorized playback, deletion. |
| **Analysis Jobs** | `POST /api/videos/{id}/analyze`, `GET /api/jobs/{job_id}`, `POST /api/jobs/{job_id}/retry` | Yes | Trigger, poll status/progress, and retry offline jobs. |
| **Player ID Review** | `GET /api/videos/{id}/tracks`, `PUT /api/tracks/{track_id}/mappings` | Yes | Inspect tracks and save coach-reviewed player mappings. |
| **Manual Events** | `GET/POST /api/videos/{id}/events`, `PATCH/DELETE /api/events/{event_id}` | Yes | Timestamped basketball event tagging. |
| **Analytics** | `GET /api/videos/{id}/analytics/trails`, `/heatmap`, `/stats` | Yes | Filtered movement trails, approximate heatmaps, aggregated stats. |
| **Reports** | `GET /api/matches/{id}/reports/csv`, `GET /api/matches/{id}/reports/pdf` | Yes | Download CSV and PDF reports with disclaimers. |
| **Live (M2 proposed)** | `/api/live/sessions` *(start, status, stop)* | Yes | Single-camera live session control (post-M1 gate). |

---

## 5. Persistence & Private Video Storage

### 5.1 SQLite Database (`app/db/`)

SQLite stores all structured metadata and analysis outputs for the MVP, using parameterized queries/ORM bindings (`SEC-07`) and foreign-key constraints (`NFR-08`).

Core logical entities (full normalized schema, constraints, and indexes in [database-design.md](database-design.md)):
- `coaches` & `coach_sessions` — account identity, email, password hash, and revocable login/refresh sessions.
- `teams` & `players` — owned by `coach_id`; jersey numbers (partial unique index for active numbers), positions, active state.
- `matches` & `match_participants` — linked to `team_id` and `coach_id`; records which roster players appeared in each match.
- `videos` — linked to `match_id`; stores UUID-based `storage_key`, sanitized `original_filename`, duration, resolution, FPS, size, and `upload_status`.
- `analysis_jobs` — linked to `video_id`; stores job state (`queued`, `processing`, `completed`, `failed`), progress percentage/stage, model identifier, frame stride, confidence threshold, attempt count, `results_artifact_key`, error summary/detail, and timestamps.
- `player_tracks` — compact summary row per detected ByteTrack `track_id` per job (first/last seen, frame count, average confidence, optional preview frame key).
- `player_track_mappings` — coach-reviewed mapping from `player_track_id` (and optional start/end timestamp segment) to `player_id` or `entity_label` (`team_player`, `opponent`, `referee`, `unassigned`), plus `review_status`.
- `events` — manual timestamped basketball events linked to `video_id`, `match_id`, optional `player_id`, `event_type`, and notes.
- `analytics_snapshots` — cached metadata/artifact pointers for trails, approximate heatmaps (`is_approximate`), and stats.
- `reports` — metadata and private `storage_key` for generated PDF/CSV export artifacts.

> **High-volume frame-level detections:** Raw per-frame bounding boxes and bottom-center anchors are **not** stored as individual SQLite rows. Instead, they are written to compressed private artifact files (e.g., `.jsonl.gz` or Parquet) referenced by `analysis_jobs.results_artifact_key`, keeping SQLite compact and responsive.

### 5.2 Private File Storage

- Uploaded MP4 videos, optional thumbnail/preview images, and generated PDF/CSV files reside in a **private server directory** outside any static/public web root (excluded from Git via `.gitignore`).
- Files are named using **server-generated UUIDs**; user-supplied filenames are stored only as sanitized database metadata (`SEC-04`).
- Playback uses an **authorized backend streaming endpoint** that verifies `coach_id` ownership before serving bytes (`PRIV-02`).
- Deleting a video or coach account removes both database rows and associated files on disk.

---

## 6. Background Processing Architecture

Long-running video inference must never block HTTP request handlers (`NFR-02`). For the MVP, PlayVision uses a **lightweight, SQLite-backed background job runner** (dedicated worker thread/process reading persisted `analysis_jobs` rows) rather than introducing Redis/Celery prematurely.

- **Persistent states:** Every job transitions explicitly through `queued → processing → completed` or `failed`.
- **Progress reporting:** The worker periodically updates `progress_pct` (0–100), `current_stage` (e.g., `probing_video`, `extracting_frames`, `running_detection_tracking`, `saving_results`), and `updated_at` in SQLite. The frontend polls `GET /api/jobs/{job_id}` to display live status.
- **Failure recovery:** On unhandled decode/inference errors, the worker catches the exception, records a concise user-facing error summary + technical detail in `analysis_jobs`, cleans up temporary frame artifacts, and transitions state to `failed`.
- **Startup recovery:** If the backend restarts while a job is stuck in `processing`, startup recovery marks orphaned jobs as `failed` (with reason `"Interrupted by server restart"`) so they never hang indefinitely.
- **Retry handling:** Coaches can click **Retry** on any `failed` job (`POST /api/jobs/{job_id}/retry`). The system re-queues the job using the existing stored MP4 file, increments `attempt_count`, and clears stale partial tracks from the failed attempt before persisting new results (`FR-23`).

---

## 7. Offline AI & Analytics Pipeline (Milestone 1)

1. **FFmpeg / Media Probe (`services/video/`):** Validates container/stream readability, extracts duration, FPS, resolution, and frame count, and optionally normalizes metadata.
2. **OpenCV Frame Extractor (`services/video/`):** Reads frames sequentially; defaults to processing **every frame** (`frame_stride = 1`) initially, with configurable stride optimization after empirical testing. Frames are processed in memory/streaming fashion rather than dumping entire videos to disk.
3. **YOLO Player Detection (`services/detection/`):** Runs local inference using a **lightweight pretrained YOLO model** selected after compatibility and hardware benchmarking, with configurable confidence thresholds, producing bounding boxes and confidence scores for detected players.
4. **ByteTrack Player Tracking (`services/tracking/`):** Associates per-frame detections into persistent `track_id` trajectories across consecutive frames. Logs parameters alongside job metadata for reproducibility (`FR-24`, `NFR-07`).
5. **Analytics & Persistence (`services/analytics/`):**
   - Stores detection boxes and bottom-center anchor coordinates (`x`, `y` normalized to frame dimensions).
   - Serves **movement trails** per track or mapped player.
   - Computes **approximate heatmaps** by aggregating anchor-point density over a 2D grid. Explicitly flagged as **approximate** whenever camera calibration/court homography is absent (`FR-34`).
   - Aggregates **match and player statistics** from coach-tagged events and basic tracking coverage (frames/duration tracked), clearly distinguishing coach-reviewed mappings from raw unreviewed tracks (`FR-28`, `FR-35`).

### 7.1 Video-Analysis Sequence Diagram

```mermaid
sequenceDiagram
    actor Coach
    participant UI as React Client
    participant API as FastAPI API
    participant DB as SQLite DB
    participant Store as Private Storage
    participant Worker as Job Worker (FFmpeg / OpenCV / YOLO / ByteTrack)

    Coach->>UI: Upload MP4 for match
    UI->>API: POST /api/videos/upload
    API->>Store: Validate & save UUID.mp4
    API->>DB: Insert video record (ready)
    API-->>UI: 201 Created (video metadata)

    Coach->>UI: Click "Start Analysis"
    UI->>API: POST /api/videos/{id}/analyze
    API->>DB: Insert analysis_job (queued)
    API-->>UI: 202 Accepted (job_id)

    Worker->>DB: Claim queued job -> processing
    Worker->>Store: Read UUID.mp4
    Worker->>Worker: FFmpeg probe -> OpenCV frames -> YOLO -> ByteTrack
    loop During processing
        Worker->>DB: Update progress_pct & stage
        UI->>API: GET /api/jobs/{job_id}
        API-->>UI: status, progress_pct, stage
    end

    alt Success
        Worker->>DB: Save tracks + mark job completed
        UI->>API: GET /api/videos/{id}/tracks
        API-->>UI: Detected track IDs
    else Failure
        Worker->>DB: Save error summary + mark job failed
        UI->>API: GET /api/jobs/{job_id}
        API-->>UI: failed + error details
        Coach->>UI: Click "Retry Analysis"
        UI->>API: POST /api/jobs/{job_id}/retry
        API->>DB: Re-queue job (attempt_count + 1)
    end
```

---

## 8. Human-Reviewed Identification, Event Tagging & Reports

- **Player identification review (`services/analytics/` + review routes):** Anonymous ByteTrack `track_id` values are never assumed to be verified identities. Coaches inspect tracks and save mappings (`track_id` + optional time segment → `player_id`, `opponent`, `referee`, or `unassigned`). Updating a mapping immediately updates derived player-level views without re-running YOLO or ByteTrack (`FR-25`–`FR-28`).
- **Manual event tagging:** Events store `video_id`, `match_id`, `start_time_sec`, optional `end_time_sec`, `event_type`, optional linked `player_id`(s), and notes. Playback seeking relies directly on `start_time_sec` (`FR-29`–`FR-32`).
- **Report generation (`services/reports/`):**
  - **CSV:** Streams structured tabular rows for match/player stats and tagged event logs (`FR-37`).
  - **PDF:** Builds a clean downloadable report combining match metadata, event-based stats, tagged event summary, optional snapshot/heatmap context, and a required disclaimer that AI detections/tracks are assistive, heatmaps are approximate (when uncalibrated), and stats reflect coach-reviewed data (`FR-38`–`FR-39`).

---

## 9. Data Ownership, Privacy & Security Boundaries

| Boundary | Controls |
|---|---|
| **Client ↔ Backend** | Explicit CORS allowlist (`CORS_ORIGINS`) with credentials enabled for `HttpOnly` session cookies, CSRF protection on state-changing routes, and HTTPS with `Secure` cookies in production (`SEC-02`, `SEC-05`). |
| **Route ↔ Data Layer** | Server-side `coach_id` ownership check on every query and mutation (`SEC-03`). Pydantic validation and parameterized SQLite queries (`SEC-07`). |
| **Upload ↔ Storage** | Strict `.mp4` extension, container/MIME signature, and configurable max-size check (**500 MB** initial default via `MAX_UPLOAD_SIZE_MB`). Safe UUID filenames prevent path traversal (`SEC-04`). |
| **Storage ↔ External Access** | No public static exposure of videos/reports; all media served via authenticated endpoints. Deletion removes both DB records and disk artifacts (`PRIV-02`). |
| **AI Inference Boundary** | Runs locally on the host machine; uploaded footage is **not** transmitted to external third-party cloud AI APIs by default (`PRIV-03`). |
| **Secrets & Repo Hygiene** | Passwords hashed with `Argon2`/`bcrypt` (`SEC-01`). Signing keys and local `.env` files excluded from Git via `.gitignore` (`SEC-06`). |

---

## 10. Proposed Live-Analysis Architecture (Milestone 2)

> **Entry Gate:** Milestone 2 starts **only after** Milestone 1's offline YOLO + ByteTrack pipeline has been validated on representative basketball footage.

```mermaid
flowchart LR
    Cam["Single Camera Feed (FR-40)"] --> Capture["Frame Capture Loop (OpenCV)"]
    Capture --> Buffer["Bounded Latest-Frame Buffer (drops stale frames)"]
    Buffer --> Infer["Shared YOLO + ByteTrack Service"]
    Infer --> Stream["Preview / Metadata Stream (WebSocket or MJPEG/SSE)"]
    Stream --> LiveUI["Live View: Overlay, Track Count & Approx. FPS"]
    Infer --> Meta[("SQLite Session Metadata & Optional Snapshots")]
```

- **Shared core:** Reuses the exact same YOLO detector and ByteTrack tracker modules validated in Milestone 1.
- **Bounded backpressure:** A small latest-frame buffer drops stale frames whenever inference lags behind capture, keeping memory bounded and preventing crashes (`FR-41`).
- **Best-effort metrics:** Displays observed approximate FPS and active track count with no guaranteed real-time rate (`FR-42`, `FR-44`).
- **Clean shutdown:** Stopping the session releases camera handles immediately and persists session metadata/snapshots for optional review in Milestone 1 workflows (`FR-43`).

---

## 11. Hardware Constraints & Future Scalability Strategy

### 11.1 CPU / GPU Constraints

- **CPU-only operation:** PlayVision must function on CPU-only machines for offline MP4 analysis, accepting that processing time scales with video duration, resolution, frame stride, and YOLO model size.
- **Optional GPU acceleration:** When a compatible GPU (e.g., CUDA) is present, the detector can use it to reduce inference time. No code path should require a dedicated GPU.
- **No unverified guarantees:** Processing speed, memory usage, and live FPS targets will be documented only after empirical benchmarking on known hardware.

### 11.2 Future Scalability Path (Incremental)

Rather than overengineering upfront, each component can evolve independently when real demand justifies it:

1. **Database:** Replace SQLite with **PostgreSQL** if multi-coach concurrent writes or cloud deployment are needed (isolated behind `app/db/`).
2. **Background jobs:** Replace the in-process SQLite job runner with a dedicated task queue (e.g., **Celery / RQ + Redis**) behind `services/jobs/`.
3. **Storage:** Move local private storage behind a storage adapter targeting **S3-compatible object storage** with short-lived signed URLs.
4. **Compute:** Offload YOLO + ByteTrack inference to dedicated GPU worker nodes without changing the REST API contract or React frontend.
5. **Calibration (optional future feature):** Add court keypoint/homography calibration inside `services/analytics/` to upgrade approximate image-space heatmaps to court-plane heatmaps.
