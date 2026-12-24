# Complete architecture

## 1. The parts

```mermaid
flowchart LR
  B["Browser<br/>React app, xterm.js"] -->|"/api (HTTP, JSON)"| V["Vite<br/>port 5173"]
  B <-->|"terminal (WebSocket)"| V
  V --> F["Flask API<br/>port 5000"]
  F -->|SQL| P[("PostgreSQL<br/>port 5432")]
  F -->|files| U["uploads folder"]
  F -->|Docker API| D["Docker"]
  D --> L1["Lab container<br/>learner A"]
  D --> L2["Lab container<br/>learner B"]
```

* **Browser:** draws pages and keeps the access token in memory. It decides nothing about rights.
* **Vite:** development server. It passes `/api` on to Flask, so the browser sees one address and cookies simply work.
* **Flask:** the only part that decides who may do what, and the only one that talks to the database and Docker.
* **PostgreSQL:** the truth. Points, progress and sessions can always be recalculated from its rows.
* **Lab containers:** temporary machines without internet. They cannot reach Flask, the database or the machines of other learners.

## 2. One request, step by step

A learner opens "My courses":

1. `pages/student/Courses.jsx` calls `learning.enrollments()` in `services/learningService.js`.
2. `services/apiClient.js` adds `Authorization: Bearer <token>`.
3. Vite forwards `GET /api/v1/learning/enrollments` to Flask.
4. `api/learning/routes.py`: `@auth_required` checks the token and loads the user.
5. `services/learning_service.py` reads that user's enrolments and calculates the progress.
6. `utils/responses.py` wraps the answer: `{"success": true, "message": …, "data": …}`.
7. The page draws loading, error, empty or data. Every page handles all four.

If the token has expired, step 4 answers 401. `apiClient.js` fetches a new one
with the refresh cookie and repeats the request; the learner notices nothing.

## 3. Layers in the backend

| Layer | Folder | Rule |
| ----- | ------ | ---- |
| Routes | `api/` | Check the role, validate the input, call one service. No business rules. |
| Schemas | `schemas/` | Describe allowed input. Unknown fields are refused. |
| Services | `services/` | All rules and all commits. |
| Models | `models/` | Tables and constraints. |
| Labs | `labs/` | The only code that talks to Docker. |

There is no separate repository layer: SQLAlchemy queries in the services are
short, and another layer would only pass them on. The specification asks for one
"where justified".

## 4. The four flows worth knowing

| Flow | Described in |
| ---- | ------------ |
| Login, token refresh, theft detection | [AUTHENTICATION_AND_RBAC](AUTHENTICATION_AND_RBAC.md) section 2 |
| Lesson → quiz → course completed → certificate, badge | [LEARNING_MANAGEMENT](LEARNING_MANAGEMENT.md), [GAMIFICATION_GUIDE](GAMIFICATION_GUIDE.md) |
| Flag → hash comparison → points ledger → leaderboard | [CTF_SYSTEM_GUIDE](CTF_SYSTEM_GUIDE.md) sections 2–4 |
| Start lab → container → terminal → result → cleanup | [VIRTUAL_LAB_ARCHITECTURE](VIRTUAL_LAB_ARCHITECTURE.md) section 1 |

## 5. Decisions and what they cost

| Decision | Reason | Price |
| -------- | ------ | ----- |
| Access token in memory, refresh token in an HttpOnly cookie | A script injected into the page cannot steal the session for later | A page reload needs one extra request |
| Labs run through a small interface (`backend/app/labs/runtime.py`) | Tests use a fake; stronger isolation can replace Docker later | One more file to understand |
| Points as a ledger, not a number on the user | Every change can be audited, nothing counts twice | A total is a sum (indexed) |
| Notifications are fetched regularly, not pushed | Simple and reliable with one server | They appear with a delay |
| Lab cleanup in a background thread | No extra software for local use | With several processes it must run separately |
| SQLite for quick tests, PostgreSQL for the real thing | Tests start in seconds | Races show only on PostgreSQL, so both are run |

## 6. A future deployment

**Not built and not tested.** This is the plan the specification asks for, so
that nobody simply opens the development server to the internet.

```mermaid
flowchart LR
  I[Internet] -->|HTTPS| R["Web server<br/>certificate, built frontend"]
  R -->|"/api"| G["WSGI server<br/>several Flask processes"]
  G --> P[(PostgreSQL)]
  G --> Q[(Redis<br/>request limits)]
  G -->|private, TLS| H["Separate lab host<br/>gVisor or virtual machines"]
  S["labs-sweep --loop<br/>exactly one"] --> P
  S --> H
```

| Before a launch | Why |
| --------------- | --- |
| Close the open points in [SECURITY_REVIEW](SECURITY_REVIEW.md) section 4 | Containers alone are not enough against hostile users |
| `FLASK_ENV=production` with random keys, HTTPS, `COOKIE_SECURE=true` | The app refuses to start with weak keys |
| WSGI server with threads (a terminal occupies one thread); not `python run.py` | The development server is not made for this |
| Tell Flask about the proxy (trusted forwarded headers) | Otherwise all visitors share one request limit |
| Redis as `RATELIMIT_STORAGE_URI` (and its Python package) | Counters must be shared by all processes |
| A real e-mail provider | Verification and password reset depend on it; code is needed |
| Daily backup and a practised restore | [DATABASE_GUIDE](DATABASE_GUIDE.md) section 6 |
| Integration tests and an independent security test on the staging copy | Local tests do not prove a server is safe |

**Monitoring and logging.** Already there: `/api/v1/health` (process alive),
`/api/v1/health/db` (503 when the database is down), an audit log in the
database, and errors with their stack trace in the server log. Still to do: store
the logs centrally, watch both health addresses, and raise an alarm for many 5xx
answers, many failed logins, a full disk, a missing backup, or lab containers
older than their time limit. Never log request bodies: they contain passwords.

Cloud services cost money. Nothing here may be ordered or deployed without your decision.

## 7. Interview questions

1. *Why may the frontend not decide about rights?* Anyone can call the API without it.
2. *Why is there a proxy in development?* One origin: the strict cookie is sent and CORS is not needed.
3. *What happens if the backend stops while a lab runs?* The container's own timer ends it, and the next cleanup pass repairs the database row.
4. *Which part would you scale first?* The Flask processes; hashing and Python work are the limit, see the [testing report](TESTING_REPORT.md).
