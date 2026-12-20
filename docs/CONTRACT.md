# Shared Contract

GP1 traffic analytics project (working name: traffic-analytics) · Version 1.1 · 20 December 2026


# 0. Read this first (for people and AI assistants)

This contract is how the code from four people fits together. Every member's AI assistant gets this contract plus that member's own brief.

**Rules for AI coding assistants working on this repo:**

1. Only create or edit files that this contract assigns to your member (section 3). If you need a change anywhere else, stop. Tell the human to open a GitHub issue labelled `contract`.
2. Never edit `backend/app/models.py`, anything under `backend/alembic/`, `backend/pyproject.toml`, `frontend/package.json` or the generated client `frontend/src/client/`. Only Mustafa changes these. To get a new dependency or database column, ask through an issue.
3. Use the names, paths, enum values, JSON shapes and status codes in this contract exactly as written. Don't rename, "improve" or add fields to a shared interface.
4. Use the shared helpers in section 6 (auth dependencies, storage, jobs, video probing) instead of writing your own.
5. Every endpoint and every piece of logic you add needs at least one test (section 9). Each test's docstring names the requirement it checks, for example `"""FR-24: client sees only own published sites."""`.
6. If the contract and a member brief disagree, the contract wins. If something isn't covered, ask the human. Don't guess.

The requirement IDs (F1–F9, FR-x, NFR-x) come from the approved Chapter 2.

# 1. The system in one paragraph

Our team (the **Admin**) creates **clients** (businesses) and their **sites** (camera locations). The admin uploads **videos** of a site, draws a counting line and a stop zone on the first frame (**calibration**), and starts a processing **job**. A separate **worker** process runs YOLO26 + ByteTrack on the video. It records each **crossing** of the line (class, direction, time) and each **stop event**, then saves 15-minute **interval counts** and deletes the video. The admin reviews the results and **publishes** the site. The **Client** logs in and sees only their own published sites on a **dashboard**.

## Glossary

| Term | Meaning |
|---|---|
| Admin | A team member. Role `admin`. Sees and manages everything. |
| Client user | A business owner's login. Role `client`, linked to exactly one client. |
| Site | A camera location belonging to one client. |
| Calibration | The counting line, reachable direction and stop zone drawn on a video's first frame. |
| Crossing | One tracked object crossing the counting line in one direction. |
| Direction `a_to_b` | Moving from the **left** side of the arrow `p1 → p2` to its **right** side, as seen on screen. `b_to_a` is the opposite. |
| Reachable direction | The direction(s) whose traffic is on the site's side of the road and can stop at the site. |
| Vehicle stop | A vehicle stationary inside the stop zone for `stop_min_s` to `stop_max_s` seconds (default 60–1800). |
| Pedestrian linger | A person inside the stop zone for more than `linger_s` seconds (default 20). |
| Interval | A 15-minute bucket, aligned to :00, :15, :30, :45. |
| No data | An interval that no processed video covers. It is different from a count of zero. |

# 2. Tech stack and versions

The skeleton pins exact versions. Use what the skeleton installs.

| Area | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, SQLModel, Alembic, psycopg 3, PyJWT, pwdlib[argon2], python-multipart, opencv-python-headless, `uv` |
| CV (Mustafa only, optional install group `cv`) | ultralytics (YOLO26), torch with CUDA |
| Database | PostgreSQL 17 in Docker Desktop (`compose.yml`, service `db`) |
| Frontend | React 19 + TypeScript 6 + Vite, React Router, TanStack Query, Tailwind CSS 4, shadcn/ui, Recharts, npm. Keep TypeScript on 6.x: TypeScript 7 breaks the API client generator. |
| API client | Generated from the backend's OpenAPI schema with `@hey-api/openapi-ts` into `frontend/src/client/`. Not committed to Git: `npm run dev` and `npm run build` regenerate it automatically. |
| Tests | pytest + FastAPI TestClient, Playwright, GitHub Actions |

Teammates never need a GPU. `uv sync` installs everything except the `cv` group. Only Mustafa runs `uv sync --group cv`.

# 3. Repository layout and ownership

Repo: `github.com/MustafaShdouh/traffic-analytics` (public, renamed later). **M** = Mustafa, **A** = Adam, **L** = Ali, **Z** = Zaid.

```
traffic-analytics/
├─ AGENTS.md  CLAUDE.md              M  AI rules (copy of section 0) + pointer to this contract
├─ README.md                         M  what it is, how to run, team
├─ compose.yml  .env.example         M  PostgreSQL only
├─ .github/workflows/ci.yml          Z  lint + tests on every PR
├─ .github/pull_request_template.md  M
├─ docs/
│  ├─ CONTRACT.md                    M  this document
│  ├─ members/                       M  one brief per member
│  └─ uml/                           M  PlantUML sources for the report
├─ backend/
│  ├─ pyproject.toml  uv.lock        M
│  ├─ alembic.ini  alembic/          M  migrations (only Mustafa creates them)
│  ├─ app/
│  │  ├─ main.py                     M  app + every router already registered
│  │  ├─ core/config.py  core/db.py  M
│  │  ├─ core/security.py            Z  hashing + JWT
│  │  ├─ models.py                   M  all tables and enums (section 4)
│  │  ├─ api/deps.py                 Z  auth + access dependencies (section 6.1)
│  │  ├─ api/routes/auth.py          Z
│  │  ├─ api/routes/clients.py       A
│  │  ├─ api/routes/sites.py         A
│  │  ├─ api/routes/videos.py        A
│  │  ├─ api/routes/jobs.py          A
│  │  ├─ api/routes/dashboard.py     L
│  │  ├─ api/routes/preview.py       M
│  │  ├─ schemas/auth.py             Z  request/response models per area
│  │  ├─ schemas/admin.py            A
│  │  ├─ schemas/dashboard.py        L
│  │  ├─ services/storage.py         M
│  │  ├─ services/jobs.py            M
│  │  ├─ services/stats.py           L  dashboard queries
│  │  ├─ cv/                         M  video_io, detector, line_counter, stop_detector, aggregator, pipeline
│  │  ├─ worker/                     M  job loop
│  │  └─ scripts/                    M  seed_demo.py, create_admin.py
│  └─ tests/
│     ├─ conftest.py                 Z  test DB, clients, login fixtures
│     ├─ api/test_auth.py, test_security.py   Z
│     ├─ api/test_clients.py, test_sites.py, test_videos.py, test_jobs.py   A
│     ├─ api/test_dashboard.py, services/test_stats.py   L
│     └─ cv/, worker/                M
└─ frontend/
   ├─ package.json                   M
   ├─ src/main.tsx  src/router.tsx   M  every route already registered with a placeholder page
   ├─ src/lib/api.ts                 M  configures the generated client (base URL + token)
   ├─ src/client/                    generated, never edit by hand
   ├─ src/components/ui/             shadcn components (anyone may add with the shadcn CLI)
   ├─ src/components/layout/         M  AppShell: header + sidebar by role
   ├─ src/auth/                      Z  AuthProvider, useAuth, RequireRole, LoginPage
   ├─ src/features/admin/            A
   ├─ src/features/dashboard/        L
   ├─ src/features/preview/          M
   └─ tests/e2e/                     Z  Playwright
```

The skeleton creates every file above with a placeholder, so nobody needs to touch `main.py`, `router.tsx` or `package.json` to register their work.

# 4. Database (owned by Mustafa)

IDs are integers. Every timestamp is `timestamptz` stored in UTC. Enum values are lowercase strings, exactly as below.

## 4.1 Enums

| Enum | Values |
|---|---|
| `Role` | `admin`, `client` |
| `BusinessType` | `cafe`, `restaurant`, `pharmacy`, `retail`, `grocery`, `other` |
| `SiteStatus` | `draft`, `published`, `unpublished` |
| `JobStatus` | `queued`, `running`, `done`, `failed` |
| `ObjectClass` | `person`, `bicycle`, `car`, `motorcycle`, `bus`, `truck` |
| `Direction` | `a_to_b`, `b_to_a` |
| `ReachableDirection` | `a_to_b`, `b_to_a`, `both` |
| `StopKind` | `vehicle_stop`, `pedestrian_linger` |

Vehicle classes are `bicycle`, `car`, `motorcycle`, `bus` and `truck`. `person` means pedestrian.

## 4.2 Tables

**user**

| Column | Type | Rule |
|---|---|---|
| id | int PK | |
| email | str, unique | stored lowercase |
| hashed_password | str | Argon2 (NFR-1) |
| full_name | str, null | |
| role | Role | |
| client_id | int FK client, null | required when role = client, null for admin |
| is_active | bool | default true |
| failed_login_count | int | default 0 (NFR-3) |
| locked_until | timestamptz, null | (NFR-3) |
| created_at | timestamptz | |

**client**: id, name (str, unique), is_active (bool, default true), created_at.

**site**

| Column | Type | Rule |
|---|---|---|
| id | int PK | |
| client_id | int FK client | |
| name | str | unique per client |
| business_type | BusinessType | |
| stop_min_s | int | default 60 (FR-16, FR-20) |
| stop_max_s | int | default 1800 (FR-17, FR-20) |
| linger_s | int | default 20 (FR-18, FR-20) |
| retain_videos | bool | default false. If true, videos are kept 7 days after upload (FR-31) |
| status | SiteStatus | default draft |
| published_at | timestamptz, null | |
| created_at | timestamptz | |

**video**

| Column | Type | Rule |
|---|---|---|
| id | int PK | |
| site_id | int FK site | |
| original_filename | str | |
| file_path | str, null | null once the file is deleted |
| recorded_start | timestamptz | required (FR-7) |
| duration_s, fps | float | from `probe_video` |
| width, height | int | |
| calibration | JSON, null | section 4.3 |
| uploaded_at | timestamptz | |
| processed_at | timestamptz, null | set by the worker when results are saved |
| deleted_at | timestamptz, null | |

**job**: id, video_id (FK), status (JobStatus, default queued), progress (int 0–100), error (str, null), processed_fps (float, null, for NFR-6), created_at, started_at, finished_at.

**crossing**: id, video_id (FK, cascade delete), site_id (FK), ts, track_id, object_class (ObjectClass), direction (Direction), reachable (bool).

**interval_count**: id, video_id (FK, cascade delete), site_id (FK), interval_start, object_class, direction, reachable (bool), count (int). Unique on (video_id, interval_start, object_class, direction).

**stop_event**: id, video_id (FK, cascade delete), site_id (FK), kind (StopKind), object_class, start_ts, end_ts, duration_s (float).

(The column is called `object_class`, not `cls`: SQLModel reserves `cls`.)

**Coverage rule (FR-29):** an interval *has data* if some video of that site with `processed_at` set covers it, using `[recorded_start, recorded_start + duration_s)`. If nothing covers it, the API returns `null` / `has_data: false`, never `0`.

## 4.3 Calibration JSON

```json
{
  "line": { "p1": [0.10, 0.62], "p2": [0.92, 0.55] },
  "reachable_direction": "a_to_b",
  "stop_zone": [[0.55, 0.70], [0.95, 0.70], [0.95, 0.98], [0.55, 0.98]]
}
```

- Coordinates are normalised to 0–1 of the frame width and height, with the origin at the top-left.
- `stop_zone` is a polygon of 3 or more points, or `null` if the site has no stop zone (then F5 is skipped for that video).
- The calibration screen must draw the arrow `p1 → p2` and label the left side **A** and the right side **B**.

# 5. API (base path `/api/v1`)

## 5.1 Conventions

- JSON everywhere except the upload (multipart), the login (form) and images and streams.
- Auth: `Authorization: Bearer <token>` on every endpoint except login.
- Timestamps in responses are ISO 8601 UTC, for example `"2026-12-27T07:15:00Z"`.
- Query parameters `from` and `to` are dates (`YYYY-MM-DD`) in **Asia/Amman** time, both inclusive. If they're left out, the site's full data range is used.
- Weekday is 0 = Monday … 6 = Sunday. Hour is 0–23. Both are in Asia/Amman time.
- Errors use FastAPI's shape `{"detail": "human readable message"}`:

| Code | When |
|---|---|
| 400 | Bad input that isn't a validation error (wrong file type, missing start time, wrong password) |
| 401 | Missing, invalid or expired token |
| 403 | Logged in, but wrong role or not your data (NFR-2) |
| 404 | The object doesn't exist |
| 409 | Not allowed in the current state (job already running, nothing to publish) |
| 422 | FastAPI validation error (automatic) |
| 423 | Account locked (NFR-3) |

## 5.2 Auth (Zaid, F1)

| Method and path | Who | Request | Response |
|---|---|---|---|
| `POST /login/access-token` | anyone | form fields `username` (email), `password` | `200 {"access_token": "...", "token_type": "bearer"}` |
| `GET /users/me` | logged in | | `200 UserPublic` |

`UserPublic`: `{"id": 3, "email": "owner@cafe.jo", "full_name": "Ahmad", "role": "client", "client_id": 1, "is_active": true}`

- Wrong email or password: `400 {"detail": "Incorrect email or password"}`. Inactive account: `400 {"detail": "Inactive user"}`.
- On the 5th consecutive failure, set `locked_until = now + 15 min`. While locked, return `423 {"detail": "Account locked until 2027-01-03T10:15:00Z"}`, even with the right password. A successful login resets `failed_login_count` to 0 (NFR-3).
- There is no public sign-up (FR-2). The first admin is created with `uv run python -m app.scripts.create_admin`.
- Token lifetime is 8 hours.

## 5.3 Admin: clients, client users, sites (Adam, F2)

All of these are **admin only**. A client user gets 403.

| Method and path | Request | Response |
|---|---|---|
| `GET /clients` | | `200 [ClientPublic]` |
| `POST /clients` | `{"name": "Ahmad's Cafe"}` | `201 ClientPublic`. Duplicate name: 409 |
| `GET /clients/{client_id}` | | `200 ClientPublic` |
| `PATCH /clients/{client_id}` | `{"name"?: str, "is_active"?: bool}` | `200 ClientPublic` (FR-3) |
| `GET /clients/{client_id}/users` | | `200 [UserPublic]` |
| `POST /clients/{client_id}/users` | `{"email": str, "password": str (min 8), "full_name"?: str}` | `201 UserPublic` with role `client` (FR-4). Email taken: 409 |
| `GET /clients/{client_id}/sites` | | `200 [SitePublic]` |
| `POST /clients/{client_id}/sites` | `{"name": str, "business_type": BusinessType, "stop_min_s"?: int, "stop_max_s"?: int, "linger_s"?: int, "retain_videos"?: bool}` | `201 SitePublic` (FR-5) |
| `GET /sites/{site_id}` | | `200 SitePublic` |
| `PATCH /sites/{site_id}` | any of the create fields | `200 SitePublic` (FR-20) |

`ClientPublic`: `{"id": 1, "name": "Ahmad's Cafe", "is_active": true, "created_at": "...", "site_count": 2}`

`SitePublic`: `{"id": 4, "client_id": 1, "name": "University St.", "business_type": "cafe", "stop_min_s": 60, "stop_max_s": 1800, "linger_s": 20, "retain_videos": false, "status": "draft", "published_at": null, "video_count": 3, "processed_video_count": 2}`

Rule: `stop_min_s < stop_max_s`, all values > 0, otherwise 400.

## 5.4 Admin: videos, calibration, jobs, publishing (Adam, F3 and F6)

| Method and path | Request | Response |
|---|---|---|
| `POST /sites/{site_id}/videos` | multipart: `file` (.mp4 .avi .mkv), `recorded_start` (ISO 8601 with offset, for example `2026-12-27T08:00:00+03:00`) | `201 VideoPublic` (FR-6, FR-7). Wrong type, unreadable file or missing start: `400` with the reason (FR-8) |
| `GET /sites/{site_id}/videos` | | `200 [VideoPublic]` |
| `GET /videos/{video_id}/first-frame` | | `200 image/jpeg`. File already deleted: 409 |
| `PUT /videos/{video_id}/calibration` | Calibration JSON (section 4.3) | `200 VideoPublic` (FR-9). Bad geometry: 400 |
| `POST /videos/{video_id}/jobs` | none | `201 JobPublic`. Calls `enqueue_job` (section 6.3). Also used for re-runs (FR-23) |
| `GET /videos/{video_id}/jobs` | | `200 [JobPublic]`, newest first |
| `GET /jobs/{job_id}` | | `200 JobPublic`. The UI polls this every 2 s while queued or running (FR-15) |
| `POST /sites/{site_id}/publish` | none | `200 SitePublic` with status `published` (FR-21). No processed video: 409 |
| `POST /sites/{site_id}/unpublish` | none | `200 SitePublic` with status `unpublished` (FR-22) |

`VideoPublic`: `{"id": 9, "site_id": 4, "original_filename": "cam1_dec27.mp4", "recorded_start": "2026-12-27T05:00:00Z", "duration_s": 3600.0, "fps": 25.0, "width": 1920, "height": 1080, "calibration": {...} | null, "file_available": true, "processed_at": null, "latest_job": JobPublic | null}`

`JobPublic`: `{"id": 12, "video_id": 9, "status": "running", "progress": 42, "error": null, "created_at": "...", "started_at": "...", "finished_at": null}`

## 5.5 Dashboard (Ali, F7)

**Access rule:** a client user only sees sites where `site.client_id == user.client_id` **and** `status == published`. Anything else returns 403 (NFR-2, FR-24). An admin sees every site in any status, so they can review before publishing. Always get the site through `get_site_for_viewer` (section 6.1).

| Method and path | Response |
|---|---|
| `GET /dashboard/sites` | `200 [DashboardSite]`: the client's own published sites, or all sites for an admin |
| `GET /dashboard/sites/{site_id}/summary?from&to` | `200 Summary` |
| `GET /dashboard/sites/{site_id}/timeseries?from&to&bucket&classes` | `200 TimeSeries` (FR-25, FR-29). `bucket` is `15min`, `hour` or `day` (default `hour`). `classes` is comma-separated (default all) |
| `GET /dashboard/sites/{site_id}/heatmap?from&to&classes` | `200 Heatmap` (FR-26) |
| `GET /dashboard/sites/{site_id}/directions?from&to` | `200 Directions` (FR-27) |
| `GET /dashboard/sites/{site_id}/stops?from&to&bucket` | `200 Stops` (FR-28). `bucket` is `hour` or `day` |

```json
// DashboardSite
{"id": 4, "name": "University St.", "client_name": "Ahmad's Cafe", "business_type": "cafe",
 "status": "published", "data_from": "2026-12-26", "data_to": "2026-12-29", "days_of_data": 3}

// Summary
{"total_vehicles": 5123, "total_pedestrians": 2210, "reachable_share": 0.58,
 "peak_hour": {"weekday": 3, "hour": 17, "avg_count": 412.5},
 "busiest_weekday": {"weekday": 4, "avg_count": 3010.0},
 "vehicle_stops": 87, "pedestrian_lingers": 41, "days_of_data": 3}

// TimeSeries: has_data=false means "No data", and counts is then null
{"bucket": "hour", "points": [
  {"start": "2026-12-27T05:00:00Z", "has_data": true,
   "counts": {"person": 80, "bicycle": 1, "car": 310, "motorcycle": 12, "bus": 4, "truck": 9}},
  {"start": "2026-12-27T06:00:00Z", "has_data": false, "counts": null}]}

// Heatmap: always 168 cells; avg_count is the average over the days that have data
{"cells": [{"weekday": 0, "hour": 0, "avg_count": null, "days": 0},
           {"weekday": 0, "hour": 8, "avg_count": 351.0, "days": 2}]}

// Directions
{"reachable_direction": "a_to_b", "reachable_share": 0.58,
 "a_to_b": {"person": 500, "car": 1600, "bicycle": 3, "motorcycle": 40, "bus": 12, "truck": 30},
 "b_to_a": {"person": 610, "car": 1200, "bicycle": 2, "motorcycle": 35, "bus": 10, "truck": 25}}

// Stops
{"bucket": "hour", "avg_vehicle_stop_s": 312.4, "points": [
  {"start": "2026-12-27T05:00:00Z", "has_data": true, "vehicle_stops": 4, "pedestrian_lingers": 2}]}
```

`reachable_share` = crossings in the reachable direction ÷ all crossings. It is 1.0 when `reachable_direction` is `both`, and `null` when there's no data.

## 5.6 Live preview (Mustafa, F9)

| Method and path | Who | Response |
|---|---|---|
| `GET /preview/token` | admin | `200 {"token": "...", "expires_in": 60}` |
| `GET /preview/stream?token=...&camera=0` | anyone with a valid preview token | `200 multipart/x-mixed-replace` MJPEG with boxes and running counts (FR-34) |

# 6. Shared Python and React interfaces

These exist in the skeleton with working first versions. Import them. Don't reimplement them.

## 6.1 `app/api/deps.py` (Zaid)

```python
SessionDep      # Annotated[Session, Depends(get_db)]
CurrentUser     # Annotated[User, Depends(get_current_user)]       -> 401 if no/invalid token
AdminUser       # Annotated[User, Depends(get_current_admin)]      -> 403 if role != admin

def get_site_for_viewer(site_id: int, session: Session, user: User) -> Site:
    """404 if missing. Admin: any site. Client: own client AND published, else 403."""

def get_site_for_admin(site_id: int, session: Session) -> Site:
    """404 if missing. Call only from routes that already depend on AdminUser."""
```

## 6.2 `app/core/security.py` (Zaid)

```python
def get_password_hash(password: str) -> str
def verify_password(plain: str, hashed: str) -> bool
def create_access_token(subject: int, expires_delta: timedelta) -> str
```

## 6.3 Services (Mustafa)

```python
# app/services/storage.py
def save_upload(upload: UploadFile, site_id: int) -> Path        # streams to VIDEO_DIR in chunks
def delete_video_file(session: Session, video: Video) -> None      # removes file, sets file_path=None, deleted_at

# app/cv/video_io.py  (OpenCV only, no GPU needed)
@dataclass
class VideoMeta: fps: float; frame_count: int; duration_s: float; width: int; height: int
class InvalidVideoError(Exception): ...
def probe_video(path: Path) -> VideoMeta                           # raises InvalidVideoError
def first_frame_jpeg(path: Path, at_s: float = 1.0) -> bytes

# app/services/jobs.py
class CalibrationMissingError(Exception): ...
class JobConflictError(Exception): ...      # a job for this video is queued or running
class VideoUnavailableError(Exception): ... # file already deleted
def enqueue_job(session: Session, video: Video) -> Job
```

Adam's routes turn these exceptions into 400 / 409 responses with a clear `detail`.

## 6.4 Worker behaviour (Mustafa)

The worker is a separate process (`uv run python -m app.worker`). Other code never calls it, only the job table.

1. Claim the oldest `queued` job (`FOR UPDATE SKIP LOCKED`), then set `running` and `started_at`.
2. Delete this video's old `crossing`, `interval_count` and `stop_event` rows, so a re-run never duplicates (NFR-7).
3. Process the video, updating `progress` about every 2%.
4. In one transaction, insert the results, set `video.processed_at`, then set the job to `done` with `finished_at` and `processed_fps`.
5. Delete the video file, unless `site.retain_videos` is true. In that case a cleanup pass deletes it 7 days after upload (FR-30, FR-31).
6. On any error, set the job to `failed` with the error text. The file is kept, so it can be re-run.

## 6.5 Frontend interfaces

```ts
// src/lib/api.ts (Mustafa): configures the generated client; import API functions from "@/client".
// src/auth/useAuth.ts (Zaid)
useAuth(): { user: UserPublic | null; isAdmin: boolean; isLoading: boolean;
             login(email: string, password: string): Promise<void>; logout(): void }
// The token lives in localStorage under the key "access_token".
// src/auth/RequireRole.tsx (Zaid)
<RequireRole role="admin" | "client">{children}</RequireRole>   // redirects to /login or "/"
// src/features/dashboard/SiteDashboard.tsx (Ali), reused by Adam on the admin review page
export function SiteDashboard(props: { siteId: number }): JSX.Element
// src/features/admin/CalibrationCanvas.tsx (Adam)
export function CalibrationCanvas(props: { imageUrl: string; value: Calibration | null;
                                          onChange: (c: Calibration) => void }): JSX.Element
```

Display times in **Asia/Amman**. Show "No data" cells in grey, never as 0.

## 6.6 Frontend routes (already registered in `router.tsx`)

| Path | Role | Owner | Page |
|---|---|---|---|
| `/login` | anyone | Zaid | Login form, with lock and error messages |
| `/` | logged in | Zaid | Redirects admin to `/admin/clients`, client to `/dashboard` |
| `/admin/clients` | admin | Adam | Client list + create |
| `/admin/clients/:clientId` | admin | Adam | Client details, its users and sites |
| `/admin/sites/:siteId` | admin | Adam | Site settings, videos, upload, jobs + progress, publish/unpublish, embedded `SiteDashboard` for review |
| `/admin/videos/:videoId/calibrate` | admin | Adam | First frame + `CalibrationCanvas` |
| `/admin/live` | admin | Mustafa | Live webcam preview |
| `/dashboard` | client or admin | Ali | Site cards |
| `/dashboard/sites/:siteId` | client or admin | Ali | `SiteDashboard` |

# 7. Running it locally (Windows)

```powershell
# one time
git clone https://github.com/MustafaShdouh/traffic-analytics.git
cd traffic-analytics
copy .env.example .env
docker compose up -d db                      # PostgreSQL in Docker Desktop
cd backend
uv sync                                      # no GPU packages
uv run alembic upgrade head
uv run python -m app.scripts.create_admin    # admin@example.com / changeme123
uv run python -m app.scripts.seed_demo       # demo clients, sites and fake counts
uv run fastapi dev app/main.py               # http://localhost:8000/docs
uv run pytest                                # uses the traffic_test database
# second terminal
cd frontend
npm install
npm run dev                                  # regenerates the API client, then http://localhost:5173
```

**After you add or change an endpoint,** restart `npm run dev` (or run `npm run generate-client`) so the frontend gets the new functions and types.

**Demo data:** `seed_demo` creates the admin, two clients ("Ahmad's Cafe", "Noor Pharmacy"), one client user each (`ahmad@demo.jo` and `noor@demo.jo`, password `demo12345`), three sites and 4 days of realistic fake interval counts and stops. Ali and Adam can therefore build and test their pages before the CV worker exists.

# 8. Git rules

- `main` is protected. Only Mustafa merges. Nobody pushes to `main` directly.
- Branch names: `<name>/<feature>-<short-description>`, for example `ali/f7-heatmap`, `adam/f3-upload`, `zaid/f1-account-lock`.
- Commit messages start with the feature: `F7: add heatmap endpoint`.
- One feature slice per PR, ideally under 400 changed lines. Title: `[F7] Heatmap endpoint and component`.
- Before asking for review: merge the latest `main` into your branch, run the tests and the frontend build locally, and fill in the PR template (what, which FR IDs, how tested, screenshot for UI changes).
- CI must be green before merge.
- Never commit `.env`, videos (`*.mp4`, `*.avi`, `*.mkv`), model weights (`*.pt`, `*.engine`, `*.onnx`), `node_modules/` or `data/`. The skeleton's `.gitignore` covers these.
- Every task is a GitHub issue labelled with its feature (`F1`…`F9`). Link the PR with `Closes #12`.
- Contract changes: open an issue labelled `contract`. Mustafa decides, updates `docs/CONTRACT.md` and bumps the version.

# 9. Tests

| Who | What must be tested |
|---|---|
| Zaid | Login success and failure, account lock and unlock (NFR-3), password hashing (NFR-1), 401 without a token, **every** admin endpoint returns 403 for a client user, **every** dashboard endpoint returns 403 for another client's site and for unpublished sites (NFR-2). Shared fixtures in `conftest.py`, Playwright end-to-end tests, CI. |
| Adam | Create, update and list for clients, users and sites. Upload validation (FR-8). Calibration validation. Job enqueue and conflict. Publish and unpublish. |
| Ali | Each dashboard endpoint against seeded data, including "No data" vs zero (FR-29), heatmap always 168 cells, reachable share. |
| Mustafa | LineCounter, StopDetector, Aggregator with synthetic tracks. Worker re-run without duplicates. A short real clip end to end (marked `gpu`, not run in CI). |

Conventions: files are named `test_<area>.py`. Each test function's docstring starts with the FR or NFR ID. Use the fixtures `client` (TestClient), `admin_token`, `client_token`, `other_client_token` and `seeded_site` from `conftest.py`. CI runs `uv run pytest -m "not gpu"` and `npm run build`.

# 10. Order of work and deadlines

| Step | Who | Ready by |
|---|---|---|
| 1. Skeleton: layout, models, migration, deps, seed data, placeholder routes and pages, CI | Mustafa | 22 Dec |
| 2. First rough PR (one working endpoint + page) | Ali, Adam, Zaid | 27 Dec |
| 3. Auth roles and account lock | Zaid | 29 Dec |
| 4. Clients, users, sites, then upload and calibration | Adam | 30 Dec |
| 5. Worker, counting and stops on real video | Mustafa | 31 Dec |
| 6. Dashboard on seeded data, then on real results | Ali | 31 Dec |
| 7. Jobs UI, publishing, admin review page | Adam | 1 Jan |
| 8. Review-ready PRs from everyone | all | **2 Jan** |
| 9. Everything merged into `main`; live preview | Mustafa | 3 Jan |
| 10. Report Chapters 3–5 from the code | all | **7 Jan** (submission) |

## Definition of done (every PR)

- It does what the FR says, using this contract's names and shapes.
- Tests are added and passing, CI is green.
- No edits outside your owned files.
- The UI works for the right role and is blocked for the wrong one.
- Screenshot included for UI changes.
