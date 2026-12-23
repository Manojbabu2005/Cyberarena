"""
FILE: app/seed/sample_labs.py

PURPOSE:
    Three safe practice labs for development and demos (Phase 6): Linux
    files, SSH log analysis and private-network service discovery. The
    network lab only ever reaches the session's own web01 container.

    Fixed answers here can be worked out from data the student sees; they
    are hashed before storage. Labs for graded use belong in the management
    UI instead, because anyone with this repository can read this file.

CONNECTIONS:
    Called from sample_content.seed. Files are made by
    labs/images/lab-base/bin/lab-setup, so keep answers and script in step.
"""
from app.extensions import db
from app.models import ContentStatus, Lab, LabTask
from app.services.lab_service import hash_answer
from app.utils.time import utcnow

LABS = [
    {
        "slug": "linux-files-and-permissions",
        "title": "Linux files and permissions",
        "summary": "Find your way around a Linux home folder, uncover a hidden file and fix a permission problem.",
        "category": "linux-fundamentals", "difficulty": "beginner", "estimated_minutes": 25, "duration_minutes": 45,
        "template_key": "linux-files",
        "description": "Sample lab. You get your own small Linux machine with a home folder full of files. Practise the commands every analyst uses daily.",
        "objectives": ["List and search files, including hidden ones", "Read the permission string shown by ls -l", "Change permissions with chmod"],
        "prerequisites": "None. This is a good first lab.",
        "instructions": "Work in your home folder, `/home/student`.\n\nUseful commands: `ls -la`, `cd`, `cat`, `find`, `wc -l`, `chmod`.\n\nFlags look like `CA{...}` and are different in every session.",
        "tasks": [
            {"title": "Count the text files", "instructions": "How many files ending in `.txt` are there inside `documents`, including its subfolders?", "hint": "`find documents -name '*.txt' | wc -l`", "points": 10, "answer": "6"},
            {"title": "Find the hidden note", "instructions": "One file in `documents` is hidden. Read it and enter its flag.", "hint": "Names starting with a dot are hidden. `ls -a` shows them.", "points": 15, "token_key": "hidden"},
            {"title": "Unlock the locked file", "instructions": "You own `projects/locked.txt` but cannot read it. Fix its permissions and enter the flag inside.", "hint": "`chmod u+r <file>` gives the owner read permission.", "points": 15, "token_key": "locked"},
        ],
    },
    {
        "slug": "investigate-ssh-brute-force",
        "title": "Investigate an SSH brute-force attack",
        "summary": "Use grep, sort and uniq on an authentication log to find the attacker and the compromised account.",
        "category": "log-analysis", "difficulty": "intermediate", "estimated_minutes": 30, "duration_minutes": 60,
        "template_key": "ssh-logs",
        "description": "Sample lab. A server's `auth.log` shows a burst of failed logins. The log is synthetic; its addresses come from ranges reserved for documentation.",
        "objectives": ["Filter log lines with grep", "Count and rank values with sort and uniq", "Connect failed and successful logins into one story"],
        "prerequisites": "Basic Linux commands.",
        "instructions": "The evidence is in `~/logs/auth.log`.\n\nBuild a pipeline one step at a time: filter, extract, sort, count.",
        "tasks": [
            {"title": "Identify the attacker", "instructions": "Which IP address has the most failed password attempts?", "hint": "`grep 'Failed password' logs/auth.log | grep -oE 'from [0-9.]+' | sort | uniq -c`", "points": 15, "answer": "203.0.113.77"},
            {"title": "Measure the attack", "instructions": "How many failed password attempts came from that address?", "hint": "`grep -c` counts matching lines.", "points": 15, "answer": "47"},
            {"title": "Find the compromised account", "instructions": "Which user account did the attacker finally log in to?", "hint": "Look for `Accepted password` from the same address.", "points": 20, "answer": "backup"},
        ],
    },
    {
        "slug": "discover-services-on-a-private-network",
        "title": "Discover services on a private network",
        "summary": "Resolve a hostname, check which ports are open and read a web page and a service banner.",
        "category": "networking-fundamentals", "difficulty": "beginner", "estimated_minutes": 30, "duration_minutes": 60,
        "template_key": "recon-pair",
        "description": "Sample lab. Your workstation shares a private network with one server, `web01`. Nothing else is reachable: no internet, no other students.",
        "objectives": ["Resolve a name to an IP address", "Test TCP ports with nc", "Inspect an HTTP response with curl"],
        "prerequisites": "Know what an IP address and a port are.",
        "instructions": "Your target is `web01`. Only ever scan systems you are authorised to test; here, that is this one machine.\n\nUseful commands: `getent hosts web01`, `ping -c 2 web01`, `nc -zv web01 <port>`, `curl http://web01:<port>/`.",
        "tasks": [
            {"title": "Find the web server port", "instructions": "`web01` serves a web page on a port between 8000 and 8100. Which one?", "hint": "`for p in $(seq 8000 8100); do nc -z -w1 web01 $p && echo $p; done`", "points": 15, "answer": "8080"},
            {"title": "Read the page source", "instructions": "A developer left a note in the HTML of the web page. Enter its flag.", "hint": "`curl` prints the raw HTML, including comments.", "points": 15, "token_key": "http"},
            {"title": "Grab the banner", "instructions": "Another service listens between 9000 and 9100. Connect to it and enter the flag in its banner.", "hint": "Find the port as before, then `nc -w2 web01 <port>`.", "points": 20, "token_key": "banner"},
        ],
    },
]


def seed_labs(instructor) -> list[str]:
    created = []
    for spec in LABS:
        if db.session.execute(db.select(Lab.id).filter_by(slug=spec["slug"])).first():
            continue
        lab = Lab(author_id=instructor.id, status=ContentStatus.PUBLISHED.value, published_at=utcnow(),
                  **{k: v for k, v in spec.items() if k != "tasks"})
        for position, task in enumerate(spec["tasks"]):
            answer = task.get("answer")
            lab.tasks.append(LabTask(position=position, answer_hash=hash_answer(answer) if answer else None,
                                     **{k: v for k, v in task.items() if k != "answer"}))
        db.session.add(lab)
        created.append(spec["title"])
    return created
