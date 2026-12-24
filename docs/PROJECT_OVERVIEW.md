# Project overview

CyberArena is a website for learning cybersecurity by doing. A learner reads a
lesson, answers a quiz, opens a real Linux machine in the browser and collects
points for solving tasks. It runs on one computer; nothing is deployed.

## The problem it solves

Security is a practical skill, but practising on real systems is dangerous and
often illegal. CyberArena gives every learner a private machine that has no
internet access and disappears afterwards.

## Who uses it

| Role | Can do | How to get it |
| ---- | ------ | ------------- |
| Student | Learn, take quizzes, run labs, solve challenges, earn certificates | Everybody who registers |
| Instructor | Also write courses, labs and challenges and see their learners' progress | An admin gives the role |
| Admin | Also approve content, manage users, read reports, the audit log and contact messages | `flask create-admin`, or another admin |

## What it contains

| Area | Pages | Guide |
| ---- | ----- | ----- |
| Public site | Home, paths, courses, pricing (free), about, contact, certificate check | [FRONTEND_GUIDE](FRONTEND_GUIDE.md) |
| Accounts | Register, verify, log in, reset the password | [AUTHENTICATION_AND_RBAC](AUTHENTICATION_AND_RBAC.md) |
| Learning | Paths, courses, lessons, quizzes, progress | [LEARNING_MANAGEMENT](LEARNING_MANAGEMENT.md) |
| Dashboard | Progress, streak, profile, notifications, settings | [STUDENT_DASHBOARD](STUDENT_DASHBOARD.md) |
| Virtual labs | Catalogue, terminal, network view, results | [VIRTUAL_LAB_ARCHITECTURE](VIRTUAL_LAB_ARCHITECTURE.md) |
| Challenges | CTF, hints, points, leaderboard | [CTF_SYSTEM_GUIDE](CTF_SYSTEM_GUIDE.md) |
| Motivation | Badges, levels, certificates, announcements | [GAMIFICATION_GUIDE](GAMIFICATION_GUIDE.md) |
| Staff | Editors, review, reports, users | [INSTRUCTOR_AND_ADMIN_GUIDE](INSTRUCTOR_AND_ADMIN_GUIDE.md) |

## A five-minute demonstration

Do [DEVELOPMENT_SETUP](DEVELOPMENT_SETUP.md) first, with the sample content and
the lab image. Start the lab once beforehand, so you know it works.

1. **Home:** the numbers are counted in the database, not invented.
2. **Register** a student. The verification link appears in the backend terminal.
3. **Course:** enrol, read a lesson, answer the quiz. Answers are explained only afterwards.
4. **Lab:** open "Linux files and permissions", type `ls -la` in the browser, solve task 1.
5. **Proof of isolation:** run `docker ps` in PowerShell and show the container; press Stop and show that it is gone.
6. **Challenge:** send a wrong flag, then the right one. Open the leaderboard.
7. **Admin:** log in as admin; show users, a report and the audit log with the student's actions.

## What makes it more than a website with lessons

* Each lab is an isolated container with limits, a timer and automatic cleanup.
* The server checks every right. Hiding a button is never the protection.
* Points are kept in a ledger, so each score can be explained.
* One test walks through all API routes and fails if somebody adds an unprotected one.

## What it does not do

No e-mail is sent (links appear in the terminal), nothing is deployed, and it is
not ready for the public internet. The full list is in
[PROJECT_STATUS](PROJECT_STATUS.md), section "Known limitations".
