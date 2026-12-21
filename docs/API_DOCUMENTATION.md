# CyberArena API v1

Base URL (local, through the Vite proxy): `http://localhost:5173/api/v1`
Direct Flask: `http://localhost:5000/api/v1`

## Response envelope

```json
{ "success": true,  "message": "Logged in.", "data": { } }
{ "success": false, "message": "Validation failed.",
  "error": { "code": "validation_error", "status": 422, "details": { "email": ["Not a valid email address."] } } }
```

`error.code` is stable and machine-readable; `message` is for people.

## Authentication

* Protected endpoints need `Authorization: Bearer <access_token>`.
* `/auth/refresh` and `/auth/logout` need the `ca_refresh` cookie **and** an
  `X-CSRF-Token` header equal to the `ca_csrf` cookie.

Common auth errors: `401 authentication_required`, `401 token_expired`,
`401 token_revoked`, `401 invalid_token`, `403 forbidden`, `429 too_many_requests`.

---

## Health

| Method | Path | Auth | Description |
| ------ | ---- | ---- | ----------- |
| GET | `/` | – | API index: version and modules. |
| GET | `/health` | – | Liveness; `data.database` reports DB status. Always 200 while running. |
| GET | `/health/db` | – | Readiness; `503 database_unavailable` when the DB is down. |

## Auth — `/auth`

| Method | Path | Auth | Rate limit | Body | Success |
| ------ | ---- | ---- | ---------- | ---- | ------- |
| POST | `/register` | – | 5/min, 30/h | `full_name, email, password, confirm_password` | 201 `{user}` |
| POST | `/verify-email` | – | 10/min | `token` | 200 `{user}` |
| POST | `/resend-verification` | – | 3/min, 10/h | `email` | 200 generic message |
| POST | `/login` | – | 10/min, 100/h | `email, password, remember?` | 200 `{access_token, token_type, expires_in, user}` + cookies |
| POST | `/refresh` | cookie + CSRF | 30/min | – | 200 same as login, rotated cookies |
| POST | `/logout` | cookie + CSRF | – | – | 200, cookies cleared |
| GET | `/me` | Bearer | – | – | 200 `{user}` |
| POST | `/forgot-password` | – | 3/min, 10/h | `email` | 200 generic message |
| POST | `/reset-password` | – | 10/min | `token, password, confirm_password` | 200 |
| POST | `/change-password` | Bearer (+cookie) | 5/min | `current_password, new_password, confirm_password` | 200 new session |
| GET | `/sessions` | Bearer (+cookie marks `current`) | – | – | 200 `{sessions:[{id, user_agent, ip_address, last_active_at, expires_at, remember, current}]}` |
| DELETE | `/sessions/<id>` | Bearer | – | – | 200; 404 if not yours |

Auth-specific error codes: `email_taken` (409), `invalid_credentials` (401),
`account_inactive` (403), `email_not_verified` (403), `csrf_failed` (403),
`invalid_refresh_token` / `refresh_token_expired` / `refresh_race` (401),
`invalid_or_expired_token` (400), `invalid_current_password` (400).

### User object

```json
{
  "id": 2, "email": "asha@example.com", "full_name": "Asha Rao",
  "roles": ["instructor", "student"], "primary_role": "instructor",
  "is_active": true, "email_verified": true,
  "created_at": "2026-12-21T18:09:18+00:00", "last_login_at": "2026-12-21T18:09:19+00:00"
}
```

`roles` is ordered by privilege; `primary_role` is the first entry and
decides which dashboard the SPA opens.

## Admin — `/admin` (admin role required)

| Method | Path | Body / query | Success |
| ------ | ---- | ------------ | ------- |
| GET | `/users` | `?search=&role=&status=active\|inactive&page=1&per_page=20` | `{items:[user], pagination:{page, per_page, total, pages}}` |
| GET | `/users/<id>` | – | `{user, history:[audit entry]}` |
| PUT | `/users/<id>/roles` | `{"roles": ["student","instructor"]}` | `{user}` |
| PATCH | `/users/<id>/status` | `{"is_active": false}` | `{user}` |
| GET | `/audit-logs` | `?action=&page=&per_page=` | `{items:[audit entry], pagination}` |

Admin error codes: `cannot_demote_self`, `cannot_deactivate_self`,
`last_admin` (400), `not_found` (404), `validation_error` (422).

### Example (PowerShell)

```powershell
$login = Invoke-RestMethod -Method Post -Uri http://localhost:5000/api/v1/auth/login -ContentType 'application/json' -Body '{"email":"admin@example.com","password":"<your password>"}'
Invoke-RestMethod -Uri 'http://localhost:5000/api/v1/admin/users?search=asha' -Headers @{ Authorization = "Bearer $($login.data.access_token)" }
```
