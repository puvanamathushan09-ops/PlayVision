# PlayVision — UI Sitemap & Low-Fidelity Wireframes

**Document Version:** 1.0  
**Status:** Draft for Review (`docs/planning` branch)  
**Aligned With:** [requirements.md](requirements.md), [mvp-scope.md](mvp-scope.md), [user-flow.md](user-flow.md), [architecture.md](architecture.md), [database-design.md](database-design.md)  
**Design Stage:** Low-fidelity structural wireframes (colors, typography, and visual styling are intentionally **not finalized**).

---

## 1. Layout & Responsive Strategy

- **Desktop-first workspace:** Core management pages work comfortably on standard laptop/desktop screens (`>= 1024px`). The **Video Analysis Workspace**, **Player Tracking Review**, and **Event Tagging** views prioritize wide desktop viewports (`>= 1280px`) for side-by-side video playback, track lists, and timelines.
- **Responsive behavior (`< 1024px`):** Persistent left sidebar collapses into a toggleable drawer/menu. Multi-column grids stack vertically, and the analysis workspace stacks the video player above tabbed side panels (`Tracks`, `Events`, `Analytics`).
- **Clear release boundary:** Milestone 1 (**Recorded Video Analysis**) ships in the initial navigation. Milestone 2 (**Live Single-Camera Analysis**) is visually separated and marked *proposed / gated behind M1 validation*.

---

## 2. Application Sitemap & Navigation Hierarchy

```mermaid
flowchart TD
    Root(["PlayVision App"]) --> Public["Public Routes"]
    Root --> Auth["Authenticated App Shell (Sidebar + Topbar)"]

    Public --> Login["/login — Login"]
    Public --> Register["/register — Register"]

    Auth --> Dashboard["/dashboard — Coach Dashboard"]
    Auth --> Teams["/teams — Teams List"]
    Teams --> TeamDetail["/teams/:teamId — Team & Players"]
    Auth --> Matches["/matches — Matches List"]
    Matches --> MatchDetail["/matches/:matchId — Match Details"]
    MatchDetail --> MatchReports["/matches/:matchId/reports — Match Reports"]
    Auth --> Videos["/videos — Video Library & Upload"]
    Videos --> VideoJob["/videos/:videoId/processing — AI Processing & Progress"]
    Videos --> Workspace["/videos/:videoId/analysis — Video Analysis Workspace"]
    Workspace --> TabReview["Tab: Player Tracking Review"]
    Workspace --> TabEvents["Tab: Event Tagging"]
    Workspace --> TabAnalytics["Tab: Performance Analytics"]
    Auth --> Reports["/reports — Reports Overview"]
    Auth --> Settings["/settings — Account Settings"]

    Auth -.->|"Milestone 2 (Gated)"| Live["/live — Live Single-Camera Analysis"]
```

### Persistent Authenticated Shell

```text
+-----------------------------------------------------------------------+
| [Menu] PlayVision            [Breadcrumb / Page Title]   [API] [User] |
+-----------------+-----------------------------------------------------+
| Dashboard       |                                                     |
| Teams           |                                                     |
| Matches         |              Main Content Area                      |
| Video Library   |                                                     |
| Reports         |                                                     |
| --------------- |                                                     |
| Live (M2)*      |                                                     |
| --------------- |                                                     |
| Settings        |                                                     |
| Log Out         |                                                     |
+-----------------+-----------------------------------------------------+
* Milestone 2 proposed item (hidden or labeled "Coming after M1 validation").
```

---

## 3. Page Inventory

| # | Page | Route | Milestone | Primary API Dependencies |
|---|---|---|---|---|
| 1 | Login & Registration | `/login`, `/register` | M1 | `POST /api/auth/login`, `POST /api/auth/register` |
| 2 | Coach Dashboard | `/dashboard` | M1 | `GET /api/health`, `GET /api/dashboard/summary` |
| 3 | Team & Player Management | `/teams`, `/teams/:teamId` | M1 | `/api/teams`, `/api/teams/{id}/players`, `/api/players/{id}` |
| 4 | Match List & Match Details | `/matches`, `/matches/:matchId` | M1 | `/api/matches`, `/api/matches/{id}`, `GET /api/videos` |
| 5 | Video Library & Upload | `/videos` | M1 | `GET /api/videos`, `POST /api/videos/upload`, `DELETE /api/videos/{id}` |
| 6 | AI Processing & Progress | `/videos/:videoId/processing` | M1 | `POST /api/videos/{id}/analyze`, `GET /api/jobs/{job_id}`, `POST /api/jobs/{job_id}/retry` |
| 7 | Video Analysis Workspace | `/videos/:videoId/analysis` | M1 | `GET /api/videos/{id}/stream`, `GET /api/jobs/{job_id}` |
| 8 | Player Tracking Review & Event Tagging | Workspace tabs (`review`, `events`) | M1 | `GET /api/videos/{id}/tracks`, `PUT /api/tracks/{id}/mappings`, `/api/videos/{id}/events`, `/api/events/{id}` |
| 9 | Performance Analytics | Workspace tab (`analytics`) | M1 | `GET /api/videos/{id}/analytics/trails`, `/heatmap`, `/stats` |
| 10 | Reports & Settings | `/reports`, `/matches/:matchId/reports`, `/settings` | M1 | `GET /api/matches/{id}/reports/csv`, `/pdf`, `GET /api/auth/me`, `POST /api/auth/logout` |
| 11 | Live Single-Camera Analysis *(proposed)* | `/live` | M2 | `/api/live/sessions` *(start, status, stop)* |

---

## 4. Low-Fidelity Page Wireframes (Milestone 1)

### 4.1 Login & Registration (`/login`, `/register`)

- **Purpose:** Authenticate existing coaches or register new coach accounts (`FR-01`–`FR-04`).
- **Primary actions:** Log in, register account, switch between Login and Register forms.
- **Required data:** Email, password (and display name on register).
- **API dependencies:** `POST /api/auth/login`, `POST /api/auth/register`.
- **States:**
  - *Loading:* Disabled submit button (`Signing in...` / `Creating account...`).
  - *Empty:* Standard empty form with clear password requirement helper text.
  - *Error:* Inline field validation (duplicate email, weak password) or generic invalid-credentials alert.

```text
+-------------------------------------------------------+
|                   PlayVision                          |
|      AI-Assisted Basketball Video Analysis            |
|                                                       |
|   +-----------------------------------------------+   |
|   | [ Login ]  [ Register ]                       |   |
|   |                                               |   |
|   | Display Name (Register only)                  |   |
|   | [                                           ] |   |
|   | Email                                         |   |
|   | [                                           ] |   |
|   | Password                                      |   |
|   | [                                           ] |   |
|   | (Helper: password requirements shown here)    |   |
|   |                                               |   |
|   | [               Submit Button               ] |   |
|   | (Error alert area)                            |   |
|   +-----------------------------------------------+   |
+-------------------------------------------------------+
```

---

### 4.2 Coach Dashboard (`/dashboard`)

- **Purpose:** Provide an overview of coach-owned teams, matches, uploaded videos, processing jobs, and backend health (`FR-07`–`FR-08`).
- **Primary actions:** Jump to create team/match, upload MP4, open processing/analysis views, check API status.
- **Required data:** Team/player/match/video counts, recent matches, active/recent job statuses, health payload.
- **API dependencies:** `GET /api/dashboard/summary`, `GET /api/health`.
- **States:**
  - *Loading:* Skeleton KPI cards and placeholder rows.
  - *Empty:* Guided onboarding panel (*"Create your first team"* → *"Upload an MP4 match video"*).
  - *Error:* Non-blocking connectivity/API banner with **Retry** button.

```text
+-------------------------------------------------------+
| Dashboard                       [+ Upload Video]      |
|-------------------------------------------------------|
| [Teams: 0]  [Players: 0]  [Matches: 0]  [API: OK]     |
|-------------------------------------------------------|
| Recent Matches                 | Active / Recent Jobs |
| +----------------------------+ | +------------------+ |
| | Team vs Opponent | Date    | | | Video | Status   | |
| | [Open Match]               | | | Q1    | 64% Proc | |
| +----------------------------+ | | Q2    | Failed   | |
|                                | | [Retry] [Open]   | |
|                                | +------------------+ |
|-------------------------------------------------------|
| Quick Actions: [Create Team] [Create Match] [Videos]  |
+-------------------------------------------------------+
```

---

### 4.3 Team & Player Management (`/teams`, `/teams/:teamId`)

- **Purpose:** Manage basketball teams and team rosters (`FR-09`–`FR-11`).
- **Primary actions:** Create/edit/delete teams; add/edit/deactivate/delete players; filter active/inactive players.
- **Required data:** Team details (`name`, `season`, `notes`), roster players (`full_name`, `jersey_number`, `position`, `is_active`).
- **API dependencies:** `GET/POST /api/teams`, `PATCH/DELETE /api/teams/{id}`, `GET/POST /api/teams/{id}/players`, `PATCH/DELETE /api/players/{id}`.
- **States:**
  - *Loading:* Card/table skeletons.
  - *Empty:* *"No teams yet"* / *"No players in this team yet"* with primary add button.
  - *Error:* Inline duplicate active jersey number warning (`FR-11`) and save/delete failure alerts.

```text
Teams List (/teams)
+-------------------------------------------------------+
| Teams                                 [+ New Team]    |
|-------------------------------------------------------|
| +-------------------+  +-------------------+          |
| | Varsity Boys      |  | U18 Squad         |          |
| | Season: 2026-27   |  | Season: 2026-27   |          |
| | Players: 12       |  | Players: 10       |          |
| | [Manage Roster]   |  | [Manage Roster]   |          |
| +-------------------+  +-------------------+          |
+-------------------------------------------------------+

Team Detail & Players (/teams/:teamId)
+-------------------------------------------------------+
| < Teams / Varsity Boys      [Edit Team] [+ Add Player]|
| Season: 2026-27 | Notes: ...                          |
|-------------------------------------------------------|
| Filter: [Active v]   Search: [               ]        |
| #  | Name            | Pos | Status | Actions         |
|----+-----------------+-----+--------+-----------------|
| 04 | A. Perera       | PG  | Active | [Edit] [Delete] |
| 12 | K. Silva        | SF  | Active | [Edit] [Delete] |
| (Modal/Drawer for Add/Edit Player + Jersey warning)   |
+-------------------------------------------------------+
```

---

### 4.4 Match List & Match Details (`/matches`, `/matches/:matchId`)

- **Purpose:** Organize basketball matches, participating players, linked videos, and match-level report links (`FR-12`–`FR-13`).
- **Primary actions:** Create/edit/delete matches, assign participants, upload/link MP4 videos, open analysis or reports.
- **Required data:** Match metadata (`team`, `opponent_name`, `match_date`, `venue`, `competition`, scores, notes), participant roster, linked videos.
- **API dependencies:** `/api/matches`, `/api/matches/{id}`, `GET /api/videos?match_id={id}`.
- **States:**
  - *Loading:* Match list/detail skeletons.
  - *Empty:* *"No matches recorded yet"* / *"No videos linked to this match"*.
  - *Error:* Form validation errors (missing team/date) and load/delete failure banners.

```text
Matches List (/matches)
+-------------------------------------------------------+
| Matches       [Filter Team v]         [+ New Match]   |
|-------------------------------------------------------|
| Date       | Team         | Opponent | Videos | Act   |
|------------+--------------+----------+--------+-------|
| 2026-12-20 | Varsity Boys | Central  | 2 MP4  | [View]|
+-------------------------------------------------------+

Match Details (/matches/:matchId)
+-------------------------------------------------------+
| < Matches / Varsity vs Central   [Edit] [Reports ->]  |
| Date: 2026-12-20 | Venue: Main Gym | Score: 68 - 61   |
|-------------------------------------------------------|
| Linked Videos                       [+ Upload MP4]    |
| [Q1–Q2 Tape | 24:10 | Completed | Open Analysis]      |
| [Q3–Q4 Tape | 23:45 | Queued    | View Progress]      |
|-------------------------------------------------------|
| Match Participants                  [Edit Roster]     |
| [#04 A. Perera (Starter)] [#12 K. Silva] ...          |
+-------------------------------------------------------+
```

---

### 4.5 Video Library & Upload (`/videos`)

- **Purpose:** Central repository to upload, validate, search, preview, analyze, and delete MP4 match recordings (`FR-14`–`FR-17`).
- **Primary actions:** Upload MP4 linked to a match, filter/search, trigger AI analysis, open workspace, delete video.
- **Required data:** Video title, linked match, duration, resolution, file size, upload date, latest job status.
- **API dependencies:** `GET /api/videos`, `POST /api/videos/upload`, `DELETE /api/videos/{id}`, `POST /api/videos/{id}/analyze`.
- **States:**
  - *Loading:* Upload progress bar (%); skeleton rows while fetching library.
  - *Empty:* *"No videos uploaded yet. Upload an MP4 match recording to begin."*
  - *Error:* Clear rejection notice for non-MP4, oversized, or corrupt files (`FR-17`).

```text
+-------------------------------------------------------+
| Video Library                       [+ Upload MP4]    |
| Search: [           ]  Match: [All v]  Status: [All v]|
|-------------------------------------------------------|
| Upload Panel (expandable / modal)                     |
| +---------------------------------------------------+ |
| | Select Match: [Varsity vs Central v]              | |
| | Title:        [Q1-Q2 Game Tape                  ] | |
| | [ Drop MP4 file here or Browse (.mp4 only)      ] | |
| | Progress: [=========>           ] 48%             | |
| +---------------------------------------------------+ |
|-------------------------------------------------------|
| Video Table                                           |
| Title | Match | Dur | Res | Size | Status | Actions   |
| Q1-Q2 | vs C. | 24m |1080p| 420M | Ready  | [Analyze] |
| Q3-Q4 | vs C. | 23m |1080p| 405M | Done   | [Open]    |
+-------------------------------------------------------+
```

---

### 4.6 AI Processing & Progress (`/videos/:videoId/processing`)

- **Purpose:** Display persistent background job lifecycle, configuration, progress, diagnostics, and recovery/retry actions (`FR-18`–`FR-24`).
- **Primary actions:** Start analysis, monitor progress, retry failed job without re-uploading, proceed to analysis workspace on completion.
- **Required data:** Job ID, `status`, `progress_pct`, `current_stage`, `model_name`, `frame_stride`, `confidence_threshold`, `attempt_count`, timestamps, `error_summary`.
- **API dependencies:** `POST /api/videos/{id}/analyze`, `GET /api/jobs/{job_id}`, `POST /api/jobs/{job_id}/retry`.
- **States:**
  - *Loading:* Live polling progress bar + stage label (`probing_video`, `extracting_frames`, `running_detection_tracking`, `saving_results`).
  - *Empty:* *"Analysis has not been run for this video yet"* with **Start Analysis** button.
  - *Error (Failed Job):* Failure card displaying concise reason, timestamp, job ID, **Retry Analysis** button, and **Delete Video** link.

```text
+-------------------------------------------------------+
| < Videos / Q1-Q2 Game Tape / Processing               |
|-------------------------------------------------------|
| Status: [ PROCESSING ]   Attempt: 1   Job ID: #14     |
| Stage:  running_detection_tracking                    |
| [================>              ] 54%                 |
|-------------------------------------------------------|
| Run Config (logged for reproducibility)               |
| Model: yolo-config | Frame Stride: 2 | Conf: 0.25     |
| Started: 2026-12-30 10:02 UTC                         |
|-------------------------------------------------------|
| (If Failed)                                           |
| +---------------------------------------------------+ |
| | ERROR: Failed to decode video frame at 04:12      | |
| | [ Retry Analysis (uses existing MP4) ]            | |
| +---------------------------------------------------+ |
| (If Completed)                                        |
| [ Open Video Analysis Workspace -> ]                  |
+-------------------------------------------------------+
```

---

### 4.7 Video Analysis Workspace (`/videos/:videoId/analysis`)

- **Purpose:** Primary **desktop-first** workspace combining synchronized MP4 playback, optional bounding-box/track overlays, and tabbed analysis tools (`FR-25`–`FR-36`).
- **Primary actions:** Play/pause/seek video, toggle track overlays, switch between **Player Review**, **Event Tagging**, and **Analytics** tabs, jump to Reports.
- **Required data:** Authorized video stream URL, duration, overlay/track metadata, tab-specific data.
- **API dependencies:** `GET /api/videos/{id}/stream`, `GET /api/jobs/{job_id}` (plus active tab endpoints).
- **States:**
  - *Loading:* Video player placeholder and tab skeleton.
  - *Empty:* Banner prompting coach to run AI processing first if no completed job exists (manual event tagging remains usable independently).
  - *Error:* Stream playback error with reload button; isolated per-tab error notices.

```text
Desktop (>= 1280px)
+-----------------------------------------------------------------------+
| < Matches / Varsity vs Central / Q1-Q2 Tape        [Export Report ->] |
|-----------------------------------------------------------------------|
| [Player Video Pane ~65%]              | [Tabs: Review | Events | Stat]|
| +-----------------------------------+ | +---------------------------+ |
| |                                   | | |                           | |
| |   MP4 Video + Optional Track      | | |   Active Side Panel       | |
| |   Bounding Box / Trail Overlays   | | |   (See 4.8 and 4.9)       | |
| |                                   | | |                           | |
| +-----------------------------------+ | |                           | |
| [Play/Pause] 04:12 / 24:10 [Overlay]  | +---------------------------+ |
|-----------------------------------------------------------------------|
| [Timeline Bar: Scrubber + Tagged Event Markers]                       |
+-----------------------------------------------------------------------+
* Responsive (< 1024px): Video pane stacks cleanly above the tabbed panel.
```

---

### 4.8 Player Tracking Review & Event Tagging (Workspace Tabs)

#### Tab A: Player Tracking Review (`FR-25`–`FR-28`)
- **Purpose:** Let coaches inspect anonymous ByteTrack track IDs and map them (whole track or time-bounded segment) to roster players, `Opponent`, `Referee`, or `Unassigned`.
- **Primary actions:** Jump to track preview frame, assign/edit mapping, split segment for ID switches, confirm `Reviewed`.
- **Required data:** Track summaries (`track_id`, `first_seen_sec`, `last_seen_sec`, `frame_count`, `preview_frame_key`), mappings, roster list.
- **API dependencies:** `GET /api/videos/{id}/tracks`, `PUT /api/tracks/{track_id}/mappings`.
- **States:**
  - *Loading:* Track row skeletons.
  - *Empty:* *"No player tracks detected"* (or prompt to run analysis).
  - *Error:* Alert on save failure while keeping unsaved coach selections intact.

```text
[ Review Tab Side Panel ]
Filter: [All v]  Reviewed: 4 / 11
+---------------------------------+
| Track #3  (00:12 - 18:40)       |
| Frames: 520   [Jump to Frame]   |
| Map To: [#04 A. Perera (PG) v]  |
| Segment: [Whole track v]        |
| Status: [ Reviewed ]  [Save]    |
+---------------------------------+
| Track #7  (01:05 - 09:12)       |
| Map To: [Unassigned v]          |
| Status: [ Unreviewed ] [Save]   |
+---------------------------------+
```

#### Tab B: Manual Event Tagging (`FR-29`–`FR-32`)
- **Purpose:** Create, view, filter, edit, delete, and seek to timestamped basketball events.
- **Primary actions:** Add event at current playback time, filter event list, click event to seek video, edit/delete.
- **Required data:** `event_type`, `start_time_sec`, optional `end_time_sec`, optional `player_id`, `notes`.
- **API dependencies:** `GET/POST /api/videos/{id}/events`, `PATCH/DELETE /api/events/{event_id}`.
- **States:**
  - *Loading:* Timeline list skeleton.
  - *Empty:* *"No events tagged yet. Click Add Event at any video timestamp."*
  - *Error:* Inline validation if `end_time_sec < start_time_sec` or required type is missing.

```text
[ Events Tab Side Panel ]
[+ Add Event @ 04:12]  [Filter v]
Form (when open):
  Type:   [shot_attempt v]
  Player: [#04 A. Perera v]
  Time:   [04:12] to [     ]
  Note:   [Pull-up 3pt    ]
  [Save Event] [Cancel]
---------------------------------
04:12 | shot_attempt | #04 | [>] [Edit]
04:14 | rebound      | #12 | [>] [Edit]
```

---

### 4.9 Performance Analytics (Workspace Tab / View)

- **Purpose:** Display movement trails, **approximate heatmaps**, and match/player statistics derived from reviewed tracks and manual event tags (`FR-33`–`FR-36`).
- **Primary actions:** Filter by player/track, time range, and event type; toggle trails vs. approximate heatmap; navigate to export report.
- **Required data:** Normalized track points, heatmap grid data, aggregated event counts, tracking coverage, `is_approximate` flag, review-status indicator.
- **API dependencies:** `GET /api/videos/{id}/analytics/trails`, `/heatmap`, `/stats`.
- **States:**
  - *Loading:* Canvas spinner and stat-card skeletons.
  - *Empty:* *"No data matches current filters"* with **Reset Filters** button.
  - *Error:* Fallback message if heatmap/trail data fails to load without hiding event-based statistics.

```text
+-------------------------------------------------------+
| Analytics   Player: [All v]  Time: [Full v] [Export]  |
| [Notice: Heatmaps are APPROXIMATE (uncalibrated view)]|
| [Notice: Stats show Reviewed vs Unreviewed coverage]  |
|-------------------------------------------------------|
| [Movement Trails / Approx. Heatmap Canvas]            |
| +---------------------------------------------------+ |
| |   View Toggle: (o) Trails  ( ) Approx. Heatmap    | |
| |         (2D frame / court-view canvas)            | |
| +---------------------------------------------------+ |
|-------------------------------------------------------|
| Aggregated Statistics (from coach-tagged events)      |
| Player | Shots | Made | Reb | Ast | TO | Stl | Blk    |
| #04    |   6   |  3   |  2  |  4  |  1 |  2  |  0     |
+-------------------------------------------------------+
```

---

### 4.10 Reports & Settings (`/reports`, `/matches/:matchId/reports`, `/settings`)

#### Reports (`FR-37`–`FR-39`)
- **Purpose:** Preview and download CSV and PDF match reports with required assistive/approximate disclaimers.
- **Primary actions:** Select match/video scope, generate/download CSV or PDF, view previously generated reports.
- **Required data:** Match metadata, summary statistics, tagged event log, report history (`format`, `created_at`).
- **API dependencies:** `GET /api/matches/{id}/reports/csv`, `GET /api/matches/{id}/reports/pdf`.
- **States:**
  - *Loading:* Button shows `Preparing CSV...` / `Generating PDF...`.
  - *Empty:* Warning if exporting a match with zero tagged events or unreviewed tracks.
  - *Error:* Clear generation error with **Try Again**; never silently download empty files.

```text
+-------------------------------------------------------+
| Match Reports — Varsity vs Central                    |
|-------------------------------------------------------|
| Scope: [Whole Match v]                                |
| [ Export CSV (Stats + Events) ]   [ Export PDF ]      |
| Disclaimer: Reports include note that AI tracks are   |
| assistive and uncalibrated heatmaps are approximate.  |
|-------------------------------------------------------|
| Previous Exports                                      |
| Date       | Format | Scope       | Action            |
| 2026-12-30 | PDF    | Whole Match | [Download] [Del]  |
+-------------------------------------------------------+
```

#### Settings (`/settings`)
- **Purpose:** View coach profile details, review privacy notice, and log out safely (`FR-04`, `PRIV-01`–`PRIV-02`).
- **Primary actions:** Log out (and future profile/password update or account deletion).
- **API dependencies:** `GET /api/auth/me`, `POST /api/auth/logout`.
- **States:** Loading profile skeleton; error banner if session fetch fails (redirects to `/login` on `401`).

```text
+-------------------------------------------------------+
| Account Settings                                      |
|-------------------------------------------------------|
| Display Name: Coach Name                              |
| Email:        coach@example.com                       |
| Privacy Note: Uploaded videos remain private and are  |
|               processed locally by default.           |
| [ Log Out ]                                           |
+-------------------------------------------------------+
```

---

## 5. Proposed Live Single-Camera Analysis (Milestone 2 — Separate Release)

> **Entry Gate:** Separated from Milestone 1. Accessible only after Milestone 1's offline AI pipeline is validated on representative basketball footage. Performance is **best-effort** and not guaranteed real-time (`FR-40`–`FR-44`).

- **Purpose:** Connect a single camera feed to run best-effort live YOLO detection and ByteTrack tracking with clean start/stop controls and optional session metadata saving.
- **API dependencies:** Proposed `/api/live/sessions` (`start`, `status`, `stop`).
- **States:**
  - *Loading:* `Connecting to camera...`
  - *Empty:* Camera selector, match linker, hardware disclaimer, and **Start Session** button.
  - *Error:* Clear prompts for denied camera permissions, busy/unplugged camera, or mid-session stream drop.

```text
+-----------------------------------------------------------------------+
| Live Analysis (Milestone 2 — Proposed)       [Status: Disconnected]   |
| Notice: Best-effort throughput — FPS depends on local hardware.       |
|-----------------------------------------------------------------------|
| Camera: [Default Webcam v]  Session Match: [Practice v]  [Start]      |
|-----------------------------------------------------------------------|
| +-----------------------------------+ | Session Metrics               |
| |                                   | | Active Tracks:  --            |
| |   Single Camera Feed + Overlays   | | Approx. FPS:    --            |
| |   (dropped frames handled safely) | | Dropped Frames: --            |
| |                                   | | [ Stop & Save Metadata ]      |
| +-----------------------------------+ |                               |
+-----------------------------------------------------------------------+
```
