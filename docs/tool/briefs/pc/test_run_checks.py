#!/usr/bin/env python3
"""Smoke test of run_checks.py, on any computer, in about a minute, with a small git repository of its own (no network):

    python docs/tool/briefs/pc/test_run_checks.py

Oracles: the lock (two calls at once: the times their suites were at work, written by the suites themselves, do not overlap);
the memory guard (a threshold no computer meets: exit 75, state 'refused', the suite never ran); a failing suite (non-zero, in the
summary); a missing package (the third state, exit code 0); sync twice (the same commit, nothing done again; a changed file is
restored; a new commit of the branch is taken); a command over its time (ended, with the process it had started); what a killed
call left running (stopped by the next call); carriage returns (none in a checkout).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_checks as RC  # noqa: E402

RUNNER = RC.__file__
SUITES = {
    "ok": "print('1 of 1 checks pass')",
    "bad": "import sys\nprint('0 of 1 checks pass')\nsys.exit(1)",
    "busy": "import os, time\nt = time.time()\ntime.sleep(2)\n"
            "open(os.path.join(os.environ['BUSY'], '%d' % os.getpid()), 'w').write('%r %r' % (t, time.time()))\nprint('done')",
    "slow": "import os, subprocess, sys, time\np = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])\n"
            "open(os.environ['BUSY'] + '/child', 'w').write(str(p.pid))\ntime.sleep(120)",
    "part": "import sys\nprint('| test_a | PASS | 0.0 |\\n| test_b | SKIP | 0.0 |\\n| test_c | ERROR | 0.0 |\\n| test_d | SKIP | 0.0 |')\n"
            "print('\\n== test_b: SKIP\\nneeded (No module named \\'no_such_package\\')\\n\\n== test_c: ERROR\\nNo module named \\'no_such_package.x\\'')\n"
            "print('\\n== test_d: SKIP\\nno switch\\n\\n1 of 4 checks pass')\nsys.exit(1)",
    "other": "import sys\nprint('| test_a | ERROR | 0.0 |\\n\\n== test_a: ERROR\\nNo module named \\'another\\'')\nsys.exit(1)",
    "whole": "import no_such_package",
}


class Box:
    def __init__(self):
        base = None                     # in a Claude Science cell: inside the workspace, as everything else
        if os.environ.get("CS_WORKDIR"):
            base = os.path.join(os.environ["CS_WORKDIR"], ".cache", "sbi", "t")
            os.makedirs(base, exist_ok=True)
        self.dir = Path(tempfile.mkdtemp(prefix="pc", dir=base))
        self.src, self.root, self.busy = self.dir / "src", self.dir / "root", self.dir / "busy"
        tests = self.src / "sbitool" / "tests"
        tests.mkdir(parents=True)
        self.busy.mkdir()
        for p in (tests.parent, tests):
            (p / "__init__.py").write_bytes(b"")
        for k, v in SUITES.items():
            (tests / ("test_smoke_tool_%s.py" % k)).write_bytes((v + "\n").encode())
        os.environ.update(GIT_CEILING_DIRECTORIES=str(self.dir.parent))
        self.bundle = self.dir / "src.bundle"       # the "remote": a file, read by git without any shell
        self.git("init", "-q", "-b", "wave-v", *RC.GIT_INIT)
        self.commit("first")
        self.config = {"repo_url": self.bundle.as_posix(), "min_free_gb": {"light": 0, "suite": 0, "heavy": 0}, "memory_wait_s": 0,
                       "missing": {"no_such_package": "cannot be installed"}}
        (self.root / "repo").mkdir(parents=True)
        self.git("init", "-q", *RC.GIT_INIT, cwd=self.root / "repo")
        self.git("remote", "add", "origin", self.bundle.as_posix(), cwd=self.root / "repo")

    def git(self, *a, cwd=None):
        r = subprocess.run(RC.GIT + ["-c", "user.name=t", "-c", "user.email=t@localhost"] + list(a), cwd=str(cwd or self.src),
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        return r.stdout.strip()

    def commit(self, text):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", text)
        self.git("bundle", "create", "-q", str(self.bundle), "--all")
        return self.git("rev-parse", "HEAD")

    def start(self, *argv, **over):
        f = self.dir / ("config%d.json" % time.time_ns())
        f.write_text(json.dumps(dict(self.config, **over)), encoding="utf-8")
        env = dict(os.environ, SBI_PC_CONFIG=str(f), BUSY=str(self.busy))
        env.pop("SBI_PC_LOCK", None)
        return subprocess.Popen([sys.executable, RUNNER, "--root", str(self.root)] + list(argv), env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)

    def call(self, *argv, **over):
        p = self.start(*argv, **over)
        out = p.communicate(timeout=120)[0]
        return p.returncode, out, json.loads((self.root / "logs" / "summary.json").read_text(encoding="utf-8"))


def test_sync_is_idempotent(b):
    head, wt = b.git("rev-parse", "HEAD"), b.root / "wt" / "x"
    code, out, s = b.call("sync", "wave-v", "x")
    assert code == 0 and s["commit"] == head and s["ref"] == "wave-v", out
    code, out, s = b.call("sync", "wave-v", "x")
    assert code == 0 and s["commit"] == head and s["results"][-1]["last_line"].startswith("already at"), out
    f = wt / "sbitool" / "tests" / "test_smoke_tool_ok.py"
    good = f.read_bytes()
    assert b"\r" not in good and good == (b.src / f.relative_to(wt)).read_bytes()
    f.write_bytes(b"spoiled")
    (wt / "left.txt").write_bytes(b"left by a check")
    code, out, s = b.call("sync", head, "x")
    assert code == 0 and f.read_bytes() == good and not (wt / "left.txt").exists(), out
    (b.src / "new.txt").write_bytes(b"new\n")
    new = b.commit("second")
    code, out, s = b.call("sync", "wave-v", "x")
    assert code == 0 and s["commit"] == new and (wt / "new.txt").read_bytes() == b"new\n", out
    code, out, s = b.call("sync", "no-such-branch", "x")
    assert code == 1 and "no such branch" in s["results"][-1]["last_line"], out


def test_a_failing_suite(b):
    code, out, s = b.call("suite", "x", "ok", "bad")
    got = {r["name"]: (r["exit"], r["state"], r["last_line"]) for r in s["results"]}
    assert code == 1 and got == {"ok": (0, "pass", "1 of 1 checks pass"), "bad": (1, "fail", "0 of 1 checks pass")}, out
    assert set(s) >= {"what", "ref", "commit", "results", "memory_free_gb", "platform"} and s["what"] == "suite x ok bad", s
    for r in s["results"]:
        assert r["last_line"] in (b.root / "logs" / r["log"]).read_text(encoding="utf-8")
    assert b.call("suite", "x", "ok")[0] == 0
    code, out, s = b.call("suite", "nowhere", "ok")
    assert code == 1 and "sync" in s["results"][0]["last_line"], out


def test_memory_guard(b):
    code, out, s = b.call("suite", "x", "busy", min_free_gb={"light": 0, "suite": 1e6, "heavy": 1e6})
    r = s["results"][0]
    assert code == 1 and r["exit"] == 75 and r["state"] == "refused" and "memory" in r["last_line"], out
    assert not list(b.busy.iterdir()), "the suite ran"


def test_missing_package(b):
    code, out, s = b.call("suite", "x", "part", "whole")
    got = [(r["name"], r["exit"], r["state"], r["last_line"]) for r in s["results"]]
    assert code == 0 and got == [("part", 1, "pass", "1 of 4 checks pass"), ("part:test_b", None, "not run here", "cannot be installed"),
                                 ("part:test_c", None, "not run here", "cannot be installed"),
                                 ("whole", 1, "not run here", "cannot be installed")], out
    assert s["results"][0]["skipped"] == {"test_d": "no switch 1 of 4 checks pass"}, s["results"][0]
    code, out, s = b.call("suite", "x", "other")        # a package that only was forgotten is a failure
    assert code == 1 and s["results"][0]["state"] == "fail" and s["results"][0]["failed"] == ["test_a"], out


def test_lock_serialises(b):
    two = [b.start("suite", "x", "busy"), b.start("suite", "x", "busy")]
    out = [p.communicate(timeout=120)[0] for p in two]
    assert [p.returncode for p in two] == [0, 0], out
    (a0, a1), (b0, b1) = sorted([float(x) for x in f.read_text().split()] for f in b.busy.iterdir())
    assert a1 - a0 >= 2 and b1 - b0 >= 2 and b0 >= a1, (a0, a1, b0, b1)


def _child(b):
    f, t0 = b.busy / "child", time.time()
    while not (f.exists() and f.read_text()) and time.time() - t0 < 60:
        time.sleep(0.1)
    return psutil.Process(int(f.read_text()))


def _gone(p):
    try:
        p.wait(10)
    except psutil.TimeoutExpired:
        return False
    return not p.is_running()


def test_timeout_stops_everything(b):
    p = b.start("--timeout", "4", "suite", "x", "slow")
    child = _child(b)
    p.communicate(timeout=120)
    s = json.loads((b.root / "logs" / "summary.json").read_text(encoding="utf-8"))
    assert p.returncode == 1 and s["results"][0]["exit"] == 124 and "TIMED OUT" in s["results"][0]["last_line"], s
    assert _gone(child), "the suite's own process is still running"


def test_a_killed_call_is_swept(b):
    p = b.start("suite", "x", "slow")
    child = _child(b)
    time.sleep(2)                           # two looks of the runner at its processes
    p.kill()
    p.wait()
    assert child.is_running()
    code, out, s = b.call("suite", "x", "ok")
    assert code == 0 and "left by a call that was killed" in out and _gone(child), out


def main():
    checks = [test_sync_is_idempotent, test_a_failing_suite, test_memory_guard, test_missing_package, test_lock_serialises,
              test_timeout_stops_everything, test_a_killed_call_is_swept]
    b, ok, t0 = Box(), 0, time.time()
    try:
        for c in checks:
            for f in b.busy.iterdir():
                f.unlink()
            try:
                c(b)
                ok += 1
                print("PASS " + c.__name__, flush=True)
            except Exception:
                print("FAIL %s\n%s" % (c.__name__, traceback.format_exc()), flush=True)
    finally:
        shutil.rmtree(b.dir, ignore_errors=True)
    print("%d of %d checks pass in %d s" % (ok, len(checks), time.time() - t0))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
