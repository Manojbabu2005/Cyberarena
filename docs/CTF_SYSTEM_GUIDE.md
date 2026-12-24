# CTF system guide (Phase 5)

How CyberArena's capture-the-flag challenges work: data model, flag
security, scoring, leaderboards and the authoring workflow.
Code: `backend/app/models/ctf.py`, `services/ctf_service.py`,
`services/ctf_authoring_service.py`, `services/leaderboard_service.py`;
API: `/api/v1/ctf/*` and `/api/v1/manage/challenges*`
(see `API_DOCUMENTATION.md`).

## 1. Tables

| Table | Purpose |
| ----- | ------- |
| `challenges` | title, Markdown description, category, difficulty, points, **flag_hash**, case sensitivity, review status, author |
| `challenge_hints` | ordered hints, each with a point `cost` |
| `hint_unlocks` | which learner unlocked which hint (unique per user + hint) |
| `challenge_submissions` | every attempt: right or wrong, points awarded, short preview of *wrong* answers |
| `points_transactions` | append-only score ledger; unique per user + reason + source |

Categories (spec 8.1): Linux, Networking, Cryptography, Web security,
Digital forensics, Log analysis, Defensive security.

## 2. Flag security (spec 8.2)

| Requirement | How it is met |
| ----------- | ------------- |
| Never expose the flag in frontend code | The frontend never receives it. Authors type it once; the API answers only `has_flag: true`. |
| Validate on the backend | `ctf_service.flag_matches` compares with `check_password_hash` (scrypt, constant-time). |
| Store flag material securely | Only a salted scrypt hash is stored — a leaked database does not reveal flags, and guessing them offline is slow. The audit log records *that* a flag changed, never its value. |
| Record successful and unsuccessful attempts | Every submission is a `challenge_submissions` row. Wrong answers keep a 60-character preview for instructors; correct answers keep **no text** (it would be the flag). |
| Prevent duplicate rewards | The ledger has `UNIQUE(user_id, reason, source_type, source_id)`. A second correct answer — even two requests racing — cannot insert a second reward; the IntegrityError becomes "already solved". |
| Prevent trivial point farming | Only students earn points; instructors, admins and the challenge's author can test a challenge but score 0. Points edits never rewrite past awards. |
| Brute force | `POST /submit` is limited to 10 per minute and 100 per hour **per user** (not per IP, because a whole college may share one IP). |

Normalisation: leading/trailing spaces are removed; when a challenge is not
case sensitive the flag is lower-cased both when hashing and when checking.
Because of that, changing case sensitivity requires typing the flag again.

## 3. Scoring

```
award = max(challenge.points − sum(cost of hints this learner unlocked), 0)
```

* Unlocking a hint is free after you have solved the challenge.
* Score = `SUM(points_transactions.amount)` — never a stored counter, so every
  point can be traced to the row that created it (spec 8.3: "transaction
  records for point awards so that score changes can be audited").
* A solve also creates a "Challenge solved" notification (category can be
  switched off in Settings).

## 4. Leaderboards

* **All time** and **This week** (rolling last 7 days, so no time-zone or
  "which day starts the week" question).
* Order: points (high first), then who reached that score first, then user id
  — every rank is unique and stable.
* Learners who switched off *Show me on leaderboards* (Settings → Privacy) are
  not listed for others and take no rank; they still see the rank they would
  have. E-mail addresses are never included.
* Ranks are computed in Python — fine for a college deployment; a large
  platform would use SQL `RANK() OVER (...)` or a cached view.

## 5. Authoring and review workflow

```
draft ──submit──▶ pending_review ──approve──▶ published ──unpublish──▶ draft
  ▲                    │
  └────── rejected ◀───┘ (note required)
```

* Instructors see and edit only their own challenges (others' ids → 404) and
  only while draft/rejected. Admins manage everything.
* A challenge needs a flag and a description before it can be submitted or
  published.
* Submissions notify admins; decisions notify the author; every step is in
  `content_approvals` (content_type = `challenge`) and the audit log.
* UI: `/app/instructor/challenges` and `/app/admin/challenges`
  (`frontend/src/pages/shared/ChallengeManagement.jsx`).

## 6. Sample challenges

`flask --app run seed-sample-content --instructor-email <instructor>` loads six
labelled sample challenges (`backend/app/seed/sample_challenges.py`): Base64,
ROT13, SSH log analysis, subnet maths, Linux permissions and file magic
bytes. Each is solvable from its description alone. Their flags are
**computed** from the puzzle data at seed time rather than written out, so the
file teaches the method — but anyone with the repository can still run it.
Real assessment challenges must be created through the management UI.

## 7. Known limitations

* Static flags only — no per-user dynamic flags or lab-generated flags yet
  (labs arrive in Phase 6).
* No team play, time-limited events or first-blood bonuses.
* Badges can add bonus points to the same ledger (`GAMIFICATION_GUIDE.md`).
* Rate limits use in-memory storage in development; production needs Redis
  (`RATELIMIT_STORAGE_URI`) so limits are shared between server processes.

## 8. Exercises

1. Submit a correct flag twice and look at `points_transactions`. Which line
   of code prevents a second reward, and what would happen without it?
2. Why does a correct submission store no text, while a wrong one stores a
   preview?
3. Change a challenge's points after someone solved it. Why does their score
   not change? Is that the right design?
4. Write a SQL query that returns the weekly top 3 directly from
   `points_transactions`.
5. Add a new category "Cloud security" end to end (model labels, schema,
   frontend list, test).
