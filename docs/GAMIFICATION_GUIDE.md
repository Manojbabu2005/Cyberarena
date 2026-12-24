# Achievements, certificates and announcements (Phase 8)

The rule of this phase: **every award and every number comes from something the
learner really did**. Nobody can hand out a badge, not even an administrator.

## 1. Setup

```powershell
cd backend
.venv\Scripts\python.exe -m flask --app run db upgrade
.venv\Scripts\python.exe -m flask --app run seed-achievements
.venv\Scripts\python.exe -m flask --app run award-achievements
```

`seed-achievements` creates the 16 standard badges. `award-achievements` gives
existing learners what they already earned before Phase 8. Both can be repeated
safely: the first skips badges that exist, the second never pays twice.

## 2. Badges

A badge is one sentence: *metric ≥ threshold*. "Steady Learner" is
`lessons_completed ≥ 10`. An administrator chooses the metric from a fixed list
and sets the threshold, points and text.

| Metric | Counted from |
| ------ | ------------ |
| `lessons_completed` | `lesson_progress` |
| `quizzes_passed`, `perfect_quizzes` | `quiz_attempts` (each quiz once) |
| `courses_completed` | `enrollments.completed_at` |
| `challenges_solved`, `challenge_categories` | correct `challenge_submissions` |
| `labs_completed` | completed `lab_sessions` (each lab once) |
| `streak_days` | longest run of days with a lesson or quiz, in the learner's time zone |
| `points_earned` | `points_transactions` without badge bonuses |

```
lesson / quiz / flag / lab answer  → saved and committed
        └─ award(user)             → own transaction, learner row locked
              count the rows → new badge? → user_achievements
                                          → points_transactions (reason "achievement")
                                          → notification
        └─ response carries new_achievements → pop-up in the browser
```

* **A failure while awarding never undoes the lesson.** The next event or opening the achievements page catches up.
* **Nobody is paid twice.** The lock makes parallel requests wait; a UNIQUE constraint is the second barrier.
* **Badges cannot trigger badges:** bonus points do not count for `points_earned`.
* **Staff accounts earn none**, the same rule as for CTF points.
* Once somebody has a badge, its rule and points are fixed (409). Switch it off and create a new one.

## 3. Levels and leaderboard

Level *n* starts at `50 × n × (n − 1)` points: 0, 100, 300, 600, 1000 … Levels
are computed from the points ledger, not stored, so they cannot disagree with it.
The leaderboard counts all points, now including badge bonuses.

## 4. Certificates

* Issued automatically when a course is completed. Not for your own course.
* Name, course title and instructor are copied at that moment. A later rename does not change the certificate.
* The code (`CA-XXXX-XXXX-XXXX-XXXX`) is random, 80 bits, so it cannot be guessed.
* Anyone with the code can check it at `/certificates` without an account. The page shows the name, course, instructor and dates — nothing else. A revoked certificate is shown as revoked.
* "Print or save as PDF" uses the browser, so no PDF library was added.
* An administrator can revoke (with a reason) and restore; both are in the audit log and the learner is notified.

A certificate says that every lesson was completed. It is not proof of identity
or of a supervised exam.

## 5. Announcements

| Who | May address |
| --- | ----------- |
| Admin | everyone, all students, all instructors, one course |
| Instructor | learners of a published course they own |

Draft → published → withdrawn. Publishing sends one in-app notification to each
recipient who has not switched that category off; the author gets none. After
publishing the text can be corrected but the audience is fixed. With an end date
the announcement disappears by itself. Nothing is sent by e-mail.

## 6. Public profiles

Private by default. A private, deleted or unknown profile gives the same 404, so
nobody can find out which accounts exist. If a learner hides from the
leaderboard, the public profile also hides level and points. The e-mail address
is never included.

## 7. Analytics

* **My analytics** (learner): points and activity per day, quiz results per course, challenges per category, labs. "No data" is shown as —, not as 0 %.
* **Retention** (admin): of the students who registered in one week, how many were active in each following week.
* **Achievements report** (admin): who earned what, with CSV download.

## 8. Known limitations

* A learner cannot correct the name on an issued certificate.
* A badge stays even if the content behind it is later archived.
* `award-achievements` sends a notification for every badge it adds.

## 9. Exercises

1. Complete a lesson and find the three rows that "First Steps" created.
2. In `achievement_service.py`, why does `award()` run after the lesson is committed and not in the same transaction?
3. Add a metric "learning paths completed" (label, one line in `METRICS`, one test).
4. Change one character of a certificate code and check it. Then revoke the certificate and check again.
5. Compute by hand which level 640 points give, then compare with the page.

Code: `backend/app/services/{achievement,certificate,announcement,community,student_analytics}_service.py`,
`backend/app/models/gamification.py`; tests: `test_gamification.py`, `test_announcements.py`.
