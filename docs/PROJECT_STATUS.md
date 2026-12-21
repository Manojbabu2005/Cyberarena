# CyberArena — Project Status

> Statuses: NOT STARTED · IN PROGRESS · IMPLEMENTED · TESTING · VERIFIED · BLOCKED
> A feature is only marked **VERIFIED** after its tests were actually run and passed.
> Last updated: 2026-12-21 (branch `phase-2-auth-rbac`).

---

## 1. Gap analysis (inspection of 2026-12-21)

### What existed before this session

| Area | Finding |
| ---- | ------- |
| Backend | Flask app factory, dev/test/prod config, CORS/JWT/Migrate extensions, health + DB-health endpoints, a `User` model (single `role` enum column, `username`), JSON error handlers. **4 pytest tests, passing.** No migrations folder, no auth endpoints. |
| Frontend | React 18 + Vite + Redux Toolkit + React Router. Design tokens, 10 UI primitives, Public/App layouts, role-based sidebar, **all 30 page routes exist** — but most are `Placeholder` screens or render `mockPreviewData.js`. `npm run build` passes. No tests, no Vitest. |
| Auth | **Preview only.** Login/Register accept any input and dispatch `previewLoginAs("student")`. A "Demo role" dropdown in the header lets anyone become Admin — acceptable for a UI preview, unacceptable once real auth exists. |
| Infra | `docker-compose.yml` (PostgreSQL 16), `.env.example`, `.gitignore`. Docker CLI installed but the **Docker daemon was not running**, so PostgreSQL was not reachable; tests use SQLite in memory. |
| Docs | `README.md` and an informal `phase 1.md`. No `docs/` folder. No per-file documentation headers. |

### Gaps against the master specification

| # | Gap | Phase |
| - | --- | ----- |
| 1 | API responses do not follow the `{success, message, data}` envelope. | 1 |
| 2 | Production config silently falls back to insecure default secrets. | 1 / 12 |
| 3 | No Alembic migrations (`flask db` never initialised). | 1 / 9 |
| 4 | Design system lacks Tabs, Pagination, Spinner, Skeleton, EmptyState, ProgressBar, Tooltip, Dropdown, Breadcrumb, SearchBar, Avatar, Course/Lab/Challenge cards. | 1 |
| 5 | No real authentication: register, login, logout, refresh rotation, revocation, email verification, password reset. | 2 |
| 6 | Data model uses a single `role` column; spec requires `roles` + `user_roles`; no token tables, no `audit_logs`, no `profiles`. | 2 / 9 |
| 7 | No backend RBAC decorators; no admin role/status management API. | 2 |
| 8 | Frontend has no protected/role routes driven by a real session; demo role switcher grants any role. | 2 |
| 9 | No rate limiting, no input-validation library, no CSRF protection for cookie-based refresh. | 2 / 12 |
| 10 | No frontend test tooling (Vitest / React Testing Library). | 2 / 15 |
| 11 | Contact form does not submit to a backend. | 1 (deferred to Phase 4 with notifications) |
| 12 | Every LMS / CTF / Lab / Analytics feature is UI-only. | 3–8 |
| 13 | No file-level documentation headers; most `docs/*.md` files missing. | 16 |

### Architectural risks

1. **Token storage in the browser.** Storing JWTs in `localStorage` exposes them to any XSS. Decision: access token kept **in memory only**; refresh token in an **HttpOnly, SameSite=Strict cookie** scoped to `/api/v1/auth`, plus a double-submit **CSRF token**.
2. **Role changes while logged in.** A JWT is valid until it expires. Decision: each user has a `token_version`; it is embedded in every access token and bumped on role change, deactivation and password change, which instantly invalidates old access tokens.
3. **Lab isolation (Phase 6)** is the highest-risk subsystem. Docker alone is not a hostile-workload boundary. It must not be started until Phases 2–5 are solid, and will need its own threat model.
4. **SQLite in tests vs PostgreSQL in dev** can hide dialect bugs (enums, timezone-aware datetimes, case-sensitive `LIKE`). Mitigation: verify migrations against real PostgreSQL once Docker is running; add a Postgres CI job later.
5. **Email delivery.** No SMTP credentials exist. A `console` mail backend logs links locally; real delivery requires your SMTP credentials (approval needed).
6. **In-memory rate-limit storage** does not work across multiple processes. Fine for local single-process dev; Redis is required before multi-worker deployment.

### Dependencies added in Phase 2 (and why)

| Package | Side | Why |
| ------- | ---- | --- |
| `marshmallow` | backend | Declarative request validation (spec 3.2). |
| `Flask-Limiter` | backend | Rate limiting for login/register/reset (spec 12.7). |
| `vitest`, `@testing-library/react`, `@testing-library/jest-dom`, `@testing-library/user-event`, `jsdom` | frontend (dev) | Frontend test suite (spec 15). |

---

## 2. Phase tracker

| Phase | Status | Notes |
| ----- | ------ | ----- |
| 1 Foundation | IMPLEMENTED | Builds and runs. Gaps 1–3 fixed in this session; gap 4 (extra UI components) carried into later phases as needed. PostgreSQL connection not verified (Docker daemon off). |
| 2 Auth & RBAC | TESTING | See section 3. |
| 3 Learning management | NOT STARTED | |
| 4 Student dashboard | NOT STARTED | |
| 5 CTF system | NOT STARTED | |
| 6 Virtual labs | NOT STARTED | |
| 7 Instructor & admin | NOT STARTED | Admin user management API started in Phase 2. |
| 8 Gamification | NOT STARTED | |
| 9 Testing & hardening | NOT STARTED | |
| 10 Final delivery | NOT STARTED | |

---

## 3. Phase 2 — Authentication and RBAC

| Feature | Status | Evidence |
| ------- | ------ | -------- |
| roles / user_roles / profiles / token / audit tables + Alembic migration | VERIFIED (SQLite) | `db upgrade`, `db check` (no drift), `db downgrade base` all succeed; roles seeded |
| Registration (Student only, scrypt hash, role field rejected) | VERIFIED | test_auth_registration.py, Register.test.jsx |
| Email verification (hashed, 24 h, single use, resend invalidates old) | VERIFIED | test_auth_registration.py; manual E2E via console mail |
| Login, remember-session policy, generic errors, timing equalisation | VERIFIED | test_auth_sessions.py, Login.test.jsx |
| Access token 15 min with token_version | VERIFIED | role change / password reset invalidate old tokens (tests + E2E) |
| Refresh rotation, reuse detection, race grace window | VERIFIED | test_auth_sessions.py |
| CSRF double-submit on refresh/logout | VERIFIED | tests + E2E (403 without header) |
| Logout / revocation | VERIFIED | test_logout_revokes_refresh_token |
| Forgot / reset password (30 min, single use) | VERIFIED | test_auth_passwords.py |
| Change password, list / revoke sessions | VERIFIED | tests; Settings page UI built |
| Backend RBAC decorators | VERIFIED | test_rbac_admin.py (403 for student/instructor, 401 anonymous) |
| Admin: list/search users, roles, activate/deactivate, last-admin policy | VERIFIED | test_rbac_admin.py; UI checked in browser |
| Rate limiting on auth endpoints | VERIFIED | test_rate_limit.py (429 on 11th login/min) |
| Audit logging of auth/admin events | VERIFIED | admin user-detail history shows events |
| Production rejects insecure secrets | VERIFIED | test_config.py |
| Frontend: in-memory token, silent single-flight refresh, session restore | VERIFIED | apiClient.test.js; E2E reload keeps session |
| Frontend: ProtectedRoute + role guards, workspace switcher limited to real roles | VERIFIED | ProtectedRoute.test.jsx, navConfig.test.js |
| Admin User Management page (real API) | IMPLEMENTED | Checked manually in browser; no automated UI test yet |
| Settings: change password + sessions UI | IMPLEMENTED | Backend verified; UI not covered by automated tests |
| PostgreSQL verification of migrations and flows | BLOCKED | Docker Desktop daemon not running on this machine |
| Real e-mail delivery (SMTP) | BLOCKED | Needs SMTP credentials and your approval |

**Phase 2 overall: TESTING** — every automated acceptance test passes; it
becomes VERIFIED once the migration and an E2E login run against PostgreSQL.

### Files created
`backend/app/{cli.py, utils/*, security/*, schemas/*, api/auth/*, api/admin/*,
models/tokens.py, models/audit_log.py, services/{auth,token,mail,audit,user_admin}_service.py}`,
`backend/migrations/**`, `backend/tests/{test_config, test_auth_registration,
test_auth_sessions, test_auth_passwords, test_rbac_admin, test_rate_limit}.py`,
`frontend/src/{services/authService.js, services/adminService.js,
components/auth/ProtectedRoute.jsx, components/ui/Spinner.*, pages/auth/VerifyEmail.jsx,
pages/admin/UserManagement.css, utils/formErrors.js, test/*}` and 6 frontend test files,
`docs/{PROJECT_STATUS, AUTHENTICATION_AND_RBAC, API_DOCUMENTATION, DEVELOPMENT_SETUP, LEARNING_PROGRESS}.md`.

### Files modified
Backend: `__init__.py, config.py, extensions.py, errors.py, api/__init__.py, api/health.py,
models/__init__.py, models/user.py, requirements.txt, tests/conftest.py, tests/test_health.py`.
Frontend: `App.jsx, main.jsx, vite.config.js, package.json, services/apiClient.js,
services/healthService.js, store/index.js, store/slices/authSlice.js, components/layout/{AppHeader,
AppLayout, Sidebar, navConfig}, components/ui/index.js, pages/auth/{Login, Register,
ForgotPassword, ResetPassword, AuthShell.css}, pages/admin/UserManagement.jsx,
pages/student/Settings.jsx, styles/global.css`.

### Breaking changes
* Every API response now uses the `{success, message, data}` envelope.
* `users.role` and `users.username` were replaced by `roles`/`user_roles`
  (no database had been migrated before, so no data is affected).
* The "Demo role" switcher is gone; roles come only from the backend.

---

## 4. Test report (2026-12-21)

| Suite | Command | Result |
| ----- | ------- | ------ |
| Backend (pytest, SQLite in memory) | `.venv\Scripts\python.exe -m pytest -q` | **58 passed** |
| Frontend (Vitest + RTL, jsdom) | `npm test` | **21 passed** (6 files) |
| Frontend build | `npm run build` | success |
| Migration | `flask db upgrade / check / downgrade base` on SQLite | success, no drift |
| Manual end-to-end | Flask + Vite proxy + SQLite file DB; curl and in-app browser | register → blocked until verified → verify via console link → login → cookies HttpOnly/Strict → student gets 403 on admin API → refresh fails without CSRF, succeeds with it → admin promotes student → student's old token rejected → admin UI login, page reload restores session, user list and history render |

Not yet tested: PostgreSQL, concurrency/load, accessibility audit, admin and
settings UI automated tests.

---

## 5. Next recommended task

1. Start Docker Desktop, run `docker compose up -d postgres`, `flask --app run db upgrade`,
   and repeat the E2E login flow against PostgreSQL → mark Phase 2 VERIFIED.
2. Phase 3 — Learning management: `learning_paths, path_courses, courses, modules,
   lessons, lesson_resources, quizzes, questions, quiz_options, quiz_attempts,
   enrollments, lesson_progress`; public catalogue + course details from the API;
   enrolment; learning workspace with progress; quizzes that never expose answers
   before submission. Replace `mockPreviewData.js` usage on catalogue pages.
