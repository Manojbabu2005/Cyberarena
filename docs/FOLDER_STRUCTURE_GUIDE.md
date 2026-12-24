# Folder structure guide

"Where do I find …?" and "where does my new code belong?"

## 1. Top level

| Path | Contents |
| ---- | -------- |
| `backend/` | Flask API, database migrations, tests |
| `frontend/` | React app |
| `labs/images/` | Dockerfile and scripts of the lab machine |
| `docs/` | All guides |
| `docker-compose.yml` | Local PostgreSQL |
| `.env.example` | Every setting with a safe example; copy it to `.env` |
| `phase 1.md` | Old notes from the first planning session; not used by the program |

Not in git: `.env` (secrets), `backend/.venv`, `backend/instance` (uploads),
`frontend/node_modules`, `frontend/dist`.

## 2. Backend

| Path | Contents | Example |
| ---- | -------- | ------- |
| `backend/run.py` | Starts the development server and the lab cleanup | |
| `backend/app/__init__.py` | `create_app()`: puts everything together | |
| `backend/app/config.py` | Settings for development, testing, production | |
| `backend/app/cli.py` | `flask …` commands | `create-admin` |
| `backend/app/api/` | One folder of routes per area | `backend/app/api/ctf/routes.py` |
| `backend/app/schemas/` | Allowed input | `backend/app/schemas/auth.py` |
| `backend/app/services/` | Rules | `backend/app/services/quiz_service.py` |
| `backend/app/models/` | Tables | `backend/app/models/learning.py` |
| `backend/app/security/` | Passwords, tokens, role checks | `backend/app/security/decorators.py` |
| `backend/app/labs/` | Lab templates and Docker | `backend/app/labs/docker_runtime.py` |
| `backend/app/seed/` | Sample content | |
| `backend/app/utils/` | Small helpers: answers, time, text | |
| `backend/migrations/versions/` | One file per database change | |
| `backend/tests/` | pytest; `conftest.py` holds shared helpers | |
| `backend/tools/` | Load test | |

## 3. Frontend (`frontend/src`)

| Path | Contents |
| ---- | -------- |
| `main.jsx`, `App.jsx` | Start and the list of all addresses |
| `pages/public`, `auth`, `student`, `instructor`, `admin` | One file per page |
| `pages/shared` | Editors used by instructors *and* admins |
| `components/ui` | Buttons, cards, forms, tables, dialogs |
| `components/layout` | Header, sidebar, footer, menus |
| `components/<area>` | Parts used by several pages of an area |
| `services/` | All API calls; a page never calls Axios itself |
| `store/slices/` | Shared state: login, server status, sidebar and toasts |
| `hooks/`, `utils/` | `useAsync`, form errors |
| `styles/` | `tokens.css` (colours, spacing), `global.css` |

Tests lie next to the file they test: `Login.jsx`, `Login.test.jsx`.

## 4. Where does new code go?

| You want to add | Touch, in this order |
| --------------- | -------------------- |
| A field in a form | model → migration → schema → service → `docs/API_DOCUMENTATION.md` → page → tests |
| An endpoint | schema, service, route, test; public ones also in `backend/tests/test_security.py` |
| A page | `pages/<area>/`, `App.jsx`, `components/layout/navConfig.js`, test |
| A setting | `backend/app/config.py` and `.env.example` |

## 5. Rules for files

1. Every file starts with a header: what it is for, who uses it, what to know before changing it.
2. `backend/tests/test_documentation.py` fails if a header, a documented route, a setting or a linked file is missing.
3. Comments explain *why*. The code already says *what*.
