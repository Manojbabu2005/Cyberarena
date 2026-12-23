"""
FILE: app/labs/docker_runtime.py

PURPOSE:
    Runs lab machines as locked-down Docker containers (spec 7.3 - 7.5).

LAYERS OF ISOLATION (all verified by tests/test_lab_docker.py):
    user            uid 1000, never root; no-new-privileges
    capabilities    every Linux capability dropped; never privileged
    filesystem      read-only root; small size-limited tmpfs for work files
    host            no bind mounts, no volumes, no Docker socket, no devices,
                    no published ports, Docker's default seccomp profile
    network         none at all, or a per-session *internal* bridge in
                    "isolated" gateway mode: no route to the host, the
                    internet or any other session
    resources       CPU, memory (no swap), process count, open files, log size
    lifetime        the main process is wrapped in `timeout`, so a container
                    ends by itself even if this backend has crashed

    Containers share the host kernel, so this is suitable for coursework on a
    trusted machine, not for hostile public users (see
    docs/VIRTUAL_LAB_ARCHITECTURE.md).

OWNERSHIP LABELS:
    Everything created carries cyberarena.instance and cyberarena.session.
    Listing and deletion always filter on both, so other containers on this
    computer are never touched.
"""
import secrets
import socket
import sys
import threading

import docker
from docker.errors import APIError, DockerException, NotFound
from docker.types import LogConfig, Ulimit

from app.labs.runtime import LabRuntime, LabRuntimeError, RunningMachine
from app.labs.templates import IMAGE, PIDS_LIMIT

LABEL_INSTANCE = "cyberarena.instance"
LABEL_SESSION = "cyberarena.session"
USER = "1000:1000"


def container_options(limits: dict, writable: str) -> dict:
    """The security-relevant options of every lab container (unit-tested)."""
    memory = f"{limits['memory_mb']}m"
    tmpfs = "rw,nosuid,nodev,uid=1000,gid=1000,mode=0700"
    return {
        "user": USER,
        "privileged": False,
        "cap_drop": ["ALL"],
        "security_opt": ["no-new-privileges:true"],
        "read_only": True,
        "tmpfs": {writable: f"{tmpfs},size=24m", "/tmp": f"{tmpfs},noexec,size=8m"},
        "mem_limit": memory,
        "memswap_limit": memory,
        "nano_cpus": limits["cpu_millis"] * 1_000_000,
        "pids_limit": PIDS_LIMIT,
        "ulimits": [Ulimit(name="nofile", soft=512, hard=512), Ulimit(name="core", soft=0, hard=0)],
        "log_config": LogConfig(type="json-file", config={"max-size": "1m", "max-file": "1"}),
        "ipc_mode": "private",
        "init": True,
        "restart_policy": {"Name": "no"},
    }


class DockerTerminal:
    """An interactive shell in one container (docker exec with a TTY)."""

    def __init__(self, client, container_id: str, cols: int, rows: int):
        self._api = client.api
        self._container_id = container_id
        self._mark = secrets.token_hex(8)
        self._closed = False
        self._exec = self._api.exec_create(
            container_id, ["bash", "--norc", "-i"], stdin=True, tty=True, user=USER, workdir="/home/student",
            environment={"TERM": "xterm-256color", "PS1": r"student@\h:\w\$ ", "HISTFILE": "", "CA_TERM": self._mark},
        )["Id"]
        raw = self._api.exec_start(self._exec, tty=True, socket=True)
        # Linux returns a SocketIO wrapper; Windows an NpipeSocket.
        self._sock = getattr(raw, "_sock", raw)
        self._raw = raw  # keep a reference: closing the wrapper closes the socket
        self._sock.settimeout(None)
        self.resize(cols, rows)

    def read(self) -> bytes:
        try:
            return self._sock.recv(8192)
        except Exception:  # closed locally or by the container ending
            return b""

    def write(self, data: bytes) -> None:
        self._sock.sendall(data)

    def resize(self, cols: int, rows: int) -> None:
        try:
            self._api.exec_resize(self._exec, height=rows, width=cols)
        except APIError:
            pass  # the shell may just have exited

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        # Docker keeps an exec'd shell alive after its client leaves, so hang it up.
        script = f'for p in /proc/[0-9]*; do grep -qz "^CA_TERM={self._mark}$" $p/environ 2>/dev/null && kill -9 "${{p#/proc/}}"; done; true'
        try:
            job = self._api.exec_create(self._container_id, ["bash", "--norc", "-c", script], user=USER)["Id"]
            self._api.exec_start(job)
        except (DockerException, OSError):
            pass  # container already gone
        try:
            if sys.platform != "win32":
                self._sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self._raw.close()
        except Exception:
            pass


class DockerRuntime(LabRuntime):
    def __init__(self, instance_id: str):
        self.instance_id = instance_id
        self._local = threading.local()

    @property
    def client(self):
        client = getattr(self._local, "client", None)
        if client is None:
            try:
                client = self._local.client = docker.from_env(timeout=30)
            except DockerException as exc:
                raise LabRuntimeError(f"Docker is not reachable: {exc}") from exc
        return client

    def _labels(self, session_id: str) -> dict:
        return {LABEL_INSTANCE: self.instance_id, LABEL_SESSION: session_id}

    def _filter(self, session_id: str | None = None) -> dict:
        labels = [f"{LABEL_INSTANCE}={self.instance_id}"]
        labels.append(f"{LABEL_SESSION}={session_id}" if session_id else LABEL_SESSION)
        return {"label": labels}

    def provision(self, session_id, template, limits, lifetime_seconds, tokens):
        try:
            return self._provision(session_id, template, limits, lifetime_seconds, tokens)
        except (DockerException, OSError) as exc:
            raise LabRuntimeError(str(exc)) from exc

    def _provision(self, session_id, template, limits, lifetime_seconds, tokens):
        client, labels = self.client, self._labels(session_id)
        prefix = f"cyberarena-lab-{session_id}"
        network = None
        if template.networked:
            network = client.networks.create(
                f"{prefix}-net", driver="bridge", internal=True, attachable=False, check_duplicate=True, labels=labels,
                options={"com.docker.network.bridge.gateway_mode_ipv4": "isolated"},
            )
        env = {f"TOKEN_{k.upper()}": v for k, v in tokens.items()}
        started = []
        for spec in template.machines:
            options = container_options(limits, spec.writable)
            if network is not None:
                options["network"] = network.name
                options["networking_config"] = {network.name: client.api.create_endpoint_config(aliases=[spec.name])}
            else:
                options["network_mode"] = "none"
            container = client.containers.create(
                IMAGE, command=["timeout", "-k", "5", str(int(lifetime_seconds)), *spec.command],
                name=f"{prefix}-{spec.name}", hostname=spec.name, labels=labels, **options,
            )
            container.start()
            for scenario in spec.scenarios:
                code, output = container.exec_run(["lab-setup", scenario], user=USER, environment=env)
                if code != 0:
                    raise LabRuntimeError(f"lab-setup {scenario} failed ({code}): {output[:200]!r}")
            started.append((spec, container))

        machines, subnet = [], None
        if network is not None:
            network.reload()
            subnet = network.attrs["IPAM"]["Config"][0]["Subnet"]
        for spec, container in started:
            container.reload()
            if container.status != "running":
                raise LabRuntimeError(f"{spec.name} is {container.status} after start")
            ip = container.attrs["NetworkSettings"]["Networks"][network.name]["IPAddress"] if network is not None else None
            machines.append(RunningMachine(spec.name, spec.role, container.id, ip, subnet, spec.has_terminal))
        return machines

    def destroy(self, session_id):
        if not session_id:
            raise ValueError("session_id is required")
        try:
            for container in self.client.containers.list(all=True, filters=self._filter(session_id), ignore_removed=True):
                try:
                    container.remove(force=True, v=True)
                except NotFound:
                    pass
                except APIError as exc:
                    if exc.status_code != 409:  # 409: removal already in progress
                        raise
            for network in self.client.networks.list(filters=self._filter(session_id)):
                try:
                    network.remove()
                except NotFound:
                    pass
        except (DockerException, OSError) as exc:
            raise LabRuntimeError(str(exc)) from exc

    def live_sessions(self):
        try:
            result = {}
            for container in self.client.containers.list(all=True, filters=self._filter(), ignore_removed=True):
                sid = container.labels[LABEL_SESSION]
                result[sid] = result.get(sid, True) and container.status == "running"
            for network in self.client.networks.list(filters=self._filter()):
                result.setdefault(network.attrs["Labels"][LABEL_SESSION], False)
            return result
        except (DockerException, OSError) as exc:
            raise LabRuntimeError(str(exc)) from exc

    def open_terminal(self, container_id, cols, rows):
        try:
            return DockerTerminal(self.client, container_id, cols, rows)
        except (DockerException, OSError) as exc:
            raise LabRuntimeError(str(exc)) from exc
