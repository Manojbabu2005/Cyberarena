"""
FILE: app/seed/sample_content.py

PURPOSE:
    A small, genuine starter curriculum for local development and demos,
    loaded with:  flask --app run seed-sample-content --instructor-email you@example.com

    It is labelled "Sample course" in every summary so it is never mistaken
    for the final curriculum. Running it twice does nothing the second time
    (courses are matched by slug). External links point to primary sources
    (Linux man pages, IETF RFCs). No video links are included because none
    have been reviewed yet. It also loads the sample CTF challenges
    (app/seed/sample_challenges.py, Phase 5).
"""
from app.extensions import db
from app.models import Category, ContentStatus, Course, LearningPath, Lesson, LessonResource, Module, Question, Quiz, QuizOption, path_courses
from app.utils.time import utcnow

CATEGORIES = [("linux", "Linux"), ("networking", "Networking"), ("defensive-security", "Defensive Security")]


def q(prompt, qtype, options, explanation):
    return {"prompt": prompt, "type": qtype, "options": options, "explanation": explanation}


COURSES = [
    {
        "slug": "linux-command-line-fundamentals",
        "title": "Linux Command Line Fundamentals",
        "summary": "Sample course: navigate the Linux filesystem, inspect files and understand permissions.",
        "description": "Most servers and security tools run on Linux. This course teaches the shell skills every analyst needs: moving around the filesystem, reading files, and understanding who is allowed to do what.",
        "prerequisites": "None. You only need curiosity and a web browser.",
        "difficulty": "beginner",
        "category": "linux",
        "modules": [
            {
                "title": "Getting around the shell",
                "lessons": [
                    {
                        "title": "What is a shell?",
                        "minutes": 6,
                        "content": """## The shell is a conversation

A **shell** is a program that reads the commands you type and asks the operating system to run them. On most Linux systems the default shell is **Bash**.

A command line usually looks like this:

```
analyst@cyberarena:~$ whoami
analyst
```

* `analyst` is the logged-in user, `cyberarena` the host name.
* `~` means *your home directory*.
* `$` means you are a normal user (`#` would mean *root*, the all-powerful administrator).

### Why security people live in the shell
Logs, configuration files and most security tools are text-based. The shell lets you search, filter and automate work on that text far faster than a graphical interface.""",
                        "resources": [("Bash reference manual (GNU)", "https://www.gnu.org/software/bash/manual/bash.html")],
                    },
                    {
                        "title": "Navigating the filesystem",
                        "minutes": 10,
                        "content": """## Everything starts at `/`

Linux has a single directory tree that starts at the **root directory** `/`.

| Command | What it does |
| ------- | ------------ |
| `pwd` | print the directory you are in |
| `ls -la` | list everything here, including hidden files, with details |
| `cd /var/log` | change into `/var/log` (an **absolute** path) |
| `cd ..` | go up one level (a **relative** path) |
| `cat file.txt` | print a file |
| `less file.txt` | page through a long file (`q` quits) |

### Important locations
* `/etc` — system configuration
* `/var/log` — log files, a favourite place for defenders
* `/home/<user>` — users' personal files
* `/tmp` — temporary files, often abused by attackers because everyone can write there""",
                        "resources": [("ls(1) manual page", "https://man7.org/linux/man-pages/man1/ls.1.html")],
                        "quiz": {
                            "title": "Filesystem check",
                            "questions": [
                                q("Which command shows the directory you are currently in?", "single",
                                  [("pwd", True), ("ls", False), ("cd", False), ("whoami", False)],
                                  "`pwd` stands for *print working directory*."),
                                q("`/var/log/auth.log` is an absolute path.", "true_false",
                                  [("True", True), ("False", False)],
                                  "It starts at the root `/`, so it is absolute."),
                                q("Which directories commonly matter to a defender investigating a Linux host? (choose all that apply)", "multiple",
                                  [("/var/log", True), ("/etc", True), ("/tmp", True), ("/usr/share/doc", False)],
                                  "Logs live in /var/log, configuration in /etc, and /tmp is world-writable so attackers often drop files there."),
                            ],
                        },
                    },
                ],
            },
            {
                "title": "Files and permissions",
                "lessons": [
                    {
                        "title": "Reading permissions",
                        "minutes": 12,
                        "content": """## Reading `ls -l` output

```
-rwxr-x--- 1 alice analysts 4096 Dec 21 10:00 report.sh
```

The first column has 10 characters:

1. type: `-` file, `d` directory, `l` link
2. three triplets — **user (owner)**, **group**, **others** — each `r` read, `w` write, `x` execute

So `rwxr-x---` means the owner can read/write/execute, the group can read/execute, and everyone else can do nothing.

### Numeric (octal) form
`r = 4`, `w = 2`, `x = 1`. Add them per triplet: `rwxr-x---` = **750**.

```
chmod 640 secrets.txt   # rw-r-----
```

### Why it matters
A world-writable script that root runs (`-rwxrwxrwx`) lets any user run code as root — a classic privilege-escalation finding.""",
                        "resources": [("chmod(1) manual page", "https://man7.org/linux/man-pages/man1/chmod.1.html")],
                        "quiz": {
                            "title": "Permissions check",
                            "questions": [
                                q("What is the octal value of `rw-r--r--`?", "single",
                                  [("644", True), ("755", False), ("640", False), ("600", False)],
                                  "rw- = 6, r-- = 4, r-- = 4."),
                                q("In `drwxr-xr-x`, the leading `d` means the entry is a directory.", "true_false",
                                  [("True", True), ("False", False)],
                                  "The first character is the file type; `d` is a directory."),
                            ],
                        },
                    },
                    {
                        "title": "Users, groups and sudo",
                        "minutes": 8,
                        "content": """## Who am I, and what may I do?

* `id` shows your user id, group id and groups.
* `/etc/passwd` lists accounts; password **hashes** live in `/etc/shadow`, readable only by root.
* `sudo <command>` runs one command as another user (root by default) if `/etc/sudoers` allows it.
* `sudo -l` lists what *you* are allowed to run with sudo.

> Defender tip: unexpected entries in `sudo -l`, or new accounts with user id 0, are strong signs of compromise.""",
                        "resources": [("sudo(8) manual page", "https://man7.org/linux/man-pages/man8/sudo.8.html")],
                    },
                ],
            },
        ],
    },
    {
        "slug": "networking-essentials-tcp-ip",
        "title": "Networking Essentials: TCP/IP",
        "summary": "Sample course: how data moves across networks — layers, addressing, TCP, UDP and DNS.",
        "description": "You cannot defend a network you do not understand. This course builds a mental model of how packets travel, from addressing to the transport protocols and name resolution.",
        "prerequisites": "Comfort using a computer. Linux Command Line Fundamentals is helpful but not required.",
        "difficulty": "beginner",
        "category": "networking",
        "modules": [
            {
                "title": "Layers and addressing",
                "lessons": [
                    {
                        "title": "The TCP/IP model",
                        "minutes": 8,
                        "content": """## Four layers

| Layer | Job | Examples |
| ----- | --- | -------- |
| Application | what the program says | HTTP, DNS, SSH |
| Transport | which program, reliably or not | TCP, UDP |
| Internet | which machine, across networks | IP, ICMP |
| Link | which device on this local network | Ethernet, Wi-Fi |

Each layer **encapsulates** the one above: an HTTP request goes inside a TCP segment, inside an IP packet, inside an Ethernet frame.

The 7-layer **OSI model** is often used in conversation ("a layer 7 attack"); TCP/IP is what the Internet actually runs.""",
                        "resources": [("RFC 1122 – Requirements for Internet Hosts", "https://www.rfc-editor.org/rfc/rfc1122")],
                    },
                    {
                        "title": "IPv4 addresses and subnets",
                        "minutes": 12,
                        "content": """## Addresses

An IPv4 address is 32 bits written as four numbers: `192.168.1.20`.

A **prefix** such as `/24` says how many leading bits identify the *network*:

* `192.168.1.0/24` → network part `192.168.1`, hosts `.1`–`.254` (256 addresses, minus network and broadcast)
* `10.0.0.0/8` → 16.7 million addresses

### Private ranges (RFC 1918)
`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` are never routed on the public Internet. Seeing them as a *source* on your Internet-facing firewall usually means spoofing or misconfiguration.""",
                        "resources": [("RFC 1918 – Address Allocation for Private Internets", "https://www.rfc-editor.org/rfc/rfc1918")],
                        "quiz": {
                            "title": "Addressing check",
                            "questions": [
                                q("How many addresses does a /24 network contain?", "single",
                                  [("256", True), ("24", False), ("65,536", False), ("254", False)],
                                  "32 − 24 = 8 host bits, and 2^8 = 256 addresses (254 usable hosts)."),
                                q("Which of these are RFC 1918 private addresses? (choose all that apply)", "multiple",
                                  [("10.4.2.1", True), ("172.20.0.5", True), ("192.168.10.10", True), ("8.8.8.8", False)],
                                  "8.8.8.8 is a public address; the others fall inside the three private ranges."),
                            ],
                        },
                    },
                ],
            },
            {
                "title": "Transport and naming",
                "lessons": [
                    {
                        "title": "TCP vs UDP",
                        "minutes": 10,
                        "content": """## Two ways to deliver data

**TCP** is connection-oriented and reliable. It starts with the **three-way handshake**:

```
client  --SYN-->      server
client  <--SYN,ACK--  server
client  --ACK-->      server
```

It numbers bytes, retransmits losses and delivers data in order. Web (443), SSH (22) and mail use TCP.

**UDP** just sends datagrams — no handshake, no guarantees, very little overhead. DNS (53), VoIP and many games use UDP.

> Defender tip: lots of SYNs without the final ACK is the signature of a SYN flood or a port scan.""",
                        "resources": [("RFC 9293 – Transmission Control Protocol", "https://www.rfc-editor.org/rfc/rfc9293")],
                        "quiz": {
                            "title": "Transport check",
                            "questions": [
                                q("What is the correct order of the TCP three-way handshake?", "single",
                                  [("SYN, SYN-ACK, ACK", True), ("ACK, SYN, FIN", False), ("SYN, ACK, SYN-ACK", False), ("HELLO, ACK, DONE", False)],
                                  "The client sends SYN, the server answers SYN-ACK, the client confirms with ACK."),
                                q("UDP guarantees that datagrams arrive in order.", "true_false",
                                  [("True", False), ("False", True)],
                                  "UDP provides no ordering or delivery guarantees; applications must handle that themselves."),
                            ],
                        },
                    },
                    {
                        "title": "DNS: turning names into addresses",
                        "minutes": 8,
                        "content": """## The Internet's phone book

When you visit `example.com`, your computer asks a **resolver** for its address. The resolver walks the hierarchy: root servers → `.com` servers → the domain's **authoritative** server.

Common record types:

| Record | Meaning |
| ------ | ------- |
| A / AAAA | IPv4 / IPv6 address |
| CNAME | alias to another name |
| MX | mail server |
| TXT | free text (SPF, verification tokens) |

Try it: `dig example.com A` or `nslookup example.com`.

> Defender tip: very long, random-looking subdomains in DNS logs can indicate data exfiltration over DNS.""",
                        "resources": [("RFC 1034 – Domain Names: Concepts and Facilities", "https://www.rfc-editor.org/rfc/rfc1034")],
                    },
                ],
            },
        ],
    },
]

PATH = {
    "slug": "cyber-foundations",
    "title": "Cyber Foundations",
    "summary": "Sample path: the Linux and networking basics every security learner needs first.",
    "description": "Start here. Work through Linux and then networking fundamentals before moving on to defensive security topics.",
    "difficulty": "beginner",
    "category": "defensive-security",
    "courses": ["linux-command-line-fundamentals", "networking-essentials-tcp-ip"],
}


def seed(instructor) -> list[str]:
    created = []
    categories = {}
    for slug, name in CATEGORIES:
        category = db.session.execute(db.select(Category).filter_by(slug=slug)).scalar_one_or_none()
        if category is None:
            category = Category(slug=slug, name=name)
            db.session.add(category)
            db.session.flush()
        categories[slug] = category

    for spec in COURSES:
        if db.session.execute(db.select(Course.id).filter_by(slug=spec["slug"])).first():
            continue
        course = Course(
            slug=spec["slug"], title=spec["title"], summary=spec["summary"], description=spec["description"],
            prerequisites=spec["prerequisites"], difficulty=spec["difficulty"], category=categories[spec["category"]],
            instructor_id=instructor.id, status=ContentStatus.PUBLISHED.value, published_at=utcnow(),
        )
        for m_pos, m in enumerate(spec["modules"]):
            module = Module(title=m["title"], position=m_pos)
            for l_pos, l in enumerate(m["lessons"]):
                lesson = Lesson(title=l["title"], content=l["content"], estimated_minutes=l["minutes"], position=l_pos)
                lesson.resources = [LessonResource(title=t, url=u, resource_type="link", position=i) for i, (t, u) in enumerate(l.get("resources", []))]
                if "quiz" in l:
                    quiz = Quiz(title=l["quiz"]["title"], pass_percentage=70)
                    for q_pos, item in enumerate(l["quiz"]["questions"]):
                        question = Question(prompt=item["prompt"], question_type=item["type"], explanation=item["explanation"], position=q_pos)
                        question.options = [QuizOption(text=t, is_correct=c, position=i) for i, (t, c) in enumerate(item["options"])]
                        quiz.questions.append(question)
                    lesson.quiz = quiz
                module.lessons.append(lesson)
            course.modules.append(module)
        db.session.add(course)
        created.append(spec["title"])
    db.session.flush()

    if not db.session.execute(db.select(LearningPath.id).filter_by(slug=PATH["slug"])).first():
        path = LearningPath(
            slug=PATH["slug"], title=PATH["title"], summary=PATH["summary"], description=PATH["description"],
            difficulty=PATH["difficulty"], category=categories[PATH["category"]], status=ContentStatus.PUBLISHED.value,
            published_at=utcnow(), created_by_id=instructor.id,
        )
        db.session.add(path)
        db.session.flush()
        for pos, slug in enumerate(PATH["courses"]):
            course_id = db.session.execute(db.select(Course.id).filter_by(slug=slug)).scalar_one()
            db.session.execute(path_courses.insert().values(path_id=path.id, course_id=course_id, position=pos))
        created.append(PATH["title"])

    from app.seed.sample_challenges import seed_challenges

    created += seed_challenges(instructor)

    from app.seed.sample_labs import seed_labs

    created += seed_labs(instructor)
    db.session.commit()
    return created
