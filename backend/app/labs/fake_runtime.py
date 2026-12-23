"""
FILE: app/labs/fake_runtime.py

PURPOSE:
    In-memory stand-in for Docker used by fast automated tests. It runs
    nothing: the "terminal" just echoes. runtime.get_runtime refuses to use
    it outside TESTING.
"""
import queue

from app.labs.runtime import LabRuntime, LabRuntimeError, RunningMachine


class FakeTerminal:
    def __init__(self):
        self._out = queue.Queue()
        self._out.put(b"fake$ ")
        self.size = None
        self.closed = False

    def read(self) -> bytes:
        return self._out.get()

    def write(self, data: bytes) -> None:
        self._out.put(data)

    def resize(self, cols, rows):
        self.size = (cols, rows)

    def close(self):
        self.closed = True
        self._out.put(b"")


class FakeRuntime(LabRuntime):
    def __init__(self):
        self.sessions = {}
        self.calls = []
        self.fail_next = False
        self.terminals = []

    def provision(self, session_id, template, limits, lifetime_seconds, tokens):
        self.calls.append(("provision", session_id, limits, lifetime_seconds, tokens))
        self.sessions[session_id] = True
        if self.fail_next:
            self.fail_next = False
            raise LabRuntimeError("simulated failure: secret host detail")
        subnet = "10.99.0.0/24" if template.networked else None
        return [
            RunningMachine(m.name, m.role, f"fake-{session_id}-{m.name}", f"10.99.0.{i + 2}" if subnet else None, subnet, m.has_terminal)
            for i, m in enumerate(template.machines)
        ]

    def destroy(self, session_id):
        self.calls.append(("destroy", session_id))
        self.sessions.pop(session_id, None)

    def live_sessions(self):
        return dict(self.sessions)

    def open_terminal(self, container_id, cols, rows):
        terminal = FakeTerminal()
        terminal.container_id = container_id
        self.terminals.append(terminal)
        return terminal
