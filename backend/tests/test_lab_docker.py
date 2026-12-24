"""
FILE: tests/test_lab_docker.py

PURPOSE:
    Isolation and security tests against REAL containers (spec Phase 6
    acceptance). They are skipped, visibly, when Docker or the lab image is
    missing:   flask --app run labs-build-image

SAFETY:
    Uses its own random LAB_INSTANCE_ID, so nothing else on this computer is
    listed or removed.
"""
import re
import secrets
import time

import pytest

docker = pytest.importorskip("docker")

from app.labs.docker_runtime import DockerRuntime, container_options  # noqa: E402
from app.labs.templates import IMAGE, TEMPLATES  # noqa: E402

LIMITS = {"duration_minutes": 5, "cpu_millis": 500, "memory_mb": 64}


def _available():
    try:
        docker.from_env(timeout=5).images.get(IMAGE)
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _available(), reason="Docker or the lab image is not available")


@pytest.fixture(scope="module")
def runtime():
    rt = DockerRuntime(f"test-{secrets.token_hex(6)}")
    yield rt
    for sid in rt.live_sessions():
        rt.destroy(sid)
    assert rt.live_sessions() == {}


@pytest.fixture(scope="module")
def labs(runtime):
    """Two students, each with a workstation and a server."""
    template = TEMPLATES["recon-pair"]
    return {
        sid: {m.name: m for m in runtime.provision(sid, template, LIMITS, 300, {"http": f"CA{{{sid}-h}}", "banner": f"CA{{{sid}-b}}"})}
        for sid in ("alice" + secrets.token_hex(4), "bob" + secrets.token_hex(4))
    }


@pytest.fixture(scope="module")
def alice(runtime, labs):
    return runtime.client.containers.get(next(iter(labs.values()))["workstation"].container_id)


def sh(container, script):
    code, out = container.exec_run(["bash", "-c", script], user="1000:1000")
    return code, out.decode(errors="replace")


def test_container_configuration(runtime, labs):
    for machines in labs.values():
        for m in machines.values():
            attrs = runtime.client.containers.get(m.container_id).attrs
            host = attrs["HostConfig"]
            assert attrs["Config"]["User"] == "1000:1000"
            assert host["Privileged"] is False and host["CapDrop"] == ["ALL"] and not host["CapAdd"]
            assert host["ReadonlyRootfs"] is True and "no-new-privileges:true" in host["SecurityOpt"]
            assert not any("unconfined" in o for o in host["SecurityOpt"])
            assert not host["Binds"] and not host["Devices"] and not host["PortBindings"] and attrs["Mounts"] == []
            assert host["Memory"] == host["MemorySwap"] == 64 * 1024 * 1024
            assert host["NanoCpus"] == 500_000_000 and host["PidsLimit"] == 128
            assert host["PidMode"] == "" and host["IpcMode"] == "private" and host["NetworkMode"] != "host"


def test_no_privileges_inside(alice):
    _, out = sh(alice, "id -u; grep -E 'Cap(Eff|Bnd|Prm)|NoNewPrivs|Seccomp:' /proc/self/status; find / -xdev -perm /6000 -type f 2>/dev/null | wc -l")
    assert out.split()[0] == "1000" and out.split()[-1] == "0"
    assert out.count("0000000000000000") == 3
    assert re.search(r"NoNewPrivs:\s+1", out) and re.search(r"Seccomp:\s+2", out)
    for command in ("touch /etc/x", "touch /usr/bin/x", "mount -t tmpfs x /mnt", "su -c id", "unshare -r id", "cat /etc/shadow", "chroot / id"):
        assert sh(alice, command)[0] != 0, command


def test_host_is_not_visible(alice):
    _, out = sh(alice, "ls /var/run/docker.sock /run/docker.sock /mnt/c /host /run/desktop 2>&1; ls /dev; cat /proc/1/cmdline | tr '\\0' ' '; env")
    assert out.count("No such file") == 5
    assert not re.search(r"\b(sd[a-z]|nvme|vd[a-z]|kvm|mem)\b", out)
    assert "docker-init" in out and "TOKEN_" not in out and "SECRET" not in out


def test_network_reaches_only_the_own_lab(runtime, labs, alice):
    (a, b) = labs.values()
    assert a["workstation"].subnet != b["workstation"].subnet
    code, out = sh(alice, "curl -s -m3 http://web01:8080/; for i in 1 2 3; do nc -w2 web01 9099 </dev/null; done")
    assert code == 0 and "-h}" in out and out.count("-b}") == 3
    assert "alice" in out and "bob" not in out
    bob = b["web01"].ip_address
    targets = [(bob, 8080), (bob, 9099), ("1.1.1.1", 443), ("8.8.8.8", 53), ("192.168.65.254", 80), ("172.17.0.1", 2375)]
    script = " ".join(f"(nc -z -w2 {ip} {port} && echo REACHED-{ip}) &" for ip, port in targets) + " wait; ip route | grep -c default"
    _, out = sh(alice, script)
    assert "REACHED" not in out and out.split()[-1] == "0"
    _, out = sh(alice, "for n in example.com host.docker.internal gateway.docker.internal; do timeout 4 getent hosts $n; done; echo done")
    assert out.strip() == "done"


def test_single_machine_labs_have_no_network(runtime):
    sid = "solo" + secrets.token_hex(4)
    (m,) = runtime.provision(sid, TEMPLATES["linux-files"], LIMITS, 300, {"hidden": "CA{one}", "locked": "CA{two}"})
    box = runtime.client.containers.get(m.container_id)
    _, out = sh(box, "ls /sys/class/net | tr '\\n' ' '; find documents -name '*.txt' | wc -l; cat documents/.hidden-note; cat projects/locked.txt; chmod u+r projects/locked.txt; cat projects/locked.txt")
    assert out.startswith("lo 6\n") and "CA{one}" in out and "Permission denied" in out and out.count("CA{two}") == 1
    runtime.destroy(sid)
    with pytest.raises(docker.errors.NotFound):
        runtime.client.containers.get(m.container_id)


def test_ssh_log_matches_the_sample_answers(runtime):
    sid = "logs" + secrets.token_hex(4)
    (m,) = runtime.provision(sid, TEMPLATES["ssh-logs"], LIMITS, 300, {})
    box = runtime.client.containers.get(m.container_id)
    _, out = sh(box, "grep 'Failed password' logs/auth.log | grep -oE 'from [0-9.]+' | sort | uniq -c | sort -rn | head -1; grep 'Accepted password' logs/auth.log")
    assert re.match(r"\s*47 from 203\.0\.113\.77\n", out) and "for backup from 203.0.113.77" in out
    runtime.destroy(sid)


def test_resource_limits_hold(runtime, labs, alice):
    _, out = sh(alice, "dd if=/dev/zero of=/home/student/big bs=1M count=100 2>&1; rm -f /home/student/big")
    assert "No space left" in out
    code, _ = sh(alice, "x=$(head -c 120M /dev/zero | tr '\\0' a); echo ${#x}")
    assert code != 0
    # The neighbour is unaffected.
    bob = runtime.client.containers.get(list(labs.values())[1]["workstation"].container_id)
    assert sh(bob, "curl -s -m3 http://web01:8080/ | grep -c bob")[1].strip() == "1"


def test_process_limit_stops_fork_floods(runtime):
    # 256 MB, so that the process limit is what stops the flood, not memory.
    sid = "fork" + secrets.token_hex(4)
    (m,) = runtime.provision(sid, TEMPLATES["ssh-logs"], {**LIMITS, "memory_mb": 256}, 60, {})
    box = runtime.client.containers.get(m.container_id)
    _, out = sh(box, "seq 200 | timeout 4 xargs -P200 -I{} sleep 3 2>&1; cat /sys/fs/cgroup/pids.max /sys/fs/cgroup/pids.events")
    runtime.destroy(sid)
    assert re.search(r"(^|\n)128\nmax [1-9]", out), out


def _read_until(term, needle, seconds=10):
    import threading

    data, done = bytearray(), threading.Event()

    def pump():
        while needle not in data and (chunk := term.read()):
            data.extend(chunk)
        done.set()

    threading.Thread(target=pump, daemon=True).start()
    assert done.wait(seconds), bytes(data)
    return bytes(data)


def test_terminal_and_cleanup_of_its_shell(runtime, labs, alice):
    term = runtime.open_terminal(alice.id, 100, 30)
    term.write(b"stty size; hostname; echo mark-$((40+2)); sleep 900 &\r")
    out = _read_until(term, b"mark-42")
    assert b"30 100" in out and b"workstation" in out
    term.close()
    time.sleep(1)
    _, ps = sh(alice, "ps -o args")
    assert "bash --norc -i" not in ps and "sleep 900" not in ps


def test_container_ends_by_itself(runtime):
    sid = "short" + secrets.token_hex(4)
    runtime.provision(sid, TEMPLATES["linux-files"], LIMITS, 10, {"hidden": "a", "locked": "b"})
    assert runtime.live_sessions()[sid] is True
    deadline = time.time() + 30
    while runtime.live_sessions()[sid] and time.time() < deadline:
        time.sleep(0.5)
    assert runtime.live_sessions()[sid] is False
    runtime.destroy(sid)


def test_destroy_touches_only_its_own_session(runtime, labs):
    other = DockerRuntime(f"test-{secrets.token_hex(6)}")
    first, second = labs
    assert other.live_sessions() == {}
    other.destroy(first)  # same session id, different instance: nothing happens
    assert set(runtime.live_sessions()) >= {first, second}
    runtime.destroy(first)
    runtime.destroy(first)  # idempotent
    live = runtime.live_sessions()
    assert first not in live and live[second] is True


def test_options_have_no_escape_hatches():
    options = container_options(LIMITS, "/home/student")
    for key in ("volumes", "mounts", "devices", "cap_add", "ports", "pid_mode", "volumes_from"):
        assert key not in options
