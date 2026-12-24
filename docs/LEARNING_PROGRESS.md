# Learning progress

Start with [LEARNING_ROADMAP](LEARNING_ROADMAP.md); record here what you have done.
Change NOT STARTED to DONE yourself.

## Concepts introduced

| Session | Level | Concepts |
| ------- | ----- | -------- |
| 2026-12-21 (Phase 2) | Beginner | HTTP methods and status codes, JSON, password hashing vs encryption, cookies, environment variables |
| | Intermediate | Flask application factory and blueprints, service layer, SQLAlchemy models and many-to-many relationships, Alembic migrations, marshmallow validation, Redux Toolkit async thunks, Axios interceptors, React Router guards |
| | Advanced | JWT structure and stateless auth, refresh-token rotation and reuse detection, CSRF double-submit + SameSite, token versioning for instant revocation, timing attacks and account enumeration, rate limiting, audit logging |
| 2026-12-22 (Phase 3) | Beginner | Markdown, slugs, pagination, one-to-many vs many-to-many, what "enrolment" means in a database |
| | Intermediate | Ordered relationships (`position`), association tables with extra columns, derived vs stored data, idempotent endpoints, query-string filters validated by a schema, custom React hooks (`useAsync`), shared components with an `area` prop |
| | Advanced | Content workflow state machine, object-level authorisation (ownership, 404 vs 403), server-side grading and answer secrecy, XSS-safe Markdown rendering, sandboxed iframes, protecting learner history from deletes |
| 2026-12-22 (Phase 4) | Beginner | Aggregating data (count, sum, average), UTC vs local time, file uploads with `multipart/form-data` |
| | Intermediate | Derived dashboards from existing tables, JSON columns for preferences, polling vs push, custom browser events, Redux updates after a save |
| | Advanced | Transactional side effects (notify in the caller's transaction), streak algorithms, upload security (magic bytes, path traversal, MIME sniffing, CSP), object-level authorisation on `/me` resources |
| 2026-12-22 (Phase 5) | Beginner | What a CTF is, Base64 vs encryption, ROT13, reading SSH logs, subnet sizes, octal permissions, file signatures (the sample challenges) |
| | Intermediate | Hashing secrets you must check but never show (flags like passwords), append-only ledgers, rate limiting per user vs per IP, leaderboard ranking and tie-breaks |
| | Advanced | Database constraints as the last line of defence against races (unique ledger rows), preventing point farming, write-only fields in an API, review workflows shared across content types, off-canvas navigation on small screens |
| 2026-12-23 (Phase 6) | Beginner | What a container and an image are, private IP addresses, basic Linux commands |
| | Intermediate | WebSocket vs HTTP, session states, background cleanup, fake objects in tests |
| | Advanced | Linux capabilities, read-only file systems, internal networks, single-use tickets, why the kernel is a shared risk |
| 2026-12-24 (Phase 7) | Beginner | Rates and averages, why "no data" is not 0 %, CSV files |
| | Intermediate | `GROUP BY` and outer joins for reports, period filters, one component used by two roles, unsaved-changes handling, keyboard-friendly reordering and charts |
| | Advanced | Row locks against edit-while-submitting, stale-client detection (409), detecting file types by content, CSV injection, limiting personal data in analytics |
| 2026-12-24 (Phase 8) | Beginner | Badges and levels as rules about counted events, certificate codes |
| | Intermediate | Rewards after the commit, catching up missed awards, choosing the recipients of an announcement |
| | Advanced | Awarding exactly once under parallel requests, retention groups, privacy of public profiles |
| 2026-12-24 (Phase 9) | Beginner | What a security advisory is, response time and median vs 95th percentile, keyboard navigation |
| | Intermediate | N+1 queries, eager and lazy loading, code splitting, error boundaries, focus management, colour contrast |
| | Advanced | Content Security Policy, testing a rule over every route, load testing and its limits, connection pools, advisory locks for "count, then take" |
| 2026-12-24 (Phase 10) | Beginner | Backup and restore, reading an ER diagram, what a header comment is for |
| | Intermediate | Following one form through every layer (contact form), environment files and which values reach the browser |
| | Advanced | Testing documentation automatically, planning a deployment, honest reporting of limits |

## Files to study, in order

1. `backend/app/__init__.py` — how the app is assembled.
2. `backend/app/models/user.py` — users, roles, user_roles, profiles.
3. `backend/app/api/auth/routes.py` → `services/auth_service.py` → `services/token_service.py` — trace one login.
4. `backend/app/security/jwt_callbacks.py` and `decorators.py` — how each request is authorised.
5. `frontend/src/services/apiClient.js` — tokens, CSRF header, silent refresh.
6. `frontend/src/store/slices/authSlice.js` and `src/App.jsx` — session restore and route guards.
7. `backend/tests/test_auth_sessions.py` — the security behaviour as executable examples.

Then read `docs/AUTHENTICATION_AND_RBAC.md`.

Phase 3:

8. `backend/app/models/learning.py` — the LMS tables (then `docs/LEARNING_MANAGEMENT.md` §1).
9. `backend/app/services/progress.py` — how a percentage is computed.
10. `backend/app/services/learning_service.py` → `quiz_service.py` — enrolment, access rules, grading.
11. `backend/app/services/authoring_service.py` — ownership checks and the review workflow.
12. `frontend/src/pages/student/LearningWorkspace.jsx` and `components/learning/QuizPanel.jsx`.
13. `backend/tests/test_quizzes.py` — the secrecy rules as tests.

Phase 4:

14. `backend/app/services/dashboard_service.py` — follow one number (e.g. the streak) from table to screen.
15. `backend/app/services/notification_service.py` and where `notify()` is called (`grep -rn "notify(" backend/app`).
16. `backend/app/services/profile_service.py` — upload checks; then `tests/test_profile.py`.
17. `frontend/src/components/layout/NotificationBell.jsx` and `pages/student/Dashboard.jsx`.

Phase 5:

18. `backend/app/models/ctf.py` — the five CTF tables and the ledger's unique constraint.
19. `backend/app/services/ctf_service.py` — `submit_flag` from top to bottom.
20. `backend/app/seed/sample_challenges.py` — solve each sample by reading only its puzzle data.
21. `backend/tests/test_ctf.py` — what "never expose the flag" looks like as a test.
22. `frontend/src/pages/student/ChallengeDetail.jsx` and `pages/shared/ChallengeManagement.jsx`.

Phase 6:

23. `docs/VIRTUAL_LAB_ARCHITECTURE.md` §1 and §3 — the whole flow and every isolation layer.
24. `backend/app/labs/docker_runtime.py` — `container_options`, then the matching tests in `tests/test_lab_docker.py`.
25. `backend/app/services/lab_service.py` — `start_session`, `_transition`, `end_session`.
26. `backend/app/services/lab_terminal.py` and `frontend/src/components/labs/LabTerminal.jsx` — both ends of one WebSocket.

Phase 7:

27. `docs/INSTRUCTOR_AND_ADMIN_GUIDE.md` §1 and §3 — roles and what each number means.
28. `backend/app/services/analytics_service.py` — `_course_numbers`, then `tests/test_analytics.py`.
29. `backend/app/services/file_service.py` — how an upload is checked.
30. `frontend/src/pages/shared/course/structure.js` — ordering logic without any React.

Phase 8:

31. `docs/GAMIFICATION_GUIDE.md` §2 — from a saved lesson to a badge.
32. `backend/app/services/achievement_service.py` — `METRICS`, `_award`, `level_for`.
33. `backend/app/services/certificate_service.py` — why the name is copied and the code is random.
34. `backend/tests/test_gamification.py` — the rules as executable examples.

Phase 9:

35. `docs/SECURITY_REVIEW.md` — then `backend/tests/test_security.py`: how one test covers every route.
36. `backend/app/services/leaderboard_service.py` — a ranking made by the database.
37. `backend/tests/test_query_count.py` — finding an N+1 problem without a stopwatch.
38. `backend/app/services/lab_service.py`, `start_session` — why the lock comes before the count.
39. `frontend/src/components/ui/Modal.jsx` and `components/layout/RouteEffects.jsx` — where the keyboard focus goes.

Phase 10:

40. `docs/LEARNING_ROADMAP.md` — the plan for studying everything above.
41. `backend/app/services/contact_service.py` and its neighbours — the smallest complete feature.
42. `backend/tests/test_documentation.py` — documents that cannot become outdated unnoticed.

## Exercises

| Exercise | Status |
| -------- | ------ |
| Trace a login request from `Login.jsx` to the `refresh_tokens` table and back | NOT STARTED |
| Exercises 1–4 in `AUTHENTICATION_AND_RBAC.md` §5 | NOT STARTED |
| Exercises 1–4 in `LEARNING_MANAGEMENT.md` §6 | NOT STARTED |
| Exercises 1–4 in `STUDENT_DASHBOARD.md` §6 | NOT STARTED |
| Exercises 1–5 in `CTF_SYSTEM_GUIDE.md` §8 | NOT STARTED |
| Exercises 1–5 in `VIRTUAL_LAB_ARCHITECTURE.md` §8 | NOT STARTED |
| Exercises 1–5 in `INSTRUCTOR_AND_ADMIN_GUIDE.md` §6 | NOT STARTED |
| Exercises 1–5 in `GAMIFICATION_GUIDE.md` §9 | NOT STARTED |
| Exercises in the frontend, backend, database, security and testing guides | NOT STARTED |
| Back up the database and restore it under another name (`DATABASE_GUIDE.md` §6) | NOT STARTED |
| Give the five-minute demonstration twice without an error | NOT STARTED |
| Remove `@auth_required` from one route and see which test fails; put it back | NOT STARTED |
| Use the site for five minutes without a mouse | NOT STARTED |
| Complete the three sample labs without hints | NOT STARTED |
| Solve the six sample challenges without hints | NOT STARTED |

## Knowledge gaps / topics to revise

_Fill in as you study: anything that was unclear goes here, and we revisit it._
