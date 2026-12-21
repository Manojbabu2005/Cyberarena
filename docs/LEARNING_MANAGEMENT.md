# Learning management (Phase 3)

How CyberArena stores courses, tracks progress and grades quizzes, and why it
is built this way. Read alongside `backend/app/models/learning.py`.

## 1. The content hierarchy

```
Category ──< Course >── path_courses ──< LearningPath
               │ (instructor_id → users)
               └──< Module ──< Lesson ──< LessonResource
                                  └── Quiz (0..1) ──< Question ──< QuizOption (is_correct)
```

| Table | Purpose |
| ----- | ------- |
| `categories` | Topic grouping (Linux, Networking …). Admin-managed. |
| `learning_paths`, `path_courses` | Ordered sequence of courses (`position`). Admin-managed. |
| `courses` | Title, slug, summary, Markdown description/prerequisites, difficulty, owner instructor, status. |
| `modules`, `lessons` | Ordered by `position`. Lesson body is Markdown; optional YouTube/Vimeo video. |
| `lesson_resources` | Links/downloads (http/https only). |
| `quizzes`, `questions`, `quiz_options` | One quiz per lesson; `single`, `multiple` or `true_false` questions. |
| `enrollments`, `path_enrollments` | Who is enrolled in what; `last_lesson_id` powers *Resume*. |
| `lesson_progress` | One row per (user, lesson) when the learner completes it. |
| `quiz_attempts` | Every graded submission with score and the chosen option ids. |
| `content_approvals` | Audit trail of submit / approve / reject / publish / unpublish. |

Progress is **derived**, not stored as a percentage: `progress.py` counts
`lesson_progress` rows against the lessons of the course. One source of truth
means a percentage can never drift out of sync when lessons are added.

## 2. Publication workflow

```
draft ──submit──> pending_review ──approve──> published ──unpublish──> draft
  ^                     │
  └──── edit ◄── rejected (note required)
archived = soft-deleted (deleted_at set), hidden everywhere
```

* Instructors create and edit **their own** courses only while `draft` or
  `rejected`; anything else returns `409 content_locked`. Another instructor's
  course returns `404` (we do not even confirm it exists).
* Only admins approve, reject, unpublish, and manage categories and paths.
* A course needs at least one lesson to be submitted; a path needs at least
  one published course to be published.
* Lessons/modules with learner progress, and quizzes with attempts, cannot be
  deleted or replaced (`409`), so learners' history is never silently lost.

The instructor/admin **authoring UI is Phase 7**. Phase 3 delivers the API
(`/api/v1/manage/*`, fully tested) and the `seed-sample-content` command.

## 3. Access rules for learners

| Situation | Result |
| --------- | ------ |
| Catalogue (`/catalog/*`) | Public; published content only; never includes lesson bodies or quiz data. |
| Lesson/quiz of a course you are not enrolled in | `403 not_enrolled` |
| Course that is not published | `404` (also for already-enrolled learners) |
| Course owner or admin | May preview without enrolling; progress is not recorded (`400 preview_only`). |

## 4. Quizzes and answer secrecy

* `GET /learning/quizzes/:id` returns questions and options **without** `is_correct`.
* Grading happens on the server. A question scores only if the chosen set
  equals the correct set exactly (multiple-select needs all correct options
  and no wrong ones).
* After a submission the learner sees which questions were right. The
  correct options **and** explanations of wrong answers are revealed only once
  the learner passes or has no attempts left, because explanations usually
  restate the answer.
* Passing completes the lesson automatically. A lesson with a quiz cannot be
  completed with "Mark complete" (`409 quiz_required`).
* Submissions are rate-limited (20/minute) to stop brute-forcing.

## 5. Safe content rendering

* Lesson Markdown is rendered with `react-markdown`, which builds React
  elements and ignores raw HTML, so `<script>` or `onerror=` in a lesson does
  nothing. `javascript:` links are dropped. Covered by `Markdown.test.jsx`.
* Video URLs are accepted only from YouTube and Vimeo and converted to their
  embed URL on the server (`utils/content.py`, YouTube uses the
  privacy-enhanced `youtube-nocookie.com` domain). The iframe is sandboxed.
* Resource URLs must be http(s).

## 6. Exercises

1. Draw the ER diagram from section 1 including every foreign key, then compare
   it with `migrations/versions/db8866fe5479_learning_management_schema.py`.
2. Why is `progress_percent` computed rather than stored? Write down one bug a
   stored percentage could cause.
3. Read `quiz_service.submit_attempt`. What would go wrong if the frontend
   graded the quiz itself?
4. Add a test: a rejected course goes back to `draft` editing and can be resubmitted.
