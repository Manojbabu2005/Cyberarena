# Learning progress

## Concepts introduced

| Session | Level | Concepts |
| ------- | ----- | -------- |
| 2026-12-21 (Phase 2) | Beginner | HTTP methods and status codes, JSON, password hashing vs encryption, cookies, environment variables |
| | Intermediate | Flask application factory and blueprints, service layer, SQLAlchemy models and many-to-many relationships, Alembic migrations, marshmallow validation, Redux Toolkit async thunks, Axios interceptors, React Router guards |
| | Advanced | JWT structure and stateless auth, refresh-token rotation and reuse detection, CSRF double-submit + SameSite, token versioning for instant revocation, timing attacks and account enumeration, rate limiting, audit logging |
| 2026-12-22 (Phase 3) | Beginner | Markdown, slugs, pagination, one-to-many vs many-to-many, what "enrolment" means in a database |
| | Intermediate | Ordered relationships (`position`), association tables with extra columns, derived vs stored data, idempotent endpoints, query-string filters validated by a schema, custom React hooks (`useAsync`), shared components with an `area` prop |
| | Advanced | Content workflow state machine, object-level authorisation (ownership, 404 vs 403), server-side grading and answer secrecy, XSS-safe Markdown rendering, sandboxed iframes, protecting learner history from deletes |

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

## Exercises

| Exercise | Status |
| -------- | ------ |
| Trace a login request from `Login.jsx` to the `refresh_tokens` table and back | NOT STARTED |
| Exercises 1–4 in `AUTHENTICATION_AND_RBAC.md` §5 | NOT STARTED |
| Exercises 1–4 in `LEARNING_MANAGEMENT.md` §6 | NOT STARTED |

## Knowledge gaps / topics to revise

_Fill in as you study: anything that was unclear goes here, and we revisit it._
