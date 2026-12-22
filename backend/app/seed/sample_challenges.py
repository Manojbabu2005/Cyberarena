"""
FILE: app/seed/sample_challenges.py

PURPOSE:
    Six small, self-contained practice challenges for local development and
    demos (Phase 5). Each is labelled "Sample challenge" and is solvable from
    its description alone; nothing needs network access or a lab machine.

WHY NO FLAG IS WRITTEN HERE IN PLAIN TEXT:
    Each flag is *computed* from the puzzle data shown to the student
    (decode the Base64, count the log lines, do the subnet maths ...), then
    hashed. Reading this file therefore teaches the solution method rather
    than simply leaking answers, and the database only ever holds the hash.
    (Anyone with the repository can of course still run the code: real
    event challenges must be created through the management UI instead.)

CONNECTIONS:
    Called from app/seed/sample_content.seed (flask seed-sample-content).
"""
import base64
import codecs
import ipaddress
import re
from collections import Counter

from app.extensions import db
from app.models import Challenge, ChallengeHint, ContentStatus
from app.services.ctf_service import hash_flag
from app.utils.time import utcnow

B64_DATA = "Q0F7YjRzZTY0X2lzX24wdF9lbmNyeXB0aTBufQ=="
ROT13_DATA = "PN{ebg13_vf_n_gbl_pvcure}"
AUTH_LOG = """\
Dec 20 10:01:12 web01 sshd[811]: Failed password for root from 203.0.113.45 port 50122 ssh2
Dec 20 10:01:15 web01 sshd[811]: Failed password for root from 203.0.113.45 port 50124 ssh2
Dec 20 10:02:03 web01 sshd[815]: Accepted publickey for deploy from 198.51.100.7 port 40110 ssh2
Dec 20 10:02:40 web01 sshd[820]: Failed password for admin from 192.0.2.10 port 61000 ssh2
Dec 20 10:03:01 web01 sshd[822]: Failed password for invalid user test from 203.0.113.99 port 51000 ssh2
Dec 20 10:03:05 web01 sshd[822]: Failed password for invalid user oracle from 203.0.113.99 port 51002 ssh2
Dec 20 10:03:09 web01 sshd[822]: Failed password for invalid user pi from 203.0.113.99 port 51004 ssh2
Dec 20 10:03:13 web01 sshd[822]: Failed password for invalid user ubuntu from 203.0.113.99 port 51006 ssh2
Dec 20 10:04:30 web01 sshd[830]: Failed password for root from 203.0.113.45 port 50200 ssh2"""
SUBNET = "192.168.10.0/27"
PERMISSIONS = "-rwxr-x---"
HEX_DUMP = "89 50 4E 47 0D 0A 1A 0A 00 00 00 0D 49 48 44 52"
FILE_SIGNATURES = {"89504E470D0A1A0A": "png", "FFD8FF": "jpeg", "25504446": "pdf", "504B0304": "zip"}


def _top_failed_ip(log: str) -> str:
    ips = re.findall(r"Failed password for .* from (\S+) port", log)
    return Counter(ips).most_common(1)[0][0]


def _octal_mode(perms: str) -> str:
    digits = []
    for i in range(1, 10, 3):
        triplet = perms[i:i + 3]
        digits.append(str((triplet[0] == "r") * 4 + (triplet[1] == "w") * 2 + (triplet[2] == "x") * 1))
    return "".join(digits)


def _file_type(hex_dump: str) -> str:
    raw = hex_dump.replace(" ", "").upper()
    return next(name for sig, name in FILE_SIGNATURES.items() if raw.startswith(sig))


def _code(text: str) -> str:
    return f"\n```text\n{text}\n```\n"


CHALLENGES = [
    {
        "slug": "base64-is-not-encryption",
        "title": "Base64 is not encryption",
        "category": "cryptography", "difficulty": "beginner", "points": 50,
        "summary": "Sample challenge. A 'secret' was hidden with Base64. Recover it.",
        "description": "A developer \"encrypted\" an API secret like this:" + _code(B64_DATA)
        + "\nRecover the original text. It is the flag, in the form `CA{...}`.",
        "flag": lambda: base64.b64decode(B64_DATA).decode(), "case": True,
        "hints": [("Base64 output uses A–Z, a–z, 0–9, + and /, often ending in `=`.", 10),
                  ("On Linux: `echo '<text>' | base64 -d`", 20)],
    },
    {
        "slug": "thirteen-steps",
        "title": "Thirteen steps",
        "category": "cryptography", "difficulty": "beginner", "points": 50,
        "summary": "Sample challenge. Undo a classic letter-rotation cipher.",
        "description": "Every letter in this message was shifted through the alphabet:" + _code(ROT13_DATA)
        + "\nShift it back to get the flag (`CA{...}`).",
        "flag": lambda: codecs.decode(ROT13_DATA, "rot13"), "case": True,
        "hints": [("The title tells you how far each letter moved.", 10)],
    },
    {
        "slug": "who-is-knocking",
        "title": "Who is knocking?",
        "category": "log-analysis", "difficulty": "beginner", "points": 100,
        "summary": "Sample challenge. Find the busiest attacker in an SSH log.",
        "description": "Here is an extract of `/var/log/auth.log` from a web server:" + _code(AUTH_LOG)
        + "\nWhich IP address made the **most failed password attempts**? "
        "Submit it as `CA{<ip address>}`, for example `CA{10.0.0.1}`.",
        "flag": lambda: f"CA{{{_top_failed_ip(AUTH_LOG)}}}", "case": True,
        "hints": [("Only count lines containing `Failed password`; ignore `Accepted`.", 20),
                  ("`grep 'Failed password' auth.log | awk '{print $(NF-3)}' | sort | uniq -c`", 40)],
    },
    {
        "slug": "subnet-headcount",
        "title": "Subnet headcount",
        "category": "networking", "difficulty": "beginner", "points": 100,
        "summary": "Sample challenge. How many hosts fit in a small subnet?",
        "description": f"A lab network uses the subnet `{SUBNET}`.\n\n"
        "How many **usable host addresses** does it have? Submit `CA{<number>}`.",
        "flag": lambda: f"CA{{{ipaddress.ip_network(SUBNET).num_addresses - 2}}}", "case": True,
        "hints": [("/27 leaves 32 − 27 = 5 bits for hosts.", 20),
                  ("Two addresses are not usable for hosts: the network and the broadcast address.", 30)],
    },
    {
        "slug": "read-the-permissions",
        "title": "Read the permissions",
        "category": "linux", "difficulty": "beginner", "points": 75,
        "summary": "Sample challenge. Convert symbolic permissions to octal.",
        "description": f"`ls -l` shows a script with these permissions:" + _code(PERMISSIONS)
        + "\nWhat `chmod` number (octal mode) produces them? Submit `CA{<three digits>}`.",
        "flag": lambda: f"CA{{{_octal_mode(PERMISSIONS)}}}", "case": True,
        "hints": [("Skip the first character (file type). Then three groups: owner, group, others.", 15),
                  ("r = 4, w = 2, x = 1. Add them up per group.", 25)],
    },
    {
        "slug": "magic-bytes",
        "title": "Magic bytes",
        "category": "digital-forensics", "difficulty": "intermediate", "points": 150,
        "summary": "Sample challenge. Identify a file from its first bytes, not its name.",
        "description": "An investigator recovered a file called `notes.txt`. Its first 16 bytes are:" + _code(HEX_DUMP)
        + "\nWhat kind of file is it really? Submit the usual file extension as `CA{<extension>}` "
        "(letter case does not matter).",
        "flag": lambda: f"CA{{{_file_type(HEX_DUMP)}}}", "case": False,
        "hints": [("Files start with a 'magic number' signature. Look up a list of file signatures.", 30),
                  ("Bytes 2–4 are printable ASCII. Decode 50 4E 47.", 50)],
    },
]


def seed_challenges(author) -> list[str]:
    created = []
    for spec in CHALLENGES:
        if db.session.execute(db.select(Challenge.id).filter_by(slug=spec["slug"])).first():
            continue
        challenge = Challenge(
            slug=spec["slug"], title=spec["title"], summary=spec["summary"], description=spec["description"],
            category=spec["category"], difficulty=spec["difficulty"], points=spec["points"],
            flag_hash=hash_flag(spec["flag"](), spec["case"]), flag_case_sensitive=spec["case"],
            status=ContentStatus.PUBLISHED.value, published_at=utcnow(), author_id=author.id,
        )
        challenge.hints = [ChallengeHint(position=i, content=c, cost=cost) for i, (c, cost) in enumerate(spec["hints"])]
        db.session.add(challenge)
        created.append(f"challenge: {spec['title']}")
    db.session.flush()
    return created
