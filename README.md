# CyberArena

A professional cybersecurity learning and network defence platform inspired by
TryHackMe — with its own design, features and architecture. Learners practise
real security and networking skills inside controlled, isolated virtual labs
from their browser.

> **Status: Phases 1–9 implemented and tested. Next: Phase 10, final delivery.**
> Real registration, e-mail verification, login, refresh-token rotation,
> password reset, backend RBAC and admin user management are in place, plus
> the course catalogue, learning paths, enrolment, lessons, quizzes,
> progress tracking, a student dashboard built from real data, profiles with
> pictures, in-app notifications and preferences, and a CTF system (challenges,
> hints, server-side flag validation, points ledger, leaderboards, challenge
> management), and virtual labs in isolated Docker containers with a browser
> terminal, course authoring with review workflow, and dashboards, analytics
> and CSV reports for instructors and admins, and badges, levels, verifiable
> certificates, announcements and public learner profiles.
> Nothing is deployed — all development is local. Test results and speed are in
> [docs/TESTING_REPORT.md](docs/TESTING_REPORT.md), the security review in
> [docs/SECURITY_REVIEW.md](docs/SECURITY_REVIEW.md).
> See [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md) for exact status and test results,
> and [docs/DEVELOPMENT_SETUP.md](docs/DEVELOPMENT_SETUP.md) to run it.

---

## Roles

| Role | Description |
| ---- | ----------- |
| Student | Anyone who registers. Learns, practises and competes. |
| Instructor | Author courses, lessons, labs and challenges. |
| Admin | Governs users, approves content and reviews analytics. Only an Admin can assign Instructor/Admin roles. |

## Tech Stack

**Frontend:** React 18 · Vite · JavaScript · React Router 7 · Axios · Redux Toolkit · lucide-react icons · HTML5 · CSS3

**Backend:** Python · Flask · Flask REST API · SQLAlchemy · PostgreSQL · JWT

**Labs and tools:** Docker & Docker Compose · WebSockets · xterm.js · Docker SDK for Python · Pytest · Vitest · axe-core

**Not used yet:** Redis (needed for more than one backend process)

> New technologies are introduced only when the relevant feature is implemented.

---

## Folder Structure

```
CyberArena/
├── docker-compose.yml          # Local PostgreSQL (dev database)
├── .env.example                # Env template (copy to .env)
├── .gitignore
├── README.md
├── backend/
│   ├── run.py                  # Flask entry point
│   ├── requirements.txt
│   ├── app/
│   │   ├── __init__.py         # create_app() factory
│   │   ├── config.py           # dev / test / prod config
│   │   ├── extensions.py       # db, migrate, jwt, cors
│   │   ├── errors.py           # JSON error handlers
│   │   ├── api/                # Blueprints, one folder per module
│   │   ├── models/             # SQLAlchemy models (User, ...)
│   │   ├── services/           # Business logic
│   │   ├── labs/               # Lab templates and the Docker runtime
│   │   ├── schemas/            # Request validation
│   │   ├── security/           # Tokens, passwords, role decorators
│   │   └── seed/               # Sample courses, challenges and labs
│   ├── migrations/             # Database versions (Alembic)
│   ├── tools/                  # Load test
│   └── tests/                  # pytest suite
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js          # dev server + /api proxy → backend
    └── src/
        ├── main.jsx            # React entry point (Redux + Router)
        ├── App.jsx             # Route table
        ├── components/
        │   ├── ui/             # Design-system components (design-system/)
        │   └── layout/         # PublicLayout, AppLayout, Sidebar, Header
        ├── pages/
        │   ├── public/         # Home, About, Paths, Courses, Pricing, Contact
        │   ├── auth/           # Login, Register, Forgot, Reset
        │   ├── student/        # Dashboards, labs, CTF, profile, ...
        │   ├── instructor/     # Authoring + progress
        │   └── admin/          # Governance + analytics
        ├── store/              # Redux Toolkit slices (system, ui, auth)
        ├── services/           # Axios client + API services
        ├── data/               # Example price plans for the Pricing page
        └── styles/             # tokens.css, global.css
```

## Architecture

- **Backend** uses a Flask application factory (`create_app`) with blueprints per
  module. `config.py` switches between development, testing and production.
  `extensions.py` holds unbound SQLAlchemy / JWT / Migrate / CORS instances.
  Models map to PostgreSQL. Tests use SQLite in memory by default and also run on PostgreSQL.
- **Frontend** is a Vite + React SPA. A reusable light-theme design system lives
  in `src/components/ui` driven by CSS custom-property tokens
  (`styles/tokens.css`). Public pages use a `PublicLayout` (header + footer);
  authenticated pages use an `AppLayout` with a collapsible role-based sidebar.
- **Connectivity:** `vite.config.js` proxies `/api` to the Flask backend. The
  `BackendStatus` indicator calls the health endpoint via Axios and the Redux
  `systemSlice` to show live backend/database connectivity.
- **Real data only:** every page uses the API. The one exception is the Pricing
  page: its plans are examples and marked as such.

## Design System

Professional light theme: white/light-grey surfaces, professional blue primary,
Inter typography, consistent spacing, modern cards, accessible buttons/forms,
and a scoped dark terminal surface for virtual labs only.

Reusable primitives: `Button`, `Card`, `Badge`, `FormElements`, `Table`,
`Modal`, `Alert`, `ToastContainer`, `StatCard`, `Logo`.

## Getting Started

### 1. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # Windows (PowerShell)
pip install -r requirements.txt
```

### 2. Database (Docker Compose)

```bash
cp .env.example .env
docker compose up -d postgres
```

### 3. Run the backend

```bash
cd backend
python run.py                     # http://localhost:5000
```

Check `/api/v1/health` and `/api/v1/health/db`.

### 4. Run the frontend

```bash
cd frontend
npm install
npm run dev                       # http://localhost:5173
```

### Tests

```bash
cd backend
pytest
```

```bash
cd frontend
npm test
```

PostgreSQL, container and speed tests: [docs/DEVELOPMENT_SETUP.md](docs/DEVELOPMENT_SETUP.md)
section 6 and [docs/TESTING_REPORT.md](docs/TESTING_REPORT.md).

## Documentation

| Read this | To learn about |
| --------- | -------------- |
| [DEVELOPMENT_SETUP](docs/DEVELOPMENT_SETUP.md) | Installing and running everything |
| [PROJECT_STATUS](docs/PROJECT_STATUS.md) | What is done, tested and open |
| [API_DOCUMENTATION](docs/API_DOCUMENTATION.md) | Every endpoint |
| [AUTHENTICATION_AND_RBAC](docs/AUTHENTICATION_AND_RBAC.md) | Login, tokens and roles |
| [LEARNING_MANAGEMENT](docs/LEARNING_MANAGEMENT.md), [STUDENT_DASHBOARD](docs/STUDENT_DASHBOARD.md) | Courses, quizzes, progress |
| [CTF_SYSTEM_GUIDE](docs/CTF_SYSTEM_GUIDE.md), [GAMIFICATION_GUIDE](docs/GAMIFICATION_GUIDE.md) | Challenges, points, badges, certificates |
| [VIRTUAL_LAB_ARCHITECTURE](docs/VIRTUAL_LAB_ARCHITECTURE.md) | Lab containers and isolation |
| [INSTRUCTOR_AND_ADMIN_GUIDE](docs/INSTRUCTOR_AND_ADMIN_GUIDE.md) | Authoring, review, reports |
| [SECURITY_REVIEW](docs/SECURITY_REVIEW.md), [TESTING_REPORT](docs/TESTING_REPORT.md) | Security, tests and speed |
| [LEARNING_PROGRESS](docs/LEARNING_PROGRESS.md) | Your study path |

## Security

Passwords hashed securely; JWT auth; role-based authorization enforced on the
backend; all inputs validated; per-user data isolation. Lab sessions are
isolated and resource-limited, with timeouts/cleanup. Docker alone is not
treated as a sufficient security boundary for hostile workloads — the lab
subsystem is designed with layered isolation and never exposes the host machine
or creates unrestricted public hacking environments.
