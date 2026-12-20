# Member Brief: Zaid

Login, roles, account lock (F1) and the test suite · for Zaid's AI assistant · v1.0, 20 Dec 2026


# How to use this brief

Give your AI assistant three things: this brief, `docs/CONTRACT.md` and `AGENTS.md` (both in the repo). The contract is the law. This brief says which part of it is yours and what "done" means.

**Start prompt you can paste:**

> You are helping Zaid build login security (feature F1) and own the test suite of the traffic-analytics repo. Read AGENTS.md, docs/CONTRACT.md and this brief first. Only edit the files listed under "Your files". Work in small steps, one pull request at a time, in the order under "Your PRs". After each step, run the tests.

# Your part in one paragraph

Login already works in the skeleton. Your job is to make it secure and to prove it.

You add the account lock: 5 failed tries locks the account for 15 minutes. You make the login page show clear messages. You also own the tests that prove the rule the committee will ask about most: **a client can never see another client's data, and a client can never use admin features**. On top of that, you own the shared test setup, the browser (Playwright) tests and the CI pipeline. Your tests are the evidence for report Chapter 5.

# Your requirements (approved Chapter 2)

| ID | Requirement |
|---|---|
| FR-1 | The system shall require a valid email and password before showing any page but the login page. |
| FR-2 | The system shall allow only the Admin to create Client accounts. |
| NFR-1 | The system shall store passwords only as salted bcrypt or Argon2 hashes. |
| NFR-2 | The server shall reject each Client request for another client's data with HTTP 403 (checked by automated tests). |
| NFR-3 | If 5 logins to one account fail in a row, then the system shall lock it for 15 minutes. |

# Your files

| File | What goes in it |
|---|---|
| `backend/app/api/routes/auth.py` | Login with the account lock (contract 5.2) |
| `backend/app/core/security.py`, `backend/app/api/deps.py` | Already working: review, keep signatures exactly as in contract 6.1 and 6.2 |
| `backend/app/schemas/auth.py` | Auth models |
| `backend/tests/conftest.py` | Shared fixtures (others rely on the names: keep them) |
| `backend/tests/api/test_auth.py`, `backend/tests/api/test_security.py` | Your tests |
| `frontend/src/auth/**` | `LoginPage`, `AuthProvider`, `context.ts`, `useAuth`, `RequireRole` |
| `frontend/tests/e2e/**`, `frontend/playwright.config.ts` | Browser tests |
| `.github/workflows/ci.yml` | CI |

Don't edit anything else. Ask Mustafa through an issue if you need a database or package change. The lock columns `failed_login_count` and `locked_until` already exist on `user`.

# Exact behaviour of the lock (NFR-3, contract 5.2)

1. Unknown email: 400 "Incorrect email or password". Nothing is counted.
2. Known email, `locked_until` in the future: **423** "Account locked until 2027-01-03T10:15:00Z" (UTC ISO). The password is not even checked.
3. Known email, wrong password: increment `failed_login_count`. If it reaches `settings.LOGIN_MAX_FAILURES` (5), set `locked_until = now + LOGIN_LOCK_MINUTES` (15) and return 423. Otherwise return 400 "Incorrect email or password".
4. Correct password: reset `failed_login_count = 0` and `locked_until = None`, then return the token. An inactive user gets 400 "Inactive user".
5. After the lock expires, the next attempt is judged normally, with the counter starting from 0.

Make the time testable: use one helper for "now", so tests can move the clock with `monkeypatch`. Don't use `sleep`.

# The security test matrix (NFR-2, FR-2)

Write `test_security.py` as **parametrized** tests over every endpoint in contract section 5:

- Every endpoint except login gives **401** with no token.
- Every admin endpoint (5.3, 5.4, 5.6 token) gives **403** for a client user.
- Every dashboard endpoint (5.5) for client A's site gives **403** for client B, and **403** for client A when the site is unpublished.
- `POST /clients/{id}/users` as a client gives 403 (FR-2).

Adam's and Ali's endpoints arrive over the next days. Write the full list now, and skip an entry automatically while its route doesn't exist yet. Check `app.routes` for the path and method. Then the matrix fills in by itself as their PRs are merged. That way the test never blocks them, and it starts protecting each endpoint the day it lands.

# Frontend

- `LoginPage`: show the API's `detail` message for 400 and for 423 (lock with the unlock time in Amman time).
- `RequireRole`: already redirects. Make sure a client typing `/admin/...` lands on `/dashboard`, and a logged-out user lands on `/login`.
- Playwright tests (`npm run test:e2e`, with the backend + `seed_demo` + `npm run dev` running):
  1. admin login goes to `/admin/clients`
  2. client login goes to `/dashboard`
  3. client opening `/admin/clients` is sent away
  4. a logged-out user opening `/dashboard` goes to `/login`
  5. wrong password shows an error
  6. once Ali's page exists, `noor@demo.jo` opening Ahmad's site URL sees an error, not data
- First time: `npx playwright install chromium`.

# CI and test conventions

- CI already runs ruff, pytest (with coverage) and the frontend build and lint on every PR. Keep it green. Add the coverage percentage to the job summary.
- Help the others when their PR fails CI. Mustafa merges only green PRs.
- Each test docstring starts with the requirement ID. Write the test-case table for report Chapter 5 (TC-01…TC-10: ID, feature, input, expected, actual, result, link to the test) from your tests by 4 January.

# Your PRs (order and dates)

| # | Branch | Content | Target |
|---|---|---|---|
| 1 | `zaid/f1-account-lock` | Lock logic in `auth.py` + `test_auth.py` (all 5 cases above, NFR-1 hash check) | **27 Dec** (first rough PR) |
| 2 | `zaid/f1-security-matrix` | `test_security.py` parametrized matrix with auto-skip | 29 Dec |
| 3 | `zaid/f1-login-ui-e2e` | Login page messages, `RequireRole` checks, Playwright tests 1–5 | 31 Dec |
| 4 | `zaid/tests-ci-polish` | Playwright test 6, coverage summary, fixes, Chapter 5 test table draft | **2 Jan** (review-ready) |

# Definition of done

Five wrong passwords lock an account for 15 minutes and the UI says so. Every endpoint in the contract is covered by the 401/403 matrix. Playwright tests pass locally. CI is green. You only edited your own files.
