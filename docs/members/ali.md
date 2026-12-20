# Member Brief: Ali

Client Dashboard (F7) · traffic-analytics · for Ali's AI assistant · v1.0, 20 Dec 2026


# How to use this brief

Give your AI assistant three things: this brief, `docs/CONTRACT.md` and `AGENTS.md` (both in the repo). The contract is the law. This brief says which part of it is yours and what "done" means.

**Start prompt you can paste:**

> You are helping Ali build the client dashboard (feature F7) of the traffic-analytics repo. Read AGENTS.md, docs/CONTRACT.md and this brief first. Only edit the files listed under "Your files". Work in small steps, one pull request at a time, in the order under "Your PRs". After each step, run the tests and the frontend build.

# Your part in one paragraph

A business owner (Client) logs in and sees their sites. For each site, they see a dashboard with: summary cards (total vehicles, total pedestrians, peak hour, busiest day, stops), counts over time per vehicle type, a weekday × hour heatmap, the direction split with the share on "our side of the road", and stops per hour. Wherever no video covered a time period, it must say **No data**, not 0. Admins see the same dashboard for any site, so they can review it before publishing. You build both the API (FastAPI) and the pages (React).

# Your requirements (approved Chapter 2)

| ID | Requirement |
|---|---|
| FR-24 | The client website shall list only the Client's own sites with published results. |
| FR-25 | The dashboard shall show counts per class over a date range the Client selects. |
| FR-26 | The dashboard shall show a heatmap of average counts by day of week and hour. |
| FR-27 | The dashboard shall show counts per direction and the share on the reachable side. |
| FR-28 | The dashboard shall show customer stops and pedestrian interest events per hour. |
| FR-29 | The dashboard shall label intervals without footage "No data", distinct from zero counts. |
| NFR-9 | A dashboard with 7 days of data shall load within 3 seconds on the reference PC. |
| NFR-10 | At least 4 of 5 new users shall find a site's busiest hour within 2 minutes unaided. |
| NFR-2 (shared) | Another client's site, or an unpublished site, returns HTTP 403 to a client. |

# Your files

| File | What goes in it |
|---|---|
| `backend/app/schemas/dashboard.py` | Response models: `DashboardSite`, `Summary`, `TimeSeries`, `Heatmap`, `Directions`, `Stops` (contract 5.5, exact fields) |
| `backend/app/services/stats.py` | All queries and aggregation |
| `backend/app/api/routes/dashboard.py` | The 6 endpoints of contract 5.5 (router already registered) |
| `backend/tests/api/test_dashboard.py`, `backend/tests/services/test_stats.py` | Your tests |
| `frontend/src/features/dashboard/**` | `DashboardHomePage.tsx`, `SiteDashboardPage.tsx`, `SiteDashboard.tsx`, plus any components you add there |

You may add shadcn components to `frontend/src/components/ui/` with `npx shadcn@latest add <name>` (for example `card`, `select`, `chart`, `tabs`, `skeleton`). Don't edit anything else. Ask Mustafa through an issue if you need a new package or a database change.

# Data you read (written by the worker or by `seed_demo`)

- `interval_count`: per video, per 15-minute `interval_start`, per `object_class` and `direction`: a `count`, plus `reachable`.
- `stop_event`: `kind` (`vehicle_stop` or `pedestrian_linger`), `start_ts`, `end_ts`, `duration_s`.
- `video`: coverage. A period has data only if a video with `processed_at` set covers it, using `[recorded_start, recorded_start + duration_s)`.
- `site.status`, `site.client_id`, `client.name`.

Run `uv run python -m app.scripts.seed_demo` to get 3 sites with 4 days of data (07:00–23:00 Amman time; nights are "No data"). You can build everything before the real CV worker exists.

# Rules that are easy to get wrong

1. **Always load the site with `get_site_for_viewer(site_id, session, user)`** from `app.api.deps`. It returns 404 or 403 for you. Never filter by client yourself.
2. **`GET /dashboard/sites`**: a client gets only their own sites with `status == "published"`; an admin gets every site.
3. **Time zone:** group by weekday and hour in `settings.LOCAL_TIMEZONE` (Asia/Amman) using `zoneinfo`. Weekday 0 = Monday. Return timestamps as UTC ISO strings.
4. **`from` / `to`** are local dates, inclusive. Default: the first and last day that have data.
5. **No data vs zero:** a time bucket (15 min, hour or day) `has_data` if at least one of its 15-minute intervals is covered by a processed video. If `has_data` is false, `counts` is `null`. If it's true and nothing passed, counts are 0.
6. **Heatmap:** always 168 cells. For each weekday and hour, `days` = number of distinct dates where that hour has data; `avg_count` = total count in that hour over those dates ÷ `days`, or `null` if `days == 0`.
7. **`reachable_share`** = count with `reachable == true` ÷ total. It is `null` if there's no data.
8. **Performance (NFR-9):** for GP1, it's fine to fetch the rows for the range and aggregate in Python. One query per table, not one query per bucket.
9. **Frontend:** call the API only with the generated functions from `@/client` inside TanStack Query hooks. Show times with `@/lib/time`. Heatmap: build a 7×24 CSS grid yourself (Recharts has no heatmap). Use a colour scale for values and grey with the title "No data" for `null`.
10. **NFR-10:** make the busiest hour obvious. Use a "Peak hour: Thursday 17:00–18:00" summary card, and highlight that cell in the heatmap.
11. `SiteDashboard({ siteId })` must keep that exact signature. Adam embeds it on the admin site page.

# Your PRs (order and dates)

| # | Branch | Content | Target |
|---|---|---|---|
| 1 | `ali/f7-sites-list` | `GET /dashboard/sites` + schemas + tests, and `DashboardHomePage` showing site cards linking to `/dashboard/sites/:id` | **27 Dec** (first rough PR) |
| 2 | `ali/f7-summary-timeseries` | `summary` + `timeseries` endpoints + tests; KPI cards and the line chart with class toggles, bucket select and date range | 29 Dec |
| 3 | `ali/f7-heatmap-directions-stops` | `heatmap`, `directions`, `stops` endpoints + tests; heatmap grid, direction bars with reachable share, stops chart | 31 Dec |
| 4 | `ali/f7-polish` | Loading and empty states, "No data" everywhere, layout polish, screenshots for the report | **2 Jan** (review-ready) |

# Tests you must have (each docstring starts with the requirement ID)

- FR-24: client A lists only A's published sites. An unpublished site of A is not listed. An admin lists all sites.
- NFR-2: client B gets 403 on every `/dashboard/sites/{A's site}/...` endpoint. Client A gets 403 on its own unpublished site.
- FR-25: timeseries totals equal the sum of the seeded `interval_count` rows for the range, and the `classes` filter works.
- FR-26: heatmap has 168 cells, and an hour with no video has `avg_count == null` and `days == 0`.
- FR-27: `reachable_share` matches a hand-computed value.
- FR-28: stops per hour match the seeded `stop_event` rows.
- FR-29: a bucket not covered by any video has `has_data == false` and `counts == null`. A covered bucket with no traffic has zeros.

Use the fixtures in `tests/conftest.py`: `client`, `session`, `admin_token`, `client_token`, `other_client_token`, `seeded_site`. Insert your own `Video`, `IntervalCount` and `StopEvent` rows in tests, so expected numbers are exact.

# Definition of done

The dashboard works for a client and for an admin. Wrong users get 403. "No data" is never shown as 0. All your tests and CI pass. You only edited your own files. Each PR has screenshots.
