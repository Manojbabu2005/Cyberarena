# CyberArena — Project Status

> Statuses: NOT STARTED · IN PROGRESS · IMPLEMENTED · TESTING · VERIFIED · BLOCKED
> A feature is only marked **VERIFIED** after its tests were actually run and passed.
> Last updated: 2026-12-24 (branch `phase-10-final-delivery`).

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
| 1 Foundation | IMPLEMENTED | Builds and runs. Gaps 1–3 fixed; gap 4 (extra UI components) carried into later phases as needed. PostgreSQL connection verified 2026-12-23. |
| 2 Auth & RBAC | VERIFIED | See section 3. Tests, migration and API flows pass on PostgreSQL 16. Real e-mail (SMTP) still blocked. |
| 3 Learning management | VERIFIED | See section 3b. PostgreSQL run done. Authoring screens added in Phase 7. |
| 4 Student dashboard | VERIFIED | See section 3c. PostgreSQL run done. |
| 5 CTF system | VERIFIED | See section 3d. PostgreSQL run done, including admin review through the API; the admin review screen has automated tests but was not clicked through. |
| 6 Virtual labs | VERIFIED | See section 3e. Acceptance tests (ownership, isolation) pass against real Docker containers, in the browser and on PostgreSQL. No load test. |
| 7 Instructor & admin | VERIFIED | See section 3f. Role permissions and the content workflow tested by automated tests and in the browser. |
| 8 Gamification | VERIFIED | See section 3g. Awards and statistics come from saved events only; tested on SQLite, PostgreSQL and in the browser. |
| 9 Testing & hardening | VERIFIED | See section 3h, `SECURITY_REVIEW.md` and `TESTING_REPORT.md`. For local use; not ready for the public internet. |
| 10 Final delivery | VERIFIED | See section 3i and "Known limitations" (section 5). Local use only; nothing deployed. |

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
| Admin User Management page (real API) | VERIFIED | `Admin.test.jsx` (Phase 7), browser |
| Settings: change password + sessions UI | IMPLEMENTED | Backend verified; UI not covered by automated tests |
| PostgreSQL verification of migrations and flows | VERIFIED | Section 4, PostgreSQL report |
| Real e-mail delivery (SMTP) | BLOCKED | Needs SMTP credentials and your approval |

**Phase 2 overall: VERIFIED** (2026-12-23), except real e-mail delivery.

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

## 3b. Phase 3 — Learning management

Guide: `docs/LEARNING_MANAGEMENT.md`. API: `docs/API_DOCUMENTATION.md` (Catalogue, Learning, Authoring).

| Feature | Status | Evidence |
| ------- | ------ | -------- |
| LMS schema (15 tables) + migration `db8866fe5479` | TESTING | upgrade / `db check` / downgrade on SQLite |
| Public catalogue: search, category, difficulty, sort, pagination | TESTING | `test_catalog.py`, browser |
| Course details + syllabus (no lesson bodies leaked) | TESTING | `test_catalog.py`, `CourseDetails.test.jsx`, browser |
| Learning paths list/detail, path enrolment | TESTING | `test_learning.py`, browser |
| Enrolment (idempotent), not-enrolled 403, unpublished 404, staff preview | TESTING | `test_learning.py` |
| Learning workspace: Markdown, video embed, resources, prev/next, mark complete | TESTING | `test_learning.py`, `Markdown.test.jsx`, browser |
| Progress + resume + course completion | TESTING | `test_learning.py`, `test_quizzes.py`, browser |
| Quizzes: server grading, no answers before submit, reveal rules, max attempts, auto-complete | TESTING | `test_quizzes.py`, `QuizPanel.test.jsx`, browser |
| Authoring API: ownership, review workflow, locking, quiz/URL validation, admin-only paths/categories | TESTING | `test_authoring.py` (no UI yet — Phase 7) |
| `seed-sample-content` CLI (2 courses, 1 path, idempotent) | TESTING | run twice on scratch DB |
| Home page featured paths/courses from the API | IMPLEMENTED | browser |

Still on mock preview data (their own phases): Dashboard activity (Phase 4),
Practice Labs (Phase 6), Pricing.

### Dependencies added in Phase 3

| Package | Why |
| ------- | --- |
| `react-markdown` 9, `remark-gfm` 4 | Render lesson Markdown (incl. tables) as React elements without `dangerouslySetInnerHTML`; raw HTML is ignored, which prevents XSS from lesson content. Adds ~50 kB gzip to the bundle; can be code-split later. |

### Decisions

* Explanations of wrong quiz answers are hidden until the learner passes or
  runs out of attempts (found during manual testing: explanations restate the answer).
* Progress percentages are computed from `lesson_progress`, never stored.
* Instructors get `404` (not `403`) for other instructors' courses.
* Vitest `testTimeout` raised to 15 s: one run under heavy load timed out at the 5 s default.

## 3c. Phase 4 — Student dashboard

Guide: `docs/STUDENT_DASHBOARD.md`. API: `docs/API_DOCUMENTATION.md` ("Me").

| Feature | Status | Evidence |
| ------- | ------ | -------- |
| Migration `0839539a1e38` (notifications table, profile privacy + preference columns) | TESTING | upgrade / `db check` / downgrade; upgrade of the populated Phase 3 E2E database |
| Dashboard statistics, course progress, 14-day activity, streaks (learner's time zone), recent activity, recommendations | TESTING | `test_dashboard.py`, `Dashboard.test.jsx`, browser |
| Notification subsystem: events, read/unread, history, delete, preferences, ownership | TESTING | `test_notifications.py`, `NotificationBell.test.jsx`, browser |
| My Profile: name, bio, skills, statistics, completed courses | TESTING | `test_profile.py`, `MyProfile.test.jsx`, browser |
| Profile picture upload (content-type sniffing, size limit, random names, safe serving) | TESTING | `test_profile.py`, browser upload |
| Settings: notification preferences, privacy flags (session management from Phase 2) | TESTING | `test_notifications.py`, `test_profile.py`, browser |
| Labs / challenges / points / achievements on the dashboard | VERIFIED | added in Phases 5, 6 and 8 |
| Public profile pages, leaderboard honouring privacy flags | VERIFIED | Phases 5 and 8 |
| E-mail or real-time delivery of notifications | NOT STARTED | in-app polling only |

No new dependencies in Phase 4.

### Decisions

* Notifications are written in the same transaction as the event.
* "Account and security" notifications are mandatory; "each completed lesson" is opt-in.
* Avatars: magic-byte detection, 512 kB, no SVG, random names, `nosniff` + CSP on serving; not re-encoded (documented limitation).
* Profiles are private by default.
* Wording found during browser testing: the "Public profile" hint no longer
  claims others can already see profiles.

## 3d. Phase 5 — CTF system

Guide: `docs/CTF_SYSTEM_GUIDE.md`. API: `docs/API_DOCUMENTATION.md` ("CTF", "Challenge management").

| Feature | Status | Evidence |
| ------- | ------ | -------- |
| Migration `f05585e7c568` (challenges, challenge_hints, hint_unlocks, challenge_submissions, points_transactions) | TESTING | upgrade / `db check` / downgrade on fresh SQLite; upgrade of the Phase 4 E2E database |
| Challenge categories (7 from spec 8.1), difficulty, points, Markdown descriptions | TESTING | `test_ctf.py`, browser |
| Flag validation: scrypt hash, never returned, normalisation, case sensitivity | TESTING | `test_ctf.py`, `test_ctf_manage.py` (responses and audit log searched for the flag) |
| Hints with point costs, unlock records, free after solving | TESTING | `test_ctf.py`, `Ctf.test.jsx`, browser |
| Submission history (right and wrong), per-user rate limit | TESTING | `test_ctf.py` incl. 429 test with limiter enabled |
| Points ledger, one award per solve (DB constraint), staff/authors never score | TESTING | `test_ctf.py` |
| Leaderboard: all time / last 7 days, tie-break, privacy flag | TESTING | `test_ctf.py`, `Ctf.test.jsx`, browser |
| Challenge management UI + API: create/edit, write-only flag, hints, submit → review → publish / reject / unpublish, archive, stats, recent submissions | TESTING | `test_ctf_manage.py`, `ChallengeManagement.test.jsx`, browser (instructor side) |
| Dashboard CTF card and "challenge solved" activity / notification | TESTING | `test_ctf.py`, `Dashboard.test.jsx`, browser |
| Sample challenges (`seed-sample-content`) | TESTING | seeded into the E2E database and solved in the browser |
| Levels, badges, achievements, certificates | VERIFIED | Phase 8, section 3g |
| Dynamic / lab-generated flags, team events | NOT STARTED | Phase 6+ |

No new dependencies in Phase 5 (flags use werkzeug's hashing, already used for passwords).

### Decisions

* Flags are hashed like passwords; correct answers are never stored as text.
* Points only through the append-only `points_transactions` ledger with a unique constraint.
* Only students score; staff and authors can test.
* Weekly leaderboard = rolling 7 days.
* Hidden learners take no rank on others' leaderboards.
* Sample challenge flags are computed from the puzzle data, not written in the seed file.

### Fixed during Phase 5 testing

* Creating a challenge without a flag failed (case-sensitivity default not set before flush) — found by `test_ctf_manage.py`.
* Challenge editor crashed in the moment between "create" and loading the new challenge — found by `ChallengeManagement.test.jsx`.
* 375 px layout: the challenge page overflowed (grid column `1fr` → `minmax(0, 1fr)`), and the instructor header was 9 px too wide.
* **Pre-existing since Phase 1:** on screens ≤ 900 px the app sidebar never hid and covered every page; the menu button had nothing to open. It is now an off-canvas drawer (`Sidebar.css`). Earlier "no horizontal overflow" checks did not catch it because the sidebar is fixed-position.

## 3e. Phase 6 — Virtual labs

Guide: `docs/VIRTUAL_LAB_ARCHITECTURE.md`. API: `docs/API_DOCUMENTATION.md` ("Virtual labs", "Lab management").
Runtime decision (approved 2026-12-23): local Docker, no cloud.

| Feature | Status | Evidence |
| ------- | ------ | -------- |
| Migration `88c14b46c8ae` (7 tables) | TESTING | upgrade / `db check` / downgrade on SQLite |
| Container isolation, limits, cleanup | TESTING | `test_lab_docker.py` (12 tests on real containers) |
| Session lifecycle, ownership, one lab per user, cap, expiry, sweeper | TESTING | `test_labs.py`, browser |
| Terminal gateway: one-time tickets, origin check, disconnection | TESTING | `test_lab_terminal.py` (real WebSockets), `LabTerminal.test.jsx`, browser |
| Tasks: fixed answers, per-session flags, hints, points once | TESTING | `test_labs.py`, browser |
| Pages 15, 21–24 and 28, dashboard card | TESTING | `Labs.test.jsx`, `LabManagement.test.jsx`, browser |
| Lab management API and review workflow | TESTING | `test_lab_manage.py`, browser (admin side) |
| Sample labs: Linux files, SSH logs, private network | TESTING | seeded; the network lab was solved in the browser |
| Labs for the other categories of spec 7.1 | NOT STARTED | categories exist; content can be added step by step |
| CTF challenges linked to labs | NOT STARTED | |
| Stronger isolation (VMs), load test | NOT STARTED | needed before any public use |

### Fixed during Phase 6 testing

* The WebSocket library allows only same-host origins by default, which would refuse browsers behind the Vite proxy; it now uses `CORS_ORIGINS`.
* After closing a terminal the web server wrote an HTTP response into the WebSocket ("Invalid frame header" in the browser console).
* Last terminal column was cut off.
* `run.py` listened on all network interfaces with the debugger on (since Phase 1). It now listens on `127.0.0.1`; `BACKEND_HOST` changes that.

## 3f. Phase 7 — Instructor and admin

Guide: `docs/INSTRUCTOR_AND_ADMIN_GUIDE.md`. API: `docs/API_DOCUMENTATION.md` ("Authoring", "Analytics").
No new dependencies and no database migration.

| Feature | Status | Evidence |
| ------- | ------ | -------- |
| Course, module, lesson and quiz editor; order; preview | VERIFIED | `CourseManagement.test.jsx`, `structure.test.js`, `test_authoring_phase7.py`, browser |
| Lesson files: type by content, 5 MB, removed with the lesson | VERIFIED | `test_authoring_phase7.py`, browser (image) |
| Review workflow: submit, request changes, approve, unpublish, history, notifications with links | VERIFIED | `test_authoring.py`, `CourseManagement.test.jsx`; browser: submit, request changes |
| Learning paths, categories, assigning an instructor (admin) | VERIFIED | `Admin.test.jsx`, `test_authoring_phase7.py`; browser: list only |
| Instructor dashboard, course analytics, student progress | VERIFIED | `test_analytics.py`, `Admin.test.jsx`, browser |
| Admin dashboard with review queue | VERIFIED | `test_analytics.py`, `Admin.test.jsx`, browser |
| Seven reports, CSV download, audit log | VERIFIED | `test_analytics.py`, `Admin.test.jsx`, browser (the download itself was not clicked) |
| Two admins cannot remove each other; simultaneous approvals and quiz saves count once | VERIFIED (PostgreSQL) | `test_concurrency.py` (the same lock also covers edit-while-submitting, which has no test of its own) |
| Platform settings, PDF reports | NOT STARTED | not part of this phase (announcements: Phase 8) |

Lab and challenge authoring were finished in Phases 5 and 6. All preview data
except the example price plans was removed.

### Phase 7 report (2026-12-24)

| Suite | Result |
| ----- | ------ |
| Backend, all tests on SQLite | **203 passed**, 20 skipped (need Docker or PostgreSQL) |
| The skipped tests | run separately: 30 lab tests with real containers and 9 race tests on PostgreSQL 16, **all passed** |
| Analytics, authoring and role tests on PostgreSQL 16 | **37 passed**; the rest of the suite was not repeated there |
| Frontend | **87 passed** (22 files), build successful |
| Browser | instructor: course → module → lessons → reorder → text, image, quiz → preview → submit → locked. Admin: notification, queue, refusal without a note, request changes. Then dashboards, reports, audit log, student progress; 375 px without overflow; no console errors |

In the browser run the approval and the learners' activity were sent through the API.

## 3g. Phase 8 — Gamification

Guide: `docs/GAMIFICATION_GUIDE.md`. API: `docs/API_DOCUMENTATION.md` ("Achievements, certificates, announcements").
Migration `00dacf0aeb7b`. No new dependencies.

| Feature | Status | Evidence |
| ------- | ------ | -------- |
| 16 standard badges, bonus points in the ledger, pop-up | VERIFIED | `test_gamification.py`, `Gamification.test.jsx`, browser |
| Levels, streaks in the learner's time zone, dashboard card | VERIFIED | `test_gamification.py`, `test_dashboard.py`, browser |
| Certificates: automatic, public check, print | VERIFIED | `test_gamification.py`, browser, printed to PDF with Chrome (one A4 page) |
| Badge and certificate administration | VERIFIED | `GamificationAdmin.test.jsx`, `test_gamification.py`; browser: lists only |
| Announcements for everyone, a role or a course | VERIFIED | `test_announcements.py`, `GamificationAdmin.test.jsx`; browser: admin publishes to everyone |
| Notification preferences for the new categories | VERIFIED | `test_announcements.py` |
| Public learner profiles | VERIFIED | `test_gamification.py`, browser |
| My analytics, retention and achievements report | VERIFIED | `test_gamification.py`, `test_analytics.py`, browser (retention, my analytics) |
| Parallel requests award each badge, certificate and announcement once | VERIFIED (PostgreSQL) | `test_concurrency.py` |
| E-mail delivery of announcements; correcting a name on a certificate | NOT STARTED | |

### Phase 8 report (2026-12-24)

| Suite | Result |
| ----- | ------ |
| Backend, all tests on SQLite | **224 passed**, 21 skipped (need Docker or PostgreSQL) |
| PostgreSQL 16 | 10 race tests and the 21 new Phase 8 tests **passed**; the rest of the suite was not repeated there |
| Migration on PostgreSQL 16 | up, drift check, down, up again: success, no drift |
| Lab tests with real containers | **25 passed** when run alone. While other suites ran at the same time, `test_container_ends_by_itself` failed because its container lives only 4 seconds; it now gets 10 and passed again |
| Frontend | **102 passed** (24 files), build successful |
| Browser | learner: enrol → lesson → badge pop-up → achievements → leaderboard → public profile → analytics. Admin: publish an announcement, badges, certificates, retention. Certificate check. 15 pages at 375 px without overflow |

Fixed during testing: the printed certificate ran onto a second page.

Not clicked in the browser: creating a badge, revoking a certificate, publishing as an instructor (covered by automated tests).

Removed: `Placeholder.jsx` and `PlaceholderSection`, because no page is a placeholder any more.

## 3h. Phase 9 — Testing and hardening

| Feature | Status | Verified by |
| ------- | ------ | ----------- |
| Every API route checked for login, role and malformed input | VERIFIED | `test_security.py` |
| Login limit per account, default limit per IP, security headers | VERIFIED | `test_security.py` |
| Wrong `FLASK_ENV` refused, no debugger in production | VERIFIED | `test_config.py` (environment); the debugger rule was only read in the code |
| Dependencies without known vulnerabilities | VERIFIED | `pip-audit`, `npm audit` |
| Content Security Policy in the production build | VERIFIED | browser: 14 pages and the lab terminal |
| Speed with 100 learners | VERIFIED | `tools/load_test.py`, `test_query_count.py` |
| Simultaneous lab starts fill all places | VERIFIED (PostgreSQL, real containers) | `test_concurrency.py`, measurement |
| Page not found, crash screen, page titles, focus | VERIFIED | `App.test.jsx`, browser |
| Accessibility | VERIFIED (automatic checks) | axe-core, `accessibility.test.jsx`; no screen reader used |
| Whole backend suite on PostgreSQL | VERIFIED | see `TESTING_REPORT.md` |

### Dependencies changed

| Package | Why |
| ------- | --- |
| Flask 3.1.3, Flask-CORS 6.0.2, python-dotenv 1.2.2, pytest 9.0.3 | Security fixes |
| react-router-dom 7, vite 8, vitest 5, @vitejs/plugin-react 6, jsdom 31 | Security fixes exist only in these major versions. Needs Node.js 22.22+ or 24.15+ |
| axe-core 4 (new, development only) | Finds accessibility problems in tests; not part of the website |

### Phase 9 report (2026-12-24)

| Suite | Result |
| ----- | ------ |
| Backend on SQLite | **253 passed**, 10 skipped (they need PostgreSQL) |
| Backend on PostgreSQL 16, the whole suite | **263 passed**. After the last lab fix the lab and concurrency tests (45) were repeated, the rest was not |
| Lab isolation with real containers (`test_lab_docker.py`) | **12 passed** |
| Frontend | **119 passed** (26 files), build successful |

Speed, labs, accessibility and everything that was *not* tested: [TESTING_REPORT.md](TESTING_REPORT.md).

## 3i. Phase 10 — Final delivery

The comparison with the specification showed that some public pages only *looked* finished.

| Feature | Status | Verified by |
| ------- | ------ | ----------- |
| Contact form that really stores messages; admin inbox | VERIFIED | `test_contact.py`, `PublicPages.test.jsx`, browser. Before, it said "received" and threw the message away |
| Home page: counted numbers, categories, reasons, labelled sample stories | VERIFIED | same tests, browser. Before, the numbers were invented |
| Pricing: free, no invented plans | VERIFIED | same tests, browser |
| About: vision, philosophy, objectives, method; footer without placeholder links | VERIFIED | browser |
| Notification when a lab ends because of time | VERIFIED | `test_contact.py`, browser session with a real container |
| The frontend reads the `.env` in the project folder | VERIFIED | fresh installation on other ports |
| Ten missing guides, headers in 61 files | VERIFIED | `test_documentation.py` checks headers, routes, settings, links |
| Fresh installation; backup and restore | VERIFIED | [TESTING_REPORT](TESTING_REPORT.md) section 1 |
| Deployment, monitoring | NOT STARTED | Plan only, in [COMPLETE_ARCHITECTURE](COMPLETE_ARCHITECTURE.md) section 6 |

Migration `c4a1d7e20b95` (table `contact_messages`). No new dependencies.
Removed: `mockPreviewData.js`, the last file with invented data.

Test results: [TESTING_REPORT.md](TESTING_REPORT.md) section 1. No test failed in the final run.

Not clicked in the browser: deleting a contact message (covered by automated tests).
Not repeated in this phase: the load test and the accessibility check of unchanged pages.

## 4. Test report: PostgreSQL 16 (2026-12-23, Phases 1–6)

The feature tables above show the status at the end of each phase; this run
completes the "PostgreSQL pending" items.

| Check | Result |
| ----- | ------ |
| Migrations: up, drift check, down to empty, up again | success, no drift |
| Backend suite on PostgreSQL | **208 passed** (201 + 7 new in `test_concurrency.py`) |
| Real server on the migrated database, over HTTP: register, verify, login, refresh, enrol, lessons, quizzes, flags, hints, leaderboard, dashboard, admin review, Docker lab | all passed, no server errors |
| The same request sent 4–6 times at once | failed at first, passes after the fixes below |

Fixed (none of these were visible on SQLite):

* **Security:** simultaneous refreshes with one refresh token each got a new session, so reuse of a stolen token could go unnoticed. The token row is now locked: exactly one succeeds. One-time e-mail links are locked the same way.
* Double clicks on enrol, path enrol, lesson complete and quiz submit could return a 500 error.
* Parallel quiz submissions were not checked against each other, so the attempt limit could be exceeded.
* Registering one address twice at the same moment returned 500; now 409.

Not covered: the browser screens were checked on SQLite only (same API), and there was no load test.

### Phase 6 report (2026-12-23)

| Suite | Result |
| ----- | ------ |
| Backend (pytest; SQLite, 12 tests with real Docker containers) | **201 passed** (142 earlier + 59 Phase 6) |
| Frontend (Vitest) | **66 passed** (18 files) |
| Frontend build | success (chunk-size warning only) |
| Browser with real Docker | student: catalogue → start → terminal commands → reset → wrong and right answers (+50 points) → network view → finish (100 %) → results and dashboard; backend restarted during a lab → reconnect works; no containers or networks left; 375 px width; admin: list, unpublish, publish, save |

Not tested: many simultaneous users, creating a lab in the browser as an instructor (covered by automated tests).

### Phase 5 report (2026-12-22)

| Suite | Command | Result |
| ----- | ------- | ------ |
| Backend (pytest, SQLite in memory) | `.venv\Scripts\python.exe -m pytest -q` | **142 passed** (122 earlier + 20 Phase 5) |
| Frontend (Vitest + RTL, jsdom) | `npm test` | **51 passed** (15 files). One earlier full run had a single failure in the dashboard empty-state test that passed alone and in three later full runs — treated as a timing flake, to watch. |
| Frontend build | `npm run build` | success (chunk-size warning only) |
| Phase 5 migration | upgrade / check / downgrade on fresh SQLite; upgrade of the Phase 4 E2E database | success, no drift |
| Manual end-to-end (Phase 5) | Flask + Vite + Phase 4 SQLite data + sample challenges, in-app browser | student: list with summary and category counts → "Who is knocking?" → wrong flag recorded → hint asks for confirmation, unlocks → correct flag awards 100 − 20 = 80 points, bell updates → same flag again: "already solved", still 80 → leaderboard #1 with 80 → dashboard CTF card and recent activity. Instructor: list with stats → create challenge with flag (flag never shown afterwards) → add hint → submit for review → form locks. 375 px: CTF list, challenge, leaderboard, editor without overflow; mobile drawer opens and closes. **Not done in the browser:** admin approve/reject (no admin account in the E2E database; covered by `test_ctf_manage.py`). |

### Phase 4 report (2026-12-22)

| Suite | Command | Result |
| ----- | ------- | ------ |
| Backend (pytest, SQLite in memory) | `.venv\Scripts\python.exe -m pytest -q` | **122 passed** (96 earlier + 26 Phase 4) |
| Frontend (Vitest + RTL, jsdom) | `npm test` | **43 passed** (13 files) |
| Frontend build | `npm run build` | success (chunk-size warning only) |
| Phase 4 migration | upgrade / check / downgrade on fresh SQLite; upgrade of the Phase 3 E2E database | success, no drift |
| Manual end-to-end (Phase 4) | Flask + Vite + Phase 3 SQLite data, in-app browser | dashboard shows real Phase 3 progress (25 %, 2 lessons, quiz 100 %, 1-day streak, 14-day chart, recent activity, "Coming next") → enable "Each completed lesson" in Settings → complete a lesson → bell badge updates immediately → dropdown shows it → upload a PNG avatar → shown in profile and header → edit bio and skills, persists after reload → notifications page "Mark all read" clears the badge → 375 px dashboard has no horizontal overflow |

### Phase 3 report (2026-12-22)

| Suite | Command | Result |
| ----- | ------- | ------ |
| Backend (pytest, SQLite in memory) | `.venv\Scripts\python.exe -m pytest -q` | **96 passed** (58 Phase 2 + 38 Phase 3) |
| Frontend (Vitest + RTL, jsdom) | `npm test` | **32 passed** (9 files) |
| Frontend build | `npm run build` | success (chunk-size warning only) |
| LMS migration | `flask db upgrade / check / downgrade` on SQLite | success, no drift |
| Manual end-to-end (Phase 3) | Flask + Vite + seeded SQLite, in-app browser | catalogue → course page logged out → "Log in to enrol" → login returns to course → enrol opens lesson 1 → mark complete (25%) → quiz: wrong attempt shows no answers → correct attempt passes, auto-completes, reveals answers (50%) → `/workspace` resumes lesson 2 → unenrolled course lesson shows "Enrol to start learning" → path enrolment enrols both courses → My Courses / My Learning Paths progress correct → 375 px width has no horizontal overflow |

### Previous report (2026-12-21, Phase 2)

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

## 5. Known limitations

| Limitation | Meaning | Next step |
| ---------- | ------- | --------- |
| Not for the public internet | Development server, limits in memory, labs share the kernel | [SECURITY_REVIEW](SECURITY_REVIEW.md) section 4 |
| No e-mail is sent | Verification and reset links appear in the backend terminal | An SMTP account and code for it |
| Notifications appear with a delay | The page asks regularly; there is no push | WebSocket or server-sent events |
| Admins cannot change platform settings on a page | The specification lists it. Settings are in `.env` and need a restart | A settings table; never for secrets |
| No data export, no self-service account deletion | An admin can deactivate an account | Needed for a public service |
| Little content | 2 sample courses, 6 challenges, 3 labs; 12 lab categories exist | Write more in the editors; new machines need code |
| No PDF reports | CSV only | |
| A name on a certificate cannot be corrected | It is a copy on purpose | Revoke it |
| No second login factor | | Before a launch, at least for admins |
| Tested in one browser type on one computer | No real phone, no screen reader | |
| Limits of single areas | In their guides, for example [CTF_SYSTEM_GUIDE](CTF_SYSTEM_GUIDE.md) section 7 | |

## 6. Next recommended task

1. Study the project with [LEARNING_ROADMAP](LEARNING_ROADMAP.md) and practise the demonstration.
2. Add your own courses and labs.
3. Only if you decide to publish it: the list in [COMPLETE_ARCHITECTURE](COMPLETE_ARCHITECTURE.md) section 6.
