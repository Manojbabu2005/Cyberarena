"""
FILE: tests/test_documentation.py

PURPOSE:
    Keeps the documents true: every source file explains itself, every API
    route and every setting is documented, and no link in docs/ is dead.

WHEN IT FAILS:
    Add the header, the table row in docs/API_DOCUMENTATION.md or the setting
    in .env.example. Do not add an exception here.
"""
import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
DOCS = sorted((ROOT / "docs").glob("*.md")) + [ROOT / "README.md"]
REQUIRED = (
    "PROJECT_OVERVIEW COMPLETE_ARCHITECTURE FOLDER_STRUCTURE_GUIDE FRONTEND_GUIDE BACKEND_GUIDE DATABASE_GUIDE "
    "API_DOCUMENTATION AUTHENTICATION_AND_RBAC SECURITY_GUIDE VIRTUAL_LAB_ARCHITECTURE CTF_SYSTEM_GUIDE TESTING_GUIDE "
    "DEVELOPMENT_SETUP TROUBLESHOOTING LEARNING_ROADMAP LEARNING_PROGRESS PROJECT_STATUS"
).split()


def _read(path):
    return path.read_text(encoding="utf-8")


def test_every_source_file_has_a_header():
    files = [p for folder in ("backend/app", "backend/tests", "backend/tools", "frontend/src", "labs")
             for p in (ROOT / folder).rglob("*") if p.suffix in {".py", ".js", ".jsx", ".css"}]
    missing = [p.relative_to(ROOT).as_posix() for p in files
               if _read(p).strip() and not re.search(r'"""|/\*|^#', "\n".join(_read(p).splitlines()[:3]), re.M)]
    assert len(files) > 200 and not missing, missing


def test_every_route_is_documented(app):
    """A route counts as documented when its method and path are in one table row."""
    documented, prefix = set(), ""
    for line in _read(ROOT / "docs" / "API_DOCUMENTATION.md").splitlines():
        if line.startswith("## "):
            found = re.search(r"`(/[\w-]+)`", line)
            prefix = found.group(1) if found else ""
        cells = re.split(r"(?<!\\)\|", line)
        if len(cells) < 4 or not re.search(r"GET|POST|PUT|PATCH|DELETE|WS", cells[1]):
            continue
        for path in re.findall(r"`(/[^`?\s]*)", cells[2]):
            path = re.sub(r"<[^>]+>", "<>", path).rstrip("/")
            for method in re.findall(r"[A-Z]+", cells[1]):
                documented |= {(method, path), (method, (prefix + path).rstrip("/"))}
    missing = []
    for rule in app.url_map.iter_rules():
        if not rule.rule.startswith("/api/v1"):
            continue
        path = re.sub(r"<[^>]+>", "<>", rule.rule.removeprefix("/api/v1")).rstrip("/")
        method = "WS" if rule.websocket else None
        for name in [method] if method else rule.methods - {"HEAD", "OPTIONS"}:
            if (name, path) not in documented and (not method or ("GET", path) not in documented):
                missing.append(f"{name} {path}")
    assert not missing, "\n".join(sorted(missing))


def test_required_documents_exist_and_links_work():
    assert not [name for name in REQUIRED if not (ROOT / "docs" / f"{name}.md").is_file()]
    dead = []
    for doc in DOCS:
        text = re.sub(r"```.*?```", "", _read(doc), flags=re.S)
        for target in re.findall(r"\]\(([^)#\s]+)", text):
            if "://" not in target and not target.startswith("mailto:") and not (doc.parent / unquote(target)).exists():
                dead.append(f"{doc.name}: {target}")
        for target in re.findall(r"`((?:docs|backend|frontend|labs)/[\w./-]+\.\w+)`", text):
            if not (ROOT / target).exists():
                dead.append(f"{doc.name}: {target}")
    assert not dead, dead


def test_every_setting_is_in_the_example_file():
    example = _read(ROOT / ".env.example")
    config = _read(ROOT / "backend" / "app" / "config.py")
    names = set(re.findall(r'(?:getenv|environ\.get|_\w+|env_\w+)\(\s*"([A-Z][A-Z_]+)"', config))
    missing = {n for n in names if n not in example} - {"TEST_DATABASE_URL"}
    assert names and not missing, missing
