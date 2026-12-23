"""
FILE: app/labs/runtime.py

PURPOSE:
    The small interface between lab_service (rules, database) and whatever
    actually runs the machines. DockerRuntime (docker_runtime.py) is the real
    one; FakeRuntime is for automated tests only and is refused elsewhere.
    A stronger backend (separate VMs) can be added later behind the same
    methods.

CONFIG:
    LAB_RUNTIME = docker | disabled | fake (tests)
"""
from dataclasses import dataclass

from flask import current_app


class LabRuntimeError(Exception):
    """Internal failure. The message is logged, never sent to the client."""


@dataclass
class RunningMachine:
    name: str
    role: str
    container_id: str
    ip_address: str | None
    subnet: str | None
    has_terminal: bool


class LabRuntime:
    def provision(self, session_id: str, template, limits: dict, lifetime_seconds: int, tokens: dict) -> list[RunningMachine]:
        raise NotImplementedError

    def destroy(self, session_id: str) -> None:
        """Remove everything belonging to the session. Must be idempotent."""
        raise NotImplementedError

    def live_sessions(self) -> dict[str, bool]:
        """{session_id: all machines running} for resources this instance owns."""
        raise NotImplementedError

    def open_terminal(self, container_id: str, cols: int, rows: int):
        """Object with read() -> bytes (b'' = closed), write(bytes), resize(cols, rows), close()."""
        raise NotImplementedError


class DisabledRuntime(LabRuntime):
    def provision(self, *args, **kwargs):
        raise LabRuntimeError("LAB_RUNTIME is disabled")

    def destroy(self, session_id):
        return None

    def live_sessions(self):
        return {}


def get_runtime() -> LabRuntime:
    app = current_app._get_current_object()
    runtime = app.extensions.get("lab_runtime")
    if runtime is None:
        kind = app.config["LAB_RUNTIME"]
        if kind == "docker":
            from app.labs.docker_runtime import DockerRuntime

            runtime = DockerRuntime(app.config["LAB_INSTANCE_ID"])
        elif kind == "fake" and app.config.get("TESTING"):
            from app.labs.fake_runtime import FakeRuntime

            runtime = FakeRuntime()
        elif kind == "disabled":
            runtime = DisabledRuntime()
        else:
            raise RuntimeError(f"Unsupported LAB_RUNTIME: {kind!r}")
        app.extensions["lab_runtime"] = runtime
    return runtime
