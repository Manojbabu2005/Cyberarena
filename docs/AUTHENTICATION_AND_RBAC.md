# Authentication and RBAC — how CyberArena knows who you are

This guide explains Phase 2 from the ground up. Read it next to the code;
every file named here has a header comment explaining its role.

---

## 1. Beginner: the vocabulary

| Term | Meaning in CyberArena |
| ---- | --------------------- |
| **Authentication** | Proving *who* you are (email + password → tokens). |
| **Authorisation** | Deciding *what* you may do (Student / Instructor / Admin). |
| **Hash** | A one-way fingerprint. We store `scrypt(password + salt)`, never the password. |
| **JWT** | JSON Web Token: a signed JSON blob (`header.payload.signature`). The server can verify it without a database lookup. |
| **Access token** | Short-lived JWT (15 min) sent on every API call: `Authorization: Bearer <jwt>`. |
| **Refresh token** | Long-lived random string used *only* to obtain new access tokens. Lives in an HttpOnly cookie. |
| **Cookie** | Small value the browser stores and automatically sends back to the server. |
| **HttpOnly** | Cookie flag: JavaScript cannot read it, so an XSS bug cannot steal it. |
| **CSRF** | Cross-Site Request Forgery: another site makes *your* browser send a request with *your* cookies. |
| **RBAC** | Role-Based Access Control: permissions are attached to roles; users hold roles. |

## 2. Intermediate: the flows

### 2.1 Registration and e-mail verification

```
React Register.jsx ──POST /auth/register {full_name,email,password,confirm_password}──▶ Flask
   schemas/auth.py RegisterSchema   (unknown fields like "role" → 422)
   auth_service.register()
       • normalise email, check password policy, reject duplicates (409)
       • INSERT users, user_roles(student), profiles
       • create email_verification_tokens row (only SHA-256 hash stored)
       • audit_logs: auth.register
   mail_service.send_verification_email()  → console log (dev) / memory (tests)
◀── 201 {"success":true,"data":{"user":{...,"email_verified":false}}}

User opens  http://localhost:5173/verify-email#token=XYZ
VerifyEmail.jsx ──POST /auth/verify-email {token}──▶ marks token used, sets users.email_verified_at
```

### 2.2 Login

```
Login.jsx → authSlice.loginUser → authService.login → POST /auth/login
Flask: verify password (timing-equalised) → is_active? → email verified?
       → INSERT refresh_tokens (hash, family_id, expires_at)
◀── body: { access_token, expires_in, user }
    Set-Cookie: ca_refresh=<random>; HttpOnly; SameSite=Strict; Path=/api/v1/auth
    Set-Cookie: ca_csrf=<random>;    SameSite=Strict; Path=/
React: apiClient.setAccessToken(token)  (memory only)  ; Redux stores the user
```

"Keep me signed in" (`remember: true`) makes the cookies persistent for 14
days; otherwise they are session cookies and the server-side session lasts
at most 12 hours.

### 2.3 Every API call and silent refresh

```
apiClient request interceptor adds  Authorization: Bearer <access>
                                    X-CSRF-Token: <ca_csrf cookie>   (POST/PUT/PATCH/DELETE)
Flask jwt_callbacks.check_if_token_revoked:
     user exists? active? not deleted? token "tv" == users.token_version ?
401 token_expired ──▶ apiClient calls POST /auth/refresh ONCE (shared by all
                      concurrent requests), stores the new access token,
                      retries the original request.
```

On page reload the access token is gone (it was only in memory), so
`App.jsx` dispatches `restoreSession()` → `/auth/refresh` → user is back.

### 2.4 Refresh-token rotation and theft detection

Each refresh **revokes** the presented token (`revoked_reason = "rotated"`)
and issues a new one in the same `family_id`. If a rotated token is ever
presented again — which normally only happens if it was stolen and both the
thief and the user use it — the entire family is revoked and the event is
written to `audit_logs` as `auth.refresh_token_reuse`. A 10-second grace
window returns `refresh_race` instead, so two browser tabs refreshing at the
same instant do not log the user out (the client simply retries).

### 2.5 Logout, password reset, change password

| Action | What is revoked |
| ------ | --------------- |
| Logout | The current session's refresh-token family; cookies cleared. |
| Reset password (e-mail link) | Every refresh token of the user **and** every access token (token_version bump). |
| Change password (logged in) | Same as reset, then a fresh session is issued for the current device. |
| Admin changes roles / deactivates | Every refresh token and every access token of that user. |

### 2.6 RBAC

```
roles(id, name)            student | instructor | admin
user_roles(user_id, role_id, assigned_at)
```

* Public registration → `student` only.
* `flask --app run create-admin` bootstraps the first admin from the server console.
* Only admins call `PUT /admin/users/<id>/roles`.
* Backend enforcement: `@roles_required("admin")` in `app/security/decorators.py`
  reads roles **from the database**, not from the token.
* Frontend: `ProtectedRoute roles={["admin"]}` only hides UI. Remove it and
  the API still answers 403.
* Policy: no self-demotion, no self-deactivation, last active admin is protected.

## 3. Advanced: design decisions and trade-offs

| Decision | Alternative | Why we chose it |
| -------- | ----------- | --------------- |
| Access token in memory | localStorage | XSS can read localStorage; memory dies with the tab and is restored via the cookie. |
| Opaque refresh token + DB row | JWT refresh token | Opaque tokens can be revoked, listed (Settings → Active sessions) and reuse-detected. |
| `token_version` claim | JWT deny-list table | One integer per user; invalidates *all* access tokens instantly without storing every `jti`. Cost: one indexed user lookup per request (we need the user anyway). |
| SameSite=Strict **and** double-submit CSRF | Either alone | Defence in depth: SameSite depends on browser behaviour; the header check does not. |
| Cookie path `/api/v1/auth` | `/` | The refresh token is only sent to the endpoints that need it, shrinking exposure. |
| SHA-256 for tokens, scrypt for passwords | scrypt for both | Tokens are 256-bit random — no brute force possible — and must be looked up by hash. |
| Generic replies for forgot/resend | Specific errors | Prevents account enumeration. |
| Token in URL **fragment** (`#token=`) | Query string | Fragments are never sent to servers, so tokens do not land in logs or Referer headers. |

### Known limitations (honest list)

* E-mail is not actually sent: the `console` mail backend prints links to the backend terminal. SMTP needs your credentials.
* Rate limiting uses in-process memory: limits reset on restart and are per-process. Use Redis (`RATELIMIT_STORAGE_URI`) before running several workers.
* Client IP comes from `request.remote_addr`. Behind a reverse proxy you must enable Werkzeug `ProxyFix`, or every user shares the proxy's IP for rate limiting and audit.
* After 10 wrong passwords for one e-mail address in 15 minutes, logins for it are refused until the time is over, from every IP address. Successful logins do not count. No MFA yet.
* 10 logins per minute per IP address can be too few for a classroom behind one address.
* The complete review with all open points is in [SECURITY_REVIEW.md](SECURITY_REVIEW.md).

## 4. Interview questions you should now be able to answer

1. Why are access tokens short-lived but refresh tokens long-lived?
2. How does refresh-token rotation detect a stolen token?
3. Why is the refresh token in an HttpOnly cookie but the access token is not in a cookie at all?
4. What is CSRF and why does a cookie-authenticated endpoint need protection while a Bearer-token endpoint does not?
5. How does CyberArena make a role change take effect immediately even though JWTs are stateless?
6. Why does login run a password hash check even when the e-mail does not exist?
7. Why must RBAC be enforced on the server even when the UI hides admin pages?

## 5. Practical exercises

1. In `backend/tests/test_auth_sessions.py`, write a test proving that a refresh with a CSRF header that does not match the cookie is rejected.
2. Add `last_used_at` to `refresh_tokens` (new Alembic migration) and show it in Settings → Active sessions.
3. In the browser DevTools → Application → Cookies, find `ca_refresh` and confirm you cannot read it via `document.cookie` in the console.
4. Change `JWT_ACCESS_TOKEN_EXPIRES` to 1 minute locally, open the Network tab, wait, then click around: watch `/auth/refresh` fire once and the original request retry.
