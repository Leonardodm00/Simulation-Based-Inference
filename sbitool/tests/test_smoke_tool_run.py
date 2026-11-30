#!/usr/bin/env python3
"""Smoke test of block 55: `python3 -m sbitool run <configuration>.json`, one
call that runs a project (specs/SPEC.md block 55, "Test oracles", checks
T55*).

Every check is written from the oracles of block 55. The entry point is a
stub `run_pipeline.sh` that each check writes into its own temporary folder
and selects through the module's one private hook (`run._ENTRY`); the stub
prints its arguments and its environment, appends its arguments to
`calls.txt` beside it, and answers each mode (--dry-run, the plain call,
--status, --foreground) as the check asks. The smoke stage is stubbed by
replacing `sbitool.smoke.run` for the check's duration. Neither the real
run_pipeline.sh nor any real smoke suite is started. A check that starts a
detached stub sequencer kills its process group and reaps it before it
returns, and asserts that it is gone. No comparison has a tolerance.

Checks
    test_t55a_order_report  the three stages in order, the report and the logs (they exist; it parses)
    test_t55b_smoke_fail    a smoke failure leaves "dry" and "chain" NOT RUN
    test_t55c_dry_refuse    a dry run that exits 0 with a REFUSE line (with and without the
                            pipeline's time prefix) fails, the chain NOT RUN; a non-zero exit fails
    test_t55d_chain_nosub   a chain without `SUBMITTED the sequencer: job <id>` fails
    test_t55e_until_skip    --until dry; --skip smoke; overall result from the stages asked
    test_t55f_local_env     --local: the runner's folder first on PATH, the spool and the cap
                            the entry point sees; the four commands installed
    test_t55g_follow        --follow: a status running twice then done (PASS, 3 polls); one that
                            never ends under a small timeout (FAIL); one that ends failed (FAIL)
    test_t55h_local_chain   --local chain: --foreground as a detached process (pid file, own
                            session), alive after START_WAIT_S; with --follow PIPELINE DONE;
                            a quick non-zero exit fails; a follow timeout fails
    test_t55i_main          main: arguments after `--` reach the entry point; exit 0 / 1; a
                            missing configuration or entry point gives 3; bad arguments 2

Run
    PYTHONDONTWRITEBYTECODE=1 python3 sbitool/tests/test_smoke_tool_run.py [check ...]
        (about 20 s: three local chains wait the 5 s START_WAIT_S of block 55)
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full
        message of every failure. Exit 1 if any check failed, errored or
        is still TODO.

Pure ASCII, LF only.
"""

import contextlib
import io
import json
import os
import shutil
import signal
import sys
import tempfile
import time
import traceback
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

_TMP = []


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)


from sbitool import run as RUN     # noqa: E402
from sbitool import smoke as SM    # noqa: E402


# ------------------------------------------------------------ the stub entry point

_STUB = r'''#!/bin/bash
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
echo "ARGS: $*" >> "$D/calls.txt"
echo "ARGS: $*"
echo "ENV PATH=$PATH"
echo "ENV SPOOL=${SBITOOL_LOCAL_SPOOL:-}"
echo "ENV CORES=${SBITOOL_LOCAL_CORES:-}"
mode=start
for a in "$@"; do
    case "$a" in
        --dry-run) mode=dry ;;
        --status) mode=status ;;
        --foreground) mode=fg ;;
    esac
done
case "$mode" in
    dry)
@DRY@
        ;;
    start)
@CHAIN@
        ;;
    status)
        n=$(cat "$D/polls" 2>/dev/null || echo 0); n=$((n + 1)); echo "$n" > "$D/polls"
@STATUS@
        ;;
    fg)
@FG@
        ;;
esac
'''

T = "2026-11-30 12:00:00 "
BODIES = {
    "dry": {
        "ok": 'echo "%sDRY RUN -- nothing is submitted"; exit 0' % T,
        "refuse_prefixed": 'echo "%sREFUSE: stage x is not built yet (block 9)"; exit 0' % T,
        "refuse_bare": 'echo "REFUSE: the configuration c.json has 1 problem(s):"; exit 0',
        "exit2": 'echo "ABORT: the configuration was refused"; exit 2',
    },
    "chain": {
        "ok": ('echo "%sSUBMITTED the sequencer: job 4242.davinci (pl_t), log /w/d.log; it runs '
               'on a compute node"; exit 0' % T),
        "nosub": 'echo "%ssomething else"; exit 0' % T,
    },
    "status": {
        "done_third": ('if [ "$n" -ge 3 ]; then echo "%schain: ended on purpose at '
                       '2026-11-30T12:00:00Z by 4242.davinci: done (exit 0) (D-111)"; else echo '
                       '"%ssequencer jobs (pl_t): 4242.davinci R"; fi; exit 0' % (T, T)),
        "never": 'echo "%ssequencer jobs (pl_t): 4242.davinci R"; exit 0' % T,
        "failed": ('echo "%schain: ended on purpose at 2026-11-30T12:00:00Z by 4242.davinci: '
                   'failed (exit 3) (D-111)"; exit 0' % T),
    },
    "fg": {
        "done": 'sleep 0.3; echo "%sPIPELINE DONE: every stage done or skipped"; exit 0' % T,
        "sleep": 'echo "$$" > "$D/fg.pid"; exec sleep 600',
        "fail": 'echo "%sREFUSE: no"; exit 2' % T,
    },
}


def _stub(tag, dry="ok", chain="ok", status="never", fg="done"):
    """A folder with a configuration and a stub entry point; returns
    (folder, config path, stub path) and selects the stub."""
    d = _tmpdir(tag)
    cfg = os.path.join(d, "proj.json")
    with open(cfg, "w") as fh:
        fh.write('{"project": "t"}\n')
    text = (_STUB.replace("@DRY@", BODIES["dry"][dry]).replace("@CHAIN@", BODIES["chain"][chain])
            .replace("@STATUS@", BODIES["status"][status]).replace("@FG@", BODIES["fg"][fg]))
    stub = os.path.join(d, "run_pipeline.sh")
    with open(stub, "w", newline="\n") as fh:
        fh.write(text)
    os.chmod(stub, 0o755)
    RUN._ENTRY = stub
    return d, cfg, stub


def _calls(d):
    p = os.path.join(d, "calls.txt")
    if not os.path.isfile(p):
        return []
    with open(p) as fh:
        return [ln.rstrip("\n")[len("ARGS: "):] for ln in fh]


def _read(p):
    with open(p) as fh:
        return fh.read()


@contextlib.contextmanager
def _smoke_stub(fail=False, seen=None):
    """sbitool.smoke.run replaced by a stub that writes a table and returns
    one suite, PASS or FAIL."""
    orig = SM.run

    def fake(names=None, with_pipeline=False, timeout_s=900.0, out=None):
        if seen is not None:
            seen.append(with_pipeline)
        res = "FAIL" if fail else "PASS"
        (out or sys.stdout).write("| suite | group | result |\n| fake | package | %s |\n" % res)
        return [{"name": "fake", "group": "package", "result": res, "passed": 1, "total": 1,
                 "skipped": [], "seconds": 0.0, "tail": ""}]
    SM.run = fake
    try:
        yield
    finally:
        SM.run = orig


def _quiet():
    msgs = []
    return msgs, msgs.append


def _results(rep):
    return [(s["name"], s["result"]) for s in rep["stages"]]


def _end_and_reap(pid):
    """Kill the detached stub's process group and reap it; assert it is gone."""
    for kill in (os.killpg, os.kill):     # its group; the process itself, should it share ours
        try:
            kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    try:
        os.waitpid(pid, 0)
    except ChildProcessError:
        pass
    deadline = time.time() + 5.0
    while time.time() < deadline:
        try:
            os.killpg(pid, 0)
        except ProcessLookupError:
            return
        time.sleep(0.05)
    raise AssertionError("the stub sequencer's process group %d is still alive" % pid)


# ------------------------------------------------------------ the checks

def test_t55a_order_report():
    d, cfg, _ = _stub("t55a")
    out = os.path.join(d, "out")
    seen = []
    msgs, log = _quiet()
    with _smoke_stub(seen=seen):
        rep = RUN.run(cfg, out, log=log)
    assert RUN.stages() == ("smoke", "dry", "chain")
    assert _results(rep) == [("smoke", "PASS"), ("dry", "PASS"), ("chain", "PASS")], rep
    assert rep["result"] == "PASS" and rep["local"] is False and rep["config"] == cfg, rep
    assert seen == [False], seen
    assert _calls(d) == ["--config %s --dry-run" % cfg, "--config %s" % cfg], _calls(d)
    assert rep["stages"][2]["detail"] == "job 4242.davinci", rep["stages"][2]
    with open(os.path.join(out, "report.json")) as fh:
        disk = json.load(fh)
    assert disk == rep, (disk, rep)
    assert set(disk) == {"config", "started_utc", "local", "stages", "result"}, disk
    for k, s in enumerate(disk["stages"], 1):
        assert set(s) == {"name", "result", "seconds", "log", "detail"}, s
        assert s["log"] == os.path.join(out, "%d_%s.log" % (k, s["name"])), s
        assert os.path.isfile(s["log"]), s
    assert "| fake | package | PASS |" in _read(disk["stages"][0]["log"])
    assert "DRY RUN" in _read(disk["stages"][1]["log"])
    assert "SUBMITTED the sequencer" in _read(disk["stages"][2]["log"])
    assert not [f for f in os.listdir(out) if f.endswith(".tmp")], os.listdir(out)
    print("[T55a] %s; report and three logs written" % _results(rep))


def test_t55b_smoke_fail():
    d, cfg, _ = _stub("t55b")
    out = os.path.join(d, "out")
    msgs, log = _quiet()
    with _smoke_stub(fail=True):
        rep = RUN.run(cfg, out, log=log)
    assert _results(rep) == [("smoke", "FAIL"), ("dry", "NOT RUN"), ("chain", "NOT RUN")], rep
    assert rep["result"] == "FAIL" and _calls(d) == [], (rep, _calls(d))
    assert rep["stages"][1]["log"] is None and not os.path.exists(os.path.join(out, "2_dry.log"))
    print("[T55b] %s; the entry point never called" % _results(rep))


def test_t55c_dry_refuse():
    for mode in ("refuse_prefixed", "refuse_bare", "exit2"):
        d, cfg, _ = _stub("t55c", dry=mode)
        msgs, log = _quiet()
        with _smoke_stub():
            rep = RUN.run(cfg, os.path.join(d, "out"), log=log)
        assert _results(rep) == [("smoke", "PASS"), ("dry", "FAIL"), ("chain", "NOT RUN")], \
            (mode, rep)
        assert rep["result"] == "FAIL" and len(_calls(d)) == 1, (mode, _calls(d))
        if mode != "exit2":
            assert "exit status 0" in rep["stages"][1]["detail"] \
                and "REFUSE" in rep["stages"][1]["detail"], rep["stages"][1]
    print("[T55c] a REFUSE line (time-prefixed and bare) under exit 0 fails the dry run; "
          "so does exit 2; the chain NOT RUN")


def test_t55d_chain_nosub():
    d, cfg, _ = _stub("t55d", chain="nosub")
    msgs, log = _quiet()
    with _smoke_stub():
        rep = RUN.run(cfg, os.path.join(d, "out"), log=log)
    assert _results(rep) == [("smoke", "PASS"), ("dry", "PASS"), ("chain", "FAIL")], rep
    assert rep["result"] == "FAIL" and "no `SUBMITTED" in rep["stages"][2]["detail"], rep
    print("[T55d] chain without the SUBMITTED line: FAIL")


def test_t55e_until_skip():
    d, cfg, _ = _stub("t55e")
    msgs, log = _quiet()
    with _smoke_stub():
        rep = RUN.run(cfg, os.path.join(d, "o1"), until="dry", log=log)
    assert _results(rep) == [("smoke", "PASS"), ("dry", "PASS"), ("chain", "NOT RUN")], rep
    assert rep["result"] == "PASS" and _calls(d) == ["--config %s --dry-run" % cfg], rep
    d, cfg, _ = _stub("t55e")
    seen = []
    with _smoke_stub(seen=seen):
        rep = RUN.run(cfg, os.path.join(d, "o2"), skip=("smoke",), log=log)
    assert _results(rep) == [("smoke", "SKIPPED"), ("dry", "PASS"), ("chain", "PASS")], rep
    assert rep["result"] == "PASS" and seen == [], (rep, seen)
    # a skipped stage never runs even when it fails: the smoke stub would FAIL
    d, cfg, _ = _stub("t55e")
    with _smoke_stub(fail=True):
        rep = RUN.run(cfg, os.path.join(d, "o3"), skip=("smoke",), until="dry", log=log)
    assert _results(rep) == [("smoke", "SKIPPED"), ("dry", "PASS"), ("chain", "NOT RUN")], rep
    assert rep["result"] == "PASS", rep
    for bad in ({"until": "nope"}, {"skip": ("dry", "nope")}, {"poll_s": 0.0},
                {"timeout_s": float("nan")}):
        try:
            RUN.run(cfg, os.path.join(d, "o4"), log=log, **bad)
        except ValueError:
            continue
        raise AssertionError("not refused: %r" % (bad,))
    print("[T55e] --until dry, --skip smoke as the oracle; bad arguments raise ValueError")


def test_t55f_local_env():
    d, cfg, _ = _stub("t55f")
    out = os.path.join(d, "out")
    msgs, log = _quiet()
    with _smoke_stub():
        rep = RUN.run(cfg, out, local=True, cores=2, until="dry", log=log)
    assert _results(rep) == [("smoke", "PASS"), ("dry", "PASS"), ("chain", "NOT RUN")], rep
    assert rep["local"] is True
    spool = os.path.join(out, "local_scheduler")
    text = _read(rep["stages"][1]["log"])
    path_line = [ln for ln in text.splitlines() if ln.startswith("ENV PATH=")][0]
    first = path_line[len("ENV PATH="):].split(os.pathsep)[0]
    assert first == os.path.join(spool, "bin"), (first, spool)
    assert "ENV SPOOL=%s" % spool in text and "ENV CORES=2" in text, text
    for cmd in ("qsub", "qstat", "qselect", "qdel"):
        p = os.path.join(spool, "bin", cmd)
        assert os.path.isfile(p) and os.access(p, os.X_OK), p
    # an explicit spool; without --local the caller's environment (no spool variable)
    d, cfg, _ = _stub("t55f")
    sp = os.path.join(d, "myspool")
    with _smoke_stub():
        rep = RUN.run(cfg, os.path.join(d, "o2"), local=True, spool=sp, until="dry",
                      skip=("smoke",), log=log)
    text = _read(rep["stages"][1]["log"])
    assert "ENV SPOOL=%s" % sp in text and "ENV CORES=%d" % (os.cpu_count() or 1) in text, text
    d, cfg, _ = _stub("t55f")
    saved = os.environ.pop("SBITOOL_LOCAL_SPOOL", None)
    try:
        rep = RUN.run(cfg, os.path.join(d, "o3"), until="dry", skip=("smoke",), log=log)
    finally:
        if saved is not None:
            os.environ["SBITOOL_LOCAL_SPOOL"] = saved
    assert "ENV SPOOL=\n" in _read(rep["stages"][1]["log"])
    try:
        RUN.run(cfg, os.path.join(d, "o4"), local=True, cores=0, log=log)
    except ValueError:
        pass
    else:
        raise AssertionError("cores=0 not refused")
    print("[T55f] PATH starts with %s; spool and cap seen by the entry point" % first)


def test_t55g_follow():
    d, cfg, _ = _stub("t55g", status="done_third")
    msgs, log = _quiet()
    rep = RUN.run(cfg, os.path.join(d, "out"), skip=("smoke",), follow=True, poll_s=0.05,
                  timeout_s=30.0, log=log)
    assert _results(rep) == [("smoke", "SKIPPED"), ("dry", "PASS"), ("chain", "PASS")], rep
    assert _read(os.path.join(d, "polls")).strip() == "3"
    assert _calls(d)[2:] == ["--config %s --status" % cfg] * 3, _calls(d)
    assert "job 4242.davinci" in rep["stages"][2]["detail"] \
        and "ended done" in rep["stages"][2]["detail"], rep["stages"][2]
    assert _read(rep["stages"][2]["log"]).count("== status poll") == 3
    d, cfg, _ = _stub("t55g", status="never")
    t0 = time.monotonic()
    rep = RUN.run(cfg, os.path.join(d, "out"), skip=("smoke",), follow=True, poll_s=0.1,
                  timeout_s=0.5, log=log)
    dt = time.monotonic() - t0
    assert _results(rep)[2] == ("chain", "FAIL") and rep["result"] == "FAIL", rep
    assert "had not ended after 0.5 s" in rep["stages"][2]["detail"], rep["stages"][2]
    # bound: 0.5 s timeout plus the stub calls (a few ms each) -- generous for a busy machine
    assert dt < 10.0, dt
    npolls = int(_read(os.path.join(d, "polls")))
    assert npolls >= 2, npolls
    d, cfg, _ = _stub("t55g", status="failed")
    rep = RUN.run(cfg, os.path.join(d, "out"), skip=("smoke",), follow=True, poll_s=0.05,
                  timeout_s=30.0, log=log)
    assert _results(rep)[2] == ("chain", "FAIL") and "failed (exit 3)" in \
        rep["stages"][2]["detail"], rep
    # without follow --status is never called
    d, cfg, _ = _stub("t55g", status="done_third")
    rep = RUN.run(cfg, os.path.join(d, "out"), skip=("smoke",), log=log)
    assert not os.path.exists(os.path.join(d, "polls")), _calls(d)
    # status_end on the lines as pipeline.cmd_status prints them
    assert RUN.status_end("%schain: ended on purpose at X by 1.d: tick limit (exit 0) (D-111)"
                          % T) == (False, "tick limit (exit 0)")
    assert RUN.status_end("%slock: none (no sequencer ticking)" % T) is None
    print("[T55g] done after 3 polls: PASS; never ends: FAIL after %.2f s (%d polls); "
          "ended failed: FAIL" % (dt, npolls))


def test_t55h_local_chain():
    # alive after START_WAIT_S: PASS, then end and reap the stub
    d, cfg, _ = _stub("t55h", fg="sleep")
    out = os.path.join(d, "out")
    msgs, log = _quiet()
    t0 = time.monotonic()
    rep = RUN.run(cfg, out, local=True, cores=1, skip=("smoke",), log=log)
    dt = time.monotonic() - t0
    pid = int(_read(os.path.join(out, "sequencer.pid")))
    try:
        assert _results(rep) == [("smoke", "SKIPPED"), ("dry", "PASS"), ("chain", "PASS")], rep
        assert rep["stages"][2]["detail"].startswith("pid %d;" % pid), rep["stages"][2]
        assert "alive" in rep["stages"][2]["detail"]
        assert dt >= RUN.START_WAIT_S, dt
        assert os.getsid(pid) == pid, "the sequencer is not in its own session"
        assert _calls(d)[1] == "--config %s --foreground" % cfg, _calls(d)
        assert rep["stages"][2]["log"] == os.path.join(out, "3_chain.log")
        text = _read(rep["stages"][2]["log"])
        assert "ENV SPOOL=%s" % os.path.join(out, "local_scheduler") in text, text
    finally:
        _end_and_reap(pid)
    # follow, PIPELINE DONE, exit 0: PASS
    d, cfg, _ = _stub("t55h", fg="done")
    out = os.path.join(d, "out")
    rep = RUN.run(cfg, out, local=True, skip=("smoke",), follow=True, timeout_s=30.0, log=log)
    pid2 = int(_read(os.path.join(out, "sequencer.pid")))
    assert _results(rep)[2] == ("chain", "PASS") and "PIPELINE DONE" in \
        rep["stages"][2]["detail"], rep
    _end_and_reap(pid2)
    # a quick non-zero exit: FAIL (without waiting the full START_WAIT_S)
    d, cfg, _ = _stub("t55h", fg="fail")
    out = os.path.join(d, "out")
    t0 = time.monotonic()
    rep = RUN.run(cfg, out, local=True, skip=("smoke", "dry"), log=log)
    dt3 = time.monotonic() - t0
    assert _results(rep) == [("smoke", "SKIPPED"), ("dry", "SKIPPED"), ("chain", "FAIL")], rep
    assert "exit status 2" in rep["stages"][2]["detail"] and dt3 < RUN.START_WAIT_S, (rep, dt3)
    _end_and_reap(int(_read(os.path.join(out, "sequencer.pid"))))
    # follow under a timeout on a sequencer that never ends: FAIL; then end and reap it
    d, cfg, _ = _stub("t55h", fg="sleep")
    out = os.path.join(d, "out")
    rep = RUN.run(cfg, out, local=True, skip=("smoke", "dry"), follow=True, timeout_s=6.0,
                  log=log)
    pid4 = int(_read(os.path.join(out, "sequencer.pid")))
    try:
        assert _results(rep)[2] == ("chain", "FAIL") and "still running after 6 s" in \
            rep["stages"][2]["detail"], rep
    finally:
        _end_and_reap(pid4)
    print("[T55h] detached --foreground alive after %.1f s: PASS (own session; ended and reaped); "
          "follow PIPELINE DONE: PASS; quick exit 2: FAIL in %.2f s; follow timeout: FAIL"
          % (dt, dt3))


def _main(argv):
    o, e = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
        code = RUN.main(argv)
    return code, o.getvalue(), e.getvalue()


def test_t55i_main():
    d, cfg, stub = _stub("t55i")
    out = os.path.join(d, "out")
    with _smoke_stub():
        code, so, se = _main([cfg, "--out", out, "--skip", "smoke", "--", "--retry", "stage_a",
                              "--accept-config-change"])
    assert code == 0, (code, so, se)
    tail = "--retry stage_a --accept-config-change"
    assert _calls(d) == ["--config %s --dry-run %s" % (cfg, tail), "--config %s %s" % (cfg, tail)], \
        _calls(d)
    assert "| chain | PASS |" in so and os.path.isfile(os.path.join(out, "report.json")), so
    # default --out: <the configuration's folder>/sbitool_run/<UTC stamp>
    d, cfg, _ = _stub("t55i")
    with _smoke_stub():
        code, so, se = _main([cfg, "--until", "dry"])
    runs = os.listdir(os.path.join(d, "sbitool_run"))
    assert code == 0 and len(runs) == 1 and runs[0].endswith("Z"), (code, runs, se)
    assert os.path.isfile(os.path.join(d, "sbitool_run", runs[0], "report.json"))
    # an overall FAIL gives 1
    d, cfg, _ = _stub("t55i", chain="nosub")
    with _smoke_stub():
        code, so, se = _main([cfg, "--out", os.path.join(d, "o")])
    assert code == 1, (code, so, se)
    # a missing configuration, a missing entry point: 3
    code, so, se = _main([os.path.join(d, "absent.json")])
    assert code == 3 and "no configuration" in se, (code, se)
    RUN._ENTRY = os.path.join(d, "no_such_run_pipeline.sh")
    code, so, se = _main([cfg, "--out", os.path.join(d, "o5")])
    assert code == 3 and "no entry point" in se, (code, se)
    RUN._ENTRY = stub
    # bad arguments: 2
    for bad in ([], [cfg, "--until", "nope"], [cfg, "--skip", "nope"], [cfg, "--cores", "0"],
                [cfg, "--timeout", "-1"], [cfg, "--poll-seconds", "nan"], [cfg, "--bogus"]):
        code, so, se = _main(bad)
        assert code == 2, (bad, code, se)
    # through the package's dispatcher
    from sbitool import __main__ as M
    with _smoke_stub():
        o = io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(io.StringIO()):
            code = M.main(["run", cfg, "--out", os.path.join(d, "o6"), "--until", "smoke"])
    assert code == 0, (code, o.getvalue())
    print("[T55i] `--` arguments reach the dry run and the chain; exits 0, 1, 3, 3, 2 as the "
          "oracle; the dispatcher runs it")


CHECKS = [("test_t55a_order_report", test_t55a_order_report),
          ("test_t55b_smoke_fail", test_t55b_smoke_fail),
          ("test_t55c_dry_refuse", test_t55c_dry_refuse),
          ("test_t55d_chain_nosub", test_t55d_chain_nosub),
          ("test_t55e_until_skip", test_t55e_until_skip),
          ("test_t55f_local_env", test_t55f_local_env),
          ("test_t55g_follow", test_t55g_follow),
          ("test_t55h_local_chain", test_t55h_local_chain),
          ("test_t55i_main", test_t55i_main)]


def main():
    rows, bad = [], 0
    t0 = time.time()
    only = set(sys.argv[1:])
    entry = RUN._ENTRY
    try:
        for name, fn in CHECKS:
            if only and name not in only:
                continue
            t1 = time.time()
            try:
                fn()
                rows.append((name, "PASS", "", time.time() - t1))
            except NotImplementedError as exc:
                bad += 1
                rows.append((name, "TODO", str(exc), time.time() - t1))
            except unittest.SkipTest as exc:
                rows.append((name, "SKIP", str(exc), time.time() - t1))
            except AssertionError as exc:
                bad += 1
                rows.append((name, "FAIL", str(exc)[:3000], time.time() - t1))
            except Exception:
                bad += 1
                rows.append((name, "ERROR", traceback.format_exc()[-3000:], time.time() - t1))
            finally:
                RUN._ENTRY = entry
    finally:
        _cleanup()
    print("| check | result | seconds |")
    print("|---|---|---|")
    for name, res, msg, dt in rows:
        print("| %s | %s | %.1f |" % (name, res, dt))
    for name, res, msg, dt in rows:
        if msg:
            print("\n== %s: %s\n%s" % (name, res, msg))
    print("\n%d of %d checks pass in %.0f s" % (sum(1 for r in rows if r[1] == "PASS"), len(rows),
                                               time.time() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
