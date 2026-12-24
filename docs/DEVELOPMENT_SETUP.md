# Development setup (Windows / PowerShell)

Requirements: Python 3.12+ (tested on 3.14), Node.js 22.22+ or 24.15+ (tested on 24.21),
Docker Desktop (for PostgreSQL and the virtual labs).

## 1. Environment file

```powershell
Copy-Item .env.example .env
```

Edit `.env` and replace `SECRET_KEY` and `JWT_SECRET_KEY` with random values:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

## 2. Database (PostgreSQL in Docker)

Start Docker Desktop first, then from the repository root:

```powershell
docker compose up -d postgres
```

## 3. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
flask --app run db upgrade
flask --app run create-admin --email you@example.com --name "Your Name"
python run.py
```

`db upgrade` creates every table and the three roles. `create-admin` asks
for a password (hidden) and creates your first administrator.

Optional — load the two sample courses and the "Cyber Foundations" learning
path (safe to run twice; existing content is left alone). The owner must be
an instructor or admin account:

```powershell
flask --app run seed-sample-content --instructor-email you@example.com
```

Create the standard badges, and give existing learners the ones they already earned
(both safe to repeat):

```powershell
flask --app run seed-achievements
flask --app run award-achievements
```

The API runs at http://localhost:5000/api/v1 — check `/health/db`.

### Virtual labs

With Docker Desktop running, build the lab image once (and after changes in `labs/images`):

```powershell
flask --app run labs-build-image
```

The backend listens on `127.0.0.1` only. Without Docker, set `LAB_RUNTIME=disabled`;
everything except starting a lab still works. Details: `docs/VIRTUAL_LAB_ARCHITECTURE.md`.

### Without Docker (quick local trial only)

```powershell
$env:DATABASE_URL = "sqlite:///cyberarena_local.db"
flask --app run db upgrade
python run.py
```

SQLite is fine for trying things out; PostgreSQL is the supported database.

## 4. Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Vite proxies `/api` to Flask, so cookies work
without CORS configuration.

## 4b. Uploads

Profile pictures are saved in `backend/instance/uploads/avatars` (git-ignored).
Set `UPLOAD_FOLDER` in `.env` to store them elsewhere.

## 5. E-mail during development

No SMTP server is configured. Verification and password-reset e-mails are
**printed in the backend terminal** (look for `[mail:console]`). Copy the
link into the browser.

## 6. Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

```powershell
cd frontend
npm test
```

The isolation tests in `tests/test_lab_docker.py` start real containers. They are
skipped (shown as `s`) when Docker or the lab image is missing, so a run with
skips has not checked isolation.

### Tests on PostgreSQL

The normal run uses in-memory SQLite. It skips `test_concurrency.py` (simultaneous
requests), which needs PostgreSQL. With `docker compose up -d postgres` running,
create a separate test database once:

```powershell
docker exec cyberarena-postgres createdb -U cyberarena cyberarena_test
```

Then, in `backend` (use your own password if you changed it in `.env`):

```powershell
$env:TEST_DATABASE_URL = "postgresql+psycopg://cyberarena:cyberarena_local_dev_password@localhost:5432/cyberarena_test"
```

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

```powershell
Remove-Item Env:TEST_DATABASE_URL
```

The tests delete every table in that database, so they refuse to start unless its
name contains `test`.

### Security and speed checks

`docs/TESTING_REPORT.md` section 6 has the commands for the dependency audits
and the load test.

### Try the production build

```powershell
cd frontend
npm run build
```

```powershell
npm run preview
```

Open http://localhost:4173 while the backend runs. This build has the Content
Security Policy; the development server does not. Check here when you add an
external font, picture host or script.

### Other ports

Another program uses port 5000 or 5432? Change `BACKEND_PORT` **and**
`VITE_BACKEND_PROXY_TARGET`, or `POSTGRES_PORT` **and** the port in `DATABASE_URL`, in
the same `.env`, then restart. Since Phase 10 the frontend reads this file too;
before, it ignored it.

### After pulling Phase 10

Run `flask --app run db upgrade` once: there is a new table for contact messages.

### After pulling Phase 9

Several packages were upgraded. Run `pip install -r requirements.txt` in
`backend` and `npm install` in `frontend` once.

## 7. Database migrations

After changing a model:

```powershell
flask --app run db migrate -m "describe the change"
flask --app run db upgrade
```

More, including backup and restore: `docs/DATABASE_GUIDE.md`.
Always open and review the generated file in `backend/migrations/versions/`
before upgrading. Never drop and recreate the database to "fix" a migration.
