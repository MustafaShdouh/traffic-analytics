# Rules for AI coding assistants

This repo is built by four students, each with their own AI assistant. These rules keep the
four parts compatible. The full rules, names and API shapes are in
[docs/CONTRACT.md](docs/CONTRACT.md). Read it before writing code. Your human will also give
you their member brief from `docs/members/`.

1. Only create or edit files that docs/CONTRACT.md section 3 assigns to your member. If you
   need a change anywhere else, stop and tell the human to open a GitHub issue labelled
   `contract`.
2. Never edit `backend/app/models.py`, `backend/alembic/`, `backend/pyproject.toml`,
   `frontend/package.json`, or the generated client `frontend/src/client/`.
3. Use the names, paths, enum values, JSON shapes and status codes from the contract exactly.
   Don't rename, "improve" or add fields to a shared interface.
4. Use the shared helpers (contract section 6): `SessionDep`, `CurrentUser`, `AdminUser`,
   `get_site_for_viewer`, `get_site_for_admin`, `save_upload`, `probe_video`,
   `first_frame_jpeg`, `enqueue_job`, `useAuth`, `RequireRole`. Don't write your own versions.
5. Every endpoint and every piece of logic gets at least one pytest test. The test docstring
   starts with the requirement ID, e.g. `"""FR-24: client sees only own published sites."""`.
6. If the contract and a member brief disagree, the contract wins. If something isn't
   covered, ask the human. Don't guess.

## Commands

```bash
# backend (from backend/)
uv sync                              # install (no GPU packages)
uv run alembic upgrade head          # create/upgrade tables
uv run python -m app.scripts.seed_demo
uv run fastapi dev app/main.py       # API on :8000, docs at /docs
uv run pytest -m "not gpu"           # tests (uses the traffic_test database)
uv run ruff check app tests && uv run ruff format app tests

# frontend (from frontend/)
npm install
npm run dev                          # regenerates src/client, serves on :5173
npm run build && npm run lint
```

## Conventions

- Backend: FastAPI routers in `app/api/routes/<area>.py`, request/response models in
  `app/schemas/<area>.py`, queries in `app/services/`. Python 3.12, type hints everywhere,
  line length 100.
- Frontend: pages and components in your `src/features/<area>/` folder, call the API only
  through the generated functions in `@/client` with TanStack Query, UI from
  `@/components/ui` (add more with `npx shadcn@latest add <name>`), Tailwind for styling.
  Show times in Asia/Amman with `@/lib/time`.
- Git: branch `<name>/<feature>-<short>`, commits start with the feature (`F7: ...`), one
  feature slice per PR, fill in the PR template. Only Mustafa merges into `main`.
