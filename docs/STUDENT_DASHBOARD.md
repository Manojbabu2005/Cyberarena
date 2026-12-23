# Student dashboard, profile and notifications (Phase 4)

How the dashboard numbers are produced, how notifications work and how
profile pictures are handled safely. Code: `backend/app/services/dashboard_service.py`,
`notification_service.py`, `profile_service.py`; API: `/api/v1/me/*`.

## 1. Where every number comes from

| Dashboard item | Source |
| -------------- | ------ |
| Course progress %, active / completed courses | `enrollments` + `lesson_progress` (same `progress_dict` as Phase 3) |
| Lessons completed, minutes learned | `lesson_progress` rows (minutes = lessons' `estimated_minutes`) |
| Pending lessons | lessons of enrolled published courses minus completed ones |
| Quiz performance | `quiz_attempts`: best score per quiz, averaged; quizzes passed |
| Learning activity (14 days) | `lesson_progress.completed_at` + `quiz_attempts.submitted_at`, grouped per local day |
| Streak | days with at least one lesson completion or quiz attempt |
| Recent activity | latest completions, attempts, enrolments, course completions |
| Recommendations | published courses you are not enrolled in: same learning path → same category → beginner/newest |
| Notifications | `notifications` table |
| CTF card: points, solved, rank, recent solves (Phase 5) | `points_transactions` + `challenge_submissions` (see `CTF_SYSTEM_GUIDE.md`) |
| Labs card: open lab, completed labs, recent results (Phase 6) | `lab_sessions` |

Achievements (Phase 8) do not exist yet; the API returns
them under `upcoming` and the page labels them "Coming next" instead of
showing invented numbers.

## 2. Days and time zones

Timestamps are stored in UTC. A lesson finished at 01:30 in India is
20:00 UTC *the previous day*, so grouping by UTC date would break an Indian
learner's streak. The browser sends `utc_offset_minutes` (330 for IST) and the
server shifts timestamps before taking the date.

**Current streak** = consecutive active days ending today, or ending yesterday
(you have not lost a streak before today is over). **Longest streak** = longest
run ever.

## 3. Notifications

* `notification_service.notify()` adds a row **in the caller's transaction**;
  the event and its notification are committed together or not at all.
* Categories and defaults live in `NotificationType.TYPES`. "Each completed
  lesson" is off by default (noisy). "Account and security" cannot be turned
  off (password changed/reset may indicate account takeover).
* A category that is switched off creates no row.
* Delivery is **in-app only**. The header bell polls the unread count every
  60 s and on window focus; learning actions also signal it immediately.
  There is no e-mail delivery of notifications and no websocket push yet.
* Users can only read/modify their own notifications (others' ids → 404).

Events that notify today: e-mail verified (welcome), password changed/reset,
course and path enrolment, lesson completed (opt-in), course completed, quiz
result, course submitted for review (admins), course approved/rejected/
unpublished (instructor).

## 4. Profile pictures (upload security)

| Risk | Defence |
| ---- | ------- |
| HTML/JS uploaded as "photo.png" | type decided from the file's first bytes (PNG/JPEG/WebP signatures), never from name or browser MIME type |
| SVG with embedded `<script>` | SVG not accepted |
| Huge files / disk filling | 512 kB limit (and Flask's 1 MB request limit) |
| Path traversal (`../../app.py`) | stored under a random 32-hex name; the original name is discarded; the media route only accepts names matching `^[0-9a-f]{32}\.(png|jpg|webp)$` |
| Browser sniffing a file as HTML | served with the correct `Content-Type`, `X-Content-Type-Options: nosniff` and `Content-Security-Policy: default-src 'none'` |
| Files committed to git | stored in `UPLOAD_FOLDER` (default `backend/instance/uploads`, git-ignored) |

Limitation: images are stored as uploaded (not re-encoded or resized). A
production setup should re-encode with an image library and use object storage.

## 5. Privacy

`profiles.is_public` (default **false**) and `show_on_leaderboard` (default
true) are stored now; public profile pages and the leaderboard that honour
them arrive in Phase 8. The e-mail address is never part of a public profile.

## 6. Exercises

1. Insert three `lesson_progress` rows on consecutive days with a Python shell
   and predict the dashboard streak before loading it.
2. Why does `notify()` not call `db.session.commit()`? Describe the bug it would cause.
3. Rename a text file to `.png` and try to upload it. Which line rejects it?
4. Add a new notification category "course announcement" (label, default,
   one `notify()` call, one test).
