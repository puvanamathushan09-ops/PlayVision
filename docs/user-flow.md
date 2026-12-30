# PlayVision — Coach User Flow Specification

**Document Version:** 1.0  
**Status:** Draft for Review (`docs/planning` branch)  
**Aligned With:** [requirements.md](requirements.md) (`FR-01` – `FR-44`), [mvp-scope.md](mvp-scope.md)  
**Domain:** Basketball-only AI-assisted video analysis

---

## 1. Overview

This document defines the end-to-end coach user flows for **PlayVision**, covering:

1. **Milestone 1 — Recorded Video Analysis:** Complete workflow from coach registration and login through team/player/match management, MP4 upload, YOLO + ByteTrack processing, failed-job recovery, coach-reviewed player identification, manual event tagging, movement trails/approximate heatmaps/statistics, and PDF/CSV report export.
2. **Milestone 2 — Live Single-Camera Analysis (Proposed Initial Implementation):** Separate workflow gated behind validation of Milestone 1's offline AI pipeline.

All flows reflect the approved scope and do not assume unverified AI accuracy or guaranteed real-time performance.

---

## 2. Navigation Requirements

### 2.1 Route Structure

| Area | Route (Conceptual) | Access | Purpose |
|---|---|---|---|
| **Authentication** | `/login`, `/register` | Public (redirect to `/dashboard` if already authenticated) | Coach account creation and sign-in (`FR-01`–`FR-04`). |
| **Dashboard** | `/dashboard` | Authenticated (`FR-05`) | Summary of teams, players, matches, video job statuses, and API health (`FR-07`–`FR-08`). |
| **Teams** | `/teams`, `/teams/:teamId` | Authenticated | Team CRUD and team roster (player) management (`FR-09`–`FR-11`). |
| **Matches** | `/matches`, `/matches/:matchId` | Authenticated | Match CRUD and linked video recordings (`FR-12`–`FR-13`). |
| **Video Library** | `/videos` | Authenticated | MP4 upload, metadata list, search/filter, playback preview, deletion, and analysis triggers (`FR-14`–`FR-17`). |
| **AI Processing & Progress** | `/videos/:videoId/processing` | Authenticated | Monitor background job status/progress, view run config, and retry failed jobs (`FR-18`–`FR-24`). |
| **Video Analysis Workspace** | `/videos/:videoId/analysis` | Authenticated | Tabbed or split view for: (a) Player ID Review, (b) Manual Event Tagging, and (c) Trails, Approximate Heatmaps & Stats (`FR-25`–`FR-36`). |
| **Reports** | `/reports`, `/matches/:matchId/reports` | Authenticated | Browse, preview, and export match/player statistics and events as CSV or PDF (`FR-37`–`FR-39`). |
| **Settings** | `/settings` | Authenticated | Coach profile details, theme preference (Dark/Light), privacy notice, and logout (`FR-04`, `PRIV-01`–`PRIV-02`). |
| **Live Analysis (M2)** | `/live` *(proposed)* | Authenticated | Single-camera live session setup, monitoring, and start/stop controls (`FR-40`–`FR-44`). |

### 2.2 Persistent Navigation & Route Guards

- **Unauthenticated access:** Navigating to any protected route redirects the coach to `/login`. API calls without valid session credentials return HTTP `401` and clear stale client auth state (`FR-05`).
- **Ownership isolation:** Accessing a resource ID belonging to another coach returns HTTP `403` or `404` and renders an access-denied or not-found message (`FR-06`, `SEC-03`).
- **Authenticated shell:** A persistent sidebar or top navigation bar provides single-click access to **Dashboard**, **Teams**, **Matches**, **Video Library**, **Live Analysis (M2, once enabled)**, and **Log Out**.
- **Contextual breadcrumbs:** Nested views display breadcrumbs (e.g., `Matches > Varsity vs. Central > Game Tape Q1 > Analysis`) so coaches can move smoothly between a match, its videos, and exported reports.

---

## 3. End-to-End Coach Workflow (Milestone 1)

```mermaid
flowchart TD
    Start(["Coach Opens PlayVision"]) --> HasAccount{"Has Account?"}
    HasAccount -->|No| Register["Register Account (FR-01)"]
    Register --> RegValid{"Valid & Unique Email?"}
    RegValid -->|No| RegErr["Show Validation Error (FR-02)"]
    RegErr --> Register
    RegValid -->|Yes| Login["Log In (FR-03)"]
    HasAccount -->|Yes| Login

    Login --> AuthOK{"Credentials Valid?"}
    AuthOK -->|No| LoginErr["Show Auth Error"]
    LoginErr --> Login
    AuthOK -->|Yes| Dashboard["Dashboard (FR-07)"]

    Dashboard --> Teams["Create / Manage Team (FR-09)"]
    Teams --> Players["Add / Edit Roster Players (FR-10, FR-11)"]
    Players --> Matches["Create / Manage Match (FR-12)"]
    Matches --> Upload["Upload MP4 Match Video (FR-14 to FR-17)"]

    Upload --> UploadValid{"Valid MP4 & Size OK?"}
    UploadValid -->|No| UploadErr["Reject Upload & Show Reason (FR-17)"]
    UploadErr --> Upload
    UploadValid -->|Yes| Library["Video Library Entry Created"]

    Library --> StartAI["Trigger AI Analysis (FR-18)"]
    StartAI --> Pipeline["YOLO Detection + ByteTrack Tracking (FR-19, FR-20)"]
    Pipeline --> JobOK{"Job Completed?"}
    JobOK -->|No| Failed["Failed State + Error Details (FR-21)"]
    Failed --> Retry["Coach Retries Job (FR-23)"]
    Retry --> Pipeline
    JobOK -->|Yes| Review["Review Player Track IDs (FR-25 to FR-28)"]

    Review --> Tag["Manual Event Tagging (FR-29 to FR-32)"]
    Tag --> Analytics["View Trails, Approximate Heatmaps & Stats (FR-33 to FR-36)"]
    Analytics --> Export["Export CSV / PDF Report (FR-37 to FR-39)"]
    Export --> Logout["Log Out (FR-04)"]
```

---

## 4. Detailed Workflow Stages (Milestone 1)

### 4.1 Registration, Login & Logout (`FR-01`–`FR-06`)

```mermaid
flowchart LR
    A["Register Form"] -->|Submit| B{"Email Unique & Password Strong?"}
    B -->|No| C["Inline Field Errors"]
    B -->|Yes| D["Create Hashed Account"]
    D --> E["Login Screen / Session"]
    E -->|Submit| F{"Valid Credentials?"}
    F -->|No| G["Generic Invalid Login Error"]
    F -->|Yes| H["Issue Token / Session"]
    H --> I["Redirect to Dashboard"]
    I -->|Log Out| J["Clear / Invalidate Session"]
    J --> E
```

- **Key details:** Error messages for failed login must be generic (avoid revealing whether an email exists). Password rules are clearly shown before submission. Logging out clears active credentials and returns to `/login`.

### 4.2 Team, Player & Match Management (`FR-09`–`FR-13`)

1. **Create Team:** Coach enters team name, optional season/category, and notes → saved to SQLite under the coach's ID.
2. **Manage Roster Players:** Inside a team view, coach adds players (name, jersey number, optional position `PG`/`SG`/`SF`/`PF`/`C`, active flag).
   - If a duplicate active jersey number is entered on the same team, the UI warns or prevents the duplicate (`FR-11`).
3. **Create Match:** Coach selects a team and enters opponent, date, optional venue/competition/score/notes.
4. **Link Videos:** From the match detail view or Video Library upload modal, the coach associates one or more MP4 recordings with the match.

### 4.3 Video Upload & Library (`FR-14`–`FR-17`)

1. Coach selects a target match and drags/browses for a local **MP4** file.
2. Client performs immediate pre-checks (extension `.mp4` and configured size limit) and displays upload progress.
3. Server validates extension, MIME type/header signature, and file size before saving under a safe server-generated UUID filename (`SEC-04`).
4. Metadata (duration, resolution, file size, upload timestamp) is extracted and the video appears in the Video Library with `upload_status = 'ready'` (no analysis job yet).
5. **Deletion:** Coach confirms deletion in a modal; backend deletes the database record and associated stored media/analysis files (`PRIV-02`).

### 4.4 AI Processing & Failed-Processing Recovery (`FR-18`–`FR-24`)

```mermaid
stateDiagram-v2
    [*] --> Ready: Valid MP4 Uploaded
    Ready --> Queued: Coach Triggers Analysis
    Queued --> Processing: Worker Starts YOLO + ByteTrack
    Processing --> Completed: Tracks & Metadata Saved
    Processing --> Failed: Decode / Inference / System Error
    Failed --> Queued: Coach Clicks Retry (No Re-upload)
    Completed --> [*]
```

- **During processing:** Coaches can navigate away to manage other teams or matches. Status updates appear both in the Video Library and on the Dashboard (`queued`, `processing`, `completed`, `failed`).
- **On failure:** The UI surfaces a clear failure banner with:
  - Timestamp of failure
  - Concise human-readable cause (e.g., corrupted video stream, unreadable frame, insufficient memory/timeout, internal processing error)
  - Technical job ID for troubleshooting
  - **Retry Analysis** button that re-queues the existing stored MP4 file without requiring re-upload (`FR-23`)
  - **Delete Video** option if the uploaded file itself is unrecoverable.

### 4.5 Coach-Reviewed Player Identification (`FR-25`–`FR-28`)

1. Coach opens the **Player ID Review** tab on a completed video.
2. UI displays the video player with optional bounding-box/track-ID overlays and a side list of detected ByteTrack track IDs (showing preview thumbnail/frame jump, tracked frame count, and review status badge: `Unreviewed` or `Reviewed`).
3. Coach clicks a track ID to jump to a clear frame and assigns it to:
   - A roster player from the linked team, **or**
   - `Opponent`, `Referee`, or `Unassigned / Ignore`.
4. If an ID switch occurs during occlusion, the coach can assign a **time-bounded segment** mapping (start/end timestamp) so one track ID maps to different players across segments (`FR-26`).
5. Coach confirms mappings, updating status to `Reviewed`. Analytics and stats visibly distinguish **reviewed** player data from **unreviewed** raw tracks (`FR-28`).

### 4.6 Manual Event Tagging (`FR-29`–`FR-32`)

1. Coach opens the **Event Tagging** tab alongside synchronized MP4 playback.
2. While watching or pausing at a key moment, coach clicks **Add Event** (pre-filled with the current video timestamp).
3. Coach selects event type (`shot_attempt`, `made_shot`, `missed_shot`, `rebound`, `assist`, `turnover`, `steal`, `block`, `foul`, or `other`), optionally sets end timestamp, links one or more roster players, and adds a brief note.
4. Saved events appear in a filterable chronological timeline/list below or beside the player.
5. Clicking any event seeks the video player directly to that event's timestamp (`FR-32`). Coach can edit or delete any event.

### 4.7 Movement Trails, Approximate Heatmaps & Statistics (`FR-33`–`FR-36`)

1. Coach opens the **Analytics** tab for a match video.
2. Filter bar allows filtering by **player / track ID**, **time range / segment**, and **event type**.
3. **Movement Trails:** Overlays trajectory paths derived from stored tracking anchor coordinates (e.g., bottom-center of bounding box).
4. **Approximate Heatmaps:** Renders positional density visualization over the video frame or normalized 2D view. Displays a prominent banner/label: *"Approximate — uncalibrated camera view"* whenever court homography/calibration has not been applied (`FR-34`).
5. **Statistics:** Displays match and per-player summaries computed from coach-tagged events (shot attempts/makes/misses, rebounds, assists, turnovers, steals, blocks, fouls) and basic tracking coverage (frames/duration tracked), along with a clear indicator when player mappings are incomplete or unreviewed (`FR-28`, `FR-35`).

### 4.8 Report Export (`FR-37`–`FR-39`)

1. From the Analytics tab or `/matches/:matchId/reports`, coach selects export format (**CSV** or **PDF**).
2. **CSV Export:** Downloads structured tabular files for match/player statistics and tagged event logs with clear headers.
3. **PDF Export:** Generates a formatted match report containing match metadata, summary statistics, key tagged events, available visual snapshot/heatmap notes, and a visible disclaimer noting that AI outputs are assistive, heatmaps are approximate (unless calibrated), and statistics reflect coach-reviewed data (`FR-39`).

---

## 5. UI State Matrix (Loading, Empty, and Error States)

| View / Workflow | Loading State | Empty State | Error State |
|---|---|---|---|
| **Login / Register** | Disable submit button; show spinner/label (`Signing in...`). | N/A | Inline validation messages (invalid email, weak password, duplicate email) or generic invalid-credentials alert. |
| **Dashboard** | Skeleton cards for summary counts, recent matches, and job statuses. | Prompt with quick actions: *"Create your first team"* and *"Upload a match video"*. | API connectivity/health warning banner with **Retry** button; non-blocking section errors. |
| **Teams & Players** | Table/card skeleton while fetching rosters. | *"No teams yet — create a team to start adding players."* / *"No players in this team yet."* | Inline form validation (missing name, duplicate active jersey warning) and toast/banner on network/save failure. |
| **Matches** | Skeleton list while loading match records. | *"No matches recorded for this team yet."* with **Create Match** button. | Validation error on invalid date/missing team; recoverable banner on load/delete failure. |
| **Video Library & Upload** | Progress bar during upload; skeleton rows during list fetch; live badge for `queued`/`processing` jobs. | *"No videos uploaded yet. Upload an MP4 match recording to begin."* | Explicit rejection for non-MP4, oversized, or corrupted files; clear upload-aborted message without leaving orphan files. |
| **AI Processing** | Status pill (`Queued` / `Processing`) with elapsed time/stage indicator. | *"Analysis has not been run yet"* with **Start Analysis** button. | Failure card with reason, job ID, timestamp, and **Retry Analysis** button (no re-upload required). |
| **Player ID Review** | Player + track list skeletons while fetching tracks. | *"No player tracks detected in this video."* (or prompt to run analysis first). | Failed track-load alert with **Reload**; save-mapping error preserving unsaved coach selection. |
| **Event Tagging** | Timeline skeleton while loading events. | *"No events tagged yet. Pause or play the video and click Add Event."* | Inline error if required fields are missing or end timestamp precedes start timestamp. |
| **Analytics** | Loading spinner/placeholder over trail/heatmap canvas and stat cards. | Prompt when no reviewed players or tagged events match active filters, with **Reset Filters** button. | Clear message if tracking data is unavailable or heatmap rendering fails, without breaking stats table. |
| **Report Export** | Disabled button with `Generating PDF...` / `Preparing CSV...` indicator. | Inform coach if exporting a match with zero tagged events or unreviewed tracks before download. | Clear toast/alert on generation failure with **Try Again** option; never download a corrupt/empty file silently. |

---

## 6. Proposed Live Single-Camera Analysis Workflow (Milestone 2)

> **Entry Gate:** This workflow is a **proposed initial implementation** for Milestone 2 and begins **only after** Milestone 1's offline YOLO + ByteTrack pipeline has been validated on representative basketball footage. Processing throughput and FPS are **best-effort** and depend on local hardware, resolution, and lighting (`FR-44`).

```mermaid
flowchart TD
    Gate(["Prerequisite: Milestone 1 Offline Pipeline Validated"]) --> LiveSetup["Open Live Analysis Screen (FR-40)"]
    LiveSetup --> SelectCam["Select Single Camera Feed & Link Match / Session"]
    SelectCam --> Connect{"Camera Accessible?"}
    Connect -->|No| CamErr["Show Camera Error & Retry / Check Permissions"]
    CamErr --> SelectCam
    Connect -->|Yes| StartSess["Coach Clicks Start Session (FR-42)"]

    StartSess --> Capture["Capture Frames from Single Feed"]
    Capture --> Lag{"Processing Keeping Up?"}
    Lag -->|No| Skip["Gracefully Drop / Skip Stale Frames (FR-41)"]
    Skip --> Infer["Run YOLO + ByteTrack"]
    Lag -->|Yes| Infer

    Infer --> Display["Display Live Overlay, Active Track Count & Approx. FPS (FR-42)"]
    Display --> Stop{"Coach Stops Session or Feed Drops?"}
    Stop -->|No| Capture
    Stop -->|Feed Dropped| Disconnect["Show Disconnected Notice & Preserve Session Data"]
    Disconnect --> SaveMeta["Persist Session Metadata / Snapshots (FR-43)"]
    Stop -->|Coach Stops| SaveMeta

    SaveMeta --> PostReview["Optional Post-Session Review in Milestone 1 Workflow"]
```

### Live Workflow States (Proposed)

- **Loading / Connecting:** Shows camera initialization indicator (`Connecting to camera...`) while verifying feed access.
- **Empty State:** No active session; displays camera selector, match/session linker, hardware disclaimer (*"Live FPS is best-effort and not guaranteed"*), and **Start Session** button.
- **Error States:** Clear prompts for missing camera permission, busy/unplugged camera, or mid-session stream drop, always ensuring clean shutdown without unbounded memory growth (`FR-41`–`FR-42`).
