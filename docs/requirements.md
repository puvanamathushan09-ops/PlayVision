# PlayVision — Software Requirements Specification (SRS)

**Document Version:** 1.0  
**Status:** Draft for Review (`docs/planning` branch)  
**Domain:** Basketball-only AI-assisted video analysis  
**Baseline:** Phase 1 — Project Setup and Foundation (`bde037a`)

---

## 1. Purpose and Scope Overview

This Software Requirements Specification (SRS) defines the approved functional, non-functional, security, privacy, and technical requirements for **PlayVision**, an AI-assisted basketball video analysis platform designed for coaches.

PlayVision focuses strictly on **basketball** and supports coaches in organizing teams, players, matches, and video recordings; running assisted player detection and tracking; reviewing and correcting player identities; manually tagging match events; exploring movement visuals and statistics; and exporting reports.

### Milestone Organization

Development is intentionally organized into **two sequential milestones**:

- **Milestone 1 — Recorded Video Analysis:** Delivers the complete authenticated coach workflow and offline processing pipeline for uploaded MP4 basketball match videos (authentication, team/player/match management, video library, YOLO player detection, ByteTrack player tracking, coach-reviewed player identification, manual event tagging, movement trails, approximate heatmaps, statistics, and PDF/CSV exports).
- **Milestone 2 — Live Single-Camera Analysis (Proposed Initial Implementation):** Begins **only after** the offline AI pipeline in Milestone 1 has been implemented and validated on representative basketball footage. Explores live basketball analysis using a **single camera feed** as a proposed initial implementation. Real-time throughput and accuracy are **not guaranteed** prior to benchmarking on target hardware.

---

## 2. Project Objectives

1. **Centralize match management:** Provide coaches with a single workspace for managing teams, rosters, matches, and basketball video recordings.
2. **Assist video review with computer vision:** Reduce manual effort during match review by automating initial player detection (YOLO) and frame-to-frame player tracking (ByteTrack) on recorded MP4 footage.
3. **Keep the coach in the loop:** Require coach review for player identification (linking anonymous track IDs to roster players) and support manual event tagging so analytical outputs reflect human-verified data.
4. **Produce interpretable outputs:** Generate movement trails, approximate heatmaps, match/player statistics, and shareable PDF and CSV reports grounded in reviewed tracking and tagged event data.
5. **Protect coach and player data:** Enforce authenticated access, secure password storage, per-account data isolation, and responsible handling of uploaded footage containing identifiable athletes.
6. **De-risk live analysis:** Validate the offline recorded-video pipeline in Milestone 1 before attempting single-camera live analysis in Milestone 2.

---

## 3. Target Users

| User Role | Description | Primary Goals |
|---|---|---|
| **Primary: Basketball Coach** | Youth, school, club, or amateur basketball coach reviewing team performance. | Organize teams and matches, upload MP4 game footage, review player tracks, tag key events, view approximate movement/heatmaps and stats, export PDF/CSV reports. |
| **Secondary: Assistant Coach / Team Analyst** | Staff member supporting match review under an authorized coach account or future shared-role model. | Note: Initial MVP uses single-role coach accounts; multi-user team sharing and granular RBAC are explicitly deferred (see Section 9). |

---

## 4. Functional Requirements

Requirements are numbered and assigned to a milestone (**M1** = Recorded Video Analysis, **M2** = Live Single-Camera Analysis).

### 4.1 Authentication & Account Management

- **FR-01 [M1]:** The system shall allow a new coach to register an account using a unique email address, display name, and password meeting defined strength rules.
- **FR-02 [M1]:** The system shall reject duplicate email registrations and return a clear, non-leaky validation error.
- **FR-03 [M1]:** The system shall allow registered coaches to log in with their email and password and receive a secure authenticated session/token.
- **FR-04 [M1]:** The system shall allow authenticated coaches to log out, invalidating or clearing their active session credentials.
- **FR-05 [M1]:** The system shall protect all coach-owned API endpoints and UI views (dashboard, teams, players, matches, videos, analysis, reports) so unauthenticated requests are rejected with HTTP `401`.
- **FR-06 [M1]:** The system shall enforce data ownership so a coach can only view, modify, process, export, or delete their own teams, players, matches, videos, events, and reports.

### 4.2 Dashboard

- **FR-07 [M1]:** The system shall provide a coach dashboard summarizing recent matches, team/player counts, uploaded video processing statuses (e.g., pending, processing, ready, failed), and quick navigation to core workflows.
- **FR-08 [M1]:** The dashboard shall surface backend connectivity/health status and clear empty states when no teams, matches, or videos exist yet.

### 4.3 Team & Player Management

- **FR-09 [M1]:** The system shall allow coaches to create, view, edit, and delete basketball teams (e.g., team name, season/category, optional notes).
- **FR-10 [M1]:** The system shall allow coaches to create, view, edit, and delete players assigned to a team (e.g., name, jersey number, optional primary position such as PG/SG/SF/PF/C, active status).
- **FR-11 [M1]:** The system shall prevent accidental duplicate active jersey numbers within the same team or clearly warn the coach during entry.

### 4.4 Match Management

- **FR-12 [M1]:** The system shall allow coaches to create, view, edit, and delete basketball matches associated with a team (e.g., opponent name, match date, venue/location, competition/type, optional score/notes).
- **FR-13 [M1]:** The system shall allow coaches to associate one or more uploaded video recordings with a match.

### 4.5 Video Library & MP4 Upload

- **FR-14 [M1]:** The system shall provide a video library listing uploaded MP4 files with metadata (title, linked match, duration, resolution, file size, upload date, and processing status).
- **FR-15 [M1]:** The system shall accept uploaded basketball match videos in **MP4** format only and validate file extension, MIME type/header signature, and configurable maximum file size before storing.
- **FR-16 [M1]:** The system shall allow coaches to preview/play uploaded MP4 videos in the browser, filter or search the library by match/status, and delete videos they own (including associated stored artifacts).
- **FR-17 [M1]:** The system shall reject unsupported, corrupted, or non-video uploads with a clear error message and without leaving orphaned partial files on disk.

### 4.6 Offline AI Processing Pipeline (YOLO + ByteTrack)

- **FR-18 [M1]:** The system shall allow a coach to trigger background analysis on an uploaded MP4 basketball video.
- **FR-19 [M1]:** The processing pipeline shall perform **player detection using YOLO** on video frames extracted at a configurable frame rate/stride.
- **FR-20 [M1]:** The processing pipeline shall perform **multi-object player tracking using ByteTrack** to assign persistent track IDs across sequential frames within the video.
- **FR-21 [M1]:** The system shall track and display job lifecycle states (`queued`, `processing`, `completed`, `failed`), progress metadata when available, timestamps, and error details if processing fails.
- **FR-22 [M1]:** The system shall store detected bounding boxes, confidence scores, frame numbers/timestamps, and track IDs persistently so visualizations and review workflows do not require re-running inference.
- **FR-23 [M1]:** The system shall support retrying a failed analysis job without forcing the coach to re-upload the MP4 file.
- **FR-24 [M1]:** The system shall **not** assume or claim unverified detection/tracking accuracy; model weights, confidence thresholds, and frame sampling parameters shall be configurable and logged with each job run for evaluation.

### 4.7 Coach-Reviewed Player Identification

- **FR-25 [M1]:** The system shall present detected ByteTrack track IDs alongside video frames or annotated previews so the coach can inspect who each track represents.
- **FR-26 [M1]:** The system shall allow coaches to manually map a track ID (or a time-bounded segment of a track ID, where ID switches occur) to a player on the match roster, or mark it as unassigned/non-team (e.g., opponent, referee, bystander).
- **FR-27 [M1]:** The system shall allow coaches to edit, clear, or confirm player-to-track mappings and persist review status (`unreviewed` vs. `reviewed`) per track/mapping.
- **FR-28 [M1]:** Player-specific statistics, trails, and heatmaps shall clearly indicate whether they derive from coach-reviewed mappings or raw unreviewed tracks.

### 4.8 Manual Event Tagging

- **FR-29 [M1]:** The system shall allow coaches to manually tag basketball events synchronized to a video timestamp (and optional end timestamp) during playback.
- **FR-30 [M1]:** Initial basketball event types shall include at minimum: `shot_attempt`, `made_shot`, `missed_shot`, `rebound`, `assist`, `turnover`, `steal`, `block`, `foul`, and `other`/custom note.
- **FR-31 [M1]:** Coaches shall be able to link each tagged event to the relevant match, video, and (optionally) one or more roster players, plus add short descriptive notes.
- **FR-32 [M1]:** Coaches shall be able to view, filter, edit, delete, and seek the video player directly to the timestamp of any tagged event.

### 4.9 Movement Trails, Approximate Heatmaps & Statistics

- **FR-33 [M1]:** The system shall render **movement trails** for selected track IDs or mapped players over the video frame or a normalized 2D view using stored tracking coordinates.
- **FR-34 [M1]:** The system shall generate **approximate heatmaps** representing positional density from tracked bounding-box anchor points (e.g., bottom-center foot position). Heatmaps must be explicitly labeled as **approximate** when no camera calibration or court homography is applied.
- **FR-35 [M1]:** The system shall calculate and display **match and player statistics** aggregated from coach-tagged events (e.g., event counts by type, shooting totals, turnovers, fouls, rebounds, assists, steals, blocks) and basic tracking coverage metrics (e.g., tracked duration/frame count).
- **FR-36 [M1]:** The system shall allow filtering trails, heatmaps, and statistics by player, time range/segment, and event type.

### 4.10 Report Export (PDF & CSV)

- **FR-37 [M1]:** The system shall allow coaches to export match and player statistics and tagged event logs as **CSV** files with clear column headers.
- **FR-38 [M1]:** The system shall allow coaches to export a formatted **PDF** match analysis report containing match metadata, summary statistics, key tagged events, and available visual snapshots/approximate heatmap notes.
- **FR-39 [M1]:** Exported PDF reports shall include a brief disclaimer noting that AI detections/tracks are assistive, heatmaps are approximate (unless calibrated), and stats reflect coach-reviewed data.

### 4.11 Live Single-Camera Basketball Analysis (Proposed Initial Implementation)

*Entry gate: Milestone 2 begins only after Milestone 1's offline AI pipeline is implemented, tested, and evaluated on representative basketball footage.*

- **FR-40 [M2]:** The system should provide an option to connect a **single camera feed** (e.g., local webcam or supported single-stream source) linked to a basketball match or practice session.
- **FR-41 [M2]:** The system should run frame capture, YOLO player detection, and ByteTrack tracking in a controlled pipeline that gracefully handles dropped frames or processing lag rather than crashing.
- **FR-42 [M2]:** The system should display live detection/tracking status (e.g., stream connected/disconnected, approximate processed FPS, active track count) and allow the coach to start and stop the session cleanly.
- **FR-43 [M2]:** The system should support saving session snapshots or recording metadata so the coach can review tracks and tag events post-session using the Milestone 1 workflow.
- **FR-44 [M2]:** Live mode performance shall be treated as **best-effort** and dependent on camera resolution, lighting, and local hardware (CPU/GPU); real-time frame rates are **not guaranteed** in this specification.

---

## 5. Non-Functional Requirements

- **NFR-01 — Modularity & Maintainability:** Backend logic shall remain cleanly separated into `api/`, `core/`, `schemas/`, `db/`, and `services/` (`video`, `detection`, `tracking`, `analytics`, and future `auth`/`reports` modules). Frontend API calls, types, and UI components shall remain separated.
- **NFR-02 — Performance & Responsiveness:** Standard CRUD and metadata API endpoints should respond promptly under normal single-coach local workloads. Long-running video analysis jobs must execute asynchronously/in the background so the API remains responsive and UI polling/status updates continue to work.
- **NFR-03 — Reliability & Error Handling:** Failed uploads, corrupt videos, missing files, or inference errors must fail gracefully with structured HTTP errors, logged diagnostics, and recoverable job states.
- **NFR-04 — Usability:** The UI shall be clear, responsive on standard desktop/laptop viewports, and provide intuitive workflows for non-technical basketball coaches, including explicit loading, progress, empty, and error states.
- **NFR-05 — Honest AI Reporting:** The system and its documentation shall not claim untested accuracy percentages, guaranteed player ID persistence across heavy occlusions, or guaranteed real-time live FPS. All metrics and accuracy benchmarks must be reported only after empirical testing on labeled footage.
- **NFR-06 — Portability & Environment Parity:** Local development and testing shall run cleanly on Windows (consistent with Phase 1) and remain compatible with Linux/macOS environments via standard Python and Node.js tooling.
- **NFR-07 — Auditability & Observability:** Processing jobs shall record start/completion timestamps, model identifier/version, frame stride, confidence threshold, and error messages to support debugging and reproducible evaluation.
- **NFR-08 — Data Integrity:** Relational references between coaches, teams, players, matches, videos, tracks, track-to-player mappings, events, and jobs shall maintain referential integrity (with defined cascade or soft-delete behavior).

---

## 6. Acceptance Criteria

### Milestone 1 — Recorded Video Analysis

1. **Authentication:** A new coach can register, log in, access protected routes, and log out; unauthenticated calls to protected endpoints return `401`; Coach A cannot access Coach B's teams, matches, videos, or reports.
2. **Management & Library:** A coach can create/edit/delete teams, players, and matches, upload a valid MP4 video linked to a match, see it in the video library with metadata, play it back, and delete it. Non-MP4 or oversized uploads are rejected cleanly.
3. **AI Pipeline:** Triggering analysis runs YOLO player detection and ByteTrack tracking in the background, updates job status from `queued` → `processing` → `completed` (or `failed` with reason), persists track data, and supports retrying failed jobs.
4. **Human Review & Tagging:** A coach can inspect detected track IDs, map/unmap tracks (or track segments) to roster players, mark mappings reviewed, and create/edit/delete manual timestamped basketball events that seek the video player when selected.
5. **Visualizations & Stats:** Selected tracks/players render movement trails and approximate heatmaps labeled as approximate (when uncalibrated). Statistics match the underlying coach-tagged events and tracking counts.
6. **Exports:** Coaches can download valid, non-empty CSV and PDF reports reflecting the match metadata, statistics, tagged events, and appropriate assistive/approximate disclaimers.
7. **Evaluation Gate (Before M2):** The offline pipeline is evaluated on representative sample basketball footage with documented observations (hardware used, processing time vs. video duration, common failure modes such as occlusions/ID switches, and tuned parameters).

### Milestone 2 — Live Single-Camera Analysis (Proposed Initial Implementation)

1. A coach can start and stop a live analysis session from a single connected camera feed without crashing the backend or frontend.
2. The UI displays live connection status, active track count, and approximate observed processing FPS (labeled as hardware-dependent).
3. Dropped frames or slow inference degrade gracefully (e.g., frame skipping) without unbounded memory growth.
4. Session metadata can be persisted for review after stopping the feed.

---

## 7. Privacy and Security Requirements

- **SEC-01 — Password Hashing:** Passwords shall never be stored in plaintext; use a modern salted adaptive hashing algorithm (e.g., `Argon2` or `bcrypt`).
- **SEC-02 — Secure Session/Cookie Handling:** Authentication shall use **`HttpOnly` cookie-based revocable server-side sessions** backed by hashed session IDs in `coach_sessions`. Session cookies shall enforce appropriate expiration, `SameSite` policy, and **CSRF protection** on state-changing requests; production deployments must enable the `Secure` cookie attribute over HTTPS. Sessions are revoked server-side and cleared on logout.
- **SEC-03 — Authorization & Ownership Checks:** Every read/write/delete/export endpoint shall enforce server-side ownership checks against the authenticated coach identity.
- **SEC-04 — Upload Validation & Path Safety:** Uploaded MP4 files shall be validated by extension, size limit, and file signature/container inspection. Stored files shall use server-generated safe identifiers (e.g., UUIDs) and never trust user-supplied filenames or paths (preventing path traversal).
- **SEC-05 — CORS & Transport Security:** Localhost CORS shall remain explicitly allowlisted via `CORS_ORIGINS`. Production deployments (if introduced later) must serve traffic over HTTPS and restrict CORS origins appropriately.
- **SEC-06 — Secrets Management:** All secrets, keys, and local `.env` files must remain excluded from version control via `.gitignore`; only `.env.example` templates are committed.
- **SEC-07 — Input Validation & Injection Protection:** All API inputs shall be validated via Pydantic schemas, and all SQLite queries shall use parameterized statements/ORM bindings.
- **PRIV-01 — Minimization & Informed Consent:** Match footage may contain identifiable athletes, including minors. Coaches are responsible for obtaining any required consent/authorization before uploading or capturing video.
- **PRIV-02 — Private Storage & Deletion:** Uploaded videos, extracted frames, tracking data, and generated reports shall be stored privately (not exposed as unauthenticated public URLs). Deleting a coach's video or account shall remove associated stored media and derived analysis records.
- **PRIV-03 — No Unapproved External Sharing:** PlayVision shall not transmit uploaded basketball footage or player data to external third-party cloud AI services by default; inference runs locally unless explicitly configured and approved in a future requirement.

---

## 8. Technical Constraints

- **Frontend stack:** React, TypeScript, and Vite (`client/`), consuming REST APIs via a centralized API service layer.
- **Backend stack:** Python (3.11+ / tested on 3.13.5), FastAPI, and Uvicorn inside an isolated virtual environment (`server/.venv`).
- **Database:** SQLite for initial MVP persistence (`app/db/`), which is well suited to single-node/local workloads but imposes concurrency limits compared to client-server databases.
- **Input format & upload limit (M1):** Recorded match videos are limited to **MP4** format with an initial configurable maximum upload size of **500 MB** (`MAX_UPLOAD_SIZE_MB=500`).
- **YOLO & frame stride defaults:** Select a **lightweight pretrained YOLO model** after compatibility and hardware benchmarking. Initially process **every frame** (`frame_stride = 1`), with configurable optimization after testing.
- **Permitted test footage:** Evaluation footage must be short, basketball-only MP4 video that is legally permitted for local testing (e.g., self-recorded footage with appropriate consent or explicitly licensed open clips — no unauthorized copyrighted broadcasts). Test videos must remain excluded from Git (`.gitignore`). **Pending task:** Select permitted short basketball MP4 footage before AI pipeline evaluation.
- **AI dependencies:** YOLO (e.g., Ultralytics), OpenCV, ByteTrack, and report-generation libraries are **not yet installed** in Phase 1 and will be introduced only during implementation phases.
- **Hardware variability:** Video processing speed and live camera frame rate depend strongly on local CPU, RAM, and optional GPU availability; no minimum real-time FPS is guaranteed across arbitrary machines.
- **Calibration constraint:** Without explicit camera calibration / court homography mapping, player positions and heatmaps exist in image/camera coordinates and are **approximate** representations of court movement.
- **Deployment baseline:** Current scope targets local single-instance execution; containerization (Docker) and cloud scaling are outside current scope.

---

## 9. Explicit Exclusions (Out of Scope)

The following items are **explicitly excluded** from the approved scope:

- Sports other than **basketball**.
- Multi-camera synchronization, 3D reconstruction, or broadcast panoramic stitching.
- Fully automated player identification / facial recognition / jersey-number OCR replacing coach review.
- Automatic refereeing, foul calling, shot-outcome adjudication, or automated tactical play classification claiming verified accuracy.
- Guaranteed real-time performance or sub-second latency on arbitrary hardware.
- Video formats other than MP4 for Milestone 1 uploads (e.g., AVI, MOV, MKV, streaming URLs).
- Multi-tenant enterprise RBAC, public social sharing, player/parent mobile apps, or native iOS/Android applications.
- Cloud-hosted video transcoding, CDN distribution, or mandatory third-party cloud AI APIs.
- Docker / Kubernetes deployment orchestration in the current foundation stage.
- Billing, subscriptions, or payment processing.
- Claiming or publishing any untested AI accuracy benchmarks, precision/recall figures, or tracking error rates.
