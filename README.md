# Traffic Analytics (working name)

A computer-vision traffic analytics platform, built as a graduation project (GP1/GP2) in
Software Engineering at JUST. Our team records a location with a fixed camera. The system
detects, tracks and counts vehicles by type and pedestrians, with direction, detects vehicles
that stop near the site, and shows each client their own results on a private dashboard.
Videos are deleted after processing; only counts are kept.

| Part | Technology |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS, shadcn/ui, TanStack Query, Recharts |
| Backend | Python 3.12, FastAPI, SQLModel, Alembic, PostgreSQL |
| Computer vision | Ultralytics YOLO26, ByteTrack, OpenCV |
| Testing | pytest, Playwright, GitHub Actions |

## Run it locally (Windows, macOS or Linux)

You need: [Docker Desktop](https://www.docker.com/products/docker-desktop/),
[uv](https://docs.astral.sh/uv/), [Node.js 22+](https://nodejs.org/) and Git.

```bash
git clone https://github.com/MustafaShdouh/traffic-analytics.git
cd traffic-analytics
cp .env.example .env                 # Windows PowerShell: copy .env.example .env
docker compose up -d db              # PostgreSQL (also creates the traffic_test database)

cd backend
uv sync
uv run alembic upgrade head
uv run python -m app.scripts.seed_demo   # demo data + admin account
uv run fastapi dev app/main.py           # API: http://localhost:8000/docs

# in a second terminal
cd frontend
npm install
npm run dev                              # app: http://localhost:5173
```

Demo logins: admin `admin@example.com` / `changeme123`, clients `ahmad@demo.jo` and
`noor@demo.jo` / `demo12345`.

The processing worker needs an NVIDIA GPU and the `cv` packages (`uv sync --group cv`);
see `backend/app/worker`.

## Repository layout

| Folder | What | Owner |
|---|---|---|
| `backend/app/models.py`, `alembic/` | Database tables and migrations | Mustafa |
| `backend/app/cv/`, `backend/app/worker/` | Detection, tracking, counting, stop detection, job worker | Mustafa |
| `backend/app/api/routes/auth.py`, `core/security.py`, `api/deps.py` | Login, roles, account lock | Zaid |
| `backend/app/api/routes/{clients,sites,videos,jobs}.py` | Admin API | Adam |
| `backend/app/api/routes/dashboard.py`, `services/stats.py` | Dashboard API | Ali |
| `frontend/src/features/admin/` | Admin pages | Adam |
| `frontend/src/features/dashboard/` | Client dashboard | Ali |
| `frontend/src/auth/`, `tests/`, `.github/workflows/` | Login UI, tests, CI | Zaid |

How the parts fit together: [docs/CONTRACT.md](docs/CONTRACT.md).
Rules for contributors and AI assistants: [AGENTS.md](AGENTS.md).

## Team

Mustafa (team lead), Ali, Adam, Zaid. Supervisor: _to add_.

## License

AGPL-3.0, because Ultralytics YOLO is AGPL-3.0. See [LICENSE](LICENSE).
