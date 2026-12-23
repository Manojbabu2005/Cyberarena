"""
FILE: app/labs/templates.py

PURPOSE:
    The allow-list of what a lab may run. A lab definition in the database
    only stores a template *key*; images, commands, machines and network
    layout are fixed here, in reviewed source code. Nobody can start an
    arbitrary image or command through the API.

    MAX_* are hard ceilings: whatever a lab row says, clamp() never lets a
    container exceed them.

TOKENS:
    Each template lists the per-session flags it can place in a container
    (LabTask.token_key must be one of them). lab-setup receives them once as
    environment variables TOKEN_<KEY>.
"""
from dataclasses import dataclass, field

IMAGE = "cyberarena/lab-base:1"

MAX_DURATION_MINUTES = 120
MAX_CPU_MILLIS = 1000
MAX_MEMORY_MB = 256
MIN_MEMORY_MB = 64
PIDS_LIMIT = 128


@dataclass(frozen=True)
class MachineSpec:
    name: str
    role: str  # workstation | server
    command: tuple[str, ...]
    scenarios: tuple[str, ...]
    writable: str  # the only writable path besides /tmp (tmpfs)
    has_terminal: bool = False


@dataclass(frozen=True)
class LabTemplate:
    key: str
    label: str
    machines: tuple[MachineSpec, ...]
    networked: bool
    tokens: tuple[str, ...] = field(default=())


def _workstation(*scenarios: str) -> MachineSpec:
    return MachineSpec("workstation", "workstation", ("sleep", "infinity"), scenarios, "/home/student", has_terminal=True)


TEMPLATES = {
    t.key: t
    for t in (
        LabTemplate("linux-files", "Linux workstation with practice files", (_workstation("linux-files"),), False, ("hidden", "locked")),
        LabTemplate("ssh-logs", "Workstation with an SSH authentication log", (_workstation("ssh-logs"),), False),
        LabTemplate(
            "recon-pair", "Workstation and web01 server on a private network",
            (_workstation("recon-client"), MachineSpec("web01", "server", ("lab-server",), ("recon-server",), "/srv/lab")),
            True, ("http", "banner"),
        ),
    )
}


def clamp(lab) -> dict:
    """The limits a session of this lab really gets."""
    return {
        "duration_minutes": max(5, min(lab.duration_minutes, MAX_DURATION_MINUTES)),
        "cpu_millis": max(100, min(lab.cpu_millis, MAX_CPU_MILLIS)),
        "memory_mb": max(MIN_MEMORY_MB, min(lab.memory_mb, MAX_MEMORY_MB)),
    }
