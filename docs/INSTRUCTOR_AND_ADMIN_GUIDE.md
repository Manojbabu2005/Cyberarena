# Instructor and admin guide (Phase 7)

How content gets written, reviewed and measured, and which code does it.

## 1. Who can do what

| Action | Student | Instructor | Admin |
| ------ | ------- | ---------- | ----- |
| Create and edit courses, labs, challenges | – | own, while draft or "needs changes" | all |
| Submit for review | – | own | – (publishes directly) |
| Approve, request changes, unpublish | – | – | yes |
| Learning paths, categories, choosing a course's instructor | – | – | yes |
| Course analytics and learner progress | – | own courses, names without e-mail addresses | all |
| Platform dashboard, reports, audit log, users and roles | – | – | yes |

The menus only hide things. The rules are enforced in Flask: `@roles_required`
for the role, `authoring_service.get_managed_course` for ownership (a foreign
course answers 404).

## 2. Writing a course

1. **Courses → New course**: only the title is required.
2. **Modules and lessons**: add modules, then lessons. The arrows change the
   order; a lesson moved past the edge of its module continues in the next one.
3. Open a lesson: Markdown text with preview, YouTube or Vimeo video, files,
   links and a quiz. "Save lesson" saves the text; files and the quiz are saved
   on their own. Leaving with unsaved text asks first. (The sidebar links do
   not ask: save before you use them.)
4. **View saved lesson as a student** shows the real page without recording progress.
5. **Details → Submit for review**. The course is locked until an admin
   approves it or requests changes; both sides get a notification with a link.

What learners have already used is protected: lessons with progress cannot be
deleted, and a quiz with attempts cannot be replaced.

### Files

PNG, JPEG, WebP, PDF, PCAP/PCAPNG and UTF-8 text up to 5 MB
(`CONTENT_FILE_MAX_BYTES`). The server looks at the content, not the name.
Images are shown in the page; everything else is only offered as a download.
A file is deleted together with its lesson.

**Limitation:** an `<img>` tag cannot send a login token, so whoever has the
(unguessable) address of a file can open it. Upload nothing confidential.
Files are not scanned for viruses.

## 3. What the numbers mean

| Number | Definition |
| ------ | ---------- |
| Active learners | people who completed a lesson, submitted a quiz or a flag, or started a lab in the period |
| Average progress | completed lessons ÷ (lessons × enrolments) |
| Completion rate | completed enrolments ÷ enrolments |
| Quiz average | mean of each learner's **best** score per quiz |
| Challenge solves | each learner counts once per challenge |
| Needs attention | enrolled, not finished, no activity for 14 days (`INACTIVE_DAYS`) |

* "—" means there is nothing to calculate from. It is not 0 %.
* Everything is counted from the database when the page opens; nothing is sample data.
* Dashboards use your local days; the growth and activity reports use UTC.
* The student report lists every account with the Student role, which includes staff who also have it.
* The instructor dashboard shows only your own content, also for admins.

### CSV download

Text starting with `=`, `+`, `-` or `@` gets a leading `'`. Otherwise a user
could register as `=HYPERLINK(...)` and Excel would run it on the admin's
computer (CSV injection). Every download is written to the audit log, because
the student report contains names and e-mail addresses.

## 4. How it is built

| Part | File |
| ---- | ---- |
| Numbers and reports | `backend/app/services/analytics_service.py`, `api/analytics/routes.py` |
| Files | `backend/app/services/file_service.py` |
| Authoring rules | `backend/app/services/authoring_service.py` |
| Course editor | `frontend/src/pages/shared/CourseManagement.jsx` and `course/` |
| Charts | `frontend/src/components/analytics/Charts.jsx` |
| Statistics and learner table | `frontend/src/components/analytics/CourseInsights.jsx` |

**No chart library.** The dashboards need one kind of chart (bars over time).
About 60 lines of HTML and CSS do that, work with the keyboard and include a table.

**Row locks.** Every change locks the course row first. Without it, an edit
could slip in between "submit" and "approve", so something would be published
that the admin never saw. Role changes lock the admin role row, so two admins
cannot remove each other at the same moment. SQLite has no row locks; these
tests run on PostgreSQL only (`tests/test_concurrency.py`).

**Order in one request.** `PUT /manage/courses/<id>/structure` sends the whole
order. If it does not name exactly the modules and lessons that exist, the
server answers 409, so an old browser tab cannot undo newer work.

## 5. Not included

* Platform settings. (Announcements, badges and certificates: `GAMIFICATION_GUIDE.md`.)
* PDF reports; the browser can print the page.
* A warning when leaving through the sidebar with unsaved text.

## 6. Exercises

1. Write a course with two modules and a quiz, submit it, and approve it as admin.
2. In `analytics_service.py`, find why a learner with two quiz attempts counts once in the average.
3. Rename a user to `=1+1`, download the student report and open it in a text editor.
4. Call `GET /api/v1/analytics/admin/overview` with an instructor's token. Which line answers 403?
5. Add a report "enrolments per category": one function and one entry in `REPORTS`.
