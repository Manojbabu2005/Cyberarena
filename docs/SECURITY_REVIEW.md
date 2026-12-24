# Security review (Phase 9, 2026-12-24; additions of Phase 10 at the end of section 2)

What protects CyberArena, how each protection was tested, and what is still
open. "Tested" means a test or a check was run and passed, not that the code
exists. Results and commands are in [TESTING_REPORT.md](TESTING_REPORT.md).

**Conclusion:** no known critical or high-severity problem remains in the
local application. It is **not** approved for the public internet: see
section 4. This was a self-review with automated tools, not a penetration test
by an independent person.

## 1. Problems found and fixed in this phase

| Problem | Effect | Fix |
| ------- | ------ | --- |
| Flask 3.1.0, Flask-CORS 5.0.0, python-dotenv 1.0.1, pytest 8.3.5 and 7 npm packages (2 critical) had published advisories | Known weaknesses in dependencies | Upgraded; both audits now report 0 |
| An unknown `FLASK_ENV` (a typing mistake such as `prodution`) started **development** mode | A server meant for production would have run with weak development settings | The app refuses to start |
| `run.py` could switch on the debugger in production | Anyone who reaches the debugger can run code | Never on in production |
| Login was limited per IP address only | Guessing one account's password from many addresses | Also 10 failures per e-mail address in 15 minutes |
| Routes without their own limit had none | Easy to overload | Default limit per IP (`RATELIMIT_DEFAULT`) |
| A NUL character in a text field caused an error 500 on PostgreSQL | Unhandled error | 400 `invalid_value` |
| A huge `page` number caused an error 500 | Unhandled error | Page limited to 100,000 |
| Private API answers could be stored by browser caches | Data left on shared computers | `Cache-Control: no-store` for every answer to a logged-in request |
| **When several learners started a lab at the same moment, all of them could be refused** | A whole class locked out although places were free | Places are given out one at a time under a database lock |

## 2. Controls and their tests

| Area | Control | Tested by |
| ---- | ------- | --------- |
| Unauthorised access | Every API route needs a login unless it is on a short public list | `test_security.py` walks through **all** routes, so a new unprotected route fails the test |
| Privilege escalation | Roles are checked in Flask and read from the database, never from the token | all staff routes as student, all admin routes as instructor, forged role claims |
| Token misuse | Short access token in memory, rotating refresh token, reuse detection, `token_version` | wrong key, `alg: none`, expired, wrong type; `test_auth_sessions.py`, `test_concurrency.py` |
| Cross-user access | Object-level checks answer 404 | tests per module; a second learner got 404 on five requests to a running lab |
| Malicious input | marshmallow schemas, SQLAlchemy parameters, Markdown without raw HTML | broken JSON, wrong types and odd query strings on every route |
| XSS, second layer | Content Security Policy in the production build | a script injected in the browser was blocked; no page and not the terminal was disturbed |
| Uploads | Type detected from content, size limits, random names | `test_profile.py`, `test_authoring_phase7.py` |
| Secrets | Production refuses missing or default keys; nothing secret in git history | `test_config.py`, search through the whole history |
| Answers and flags | Hashed, never sent before submission | `test_quizzes.py`, `test_ctf.py` |
| Lab isolation | No internet, no capabilities, read-only system, limits for CPU, memory and processes | `test_lab_docker.py` with real containers |
| Resource exhaustion | Limits per user and per platform for labs, terminals and requests | `test_labs.py`, `test_lab_terminal.py`, six real labs started at once |
| Error messages | No internal details | `test_unexpected_errors_reveal_nothing` |

**Phase 10:** the new public contact form accepts only known fields, is limited to 5
messages per minute and 30 per hour per IP address, and shows its text without HTML.
Only admins can read messages (`test_contact.py`, browser). The notification to
admins contains no personal data.

Static analysis (Bandit, Phase 9): 0 high. 2 medium, both checked and harmless (a
`/tmp` path *inside* the lab container and a quiz text). 9 low.

## 3. Rules when you add something

1. A new route gets `@auth_required` or `@roles_required`. If it must be public, add it to the list in `test_security.py` and be able to say why.
2. Load objects through a function that checks the owner. Return 404, not 403.
3. Validate with a schema; never pass request data to SQL, a shell or Docker.
4. Run `pytest` and both audits (commands in the testing report).

## 4. Open points

| Point | Risk | Needed before a public launch |
| ----- | ---- | ----------------------------- |
| Containers share the kernel of the host | A kernel bug could break isolation | gVisor or virtual machines, on a separate host |
| Flask's development server is used | Not made for hostile traffic | A production WSGI server behind HTTPS |
| Request limits are kept in memory | Each process counts separately; a restart resets them | Redis |
| Limits per IP address | A classroom behind one address shares 10 logins per minute | Raise the limit, or a trusted proxy setup |
| 10 wrong passwords block *any* login to that address for up to 15 minutes | Somebody can annoy a user on purpose | Accepted: guessing is the greater danger |
| Uploaded lesson files open without login if you know the random address | A shared link keeps working | Signed links |
| No second factor (MFA) | A stolen password is enough | MFA, at least for admins |
| Expired refresh tokens stay in the database | Table grows; they cannot be used | A cleanup job |
| The contact form has no spam filter | Somebody with many addresses can fill the inbox | Spam check, automatic deletion after some months |
| A learner cannot export or delete their own account | Required by law in many countries for a public service | Both functions |
| E-mail is only printed to the terminal | No real verification or reset | An SMTP account |
