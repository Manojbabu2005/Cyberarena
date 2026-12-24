# Troubleshooting

Find the message or symptom. If nothing fits: read the *first* error in the backend
terminal, not the last one, and check `http://localhost:5000/api/v1/health/db`.

## Installation and start

| Symptom | Cause | Solution |
| ------- | ----- | -------- |
| `Activate.ps1 cannot be loaded because running scripts is disabled` | PowerShell policy | Use `.\.venv\Scripts\python.exe` directly; no activation is needed |
| `No module named flask` | Wrong Python | Use the Python in `backend\.venv` |
| `Unknown FLASK_ENV` | Typing mistake in `.env` | `development`, `testing` or `production` |
| `Insecure production configuration` | Weak or missing keys | Create keys, see [DEVELOPMENT_SETUP](DEVELOPMENT_SETUP.md) section 1. Do not weaken the check |
| `npm install` reports `Unsupported engine` | Old Node.js | 22.22+ or 24.15+ |
| `Port 5173 is already in use` | Vite still runs in another window | Close it there. The port is fixed on purpose, because e-mail links and CORS use it |
| Flask: address already in use | Another program on port 5000 | Set `BACKEND_PORT` **and** `VITE_BACKEND_PROXY_TARGET` in `.env`, restart both |

## Database

| Symptom | Cause | Solution |
| ------- | ----- | -------- |
| Pill in the header: "database" problem; `503 database_unavailable` | PostgreSQL is not running | Start Docker Desktop, `docker compose up -d postgres` |
| `password authentication failed` | The volume was created with another password | Use the old password in `.env`. Changing `.env` does not change an existing database |
| `port is already allocated` (5432) | Another PostgreSQL | Change `POSTGRES_PORT` and the port in `DATABASE_URL` |
| `relation … does not exist`, `no such table` | Migrations missing | `flask --app run db upgrade` |
| `Target database is not up to date` | Same | Same, then create your migration |
| `Can't locate revision …` | The database is newer than the code | Switch to the newer branch. Never delete the version table |
| `too many clients` | Too many processes or a large pool | Lower `DB_POOL_SIZE`; stop old backends |

`docker compose down -v` **deletes the database**. Without `-v` it stays.

## Login

| Symptom | Cause | Solution |
| ------- | ----- | -------- |
| No verification e-mail | No mail provider exists | Copy the link after `[mail:console]` in the backend terminal |
| "Too many requests" | Limit reached | Wait a minute; after 10 wrong passwords up to 15 minutes |
| Logged out after every reload | Cookie not stored: `COOKIE_SECURE=true` without HTTPS, or a mixture of `localhost` and `127.0.0.1` | `COOKIE_SECURE=false` locally; always open `http://localhost:5173` |
| `csrf_failed` | Cookies deleted while the page was open | Reload and log in |
| Suddenly 401 after a role change | Intended: old tokens are cancelled | Log in again |

## Labs

| Symptom | Cause | Solution |
| ------- | ----- | -------- |
| `lab_unavailable` | Docker stopped, image missing, or `LAB_RUNTIME=disabled` | Start Docker Desktop, `flask --app run labs-build-image` |
| `labs_busy` | All places taken | Wait, or raise `LAB_MAX_CONCURRENT_SESSIONS` if memory allows |
| `session_active` | You already run a lab | "Current Lab" → Stop |
| Terminal disconnects | Time or idle limit, stop in another tab, password change | The page shows the reason; start again |
| Containers remain | The backend was stopped hard | Start it; the cleanup removes them |

## Tests

| Symptom | Cause | Solution |
| ------- | ----- | -------- |
| Many `s` | PostgreSQL or Docker missing | Normal, but not a full test |
| `TEST_DATABASE_URL must point to a database with 'test'` | Protection of your data | Use a separate test database |
| `test_container_ends_by_itself` fails | Computer busy; it measures time | Run `test_lab_docker.py` alone |
| `test_documentation.py` fails | Header, route, setting or link missing | The message names it |

## How to search for an error

1. Browser, F12, *Network*: which request failed, which `error.code`?
2. Search that code in `backend/app`: it is written where the rule is.
3. Repeat it as small as possible, best as a test.
4. Change one thing at a time.
