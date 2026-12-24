# CyberArena

A professional cybersecurity learning and network defence platform inspired by
TryHackMe — with its own design, features and architecture. Learners practise
real security and networking skills inside controlled, isolated virtual labs
from their browser.

> **Status: all ten phases are implemented and tested on a local computer.**
> Nothing is deployed, no e-mail is sent, and it is not ready for the public
> internet. [PROJECT_STATUS](docs/PROJECT_STATUS.md) lists what is done, tested and
> still open.

**What it can do:** courses, learning paths and quizzes with progress · virtual Linux
labs with a terminal in the browser · CTF challenges, points and leaderboards · badges
and verifiable certificates · course, lab and challenge editors with a review workflow ·
reports, user management and an audit log for admins.

New here? Read [PROJECT_OVERVIEW](docs/PROJECT_OVERVIEW.md), then
[DEVELOPMENT_SETUP](docs/DEVELOPMENT_SETUP.md). Want to learn from it? Start with
[LEARNING_ROADMAP](docs/LEARNING_ROADMAP.md).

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
- **Real data only:** every number comes from the API. The learner stories on the
  home page are invented and labelled as sample content.

## Design System

Professional light theme: white/light-grey surfaces, professional blue primary,
Inter typography, consistent spacing, modern cards, accessible buttons/forms,
and a scoped dark terminal surface for virtual labs only.

Reusable primitives: `Button`, `Card`, `Badge`, `FormElements`, `Table`,
`Modal`, `Alert`, `ToastContainer`, `StatCard`, `Logo`.

## Getting Started

You need Python 3.12+, Node.js 22.22+ or 24.15+ and Docker Desktop. The short version
for PowerShell; explanations are in [DEVELOPMENT_SETUP](docs/DEVELOPMENT_SETUP.md):

1. `Copy-Item .env.example .env`, then put your own random `SECRET_KEY` and `JWT_SECRET_KEY` in it
2. `docker compose up -d postgres`
3. In `backend`: create `.venv`, install `requirements.txt`, `flask --app run db upgrade`, `flask --app run create-admin …`, `python run.py`
4. In `frontend`: `npm install`, `npm run dev`
5. Open http://localhost:5173

Tests: `pytest` in `backend`, `npm test` in `frontend`. See [TESTING_GUIDE](docs/TESTING_GUIDE.md).

## Documentation

| Read this | To learn about |
| --------- | -------------- |
| [PROJECT_OVERVIEW](docs/PROJECT_OVERVIEW.md) | What it is, a five-minute demonstration |
| [DEVELOPMENT_SETUP](docs/DEVELOPMENT_SETUP.md), [TROUBLESHOOTING](docs/TROUBLESHOOTING.md) | Installing, running, and what to do when it fails |
| [PROJECT_STATUS](docs/PROJECT_STATUS.md) | What is done, tested and open; known limitations |
| [COMPLETE_ARCHITECTURE](docs/COMPLETE_ARCHITECTURE.md), [FOLDER_STRUCTURE_GUIDE](docs/FOLDER_STRUCTURE_GUIDE.md) | How the parts work together, where things are |
| [FRONTEND_GUIDE](docs/FRONTEND_GUIDE.md), [BACKEND_GUIDE](docs/BACKEND_GUIDE.md), [DATABASE_GUIDE](docs/DATABASE_GUIDE.md) | Each layer from the basics; backup and restore |
| [API_DOCUMENTATION](docs/API_DOCUMENTATION.md) | Every endpoint |
| [AUTHENTICATION_AND_RBAC](docs/AUTHENTICATION_AND_RBAC.md) | Login, tokens and roles |
| [LEARNING_MANAGEMENT](docs/LEARNING_MANAGEMENT.md), [STUDENT_DASHBOARD](docs/STUDENT_DASHBOARD.md) | Courses, quizzes, progress |
| [CTF_SYSTEM_GUIDE](docs/CTF_SYSTEM_GUIDE.md), [GAMIFICATION_GUIDE](docs/GAMIFICATION_GUIDE.md) | Challenges, points, badges, certificates |
| [VIRTUAL_LAB_ARCHITECTURE](docs/VIRTUAL_LAB_ARCHITECTURE.md) | Lab containers and isolation |
| [INSTRUCTOR_AND_ADMIN_GUIDE](docs/INSTRUCTOR_AND_ADMIN_GUIDE.md) | Authoring, review, reports |
| [SECURITY_GUIDE](docs/SECURITY_GUIDE.md), [SECURITY_REVIEW](docs/SECURITY_REVIEW.md) | How it is protected; what was tested and is open |
| [TESTING_GUIDE](docs/TESTING_GUIDE.md), [TESTING_REPORT](docs/TESTING_REPORT.md) | Writing tests; results and speed |
| [LEARNING_ROADMAP](docs/LEARNING_ROADMAP.md), [LEARNING_PROGRESS](docs/LEARNING_PROGRESS.md) | The final learning guide and your progress |

## Security

Passwords hashed securely; JWT auth; role-based authorization enforced on the
backend; all inputs validated; per-user data isolation. Lab sessions are
isolated and resource-limited, with timeouts/cleanup. Docker alone is not
treated as a sufficient security boundary for hostile workloads — the lab
subsystem is designed with layered isolation and never exposes the host machine
or creates unrestricted public hacking environments.
