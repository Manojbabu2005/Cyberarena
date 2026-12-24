# Database guide

PostgreSQL 16, SQLAlchemy models in `backend/app/models`, Alembic migrations in
`backend/migrations/versions`. 41 tables plus Alembic's version table.

## 1. Beginner

A **table** is a list of things of one kind, a **row** is one thing. The
**primary key** (`id`) names it. A **foreign key** points to a row in another table:
`enrollments.course_id` says which course. The database refuses a value that
does not exist.

| Relationship | Example | How |
| ------------ | ------- | --- |
| One to many | A course has many modules | `modules.course_id` |
| Many to many | Users and roles | Table in between: `user_roles` |
| One to one | User and profile | `profiles.user_id` is also the primary key |

Look around yourself (this changes nothing):

```powershell
docker exec -it cyberarena-postgres psql -U cyberarena cyberarena_dev
```

`\dt` lists the tables, `\d enrollments` shows one, `select title from courses;` reads, `\q` leaves.

## 2. The main relationships

```mermaid
erDiagram
  users ||--|| profiles : has
  users }o--o{ roles : user_roles
  users ||--o{ refresh_tokens : "is logged in with"
  users ||--o{ courses : teaches
  learning_paths }o--o{ courses : path_courses
  categories ||--o{ courses : groups
  courses ||--o{ modules : contains
  modules ||--o{ lessons : contains
  lessons ||--o{ lesson_resources : offers
  lessons ||--o| quizzes : ends_with
  quizzes ||--o{ questions : asks
  questions ||--o{ quiz_options : offers
  users ||--o{ enrollments : joins
  courses ||--o{ enrollments : has
  users ||--o{ lesson_progress : completes
  lessons ||--o{ lesson_progress : ""
  users ||--o{ quiz_attempts : submits
  quizzes ||--o{ quiz_attempts : ""
  users ||--o{ certificates : earns
  courses ||--o{ certificates : ""
```

```mermaid
erDiagram
  challenges ||--o{ challenge_hints : has
  challenges ||--o{ challenge_submissions : receives
  users ||--o{ challenge_submissions : sends
  challenge_hints ||--o{ hint_unlocks : ""
  users ||--o{ hint_unlocks : ""
  users ||--o{ points_transactions : collects
  achievements ||--o{ user_achievements : ""
  users ||--o{ user_achievements : earns
  labs ||--o{ lab_tasks : has
  labs ||--o{ lab_sessions : "is run as"
  users ||--o{ lab_sessions : starts
  lab_sessions ||--o{ lab_machines : uses
  lab_sessions ||--o{ lab_session_events : logs
  lab_sessions ||--o{ lab_task_attempts : ""
  lab_tasks ||--o{ lab_task_attempts : ""
  lab_sessions ||--o{ lab_terminal_tickets : ""
```

## 3. All tables

| Group | Tables | Remember |
| ----- | ------ | -------- |
| Accounts | `users`, `roles`, `user_roles`, `profiles` | Only a password hash is stored. `token_version` cancels old tokens |
| Tokens | `refresh_tokens`, `email_verification_tokens`, `password_reset_tokens` | Hashes only; the real token is never stored |
| Content | `categories`, `learning_paths`, `path_courses`, `courses`, `modules`, `lessons`, `lesson_resources` | `position` keeps the order; `status` is the review state |
| Quizzes | `quizzes`, `questions`, `quiz_options`, `quiz_attempts` | Correct options stay on the server until submission |
| Progress | `enrollments`, `path_enrollments`, `lesson_progress` | Percentages are calculated, not stored |
| Challenges | `challenges`, `challenge_hints`, `hint_unlocks`, `challenge_submissions` | `flag_hash`, never the flag |
| Points | `points_transactions` | Append only. The score is the sum |
| Labs | `labs`, `lab_tasks`, `lab_sessions`, `lab_machines`, `lab_session_events`, `lab_task_attempts`, `lab_terminal_tickets` | Results stay after the container is gone |
| Motivation | `achievements`, `user_achievements`, `certificates` | A certificate copies names, so it stays true when they change |
| Messages | `notifications`, `announcements`, `contact_messages` | |
| Control | `content_approvals`, `audit_logs` | Who decided or changed what |

The specification also lists lab templates, container assignments and resource
quotas as "supporting tables where necessary". Templates are code
(`backend/app/labs/templates.py`), because an administrator must not be able to
define arbitrary containers in a form. Containers are in `lab_machines`, limits
in the columns of `labs`.

## 4. Intermediate: rules in the database

| Rule | Constraint |
| ---- | ---------- |
| Enrol once | `uq_enrollment_user_course` |
| Points for the same thing only once | `uq_points_once_per_source` (`user_id, reason, source_type, source_id`) |
| One active lab per learner | unique `lab_sessions.active_key`, empty when the lab ended |
| One certificate per course | `uq_certificate_user_course` |

* **Deleting:** courses, paths, challenges, labs and users have `deleted_at`. They disappear from lists, the history remains. Contact messages are really deleted.
* **Time** is always UTC with time zone. The browser shows local time.
* **`content_approvals.content_id` and `points_transactions.source_id` have no foreign key**, because they can point to different tables. The services keep them correct; that is the price of one table for all kinds.

## 5. Changing a table

```powershell
flask --app run db migrate -m "describe the change"
```

Open the new file and check it: Alembic does not notice renamed columns (it writes
"drop and add", which loses data), and a new required column needs a value for old
rows. Then:

```powershell
flask --app run db upgrade
```

```powershell
flask --app run db check
```

| Migration | Contents |
| --------- | -------- |
| `8656eead465b` | Accounts, tokens, audit log |
| `db8866fe5479` | Courses, quizzes, progress |
| `0839539a1e38` | Notifications, profile |
| `f05585e7c568` | Challenges, points |
| `88c14b46c8ae` | Labs |
| `00dacf0aeb7b` | Achievements, certificates, announcements |
| `c4a1d7e20b95` | Contact messages |

Never change a migration that other people have already run; write a new one. Make a backup first.

## 6. Backup and restore

A backup is two things: the database **and** the folder `backend/instance/uploads`.
Run these from the project folder; `backups` is ignored by git, because a backup
contains personal data and password hashes. Store a copy on another device.

### Backup

```powershell
New-Item -ItemType Directory -Force backups
```

```powershell
docker exec cyberarena-postgres pg_dump -U cyberarena -d cyberarena_dev -Fc -f /tmp/cyberarena.dump
```

```powershell
docker cp cyberarena-postgres:/tmp/cyberarena.dump "backups/cyberarena-$(Get-Date -Format yyyy-MM-dd).dump"
```

```powershell
if (Test-Path backend/instance/uploads) { Copy-Item backend/instance/uploads "backups/uploads-$(Get-Date -Format yyyy-MM-dd)" -Recurse }
```

Copy with `docker cp`, not with `>`: PowerShell would change the binary file.

### Restore

Restore into a **new** database first. The old one stays until you have looked at the result.

```powershell
docker cp backups/cyberarena-2026-12-24.dump cyberarena-postgres:/tmp/restore.dump
```

```powershell
docker exec cyberarena-postgres createdb -U cyberarena cyberarena_restored
```

```powershell
docker exec cyberarena-postgres pg_restore -U cyberarena -d cyberarena_restored --exit-on-error --no-owner /tmp/restore.dump
```

Set the database name in `DATABASE_URL` to `cyberarena_restored`, restart the
backend and check the site. Copy the uploads folder back.

**Tested 2026-12-24** with a separate test container: all 42 tables with 142 rows were
identical after the restore. Not tested: a large database, and the uploads folder.

**For a server:** every night, keep 7 daily and 4 weekly copies, encrypt them, and
practise the restore every few months. A backup nobody has restored is only a hope.

## 7. Advanced

* **Index:** a sorted directory for a column. Without it PostgreSQL reads every row. `EXPLAIN ANALYZE select …` shows which way it took.
* **Transaction:** all or nothing. If the notification cannot be saved, the enrolment is not saved either.
* **Lost update:** two requests read 5 and both write 6. Solutions here: constraint, row lock, or calculating inside the database.
* **Ranking** is done in SQL (`backend/app/services/leaderboard_service.py`), not by loading all learners into Python.

## 8. Interview questions

1. *Why a table between users and roles?* A user can have several roles and a role many users.
2. *What does normalised mean?* Each fact is stored once. The copied names on certificates are a deliberate exception.
3. *Why check duplicates in the database although the code checks too?* Two requests at the same moment.
4. *Primary key or unique constraint?* Both forbid duplicates; the primary key also identifies the row.
5. *What does Alembic do?* It changes existing databases step by step and remembers the current version.

## 9. Exercises

1. Beginner: count published courses with SQL and compare with the home page.
2. Intermediate: write the query for one learner's points and compare it with the leaderboard.
3. Advanced: add a nullable column in a test database, go up, down and up again, and run `db check`.
