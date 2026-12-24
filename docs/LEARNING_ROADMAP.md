# Learning roadmap: understand the whole project

The final learning guide. Goal: you can explain, change and defend every part.
Tick your progress in [LEARNING_PROGRESS](LEARNING_PROGRESS.md), which also lists the
files to study.

**How to study:** read a guide, open the files, *predict* what happens, then try it.
Break something on purpose, see which test fails, repair it. Work on a branch of
your own, so nothing can be lost.

## Stage 1: use it (beginner)

| Do | Read |
| -- | ---- |
| Install and run it | [DEVELOPMENT_SETUP](DEVELOPMENT_SETUP.md) |
| Play all three roles for an hour | [PROJECT_OVERVIEW](PROJECT_OVERVIEW.md) |
| Find your way through the folders | [FOLDER_STRUCTURE_GUIDE](FOLDER_STRUCTURE_GUIDE.md) |

You are ready when you can say what each folder is for without looking.

## Stage 2: follow one request (beginner)

The contact form is small and touches every layer. In this order:

1. `frontend/src/pages/public/Contact.jsx`: the form
2. `frontend/src/services/contactService.js`: the call
3. `backend/app/api/contact/routes.py`: the route
4. `backend/app/schemas/contact.py`: the checks
5. `backend/app/services/contact_service.py`: the rule
6. `backend/app/models/contact.py`: the table
7. `backend/tests/test_contact.py`: the proof

Read alongside: first parts of [FRONTEND_GUIDE](FRONTEND_GUIDE.md), [BACKEND_GUIDE](BACKEND_GUIDE.md), [DATABASE_GUIDE](DATABASE_GUIDE.md).

You are ready when you can draw this path on paper.

## Stage 3: the core (intermediate)

| Topic | Guide | You can explain |
| ----- | ----- | --------------- |
| Login and roles | [AUTHENTICATION_AND_RBAC](AUTHENTICATION_AND_RBAC.md) | Two tokens, rotation, why the frontend is not enough |
| Learning | [LEARNING_MANAGEMENT](LEARNING_MANAGEMENT.md) | Review workflow, where the percentage comes from |
| Dashboard | [STUDENT_DASHBOARD](STUDENT_DASHBOARD.md) | How a streak is calculated |
| Challenges | [CTF_SYSTEM_GUIDE](CTF_SYSTEM_GUIDE.md) | Why points cannot be collected twice |
| Tests | [TESTING_GUIDE](TESTING_GUIDE.md) | Which test protects which rule |

Build something small: an optional phone number on the contact form, through all layers, with test and documentation.

## Stage 4: the difficult parts (advanced)

| Topic | Guide | You can explain |
| ----- | ----- | --------------- |
| Labs | [VIRTUAL_LAB_ARCHITECTURE](VIRTUAL_LAB_ARCHITECTURE.md) | Every isolation layer and what it does not stop |
| Security | [SECURITY_GUIDE](SECURITY_GUIDE.md), [SECURITY_REVIEW](SECURITY_REVIEW.md) | Threats, defences, open points |
| Simultaneous requests | [DATABASE_GUIDE](DATABASE_GUIDE.md) section 7 | Constraint, lock, conditional update |
| Architecture | [COMPLETE_ARCHITECTURE](COMPLETE_ARCHITECTURE.md) | Each decision and its price |
| Speed | [TESTING_REPORT](TESTING_REPORT.md) section 2 | What was slow and why |

Build something larger: a new lab template with its own test.

## Stage 5: present it

Practise the five-minute demonstration in [PROJECT_OVERVIEW](PROJECT_OVERVIEW.md) until it
works twice in a row. Prepare a video recording in case the projector or network fails.

### Questions an examiner is likely to ask

| Question | Short answer; look up the details |
| -------- | --------------------------------- |
| What is new compared with TryHackMe? | Not the idea. Own implementation, self-hosted, with course authoring and review, labs on your own computer, and every number traceable |
| Why Flask and not Django? | Small and explicit: each part (login, roles, validation) is visible. Django would have brought an admin site |
| How do you stop a student from breaking out? | Layers: no internet, no capabilities, read-only, limits, normal user. The kernel is shared, therefore not for the public internet |
| How is a flag stored? | As a hash; comparison only on the server |
| What if two requests arrive together? | Unique constraint in the database; proven in `test_concurrency.py` |
| How many users can it serve? | On this laptop about 16–18 requests per second. 100 learners who read before clicking are fine. Measured, not estimated |
| What was the hardest bug? | All simultaneous lab starts were refused, because each request saw the others. Now places are given out one at a time under a lock |
| Is it secure? | No known serious problem in the local version, tested by ourselves. Section 4 of the security review lists what is open |
| What would you do next? | E-mail, WSGI server and Redis, then stronger lab isolation |

Say honestly which parts were built with the help of an AI assistant, following the
rules of your college. What counts is that you can explain and change the code. That
is what these stages are for.

## Schedule (suggestion, about one hour a day)

| Week | Stage |
| ---- | ----- |
| 1 | 1 and 2 |
| 2–3 | 3, one topic every two or three days, with its exercises |
| 4–5 | 4 |
| 6 | 5 and everything in "Knowledge gaps" |

## Beyond the project

HTTP and SQL basics → OWASP Top 10 → Docker networking → Linux capabilities and
namespaces → a WSGI deployment on a test machine. Attack only systems that belong
to you or whose owner has allowed it in writing.
