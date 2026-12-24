# CyberArena API v1

Base URL (local, through the Vite proxy): `http://localhost:5173/api/v1`
Direct Flask: `http://localhost:5000/api/v1`

## Response envelope

```json
{ "success": true,  "message": "Logged in.", "data": { } }
{ "success": false, "message": "Validation failed.",
  "error": { "code": "validation_error", "status": 422, "details": { "email": ["Not a valid email address."] } } }
```

`error.code` is stable and machine-readable; `message` is for people.

## Authentication

* Protected endpoints need `Authorization: Bearer <access_token>`.
* `/auth/refresh` and `/auth/logout` need the `ca_refresh` cookie **and** an
  `X-CSRF-Token` header equal to the `ca_csrf` cookie.

Common auth errors: `401 authentication_required`, `401 token_expired`,
`401 token_revoked`, `401 invalid_token`, `403 forbidden`, `429 too_many_requests`.

Routes without a limit in the tables below share the default limit per IP address
(`RATELIMIT_DEFAULT`, 1200 per minute). A value the database cannot store, such
as a NUL character, gives `400 invalid_value`. `page` may be at most 100,000.
Answers to logged-in requests carry `Cache-Control: no-store`.

---

## Health

| Method | Path | Auth | Description |
| ------ | ---- | ---- | ----------- |
| GET | `/` | – | API index: version and modules. |
| GET | `/health` | – | Liveness; `data.database` reports DB status. Always 200 while running. |
| GET | `/health/db` | – | Readiness; `503 database_unavailable` when the DB is down. |

## Auth — `/auth`

| Method | Path | Auth | Rate limit | Body | Success |
| ------ | ---- | ---- | ---------- | ---- | ------- |
| POST | `/register` | – | 5/min, 30/h | `full_name, email, password, confirm_password` | 201 `{user}` |
| POST | `/verify-email` | – | 10/min | `token` | 200 `{user}` |
| POST | `/resend-verification` | – | 3/min, 10/h | `email` | 200 generic message |
| POST | `/login` | – | 10/min, 100/h per IP; 10 failures per 15 min per e-mail | `email, password, remember?` | 200 `{access_token, token_type, expires_in, user}` + cookies |
| POST | `/refresh` | cookie + CSRF | 30/min | – | 200 same as login, rotated cookies |
| POST | `/logout` | cookie + CSRF | – | – | 200, cookies cleared |
| GET | `/me` | Bearer | – | – | 200 `{user}` |
| POST | `/forgot-password` | – | 3/min, 10/h | `email` | 200 generic message |
| POST | `/reset-password` | – | 10/min | `token, password, confirm_password` | 200 |
| POST | `/change-password` | Bearer (+cookie) | 5/min | `current_password, new_password, confirm_password` | 200 new session |
| GET | `/sessions` | Bearer (+cookie marks `current`) | – | – | 200 `{sessions:[{id, user_agent, ip_address, last_active_at, expires_at, remember, current}]}` |
| DELETE | `/sessions/<id>` | Bearer | – | – | 200; 404 if not yours |

Auth-specific error codes: `email_taken` (409), `invalid_credentials` (401),
`account_inactive` (403), `email_not_verified` (403), `csrf_failed` (403),
`invalid_refresh_token` / `refresh_token_expired` / `refresh_race` (401),
`invalid_or_expired_token` (400), `invalid_current_password` (400).

### User object

```json
{
  "id": 2, "email": "asha@example.com", "full_name": "Asha Rao",
  "roles": ["instructor", "student"], "primary_role": "instructor",
  "is_active": true, "email_verified": true,
  "created_at": "2026-12-21T18:09:18+00:00", "last_login_at": "2026-12-21T18:09:19+00:00"
}
```

`roles` is ordered by privilege; `primary_role` is the first entry and
decides which dashboard the SPA opens.

## Admin — `/admin` (admin role required)

| Method | Path | Body / query | Success |
| ------ | ---- | ------------ | ------- |
| GET | `/users` | `?search=&role=&status=active\|inactive&page=1&per_page=20` | `{items:[user], pagination:{page, per_page, total, pages}}` |
| GET | `/users/<id>` | – | `{user, history:[audit entry]}` |
| PUT | `/users/<id>/roles` | `{"roles": ["student","instructor"]}` | `{user}` |
| PATCH | `/users/<id>/status` | `{"is_active": false}` | `{user}` |
| GET | `/audit-logs` | `?action=&page=&per_page=` | `{items:[audit entry], pagination}` |
| GET | `/admin/contact-messages?status=new\|handled&page=&per_page=` | – | `{items:[message], new_count, pagination}` |
| PATCH | `/admin/contact-messages/<id>` | `{"status": "new"\|"handled"}` | `{message}` |
| DELETE | `/admin/contact-messages/<id>` | – | 200; deleted for good, recorded in the audit log |

Admin error codes: `cannot_demote_self`, `cannot_deactivate_self`,
`last_admin` (400), `not_found` (404), `validation_error` (422).

### Example (PowerShell)

```powershell
$login = Invoke-RestMethod -Method Post -Uri http://localhost:5000/api/v1/auth/login -ContentType 'application/json' -Body '{"email":"admin@example.com","password":"<your password>"}'
Invoke-RestMethod -Uri 'http://localhost:5000/api/v1/admin/users?search=asha' -Headers @{ Authorization = "Bearer $($login.data.access_token)" }
```

## Catalogue — `/catalog` (public; adds your progress when a token is sent)

| Method | Path | Notes |
| ------ | ---- | ----- |
| GET | `/catalog/categories` | |
| GET | `/catalog/stats` | `{stats: {courses, learning_paths, labs, challenges}}`: published content, counted for this request. |
| GET | `/catalog/courses` | `search`, `category` (slug), `difficulty` (beginner/intermediate/advanced), `sort` (newest/title/difficulty), `page`, `per_page` (≤50). Returns `{items, pagination}`. Published only. |
| GET | `/catalog/courses/<slug>` | Details + syllabus (lesson titles only) + learning paths. `404` if not published. |
| GET | `/catalog/learning-paths` | `search`, `category`, `difficulty` |
| GET | `/catalog/learning-paths/<slug>` | Ordered published courses. |

Each course/path includes `enrollment` / `progress` (`null` when anonymous or not enrolled):
`{enrolled, completed, completed_lessons, total_lessons, progress_percent, resume_lesson_id, …}`.

## Learning — `/learning` (any signed-in user)

| Method | Path | Notes |
| ------ | ---- | ----- |
| POST | `/learning/courses/<slug>/enroll` | Idempotent: `201` first time, `200` afterwards. |
| POST | `/learning/paths/<slug>/enroll` | Also enrols in every published course of the path. |
| GET | `/learning/enrollments` | My courses with progress. |
| GET | `/learning/paths` | My learning paths with per-course progress. |
| GET | `/learning/resume` | `{course_slug, course_title, lesson_id}` of the most recent activity, or `null`. |
| GET | `/learning/courses/<slug>` | Outline with completion flags. `403 not_enrolled`. |
| GET | `/learning/lessons/<id>` | Markdown content, `video_embed_url`, resources, quiz summary, previous/next, position. Records last activity. |
| POST | `/learning/lessons/<id>/complete` | `409 quiz_required` if the lesson has a quiz; `400 preview_only` for staff previews. |
| GET | `/learning/quizzes/<id>` | Questions without answers + attempt summary. |
| POST | `/learning/quizzes/<id>/attempts` | Body `{"answers": {"<question_id>": [option_id, …]}}`. `409 attempts_exhausted`. Rate limit 20/min. |
| GET | `/learning/quizzes/<id>/attempts` | My attempt history. |

## Authoring — `/manage` (instructor or admin; see `docs/LEARNING_MANAGEMENT.md` §2)

| Method | Path | Role |
| ------ | ---- | ---- |
| GET / POST | `/manage/courses` | staff (instructors see only their own) |
| GET / PATCH / DELETE | `/manage/courses/<id>` | owner or admin (DELETE = archive) |
| POST | `/manage/courses/<id>/submit` | owner or admin |
| GET | `/manage/courses/<id>/approvals` | owner or admin |
| POST | `/manage/courses/<id>/review` | admin — `{"decision": "approve\|reject", "note"}` (note required to reject) |
| POST | `/manage/courses/<id>/unpublish` | admin |
| POST | `/manage/courses/<id>/modules` | owner or admin |
| PATCH / DELETE | `/manage/modules/<id>` | owner or admin |
| POST | `/manage/modules/<id>/lessons` | owner or admin |
| PATCH / DELETE | `/manage/lessons/<id>` | owner or admin |
| POST | `/manage/lessons/<id>/resources` | owner or admin |
| DELETE | `/manage/resources/<id>` | owner or admin |
| PUT / DELETE | `/manage/lessons/<id>/quiz` | owner or admin — PUT replaces the whole quiz; blocked once attempts exist |
| POST | `/manage/categories` | admin — DELETE answers `409 category_in_use` while it is used |
| PATCH / DELETE | `/manage/categories/<id>` | admin — DELETE answers `409 category_in_use` while it is used |
| GET | `/manage/courses/options` | staff — `{categories, instructors}` for the form (instructors: admin only) |
| PUT | `/manage/courses/<id>/structure` | owner or admin — `{"modules": [{"id", "lesson_ids": [...]}]}`, all modules and lessons exactly once, else `409 structure_changed` |
| POST | `/manage/lessons/<id>/files` | owner or admin — multipart `file`, optional `title`; 5 MB; `422` for other file types, `413` if too large |
| GET / POST | `/manage/learning-paths` | admin |
| PATCH / DELETE | `/manage/learning-paths/<id>` | admin |
| PUT | `/manage/learning-paths/<id>/courses` | admin — `{"course_ids": [...]}` in order |
| POST | `/manage/learning-paths/<id>/status` | admin — `{"publish": true\|false}` |

Instructors editing a course that is `pending_review` or `published` get `409 content_locked`;
another instructor's content returns `404`.

### Files

| Method | Path | Access |
| ------ | ---- | ------ |
| GET | `/media/content/<name>` | **public** — uploaded lesson files; names are random |

## Analytics — `/analytics` (Phase 7, see `docs/INSTRUCTOR_AND_ADMIN_GUIDE.md` §3)

`days` is 7, 30 (default), 90 or 365; `utc_offset_minutes` is the viewer's offset (330 for India).

| Method | Path | Role |
| ------ | ---- | ---- |
| GET | `/analytics/instructor/overview?days=` | staff — own content only |
| GET | `/analytics/courses/<id>?days=` | owner or admin — totals, enrolments per day, lessons, quizzes |
| GET | `/analytics/courses/<id>/learners?search=&status=&page=&per_page=` | owner or admin — `status`: `needs_attention`, `not_started`, `in_progress`, `completed` |
| GET | `/analytics/courses/<id>/learners/<user_id>` | owner or admin — lesson by lesson |
| GET | `/analytics/admin/overview?days=` | admin |
| GET | `/analytics/admin/reports/<name>` | admin — `courses`, `challenges`, `labs`, `students`, `instructors`, `achievements`, `growth`, `activity`; first 200 rows |
| GET | `/analytics/admin/retention` | admin — weekly registration groups and the share active in later weeks |
| GET | `/analytics/admin/reports/<name>/csv` | admin — all rows; recorded in the audit log |

## Me — `/me` (any signed-in user; Phase 4, see `docs/STUDENT_DASHBOARD.md`)

| Method | Path | Notes |
| ------ | ---- | ----- |
| GET | `/me/dashboard?utc_offset_minutes=330` | `{stats, streak, activity[14], recent_activity, courses, resume, recommendations, notifications, achievements, announcements}`. Offset −720…840. |
| GET | `/me/profile` | `{user, bio, skills, avatar_url, is_public, show_on_leaderboard, member_since, stats, completed_courses}` |
| PATCH | `/me/profile` | Any of `full_name` (2–120), `bio` (≤1000), `skills` (≤20 × ≤40 chars), `is_public`, `show_on_leaderboard`. Other fields (e.g. `email`, `roles`) → 422. |
| PUT | `/me/profile/avatar` | `multipart/form-data`, field `avatar`: PNG/JPEG/WebP by content, ≤512 kB. 413 if larger, 422 otherwise invalid. |
| DELETE | `/me/profile/avatar` | |
| GET | `/me/notifications?unread_only=&page=&per_page=` | `{items, unread_count, pagination}` |
| GET | `/me/notifications/unread-count` | `{unread_count}` |
| POST | `/me/notifications/<id>/read` | `{"read": true|false}` (default true). Others' ids → 404. |
| POST | `/me/notifications/read-all` | `{updated}` |
| DELETE | `/me/notifications/<id>` | |
| GET / PUT | `/me/notification-preferences` | PUT `{"preferences": {"quiz_result": false}}`; `account` cannot be disabled (422). |
| GET | `/media/avatars/<name>` | Public image; strict name pattern; `nosniff` + CSP. |

## CTF — `/ctf` (any signed-in user; Phase 5, see `docs/CTF_SYSTEM_GUIDE.md`)

| Method | Path | Notes |
| ------ | ---- | ----- |
| GET | `/ctf/challenges?category=&difficulty=&status=solved\|unsolved&search=` | `{challenges, categories (with your solved/total), all_categories, summary {points, solved, total_challenges, rank, can_score}}`. Published only. |
| GET | `/ctf/challenges/<slug>` | Detail. Locked hints have `content: null`; `hint_penalty`, `points_awarded`, your last 10 attempts. Never contains the flag or its hash. |
| POST | `/ctf/challenges/<slug>/hints/<hint_id>/unlock` | Records the unlock (its cost is deducted from a later award). Free after solving. 30/min per user. |
| POST | `/ctf/challenges/<slug>/submit` | `{"flag": "CA{...}"}` (1–200 chars; other fields → 422). Returns `{result: {correct, already_solved, points_awarded, message, total_points}}`. **10/min and 100/hour per user** → 429. |
| GET | `/ctf/submissions?page=&per_page=` | Your attempts. `submitted` is `null` for correct answers. |
| GET | `/ctf/points` | `{total, transactions}` — your points ledger. |
| GET | `/ctf/leaderboard?period=all\|weekly&limit=` | `{period, entries [{rank, name, avatar_url, points, solved, is_me}], me, total_ranked}`. Weekly = last 7 days. Hidden users are omitted for others. |

## Challenge management — `/manage` (instructor or admin; Phase 5)

Instructors only see their own challenges (others → 404) and can edit them only
while `draft` or `rejected` (else 409). The flag is write-only: responses carry `has_flag`.

| Method | Path | Notes |
| ------ | ---- | ----- |
| GET | `/manage/challenges?status=` | List with `stats {attempts, participants, solves, success_rate}` |
| POST | `/manage/challenges` | `{title, summary, description, category, difficulty, points (10–1000), flag (4–200), flag_case_sensitive, hints: [{content, cost}]}` → draft |
| GET | `/manage/challenges/<id>` | Detail incl. hints, stats and review history |
| PATCH | `/manage/challenges/<id>` | Any field; omit `flag` to keep it. Changing `flag_case_sensitive` needs a new `flag` (422 otherwise). |
| DELETE | `/manage/challenges/<id>` | Archive (instructors: draft/rejected only) |
| POST | `/manage/challenges/<id>/submit` | `{note}` → `pending_review`; needs flag + description (409) |
| GET | `/manage/challenges/<id>/submissions` | Recent attempts (wrong answers show a preview; correct ones none) |
| POST | `/manage/challenges/<id>/hints` | `{content, cost}` |
| PATCH / DELETE | `/manage/challenge-hints/<id>` | Edit or delete a hint |
| POST | `/manage/challenges/<id>/review` | **Admin.** `{decision: approve\|reject, note}` (note required to reject) |
| POST | `/manage/challenges/<id>/unpublish` | **Admin.** `{note}` → draft |

## Virtual labs — `/labs` (any signed-in user; Phase 6, see `docs/VIRTUAL_LAB_ARCHITECTURE.md`)

Sessions of other users always return 404. Action bodies reject unknown fields (422).

| Method | Path | Notes |
| ------ | ---- | ----- |
| GET | `/labs/catalog?category=&difficulty=&status=&search=` | `{labs, categories, active_session}`. `status`: not_started, in_progress, attempted, completed. |
| GET | `/labs/catalog/<slug>` | Definition, limits, access. Drafts: author and admin only. |
| POST | `/labs/catalog/<slug>/start` | 201 `{session}`. 403 `enrollment_required`; 409 `session_active`, `lab_incomplete`; 503 `labs_busy`, `lab_unavailable`. 6/min. |
| GET | `/labs/sessions?lab=<slug>` | Your sessions and results |
| GET | `/labs/sessions/<id>` | Status, `server_time`, `expires_at`, tasks, events |
| POST | `/labs/sessions/<id>/stop` | Removes the machines, saves the result. Safe to repeat. |
| POST | `/labs/sessions/<id>/reset` | Fresh machines; time left and solved tasks stay. 6/min. |
| GET | `/labs/sessions/<id>/network` | Machines, addresses, links of this session |
| POST | `/labs/sessions/<id>/tasks/<task_id>/answer` | `{answer}` → `{result: {correct, already_solved, points_awarded, message}}`. 20/min, 200/hour. |
| POST | `/labs/sessions/<id>/tasks/<task_id>/hint` | Reveals the hint (free) |
| POST | `/labs/sessions/<id>/terminal-ticket` | `{ticket, expires_in: 30}`; single use |
| WS | `/labs/terminal` | First message `{type: "auth", ticket, cols, rows}`; then `{type: "input", data}` / `{type: "resize", cols, rows}`. Server sends binary output and `{type: "ready"}` / `{type: "closed", reason}`. |

## Lab management — `/manage` (instructor or admin; Phase 6)

Same ownership and lock rules as challenges. Answers are write-only (`has_answer`).

| Method | Path | Notes |
| ------ | ---- | ----- |
| GET | `/manage/labs/options` | Templates, categories, your courses, maximum limits |
| GET / POST | `/manage/labs` | List (`?status=`) / create a draft. Each task needs `answer` or `token_key`, not both. |
| GET / PATCH / DELETE | `/manage/labs/<id>` | `tasks` replaces the list; keep `id` to update a task in place. DELETE archives. |
| POST | `/manage/labs/<id>/submit` | `{note}` → `pending_review` |
| GET | `/manage/labs/<id>/sessions` | Usage |
| POST | `/manage/labs/<id>/review` | **Admin.** |
| POST | `/manage/labs/<id>/unpublish` | **Admin.** |
| GET | `/manage/lab-sessions` | **Admin.** Running now |
| POST | `/manage/lab-sessions/<id>/stop` | **Admin.** |

## Achievements, certificates, announcements (Phase 8, see `docs/GAMIFICATION_GUIDE.md`)

Completing a lesson, quiz, challenge or lab task also returns `new_achievements: [{title, description, points}]`.

| Method | Path | Access and notes |
| ------ | ---- | ---------------- |
| GET | `/me/achievements` | signed in — all badges with progress, level; awards anything missed |
| GET | `/me/certificates` | signed in |
| GET | `/me/announcements` | signed in — published, not expired, meant for you |
| GET | `/me/analytics?days=` | signed in — own data only |
| GET | `/learners/<id>` | signed in — 404 if private, deleted or unknown. 60/min |
| GET | `/certificates/<code>` | **public** — 404 if unknown. 30/min |
| GET / POST | `/manage/achievements` | **Admin.** List / create |
| PATCH / DELETE | `/manage/achievements/<id>` | **Admin.** 409 `already_earned` when the rule, points or badge can no longer change |
| GET | `/manage/certificates?search=&page=&per_page=` | **Admin.** |
| POST | `/manage/certificates/<id>/revoke` | **Admin.** Revoke needs a `reason` |
| POST | `/manage/certificates/<id>/restore` | **Admin.** Revoke needs a `reason` |
| GET / POST | `/manage/announcements` | staff — list / create a draft; instructors: own courses only |
| PATCH / DELETE | `/manage/announcements/<id>` | staff — audience fixed after publishing; only drafts can be deleted |
| POST | `/manage/announcements/<id>/publish` | staff — publishing returns the number of notifications sent |
| POST | `/manage/announcements/<id>/withdraw` | staff — publishing returns the number of notifications sent |

## Contact form (Phase 10)

| Method | Path | Notes |
| ------ | ---- | ----- |
| POST | `/contact` | **public** — `{name (2–120), email, subject: general\|account\|content\|bug, message (10–4000)}` → 201. 5/min and 30/h per IP. Admins get an in-app notification; no e-mail is sent. |

`backend/tests/test_documentation.py` fails when a route is missing in this file.
