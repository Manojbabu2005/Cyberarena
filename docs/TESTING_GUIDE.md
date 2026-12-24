# Testing guide

How to run and write tests. The latest results are in [TESTING_REPORT](TESTING_REPORT.md).

## 1. Beginner

A test prepares something, does one thing and checks the result:

```python
def test_only_admins_read_messages(client):
    make_user()
    r = client.get("/api/v1/admin/contact-messages", headers=bearer(login(client)))
    assert r.status_code == 403
```

| Kind | Tool | Question |
| ---- | ---- | -------- |
| Backend | pytest | Does the API follow the rules? |
| Frontend | Vitest, Testing Library | Does a person see and get the right thing? |
| Labs | pytest with real containers | Is the isolation real? |
| By hand | Browser | Does it work together and look right? |

## 2. Run

| What | Where | Command | Time on the test laptop |
| ---- | ----- | ------- | ----------------------- |
| All backend tests | `backend` | `.\.venv\Scripts\python.exe -m pytest -q` | several minutes |
| One file | `backend` | `… -m pytest -q tests/test_ctf.py` | seconds |
| By name | `backend` | `… -m pytest -q -k "refresh"` | seconds |
| Frontend | `frontend` | `npm test` | under a minute |
| While you work | `frontend` | `npm run test:watch` | |

An `s` means *skipped*: races need PostgreSQL, isolation needs Docker. Skipped is
not passed. PostgreSQL: [DEVELOPMENT_SETUP](DEVELOPMENT_SETUP.md) section 6.

## 3. Intermediate: which file tests what

| Topic | Files in `backend/tests` |
| ----- | ------------------------ |
| Accounts and tokens | `test_auth_*.py`, `test_rbac_admin.py`, `test_rate_limit.py` |
| Learning | `test_catalog.py`, `test_learning.py`, `test_quizzes.py`, `test_authoring*.py` |
| Challenges, points | `test_ctf*.py`, `test_gamification.py` |
| Labs | `test_labs.py`, `test_lab_*.py` |
| Everything at once | `test_security.py` (all routes), `test_documentation.py`, `test_query_count.py` |
| Simultaneous requests | `test_concurrency.py` |

Helpers: `make_user`, `login`, `bearer` in `conftest.py`; `make_lab`, `start` in
`lab_helpers.py`; `renderWithProviders` in `frontend/src/test/utils.jsx`.

### Good tests here

* Check behaviour, not the inside: status and data; text and buttons by their role.
* Always include somebody who is *not* allowed.
* A bug first gets a failing test, then the repair.
* Frontend tests replace the service functions. A request to a real network fails on purpose.

## 4. Advanced

* **SQLite is not PostgreSQL.** Locks, NUL characters and simultaneous writes behave differently. Run both before a release.
* **Fake and real runtime.** Lab rules are tested with `fake_runtime.py` (fast); only `test_lab_docker.py` proves isolation. A fake can never prove security.
* **Time.** Tests change the stored date instead of waiting.
* **Load:** `backend/tools/load_test.py`. Compare before and after on the same computer; absolute numbers from a laptop mean little.
* **Accessibility:** axe-core finds missing names and weak contrast, not whether the site is pleasant to use with a screen reader.

## 5. Release checklist

- [ ] Backend on SQLite and PostgreSQL, `test_lab_docker.py` alone
- [ ] `npm test`, `npm run build`
- [ ] Both audits ([TESTING_REPORT](TESTING_REPORT.md) section 6)
- [ ] `flask --app run db check` finds no difference
- [ ] Register → course → quiz → lab → challenge → admin once by hand
- [ ] Results and everything *not* tested written into the report

## 6. Interview questions

1. *Unit or integration test?* One function alone, or several real parts together. Most API tests here are integration tests.
2. *When do you mock?* At a border you do not want to test: the network, Docker, the clock.
3. *Does 100 % coverage prove correctness?* No. It shows executed lines, not checked results.
4. *What is a flaky test?* It fails now and then without a change; usually time or order. Repair the cause, do not repeat it until it is green.

## 7. Exercises

1. Beginner: change an expected status in a test and read the message.
2. Intermediate: test that an instructor cannot delete a contact message.
3. Advanced: remove one `@roles_required` and predict which tests fail before you run them. Put it back.
