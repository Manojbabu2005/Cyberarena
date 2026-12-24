# Testing report (Phases 9 and 10, 2026-12-24)

Computer: Intel Core i3-1305U (5 cores, 6 threads), 8 GB RAM,
Windows 11, with Docker Desktop running on the same machine. PostgreSQL 16 in Docker.

## 1. Results (final run, Phase 10)

| Suite | Result |
| ----- | ------ |
| Backend on SQLite | **262 passed**, 10 skipped (they need PostgreSQL) |
| Backend on PostgreSQL 16, everything except the container tests | **272 passed**, none skipped |
| Lab isolation with real containers (`test_lab_docker.py`) | **12 passed** |
| Frontend (Vitest) | **127 passed** (27 files); production build successful |
| Dependency audits (`pip-audit`, `npm audit`) | 0 known vulnerabilities |

### Fresh installation (Phase 10)

The files of the project were copied to an empty folder and set up with the commands of
[DEVELOPMENT_SETUP](DEVELOPMENT_SETUP.md), with a new PostgreSQL container on another port.

| Step | Result |
| ---- | ------ |
| `pip install`, `npm ci` | success |
| Migrations: up, one back, up; down to empty, up again; `db check` | success, no difference to the models |
| First admin, sample content, badges, lab image | success (Docker reused stored image layers) |
| Browser: contact form → admin inbox → handled; start a lab, use the terminal, let the time run out | success; container removed, learner notified |
| Production build with its Content Security Policy | 7 pages without a violation, no page wider than a 375 px screen |
| axe-core on the 4 changed public pages, the catalogue and the admin inbox | 0 problems |
| Backup and restore ([DATABASE_GUIDE](DATABASE_GUIDE.md) section 6) | 42 tables, 142 rows, identical |

Not the same as a new computer: Python, Node.js and Docker were already installed,
and `docker compose up` itself was not run, to leave the existing database container alone.

Found and fixed by this: the frontend ignored `.env`, so another backend port did not
work; course cards on the home page had no styling until the catalogue had been opened.

Release acceptance (spec: "no known critical security issues remain, and all
release acceptance tests pass"): fulfilled for local use. The limits are listed
in [SECURITY_REVIEW.md](SECURITY_REVIEW.md) section 4.

## 2. Load test (Phase 9)

`tools/load_test.py`, PostgreSQL with 2,000 learners and more than 40 courses,
100 learners logged in at the same time. Server, database and the simulated
learners shared this one laptop, and the server was Flask's development server
in one process. So these numbers show the *improvement*, not what a real server could do.

| 100 learners | Before | After |
| ------------ | ------ | ----- |
| Requests per second (1 s between clicks) | 5 | **18** |
| Typical answer (median) | 13.3 s | **3.8 s** |
| 95 % faster than | 27.5 s | **6.8 s** |
| Failed requests | 2 | **0** |
| With 5 s between clicks: median / 95 % | not measured | **0.24 s / 1.2 s**, 0 errors, 16 requests/s |
| 100 logins at the same moment: median | 6.1 s | 8.1 s and 2.7 s in two runs |

**How to read it:** this laptop handles about 16–18 requests per second. 100
learners who read before they click (5 s) stay below that and the site feels
fast. When all click every second, requests queue up. Logins are slow on
purpose: password hashing costs computing time to stop guessing. More capacity
needs several server processes (a WSGI server) and Redis, not planned locally.

### What was slow

| Page (one learner) | SQL statements | Time |
| ------------------ | -------------- | ---- |
| Dashboard | 82 → 41 | 798 → 190 ms |
| Challenges | 24 → 10 | 413 → 55 ms |
| Leaderboard | 12 → 5 | 325 → 53 ms |
| Achievements | 50 → 33 | 248 → 118 ms |
| My courses | 18 → 10 | 103 → 49 ms |

* The rank was computed in Python from *all* learners, on every dashboard visit. PostgreSQL now sorts and counts.
* Lists loaded full lesson texts, files, roles and profiles that nobody displayed. They are now loaded when used.
* Some lists sent one extra query per row (the "N+1 problem"). `tests/test_query_count.py` now fails if a page's number of queries grows with its data.
* 15 database connections were too few for 100 learners (the two errors). Now 30, adjustable with `DB_POOL_SIZE` and `DB_MAX_OVERFLOW`.

## 3. Labs (Phase 9)

Six learners started the two-machine network lab at the same moment, limit 4:

| Measured | Result |
| -------- | ------ |
| Started / refused | 4 / 2 (`labs_busy`, after 0.2 s) |
| Time to start four labs (8 containers) | 5.4 s |
| Memory per idle container | about 2 MB of the 128 MB allowed |
| Dashboard while the labs ran | 0.32 s |
| Another learner opens, stops, resets, connects to or lists a lab | 404 every time |
| Stopping all four | 2.5 s, no container or network left |

The first run found a bug: all six were refused (fixed, see the security
review). Only idle labs were measured. The limit of 4 stays, because four
labs of two machines may use up to 1 GB of memory and 4 CPU cores.

## 4. Accessibility (Phase 9)

axe-core in a real browser, including colour contrast: 49 pages (public, login,
learner, instructor, admin and lab workspace), most of them also at 375 px width.
**0 problems left** after these fixes: contrast of small grey text, order of
headings, unnamed table column, tables and code blocks that could not be scrolled
with the keyboard. No page is wider than the screen at 375 px.

New for keyboard and screen readers: a "Skip to main content" link, focus moves to
the new page, dialogs keep the focus inside and give it back, error messages are
connected with their field, every page names the browser tab, reduced motion is respected.

Automatic checks find only part of all barriers. **No screen reader was used** and
nobody with a disability tested the site.

## 5. Error handling

* Unknown addresses show a "Page not found" page. Before, they led silently to the start page.
* A crash in one page shows a message with a way out; the rest of the site keeps working.
* The terminal cut off its last column until the font was loaded; fixed.
* Pages load their code when opened: the first download shrank from 206 to 110 kB (compressed).

## 6. Run it yourself

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

PostgreSQL: see [DEVELOPMENT_SETUP.md](DEVELOPMENT_SETUP.md) section 6. Run
`tests/test_lab_docker.py` alone: it measures real time, so other heavy work can disturb it.

```powershell
cd frontend
npm test
```

```powershell
npm audit
```

Python audit (`pip install pip-audit` in a *separate* environment): `pip-audit -r backend/requirements.txt`

Speed: the header of `backend/tools/load_test.py` lists the steps. Always use a
separate database; it writes thousands of rows.

## 7. Not tested

* Browsers other than the Chromium-based one in the development tool; real phones; screen readers.
* Load on several server processes; many *busy* labs at once.
* Real e-mail delivery (no SMTP account).
* An attack by an independent tester.
