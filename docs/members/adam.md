# Member Brief: Adam

Admin pages: clients, sites, upload, calibration, publishing (F2, F3, F6) · for Adam's AI assistant · v1.0, 20 Dec 2026


# How to use this brief

Give your AI assistant three things: this brief, `docs/CONTRACT.md` and `AGENTS.md` (both in the repo). The contract is the law. This brief says which part of it is yours and what "done" means.

**Start prompt you can paste:**

> You are helping Adam build the admin area (features F2, F3 and F6) of the traffic-analytics repo. Read AGENTS.md, docs/CONTRACT.md and this brief first. Only edit the files listed under "Your files". Work in small steps, one pull request at a time, in the order under "Your PRs". After each step, run the tests and the frontend build.

# Your part in one paragraph

Our team members are the Admin. In your pages the admin:

1. creates clients (businesses), their login accounts and their sites (camera locations)
2. uploads a recorded video for a site with its start date and time
3. draws the counting line, the reachable direction and the stop zone on the video's first frame
4. starts processing and watches a progress bar
5. reviews the results using Ali's dashboard component
6. publishes or unpublishes the site for the client

You build both the API (FastAPI) and the pages (React). The processing itself is done by Mustafa's worker; you only queue the job with `enqueue_job`.

# Your requirements (approved Chapter 2)

| ID | Requirement |
|---|---|
| FR-3 | The Admin shall be able to create, edit and deactivate client records. |
| FR-4 | The Admin shall be able to create one or more Client login accounts for each client. |
| FR-5 | The Admin shall be able to add several sites, each with a business type, to a client. |
| FR-6 | The Admin shall be able to upload MP4, AVI or MKV video files to a site. |
| FR-7 | The system shall require the recording start date and time of each uploaded file. |
| FR-8 | If a file has a wrong format or no start time, then the system shall reject it with the reason. |
| FR-9 | The Admin shall be able to draw the count line, reachable side and stop zone on the first frame. |
| FR-15 | While a job runs in the background, the system shall show its progress in percent. |
| FR-20 | The Admin shall be able to change the stop and lingering time limits of each site. |
| FR-21 | The Admin shall be able to publish a site's results to the client that owns the site. |
| FR-22 | When the Admin unpublishes a site, the system shall hide its results from the Client. |
| FR-23 | The Admin shall be able to re-run a site's processing, replacing its previous results. |

# Your files

| File | What goes in it |
|---|---|
| `backend/app/schemas/admin.py` | `ClientPublic`, `SitePublic`, `VideoPublic`, `JobPublic`, `Calibration`, create/update bodies (contract 4.3, 5.3, 5.4, exact fields) |
| `backend/app/api/routes/clients.py` | Clients and client users (contract 5.3) |
| `backend/app/api/routes/sites.py` | Sites, publish and unpublish (contract 5.3, 5.4) |
| `backend/app/api/routes/videos.py` | Upload, list, first frame, calibration (contract 5.4) |
| `backend/app/api/routes/jobs.py` | Queue, list and get jobs (contract 5.4) |
| `backend/tests/api/test_clients.py`, `test_sites.py`, `test_videos.py`, `test_jobs.py` | Your tests |
| `frontend/src/features/admin/**` | `ClientsPage`, `ClientDetailPage`, `SitePage`, `CalibratePage`, `CalibrationCanvas`, plus any components you add there |

All routers are already registered. You may add shadcn components with `npx shadcn@latest add <name>` (for example `table`, `dialog`, `select`, `progress`, `badge`, `switch`). Don't edit anything else.

# Shared helpers you must use

| Helper | From | Use |
|---|---|---|
| `AdminUser`, `SessionDep` | `app.api.deps` | Every one of your endpoints depends on `AdminUser` (a client gets 403) |
| `get_site_for_admin(site_id, session)` | `app.api.deps` | Load a site (404 if missing) |
| `get_password_hash` | `app.core.security` | Hash client passwords in `POST /clients/{id}/users` |
| `save_upload(upload, site_id)` | `app.services.storage` | Stream the upload to disk |
| `probe_video(path)` / `InvalidVideoError` | `app.cv.video_io` | Read fps, duration, size; reject unreadable files |
| `first_frame_jpeg(path)` | `app.cv.video_io` | The image for calibration |
| `enqueue_job(session, video)` + its 3 exceptions | `app.services.jobs` | Queue a run or re-run. `CalibrationMissingError` and `VideoUnavailableError` give 400, `JobConflictError` gives 409 |
| `SiteDashboard({ siteId })` | `@/features/dashboard/SiteDashboard` (Ali) | Embed on `SitePage` for review before publishing |

# Rules that are easy to get wrong

1. **Upload (FR-6 to FR-8):** `POST /sites/{id}/videos` takes multipart `file` + form field `recorded_start`.
   - Check the extension (`.mp4`, `.avi`, `.mkv`, case-insensitive) **before** saving. Otherwise return 400 "Only MP4, AVI or MKV files are allowed".
   - `recorded_start` must be ISO 8601 **with a time zone offset**. If it's missing or has no offset, return 400 with the reason.
   - After saving, call `probe_video`. On `InvalidVideoError`, delete the saved file and return 400.
   - Store `duration_s`, `fps`, `width`, `height`.
2. **Calibration (FR-9):**
   - Every coordinate must be between 0 and 1.
   - The line points must be at least 0.05 apart.
   - `stop_zone` is `null` or has 3+ points.
   - `reachable_direction` must be `a_to_b`, `b_to_a` or `both`.
   - Anything else returns 400.
   - The canvas must draw the arrow p1→p2 and label the **left side A** and the **right side B** as seen on screen. `a_to_b` means moving from A to B.
3. **First frame in the browser:** an `<img src>` cannot send the login token. Fetch the image with the generated client (`parseAs: "blob"`) and show it with `URL.createObjectURL`.
4. **Start time input:** use `<input type="datetime-local">` and send it as Amman time with `+03:00`, for example `2026-12-27T08:00:00+03:00`.
5. **Progress (FR-15):** poll `GET /jobs/{id}` every 2 seconds (TanStack Query `refetchInterval`) while the job is `queued` or `running`. Show a progress bar and the error text if it fails.
6. **Re-run (FR-23):** just call `POST /videos/{id}/jobs` again. The worker deletes the old results itself.
7. **Publish (FR-21):** 409 "Nothing to publish yet" if no video of the site has `processed_at`. Set `status = published` and `published_at = now`. Unpublish sets `status = unpublished`.
8. **Site limits (FR-20):** `stop_min_s < stop_max_s` and every value > 0, otherwise 400.
9. **Clients:** duplicate client name or user email gives 409. New users get `role = client` and that `client_id`. Store emails lowercase. Deactivating a client (`is_active: false`) does not delete anything.
10. Counts in `ClientPublic.site_count`, `SitePublic.video_count` and `processed_video_count` are computed in the route, not stored.

# Your PRs (order and dates)

| # | Branch | Content | Target |
|---|---|---|---|
| 1 | `adam/f2-clients` | Clients endpoints + tests; `ClientsPage` (table + create dialog) | **27 Dec** (first rough PR) |
| 2 | `adam/f2-users-sites` | Client users + sites endpoints + tests; `ClientDetailPage` (users, sites, create forms, deactivate) | 29 Dec |
| 3 | `adam/f3-upload-calibration` | Upload, list, first frame, calibration endpoints + tests; `SitePage` video list + upload form; `CalibratePage` + `CalibrationCanvas` | 30 Dec |
| 4 | `adam/f6-jobs-publish` | Jobs + publish/unpublish endpoints + tests; run/re-run buttons, progress bar, publish toggle, embedded `SiteDashboard`, site settings form (FR-20) | 1 Jan |
| 5 | `adam/admin-polish` | Error messages, empty states, screenshots for the report | **2 Jan** (review-ready) |

To test upload locally without the GPU worker: upload any short MP4 (a phone video works), calibrate it, queue a job, and check that it shows "queued". Mustafa's worker will pick it up once merged.

# Tests you must have (each docstring starts with the requirement ID)

- FR-3, FR-4, FR-5: create, list and update work; duplicates give 409; a client user gets 403 on every one of your endpoints.
- FR-6, FR-8: `.txt` upload gives 400; a missing or naive `recorded_start` gives 400; an unreadable `.mp4` gives 400 and no file is left on disk.
- FR-6, FR-7: a valid tiny clip gives 201 with duration and fps filled. Make one in the test with OpenCV, like `tests/cv/test_video_io.py` does.
- FR-9: valid calibration is saved; out-of-range points and 2-point zones give 400.
- FR-15, FR-23: queueing gives 201 `queued`; queueing again while queued gives 409; without calibration gives 400.
- FR-21, FR-22: publish without processed video gives 409; with one gives `published`; unpublish gives `unpublished`.

Use the fixtures in `tests/conftest.py` (`client`, `session`, `admin_token`, `client_token`, `client_a`, `seeded_site`). Point `settings.VIDEO_DIR` at `tmp_path` in upload tests (pytest `monkeypatch`).

# Definition of done

An admin can go from "new client" to "published site" entirely in the browser. Every endpoint is admin-only and returns the contract's shapes and status codes. All your tests and CI pass. You only edited your own files. Each UI PR has screenshots.
