# Virtual lab architecture (Phase 6)

## 1. What happens when a student clicks "Start lab"

```
Browser                Flask                         Docker (this computer)
  | POST start  ------> published? enrolled? free slot?
  |                     INSERT lab_sessions (unique active_key)
  |                     provision ------------------> private network (if the lab needs one)
  |                                                   locked-down container(s), lab-setup
  | <-- session --------  status = running
  | POST terminal-ticket  one-time ticket, 30 seconds, stored hashed
  | WebSocket, first message = ticket
  |        <=========== gateway <===================> bash in the student's container
  | answers ----------->  checked on the server, points in the ledger
  | POST stop --------->  close terminals -> remove containers -> save result
```

New ideas:

* **Container**: a process with its own view of files, users and network. It is
  not a full virtual machine: it shares the kernel of the computer it runs on.
* **WebSocket**: a connection that stays open in both directions. HTTP answers
  one question at a time; a terminal needs a continuous conversation.
* **Compare-and-set**: "change the status to stopping, *only if* it is still
  running". When two requests race, the database lets exactly one win.

## 2. Files

| File | Role |
| ---- | ---- |
| `labs/images/lab-base/` | The one image, and the scripts that create lab files |
| `backend/app/labs/templates.py` | Allow-list: images, commands, networks, hard maximums |
| `backend/app/labs/docker_runtime.py` | Creates and removes containers; all isolation options |
| `backend/app/services/lab_service.py` | Access, session states, answers, points, results |
| `backend/app/services/lab_terminal.py` | Tickets and the WebSocket gateway |
| `backend/app/services/lab_maintenance.py` | Sweeper: expiry, crashes, orphans |
| `backend/app/services/lab_authoring_service.py` | Lab management and review |
| `frontend/src/components/labs/LabTerminal.jsx` | xterm.js and the browser end of the WebSocket |

Tables: `labs`, `lab_tasks`, `lab_sessions`, `lab_machines`, `lab_task_attempts`,
`lab_session_events`, `lab_terminal_tickets` (migration `88c14b46c8ae`).
Templates and quotas from the specification's "supporting tables" list are source
code and columns of `labs`, so that no API call can introduce a new image or command.

## 3. Isolation layers

| Layer | Setting | Tested in `test_lab_docker.py` |
| ----- | ------- | ----- |
| User | uid 1000, no sudo, no setuid files, `no-new-privileges` | yes |
| Kernel rights | all capabilities dropped, never privileged, default seccomp filter | yes |
| Files | read-only root; small `tmpfs` for the home folder and `/tmp` | yes |
| Host | no mounts, no Docker socket, no devices, no published ports | yes |
| Network | none, or a private bridge per session without a gateway | yes: other student, internet, host and Docker addresses |
| Resources | CPU, memory without swap, 128 processes | yes (CPU: setting only) |
| Lifetime | time limit, idle limit, `timeout` inside the container, sweeper | yes |

Session rules: one active lab per user (unique constraint), a platform-wide cap,
another user's session is always `404`, flags differ per session.

## 4. Honest limits

* **Containers share the host kernel.** A kernel vulnerability could break the
  isolation. This setup is meant for coursework and demos on a trusted machine. Do
  not offer it to the public; that needs separate virtual machines or a sandbox
  such as gVisor, behind the same `LabRuntime` interface.
* The backend can control Docker, which is equal to administrator rights on that
  machine. `run.py` therefore listens on `127.0.0.1` only. In production labs are
  off unless `LAB_RUNTIME=docker` is set.
* Stop/reset close terminals at once only in the process that holds them; with
  several worker processes the others notice within 5 seconds.
* Starting a lab keeps its HTTP request open for a few seconds. A job queue would
  be better for many simultaneous users.
* The network lab was tested with two sessions side by side, not under load.

## 5. Running it

Start Docker Desktop, then once:

```powershell
cd backend
flask --app run labs-build-image
```

`python run.py` starts the sweeper too. With another web server, run it separately:

```powershell
flask --app run labs-sweep --loop
```

Settings (`.env`): `LAB_RUNTIME`, `LAB_INSTANCE_ID`, `LAB_MAX_CONCURRENT_SESSIONS`,
`LAB_IDLE_TIMEOUT_MINUTES`, `LAB_SWEEP_SECONDS`. Two backends with different databases on
one computer need different `LAB_INSTANCE_ID`s, or each removes the other's labs.

To see lab containers: `docker ps --filter label=cyberarena.session`

Places are given out one at a time (`start_session` takes a PostgreSQL advisory
lock), so a class that starts together fills every place and never exceeds the
limit. Measurements: [TESTING_REPORT.md](TESTING_REPORT.md) section 3.

## 6. Adding an environment

1. Add a scenario to `labs/images/lab-base/bin/lab-setup`.
2. Add a `LabTemplate` in `templates.py`; list its per-session flags in `tokens`.
3. Change the image version in `IMAGE`, rebuild, and extend `test_lab_docker.py`.
4. Create the lab in the management page and submit it for review.

## 7. Dependencies added

| Package | Why |
| ------- | --- |
| `docker` 7.2 | Official Docker SDK for Python (named in the specification) |
| `flask-sock` 1.0 (with `simple-websocket`) | WebSocket routes in Flask without changing the web server |
| `@xterm/xterm` 6, `@xterm/addon-fit` | Browser terminal (named in the specification); loaded only in the workspace |

## 8. Exercises

1. Start the network lab and run `ip route`. Why is there no `default` line?
2. In a lab, try `touch /etc/test`, then `id`. Which two layers stop you?
3. Read `_transition` in `lab_service.py`. What would go wrong with "read the status, then write it"?
4. Why is the terminal ticket sent as a message and not in the URL?
5. Remove `cap_drop` from `container_options` and run `test_lab_docker.py`. Which tests fail? Put it back.
