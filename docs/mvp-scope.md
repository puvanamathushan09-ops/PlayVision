# PlayVision MVP Scope

This document summarizes the revised, approved scope for **PlayVision**, an AI-assisted **basketball-only** video analysis platform. For full numbered requirements, non-functional requirements, security/privacy rules, and acceptance criteria, see [Software Requirements Specification (requirements.md)](requirements.md).

---

## Phase 1 — Project Setup and Foundation (Completed)

- Clean monorepo layout (`client/`, `server/`, `docs/`).
- React + TypeScript frontend initialized with Vite.
- Isolated Python virtual environment (`server/.venv`) with FastAPI, Uvicorn, and python-dotenv.
- Modular backend structure prepared for future video, detection, tracking, analytics, and database modules.
- `GET /api/health` endpoint returning application metadata and health status.
- Environment-based configuration and localhost CORS.
- Frontend wired to display live backend connection status.
- Documentation, `.env.example`, `.gitignore`, `requirements.txt`, and Git repository initialized and pushed (`main`).

---

## Milestone 1 — Recorded Video Analysis (Primary MVP)

Milestone 1 delivers the complete end-to-end workflow for **uploaded MP4 basketball match videos**:

### 1. Authentication & Core Management
- Coach registration, login, logout, and secure authentication (hashed passwords, protected routes, per-coach data ownership).
- SQLite database schema and persistence for coaches, teams, players, matches, videos, analysis jobs, tracks, mappings, and events.
- Coach dashboard summarizing teams, matches, video statuses, and quick actions.
- Team management, player management (roster/jersey numbers/positions), and match management.
- Video library with MP4 upload validation, playback preview, filtering, and deletion.

### 2. Offline AI Detection & Tracking Pipeline
- Background processing for uploaded MP4 match videos.
- **YOLO** player detection and **ByteTrack** multi-object player tracking.
- Job status tracking (`queued`, `processing`, `completed`, `failed`), error logging, and retry support.
- Persistent storage of detections, track IDs, frame numbers/timestamps, and run configuration for reproducibility.

### 3. Human-in-the-Loop Review & Analytics
- Coach-reviewed player identification (mapping ByteTrack track IDs or segments to roster players, or marking non-team/unassigned).
- Manual timestamped basketball event tagging (e.g., shot attempt, made/missed shot, rebound, assist, turnover, steal, block, foul, notes) synced with video playback.
- Movement trails and **approximate heatmaps** (explicitly labeled as approximate when uncalibrated).
- Match and player statistics derived from reviewed tracking and tagged events.
- **PDF** and **CSV** report export with clear assistive/approximate disclaimers.

### Validation Gate (Required Before Milestone 2)
Before beginning Milestone 2, the Milestone 1 offline AI pipeline must be evaluated on representative basketball footage to document observed processing speed, hardware requirements, detection/tracking behavior, and known failure modes (e.g., occlusions and track ID switches).

---

## Milestone 2 — Live Single-Camera Analysis (Proposed Initial Implementation)

Milestone 2 begins **only after** the offline pipeline in Milestone 1 is validated:

- Proposed initial implementation of live basketball analysis using a **single camera feed**.
- Live YOLO detection and ByteTrack tracking with graceful handling of lag or dropped frames.
- Live status display (connection state, active track count, approximate observed FPS) and clean start/stop controls.
- Option to persist session snapshots/metadata for post-session review using Milestone 1 workflows.
- Best-effort performance only — **no guaranteed real-time FPS** or untested accuracy claims are made.

---

## Confirmed Implementation Order

1. **Backend & Database Foundation:** SQLite schema, authentication (`coaches`, `coach_sessions`), ownership enforcement, CRUD APIs (teams, players, matches, participants), private UUID MP4 storage, and job metadata tables.
2. **Frontend Implementation:** Arena Dark (default) + Light Mode theme system, app shell/navigation, authentication screens, dashboard, teams/players, matches, video library/upload, reports overview, and settings.
3. **Video Processing:** FFmpeg media probing, OpenCV frame extraction, SQLite-backed background job runner, progress reporting, failure recovery, and retry handling.
4. **AI Detection:** Local YOLO player detection integrated into the offline processing pipeline.
5. **Player Tracking & Human Review:** ByteTrack multi-object tracking, compressed artifact storage, coach-reviewed track-to-player mappings, and manual timestamped basketball event tagging.
6. **Analytics & Report Exports:** Movement trails, approximate heatmaps (explicitly labeled uncalibrated), event-based statistics, and PDF/CSV report generation with disclaimers.
7. **Live Single-Camera Analysis (Milestone 2):** Begins **only after** the Milestone 1 offline AI pipeline is validated on permitted, representative basketball footage.

---

## Finalized Phase 0 Technical Decisions

| Area | Decision |
|---|---|
| **Authentication** | `HttpOnly` cookie-based revocable server-side sessions (`coach_sessions`), CSRF protection on state-changing requests, `SameSite` policy, and `Secure` flag in HTTPS production. |
| **Max MP4 Upload Size** | **500 MB** initial default, configurable via environment variable (`MAX_UPLOAD_SIZE_MB=500`). |
| **YOLO Model** | Lightweight pretrained YOLO model selected after compatibility and hardware benchmarking. |
| **Frame Stride** | Initial default: **every frame (`frame_stride = 1`)**, with configurable optimization after testing. |
| **Test Footage** | **Pending task:** Select permitted short basketball MP4 footage before AI pipeline evaluation. |

---

## Permitted Test Footage Requirements

Before evaluating Milestone 1's offline AI pipeline, test footage must satisfy these requirements:
- **Basketball-only MP4** video matching Milestone 1 upload constraints (initial configurable max **500 MB**).
- **Permitted use:** Self-recorded footage with participant/guardian consent, or openly licensed/explicitly permitted basketball clips (no unauthorized copyrighted broadcast downloads).
- **Representative quality:** Fixed or minimally panning camera showing multiple players on court, including realistic motion and partial occlusions.
- **Repository hygiene:** Never commit video files to Git (`.gitignore` excludes `*.mp4`, `*.mov`, `*.avi`, `*.mkv`, `*.webm`, `uploads/`, and `outputs/`).
- **Current status:** **Pending** — permitted short basketball MP4 footage must be selected before AI pipeline evaluation.

---

## Out of Scope

See Section 9 of [requirements.md](requirements.md) for the full list of explicit exclusions. Key exclusions include:
- Sports other than basketball.
- Multi-camera synchronization, 3D reconstruction, or mobile native apps.
- Fully automated player identification/OCR replacing coach review.
- Guaranteed real-time performance or unverified AI accuracy claims.
- Non-MP4 uploads in Milestone 1, billing, social sharing, and Docker/cloud orchestration in the current stage.
