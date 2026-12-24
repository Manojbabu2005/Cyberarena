# Backend guide

Flask, SQLAlchemy, marshmallow. The address of every endpoint is in
[API_DOCUMENTATION](API_DOCUMENTATION.md); tables are in [DATABASE_GUIDE](DATABASE_GUIDE.md).

## 1. Beginner

**API:** the browser sends a request (`GET`, `POST` …), the server answers with JSON and a number.

| Status | Meaning here |
| ------ | ------------ |
| 200, 201 | Done; created |
| 400, 422 | Request not possible; a field is wrong (`error.details` names it) |
| 401 | Not logged in, or the token expired |
| 403 | Logged in, but not allowed |
| 404 | Does not exist, *or belongs to somebody else* |
| 409 | Not possible in the current state, for example already published |
| 429 | Too many requests |

**Route:** a function connected with an address. This is a complete one:

```python
@contact_bp.post("/contact")
@limiter.limit("5 per minute; 30 per hour")
def send_message():
    contact_service.submit(_body(ContactSchema()))
    return success(None, "Message sent.", 201)
```

**Blueprint:** a group of routes (one per folder in `backend/app/api`).

## 2. Intermediate

### The contact form is the best first example

It is small and has every layer. Read in this order:
`backend/app/models/contact.py`, `backend/app/schemas/contact.py`,
`backend/app/services/contact_service.py`, `backend/app/api/contact/routes.py`,
`backend/tests/test_contact.py`.

### Rules in every service

1. The service commits, once, at the end. Notifications and audit entries join the same transaction, so either everything is saved or nothing.
2. Problems are raised as `ApiError(409, "content_locked", "…")`. `errors.py` turns them into JSON. Unexpected errors answer 500 without details.
3. Load an object through a function that checks its owner.
4. Times are stored in UTC; use `utcnow()`.

### Why an application factory

`create_app("testing")` builds a fresh app for each test, with another database.
A global `app` object would make that impossible and cause circular imports.

### Settings

`config.py` reads them from the environment (`.env` locally). Production refuses
to start with missing or weak keys, and an unknown `FLASK_ENV` stops the program
instead of guessing.

## 3. Advanced

* **Two requests at once.** "Read, check, write" is wrong if another request writes in between. Used here: unique constraints (points, enrolments), row locks (`with_for_update`), conditional updates (`_transition` in `lab_service.py`) and an advisory lock for free lab places. `backend/tests/test_concurrency.py` proves them on PostgreSQL.
* **N+1 queries.** One query for a list plus one per row. Load related rows together with `selectinload`. `backend/tests/test_query_count.py` fails if the number grows with the data.
* **Side effects after the commit.** Badges are awarded after the lesson is saved. If that fails, the lesson still counts and the badge is caught up later.
* **Sessions and long work.** Never keep a transaction open while Docker works; the lab service commits first.

## 4. Commands

Run in `backend` with the virtual environment active, each as `flask --app run <command>`:

| Command | Effect |
| ------- | ------ |
| `db upgrade` | Update the database |
| `create-admin --email … --name …` | First administrator; asks for the password |
| `seed-roles` | Create missing roles (the migration already does) |
| `seed-sample-content --instructor-email …` | Sample courses, challenges and labs |
| `seed-achievements`, `award-achievements` | Standard badges; give earned ones |
| `labs-build-image` | Build the lab machine |
| `labs-sweep [--loop]` | Clean up labs without `run.py` |

## 5. Recipe: a new endpoint

1. Write the test first: right user, wrong user, wrong input.
2. Schema → service → route with `@auth_required` or `@roles_required("admin")`.
3. Document it. Two tests watch you: one for missing protection, one for missing documentation.

## 6. Interview questions

1. *Authentication or authorisation?* Who are you; what may you do.
2. *Why 404 for somebody else's object?* A 403 would confirm that it exists.
3. *How does SQLAlchemy prevent SQL injection?* Values are sent separately from the statement.
4. *What is idempotent?* Repeating the request changes nothing more, for example enrolling twice.
5. *Why is a check in Python not enough against duplicates?* Two requests can both pass it; only the database sees both.

## 7. Exercises

1. Beginner: call `/api/v1/health/db` with the database running and stopped. Compare status and text.
2. Intermediate: add an optional field `course` to contact messages, through all layers.
3. Advanced: remove the unique constraint `uq_points_once_per_source` in a test database and run `test_concurrency.py` there. Explain the result.
