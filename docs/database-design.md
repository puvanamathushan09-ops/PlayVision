# PlayVision — Normalized SQLite Database Design

**Document Version:** 1.0  
**Status:** Draft for Review (`docs/planning` branch)  
**Aligned With:** [requirements.md](requirements.md), [mvp-scope.md](mvp-scope.md), [user-flow.md](user-flow.md), [architecture.md](architecture.md)  
**Database Engine:** SQLite (MVP persistence layer, `server/app/db/`)

> **Documentation only:** No database file, schema migration, or ORM model has been created yet.

---

## 1. Design Goals & SQLite Conventions

- **Normalized relational integrity:** Separate core entities (`coaches`, `teams`, `players`, `matches`, `videos`) from analysis workflows (`analysis_jobs`, `player_tracks`, `player_track_mappings`, `events`) and export metadata (`analytics_snapshots`, `reports`).
- **Foreign keys enabled:** Connections must enable `PRAGMA foreign_keys = ON;` so all foreign key and cascade constraints are enforced by SQLite.
- **Concurrency mode:** Enable `PRAGMA journal_mode = WAL;` and a sensible `busy_timeout` so background job progress updates and API reads coexist smoothly on SQLite.
- **Key types:** Use `INTEGER PRIMARY KEY AUTOINCREMENT` for internal relational keys (compact indexes and joins in SQLite) or UUID strings strictly for externally exposed storage keys (`storage_key`) so private filenames never reveal sequential IDs (`SEC-04`).
- **Timestamps:** Store UTC ISO-8601 strings (`TEXT`, e.g., `2026-12-30T10:15:00Z`).
- **Parameterized queries:** All reads and writes must use parameterized SQL / ORM bindings (`SEC-07`).

---

## 2. MVP vs. Optional Future Tables

| Category | Table | Purpose |
|---|---|---|
| **Essential MVP (M1)** | `coaches` | Coach accounts and hashed credentials (`FR-01`–`FR-03`). |
| **Essential MVP (M1)** | `coach_sessions` | Active/revoked login sessions or refresh tokens (`FR-03`–`FR-04`). |
| **Essential MVP (M1)** | `teams` | Basketball teams owned by a coach (`FR-09`). |
| **Essential MVP (M1)** | `players` | Team roster entries (`FR-10`–`FR-11`). |
| **Essential MVP (M1)** | `matches` | Basketball matches linked to a team (`FR-12`). |
| **Essential MVP (M1)** | `match_participants` | Which roster players participated in a match (`FR-12`, `FR-35`). |
| **Essential MVP (M1)** | `videos` | Uploaded MP4 metadata and private storage reference (`FR-13`–`FR-17`). |
| **Essential MVP (M1)** | `analysis_jobs` | Offline YOLO + ByteTrack job state, progress, config, retries (`FR-18`–`FR-24`). |
| **Essential MVP (M1)** | `player_tracks` | Summary metadata per detected ByteTrack `track_id` (`FR-25`). |
| **Essential MVP (M1)** | `player_track_mappings` | Coach-reviewed track-to-player mappings (supports segments) (`FR-26`–`FR-28`). |
| **Essential MVP (M1)** | `events` | Manual timestamped basketball event tags (`FR-29`–`FR-32`). |
| **Essential MVP (M1)** | `analytics_snapshots` | Cached metadata/artifact pointers for trails, approximate heatmaps, and stats (`FR-33`–`FR-36`). |
| **Essential MVP (M1)** | `reports` | Generated CSV/PDF report metadata and storage reference (`FR-37`–`FR-39`). |
| **Optional Future (M2)** | `live_sessions` | Proposed single-camera live session metadata (`FR-40`–`FR-44`). |
| **Optional Future (M2)** | `live_session_snapshots` | Proposed saved snapshots/summaries from live sessions (`FR-43`). |
| **Optional Future (M2+)** | `court_calibrations` | Optional future homography calibration to upgrade approximate heatmaps. |

---

## 3. Mermaid ER Diagram (Essential MVP Schema)

```mermaid
erDiagram
    COACHES ||--o{ COACH_SESSIONS : has
    COACHES ||--o{ TEAMS : owns
    COACHES ||--o{ MATCHES : owns
    COACHES ||--o{ VIDEOS : owns
    COACHES ||--o{ REPORTS : generates

    TEAMS ||--o{ PLAYERS : contains
    TEAMS ||--o{ MATCHES : plays

    MATCHES ||--o{ MATCH_PARTICIPANTS : lists
    PLAYERS ||--o{ MATCH_PARTICIPANTS : appears_in

    MATCHES ||--o{ VIDEOS : has_recordings
    VIDEOS ||--o{ ANALYSIS_JOBS : processed_by
    ANALYSIS_JOBS ||--o{ PLAYER_TRACKS : detects

    PLAYER_TRACKS ||--o{ PLAYER_TRACK_MAPPINGS : mapped_by
    PLAYERS |o--o{ PLAYER_TRACK_MAPPINGS : assigned_to

    VIDEOS ||--o{ EVENTS : contains
    MATCHES ||--o{ EVENTS : logs
    PLAYERS |o--o{ EVENTS : involves

    VIDEOS ||--o{ ANALYTICS_SNAPSHOTS : summarizes
    MATCHES ||--o{ REPORTS : exported_as
    VIDEOS |o--o{ REPORTS : scoped_to

    COACHES {
        int id PK
        text email UK
        text display_name
        text password_hash
        text created_at
        text updated_at
    }
    COACH_SESSIONS {
        int id PK
        int coach_id FK
        text token_hash UK
        text expires_at
        text revoked_at
        text created_at
    }
    TEAMS {
        int id PK
        int coach_id FK
        text name
        text season
        text notes
        text created_at
        text updated_at
    }
    PLAYERS {
        int id PK
        int team_id FK
        text full_name
        int jersey_number
        text position
        int is_active
        text created_at
        text updated_at
    }
    MATCHES {
        int id PK
        int coach_id FK
        int team_id FK
        text opponent_name
        text match_date
        text venue
        text competition
        text notes
        text created_at
        text updated_at
    }
    MATCH_PARTICIPANTS {
        int id PK
        int match_id FK
        int player_id FK
        int is_starter
        text notes
    }
    VIDEOS {
        int id PK
        int coach_id FK
        int match_id FK
        text title
        text original_filename
        text storage_key UK
        int file_size_bytes
        real duration_sec
        int width_px
        int height_px
        real fps
        text upload_status
        text created_at
        text updated_at
    }
    ANALYSIS_JOBS {
        int id PK
        int video_id FK
        text status
        int progress_pct
        text current_stage
        text model_name
        real frame_stride
        real confidence_threshold
        int attempt_count
        text results_artifact_key
        text error_summary
        text error_detail
        text started_at
        text completed_at
        text created_at
        text updated_at
    }
    PLAYER_TRACKS {
        int id PK
        int job_id FK
        int track_id
        real first_seen_sec
        real last_seen_sec
        int frame_count
        real avg_confidence
        text preview_frame_key
        text created_at
    }
    PLAYER_TRACK_MAPPINGS {
        int id PK
        int player_track_id FK
        int player_id FK
        text entity_label
        real start_time_sec
        real end_time_sec
        text review_status
        text notes
        text updated_at
    }
    EVENTS {
        int id PK
        int match_id FK
        int video_id FK
        int player_id FK
        text event_type
        real start_time_sec
        real end_time_sec
        text notes
        text created_at
        text updated_at
    }
    ANALYTICS_SNAPSHOTS {
        int id PK
        int video_id FK
        int job_id FK
        text snapshot_type
        int is_approximate
        text artifact_key
        text summary_json
        text created_at
    }
    REPORTS {
        int id PK
        int coach_id FK
        int match_id FK
        int video_id FK
        text format
        text storage_key UK
        int includes_disclaimer
        text created_at
    }
```

---

## 4. Essential MVP Table Definitions (Milestone 1)

### 4.1 `coaches`
Stores registered basketball coach accounts (`FR-01`–`FR-03`, `SEC-01`).

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Internal coach ID. |
| `email` | `TEXT` | `NOT NULL UNIQUE` | Stored normalized (lowercased/trimmed). |
| `display_name` | `TEXT` | `NOT NULL` | Coach display name. |
| `password_hash` | `TEXT` | `NOT NULL` | Salted `Argon2` or `bcrypt` hash (never plaintext). |
| `created_at` | `TEXT` | `NOT NULL` | UTC ISO-8601. |
| `updated_at` | `TEXT` | `NOT NULL` | UTC ISO-8601. |

- **Indexes:** Unique index on `email`.

### 4.2 `coach_sessions`
Tracks **`HttpOnly` cookie-based revocable server-side sessions** so logout and session expiry are enforced server-side (`FR-03`–`FR-04`, `SEC-02`).

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Session ID. |
| `coach_id` | `INTEGER` | `NOT NULL REFERENCES coaches(id) ON DELETE CASCADE` | Owner. |
| `token_hash` | `TEXT` | `NOT NULL UNIQUE` | SHA-256 hash of opaque session ID stored in `HttpOnly` cookie (never raw token). |
| `expires_at` | `TEXT` | `NOT NULL` | UTC ISO-8601 expiry. |
| `revoked_at` | `TEXT` | `NULL` | Set on logout or revocation. |
| `created_at` | `TEXT` | `NOT NULL` | UTC ISO-8601. |

- **Indexes:** `idx_coach_sessions_coach_id(coach_id)`, unique index on `token_hash`, `idx_coach_sessions_expires_at(expires_at)`.

### 4.3 `teams`
Basketball teams owned by a coach (`FR-09`).

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Team ID. |
| `coach_id` | `INTEGER` | `NOT NULL REFERENCES coaches(id) ON DELETE CASCADE` | Data isolation owner. |
| `name` | `TEXT` | `NOT NULL` | Team name. |
| `season` | `TEXT` | `NULL` | e.g., `2026-2027`. |
| `notes` | `TEXT` | `NULL` | Optional notes. |
| `created_at` | `TEXT` | `NOT NULL` | UTC ISO-8601. |
| `updated_at` | `TEXT` | `NOT NULL` | UTC ISO-8601. |

- **Indexes:** `idx_teams_coach_id(coach_id)`.

### 4.4 `players`
Team roster players (`FR-10`–`FR-11`).

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Player ID. |
| `team_id` | `INTEGER` | `NOT NULL REFERENCES teams(id) ON DELETE CASCADE` | Parent team. |
| `full_name` | `TEXT` | `NOT NULL` | Player name. |
| `jersey_number` | `INTEGER` | `NOT NULL CHECK (jersey_number >= 0 AND jersey_number <= 99)` | Jersey number. |
| `position` | `TEXT` | `NULL CHECK (position IN ('PG','SG','SF','PF','C'))` | Optional basketball position. |
| `is_active` | `INTEGER` | `NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))` | Boolean flag. |
| `created_at` | `TEXT` | `NOT NULL` | UTC ISO-8601. |
| `updated_at` | `TEXT` | `NOT NULL` | UTC ISO-8601. |

- **Indexes:** `idx_players_team_id(team_id)`, **partial unique index** `uq_players_active_jersey ON players(team_id, jersey_number) WHERE is_active = 1` (enforces `FR-11` cleanly while allowing inactive/former players to reuse numbers).

### 4.5 `matches`
Basketball matches associated with a team (`FR-12`).

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Match ID. |
| `coach_id` | `INTEGER` | `NOT NULL REFERENCES coaches(id) ON DELETE CASCADE` | Direct owner for fast auth checks. |
| `team_id` | `INTEGER` | `NOT NULL REFERENCES teams(id) ON DELETE CASCADE` | Coach's team. |
| `opponent_name` | `TEXT` | `NOT NULL` | Opponent team name. |
| `match_date` | `TEXT` | `NOT NULL` | ISO-8601 date (`YYYY-MM-DD`). |
| `venue` | `TEXT` | `NULL` | Location/gym. |
| `competition` | `TEXT` | `NULL` | League/tournament/friendly. |
| `team_score` | `INTEGER` | `NULL CHECK (team_score >= 0)` | Optional final score. |
| `opponent_score` | `INTEGER` | `NULL CHECK (opponent_score >= 0)` | Optional final score. |
| `notes` | `TEXT` | `NULL` | Optional match notes. |
| `created_at` | `TEXT` | `NOT NULL` | UTC ISO-8601. |
| `updated_at` | `TEXT` | `NOT NULL` | UTC ISO-8601. |

- **Indexes:** `idx_matches_coach_date(coach_id, match_date DESC)`, `idx_matches_team_id(team_id)`.

### 4.6 `match_participants`
Records which roster players appeared in a specific match (`FR-12`, `FR-35`).

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Row ID. |
| `match_id` | `INTEGER` | `NOT NULL REFERENCES matches(id) ON DELETE CASCADE` | Match reference. |
| `player_id` | `INTEGER` | `NOT NULL REFERENCES players(id) ON DELETE CASCADE` | Player reference. |
| `is_starter` | `INTEGER` | `NOT NULL DEFAULT 0 CHECK (is_starter IN (0, 1))` | Optional starter flag. |
| `notes` | `TEXT` | `NULL` | Optional game-specific note. |

- **Constraints & Indexes:** `UNIQUE(match_id, player_id)`, `idx_match_participants_player_id(player_id)`.

### 4.7 `videos`
Uploaded MP4 match video metadata and private file storage reference (`FR-13`–`FR-17`, `SEC-04`, `PRIV-02`).

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Video ID. |
| `coach_id` | `INTEGER` | `NOT NULL REFERENCES coaches(id) ON DELETE CASCADE` | Direct owner. |
| `match_id` | `INTEGER` | `NOT NULL REFERENCES matches(id) ON DELETE CASCADE` | Linked match. |
| `title` | `TEXT` | `NOT NULL` | User-editable display title. |
| `original_filename` | `TEXT` | `NOT NULL` | Sanitized metadata only; never used as disk path. |
| `storage_key` | `TEXT` | `NOT NULL UNIQUE` | Safe server-generated UUID path (e.g., `videos/<uuid>.mp4`). |
| `file_size_bytes` | `INTEGER` | `NOT NULL CHECK (file_size_bytes > 0)` | Validated size (initial configurable max: **500 MB**). |
| `duration_sec` | `REAL` | `NULL CHECK (duration_sec >= 0)` | From FFmpeg probe. |
| `width_px` | `INTEGER` | `NULL` | Video width. |
| `height_px` | `INTEGER` | `NULL` | Video height. |
| `fps` | `REAL` | `NULL` | Source frame rate. |
| `upload_status` | `TEXT` | `NOT NULL DEFAULT 'ready' CHECK (upload_status IN ('ready','deleted'))` | Upload validity state. |
| `created_at` | `TEXT` | `NOT NULL` | UTC ISO-8601. |
| `updated_at` | `TEXT` | `NOT NULL` | UTC ISO-8601. |

- **Indexes:** `idx_videos_coach_id(coach_id)`, `idx_videos_match_id(match_id)`, unique index on `storage_key`.

### 4.8 `analysis_jobs`
Tracks background YOLO + ByteTrack processing jobs, configuration, progress, errors, and retries (`FR-18`–`FR-24`).

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Job ID. |
| `video_id` | `INTEGER` | `NOT NULL REFERENCES videos(id) ON DELETE CASCADE` | Target video. |
| `status` | `TEXT` | `NOT NULL CHECK (status IN ('queued','processing','completed','failed'))` | Job lifecycle state. |
| `progress_pct` | `INTEGER` | `NOT NULL DEFAULT 0 CHECK (progress_pct BETWEEN 0 AND 100)` | Pollable progress. |
| `current_stage` | `TEXT` | `NULL` | e.g., `probing_video`, `extracting_frames`, `running_detection_tracking`, `saving_results`. |
| `model_name` | `TEXT` | `NOT NULL` | Lightweight pretrained YOLO model ID selected after benchmarking. |
| `frame_stride` | `REAL` | `NOT NULL DEFAULT 1` | Initial default: `1` (every frame); configurable after testing. |
| `confidence_threshold` | `REAL` | `NOT NULL DEFAULT 0.25` | Detection threshold. |
| `attempt_count` | `INTEGER` | `NOT NULL DEFAULT 1 CHECK (attempt_count >= 1)` | Incremented on retry (`FR-23`). |
| `results_artifact_key` | `TEXT` | `NULL` | Private path to compressed per-frame detections (Section 5). |
| `error_summary` | `TEXT` | `NULL` | User-facing failure reason. |
| `error_detail` | `TEXT` | `NULL` | Diagnostic log snippet (server-side). |
| `started_at` | `TEXT` | `NULL` | UTC ISO-8601. |
| `completed_at` | `TEXT` | `NULL` | UTC ISO-8601. |
| `created_at` | `TEXT` | `NOT NULL` | UTC ISO-8601. |
| `updated_at` | `TEXT` | `NOT NULL` | UTC ISO-8601. |

- **Indexes:** `idx_analysis_jobs_video_id(video_id)`, `idx_analysis_jobs_status(status, created_at)`.

### 4.9 `player_tracks`
Compact summary row per detected ByteTrack `track_id` for a completed job (`FR-25`).

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Internal row ID. |
| `job_id` | `INTEGER` | `NOT NULL REFERENCES analysis_jobs(id) ON DELETE CASCADE` | Producing job. |
| `track_id` | `INTEGER` | `NOT NULL` | ByteTrack track identifier within this job. |
| `first_seen_sec` | `REAL` | `NOT NULL` | Earliest frame timestamp. |
| `last_seen_sec` | `REAL` | `NOT NULL` | Latest frame timestamp. |
| `frame_count` | `INTEGER` | `NOT NULL CHECK (frame_count >= 0)` | Sampled frames containing track. |
| `avg_confidence` | `REAL` | `NULL CHECK (avg_confidence BETWEEN 0 AND 1)` | Mean YOLO confidence. |
| `preview_frame_key` | `TEXT` | `NULL` | Optional private thumbnail crop for coach review. |
| `created_at` | `TEXT` | `NOT NULL` | UTC ISO-8601. |

- **Constraints & Indexes:** `UNIQUE(job_id, track_id)`, `idx_player_tracks_job_id(job_id)`.

### 4.10 `player_track_mappings`
Coach-reviewed mapping linking a track (or time-bounded segment to handle ID switches) to a roster player or non-team label (`FR-26`–`FR-28`).

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Mapping ID. |
| `player_track_id` | `INTEGER` | `NOT NULL REFERENCES player_tracks(id) ON DELETE CASCADE` | Target track summary. |
| `player_id` | `INTEGER` | `NULL REFERENCES players(id) ON DELETE SET NULL` | Set when `entity_label = 'team_player'`. |
| `entity_label` | `TEXT` | `NOT NULL DEFAULT 'unassigned' CHECK (entity_label IN ('team_player','opponent','referee','unassigned'))` | Classification. |
| `start_time_sec` | `REAL` | `NULL` | Optional segment start (NULL = whole track). |
| `end_time_sec` | `REAL` | `NULL` | Optional segment end (`>= start_time_sec`). |
| `review_status` | `TEXT` | `NOT NULL DEFAULT 'unreviewed' CHECK (review_status IN ('unreviewed','reviewed'))` | Coach verification flag. |
| `notes` | `TEXT` | `NULL` | Optional note. |
| `updated_at` | `TEXT` | `NOT NULL` | UTC ISO-8601. |

- **Indexes:** `idx_track_mappings_track_id(player_track_id)`, `idx_track_mappings_player_id(player_id)`.

### 4.11 `events`
Manual timestamped basketball event tags (`FR-29`–`FR-32`).

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Event ID. |
| `match_id` | `INTEGER` | `NOT NULL REFERENCES matches(id) ON DELETE CASCADE` | Linked match. |
| `video_id` | `INTEGER` | `NOT NULL REFERENCES videos(id) ON DELETE CASCADE` | Linked video. |
| `player_id` | `INTEGER` | `NULL REFERENCES players(id) ON DELETE SET NULL` | Optional involved roster player. |
| `event_type` | `TEXT` | `NOT NULL CHECK (event_type IN ('shot_attempt','made_shot','missed_shot','rebound','assist','turnover','steal','block','foul','other'))` | Approved basketball events. |
| `start_time_sec` | `REAL` | `NOT NULL CHECK (start_time_sec >= 0)` | Video seek timestamp. |
| `end_time_sec` | `REAL` | `NULL CHECK (end_time_sec IS NULL OR end_time_sec >= start_time_sec)` | Optional duration end. |
| `notes` | `TEXT` | `NULL` | Coach note. |
| `created_at` | `TEXT` | `NOT NULL` | UTC ISO-8601. |
| `updated_at` | `TEXT` | `NOT NULL` | UTC ISO-8601. |

- **Indexes:** `idx_events_video_time(video_id, start_time_sec)`, `idx_events_match_type(match_id, event_type)`, `idx_events_player_id(player_id)`.

### 4.12 `analytics_snapshots`
Stores lightweight metadata/cached aggregates for trails, approximate heatmaps, and stats (`FR-33`–`FR-36`).

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Snapshot ID. |
| `video_id` | `INTEGER` | `NOT NULL REFERENCES videos(id) ON DELETE CASCADE` | Target video. |
| `job_id` | `INTEGER` | `NOT NULL REFERENCES analysis_jobs(id) ON DELETE CASCADE` | Source job. |
| `snapshot_type` | `TEXT` | `NOT NULL CHECK (snapshot_type IN ('trails','heatmap','stats'))` | Output type. |
| `is_approximate` | `INTEGER` | `NOT NULL DEFAULT 1 CHECK (is_approximate IN (0, 1))` | `1` when uncalibrated. |
| `artifact_key` | `TEXT` | `NULL` | Optional cached JSON grid/series file in private storage. |
| `summary_json` | `TEXT` | `NULL` | Small JSON summary metadata (filters, counts, version). |
| `created_at` | `TEXT` | `NOT NULL` | UTC ISO-8601. |

- **Indexes:** `idx_analytics_snapshots_video_type(video_id, snapshot_type)`.

### 4.13 `reports`
Tracks generated CSV and PDF match reports stored privately on disk (`FR-37`–`FR-39`).

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Report ID. |
| `coach_id` | `INTEGER` | `NOT NULL REFERENCES coaches(id) ON DELETE CASCADE` | Owner. |
| `match_id` | `INTEGER` | `NOT NULL REFERENCES matches(id) ON DELETE CASCADE` | Target match. |
| `video_id` | `INTEGER` | `NULL REFERENCES videos(id) ON DELETE SET NULL` | Optional single-video scope. |
| `format` | `TEXT` | `NOT NULL CHECK (format IN ('csv','pdf'))` | Export format. |
| `storage_key` | `TEXT` | `NOT NULL UNIQUE` | Safe UUID path (e.g., `reports/<uuid>.pdf`). |
| `includes_disclaimer` | `INTEGER` | `NOT NULL DEFAULT 1 CHECK (includes_disclaimer IN (0, 1))` | Tracks `FR-39` compliance. |
| `created_at` | `TEXT` | `NOT NULL` | UTC ISO-8601. |

- **Indexes:** `idx_reports_coach_id(coach_id)`, `idx_reports_match_id(match_id)`.

---

## 5. High-Volume Frame-Level AI Results Strategy

Storing one SQLite row per detected player per frame would rapidly bloat the database file (for example, a single 40-minute video sampled at 5–10 FPS with ~10 players generates **120,000–240,000+ rows**).

### Recommended Hybrid Strategy

1. **Keep SQLite lean (structured metadata & human data only):**
   - Store job lifecycle/config in `analysis_jobs`.
   - Store **one summary row per track** in `player_tracks` (~tens of rows per video, not hundreds of thousands).
   - Store coach-reviewed mappings (`player_track_mappings`), manual `events`, and `reports` in SQLite for fast relational queries and joins.
2. **Store frame-level detections in compressed private artifact files:**
   - Write per-frame bounding boxes, normalized bottom-center foot anchors, confidence scores, frame numbers/timestamps, and `track_id`s to a compressed file (e.g., **gzipped JSON Lines** `results/<job_uuid>.jsonl.gz` or Parquet) inside private storage.
   - Reference that file from `analysis_jobs.results_artifact_key`.
3. **Why this works well for PlayVision:**
   - Keeps `playvision.db` small, fast to back up, and easy to query.
   - Avoids SQLite write-lock contention during background inference.
   - Makes retrying a failed job or deleting a video simple: unlink the artifact file cleanly.
   - Lets future phases swap local artifact storage for S3-compatible object storage without changing the relational schema.

---

## 6. Ownership Enforcement & Data Isolation

- **Direct `coach_id` scoping:** Top-level coach-owned resources (`teams`, `matches`, `videos`, `reports`, `coach_sessions`) store `coach_id` directly.
- **Child resource scoping:** Queries on child tables (`players`, `match_participants`, `analysis_jobs`, `player_tracks`, `player_track_mappings`, `events`, `analytics_snapshots`) must join back to the owning `videos.coach_id`, `matches.coach_id`, or `teams.coach_id` and filter strictly by the authenticated `coach_id` from the session dependency (`FR-06`, `SEC-03`).
- **Cross-coach integrity:** When creating a match, video, event, or track mapping, backend validation verifies that referenced `team_id`, `match_id`, `video_id`, and `player_id` all belong to the **same authenticated coach**.

---

## 7. Deletion Rules, Data Integrity & Storage Cleanup

| Action | Database Behavior | File Storage Cleanup |
|---|---|---|
| **Delete Coach** | `ON DELETE CASCADE` removes sessions, teams, players, matches, videos, jobs, tracks, mappings, events, snapshots, and reports. | Remove coach's MP4 videos, preview frames, result artifacts, cached snapshots, and reports. |
| **Delete Team / Match** | Cascades to dependent matches/videos/jobs/tracks/events/reports. | Collect all child `storage_key` / `artifact_key` values before commit and delete files afterward. |
| **Delete Video** | Cascades to `analysis_jobs`, `player_tracks`, `player_track_mappings`, `events`, `analytics_snapshots`; sets `reports.video_id = NULL`. | Delete `videos.storage_key`, `preview_frame_key`s, `results_artifact_key`s, and snapshot artifacts. |
| **Delete Player** | Cascades `match_participants`; sets `player_track_mappings.player_id = NULL` and `events.player_id = NULL` so match history is preserved cleanly. | None required. |
| **Retry Failed Job** | Re-queues job row, increments `attempt_count`, clears old `error_summary`/`error_detail` and partial `player_tracks`. | Delete any partial `results_artifact_key` and preview frames from the failed attempt. |

**Safe two-step cleanup rule:** Never delete files on disk *before* the SQLite transaction commits. Collect affected storage keys in memory, commit the DB delete, then remove the files on disk (logging any failed unlink so a cleanup pass can retry safely).

---

## 8. Optional Future Tables (Milestone 2+ — Not Required for Milestone 1)

*Proposed only after Milestone 1's offline AI pipeline is validated:*

- **`live_sessions` (M2):** Tracks single-camera live session metadata (`id`, `coach_id`, `match_id`, `status` [`connecting`/`active`/`stopped`/`failed`], `camera_label`, `approx_fps`, `started_at`, `ended_at`, `error_summary`).
- **`live_session_snapshots` (M2):** Stores optional periodic snapshots or summary track counts captured during a live session (`id`, `live_session_id`, `captured_at`, `active_track_count`, `snapshot_artifact_key`).
- **`court_calibrations` (M2+ optional):** Stores optional camera-to-court homography matrices (`id`, `video_id` or `live_session_id`, `homography_json`, `calibration_method`, `created_at`) to upgrade approximate image-space heatmaps (`is_approximate = 1`) to calibrated court-plane heatmaps (`is_approximate = 0`).
