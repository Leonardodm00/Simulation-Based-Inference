#!/usr/bin/env python3
"""Smoke test of block 91's command (sbitool/steps.py; specs/SPEC.md block 91, T91a to T91c).

Every form is run as the cluster runs it, in a process of its own: `python3 -m sbitool steps ...`.
    Processing                      the recordings of block 86's suite (raw voltage, 8 channels)
    a node's steps                  block 89's project (test_smoke_tool_posteriors: 2 recordings of
                                    4 windows, 2 tiny networks) with its stand-in density `Cheap`
                                    and groups of 2 chains, put in place in the other process by the
                                    stand-in python of `stand_in` (the flows of the fixture take
                                    minutes per part)
    Network diagnostics, heldout    block 41's fixture bundle, evaluation and bank

Tolerance: none. Two records are equal when every array, params, inputs, needs and the summary are,
bit for bit, but for the summary's timing; `timing`, `route` and `software` are not compared.

Checks
    test_t91a_records       run processing (eight steps): the records equal the engine's
                            called in process; route "hpc"; again: 0 run, 8 done; --again;
                            the steps in the layout's order whatever the order given; --params
    test_t91b_codes         exit 0, 2 (layout, step, form, part, subject, params), 3 (the engine's
                            own line on standard error; `ppc` refused), 1 (a traceback)
    test_t91b_stopped       SIGTERM during a `sample` part: exit 4 and its line; the same call again
                            ends 0, its unit equal to an uninterrupted one's
    test_t91c_parts         sample in 3 parts and ccorr in 2, then their merges, equal
                            posteriors.run; a second merge keeps the record; an unfinished merge is
                            refused with its line
    test_t91a_heldout       --evaluation and --simulations equal load_evaluation and
                            compute_heldout; what is skipped the second time

Run
    cd <repo> && PYTHONDONTWRITEBYTECODE=1 SBIX_CLONE=<Sbi-extractor> flock /tmp/heavy.lock \\
        python3 sbitool/tests/test_smoke_tool_steps.py [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then the full message of every failure. Exit 1
        if any check failed or errored. REC_FIXTURE=<dir> reuses a kept fixture tree.

Not run here: the cluster (its scheduler, its environment); a sample on real flows.

Pure ASCII, LF only.
"""

import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import traceback
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

from sbitool import posteriors as PO  # noqa: E402
from sbitool import processing as PR  # noqa: E402
from sbitool import project as P  # noqa: E402
from sbitool import results as R  # noqa: E402
from sbitool import steps as ST  # noqa: E402
from sbitool.tests import test_smoke_tool_posteriors as TP  # noqa: E402
from sbitool.tests import test_smoke_tool_processing as TPR  # noqa: E402

TIMEOUT_S = 600
CC = dict(TP.SHORT)                     # chains 6, warm-up 25, 50 draws a chain, 5 conditions
REC = "batch1/rec_A"
_TMP = []

# The other process's python: `-m sbitool ...` with, when STEPS_CHEAP=<g> is set, block 89's
# stand-in density in groups of g chains, STEPS_SLOW seconds added to each of its calls; anything
# else goes to the real python.
_SHIM = '''import os, sys
sys.path.insert(0, %r)
if sys.argv[1:3] != ["-m", "sbitool"]:
    os.execv(sys.executable, [sys.executable] + sys.argv[1:])
if os.environ.get("STEPS_CHEAP"):
    import time
    from sbitool.tests import test_smoke_tool_posteriors as TP
    TP.cheap(int(os.environ["STEPS_CHEAP"])).__enter__()
    slow, joint = float(os.environ.get("STEPS_SLOW", "0")), TP.Cheap.logq_windows
    if slow:
        TP.Cheap.logq_windows = lambda self, U: (time.sleep(slow), joint(self, U))[1]
from sbitool.__main__ import main
sys.exit(main(sys.argv[3:]))
''' % _REPO


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)
    TP._cleanup()
    for d in TPR._TMP:
        shutil.rmtree(d, ignore_errors=True)


def stand_in():
    """A folder holding `python3`, to be put first on PATH."""
    d = _tmpdir("t91_bin")
    shim, py = os.path.join(d, "shim.py"), os.path.join(d, "python3")
    with open(shim, "w") as fh:
        fh.write(_SHIM)
    with open(py, "w") as fh:
        fh.write('#!/bin/sh\nexec "%s" "%s" "$@"\n' % (sys.executable, shim))
    os.chmod(py, os.stat(py).st_mode | stat.S_IXUSR)
    return d


def environment(cheap=None, slow=0.0, **more):
    """The other process's environment: no NCPUS, and OMP_NUM_THREADS this process's number of
    torch threads, which is not always the variable's (the fixture's evaluation changes it), so
    that what both sample can be compared bit for bit (D-325). SyntaxWarnings are left out of its
    standard error, whose first line is read: python >= 3.12 gives one for a docstring of the
    extractor (channel_subset_extraction.py) whenever it has no bytecode of it."""
    env = {k: v for k, v in os.environ.items()
           if k not in ("NCPUS", "PBS_JOBID", "PBS_ARRAY_INDEX", "STEPS_CHEAP", "STEPS_SLOW")}
    env.update(PATH=stand_in() + os.pathsep + env["PATH"], PYTHONDONTWRITEBYTECODE="1",
               PYTHONWARNINGS="ignore::SyntaxWarning")
    env["STEPS_SHIM"] = os.path.join(env["PATH"].split(os.pathsep)[0], "shim.py")
    if "torch" in sys.modules:
        env["OMP_NUM_THREADS"] = str(sys.modules["torch"].get_num_threads())
    if cheap:
        env.update(STEPS_CHEAP=str(cheap), STEPS_SLOW=str(slow))
    env.update(more)
    return env


def python(env):
    """The stand-in of `environment`, as a command. Windows runs no file by its first line (`#!`): there it is named."""
    return ["python3"] if os.name != "nt" else [sys.executable, env["STEPS_SHIM"]]


def steps(*args, code=0, env=None, cwd=_REPO):
    """`python3 -m sbitool steps <args>`; asserts the exit code; (stdout, stderr)."""
    env = env or environment()
    q = subprocess.run(python(env) + ["-m", "sbitool", "steps"] + [str(a) for a in args], cwd=cwd,
                       env=env, capture_output=True, text=True, timeout=TIMEOUT_S)
    assert q.returncode == code, (q.returncode, args, q.stdout[-2000:], q.stderr[-3000:])
    assert (code == 0) == bool(re.match(
        r"STEPS [A-Z ]*OK\b", last(q.stdout) if q.stdout.strip() else "")), q.stdout
    return q.stdout, q.stderr


def last(out):
    return out.strip().splitlines()[-1]


def json_file(value, tag="t91_params"):
    p = os.path.join(_tmpdir(tag), "params.json")
    with open(p, "w") as fh:
        json.dump(value, fh)
    return p


def copy_of(prj, tag):
    d = os.path.join(_tmpdir(tag), "prj")
    shutil.copytree(prj.folder, d)
    return P.open(d)


same = TP.same              # two records but for timing, route and software


# ------------------------------------------------------------------ T91a
def test_t91a_records():
    TPR._need(extractor=True)
    here = TPR._project("t91a")
    there = copy_of(here, "t91a_cmd")
    for s in TPR.ORDER:
        PR.run(here, REC, s)
    out, _err = steps("run", "processing", "--project", there.folder, "--subject", REC, "--steps",
                      ",".join(reversed(TPR.ORDER)))
    assert last(out) == "STEPS OK: processing %s: 8 run, 0 already done" % REC, out
    told = [x.split("]")[0][1:] for x in out.splitlines() if x.endswith("] done")]
    assert told == list(TPR.ORDER), told
    names = [("processing", s) for s in TPR.ORDER]
    n = 0
    for lay, s in names:
        a, b = R.read(here, lay, REC, s), R.read(there, lay, REC, s)
        assert (a["route"], b["route"]) == ("local", "hpc")
        n += len(a["arrays"])
        # `needs` are digests of the records before, whose timing differs: the same names
        assert set(a["needs"]) == set(b["needs"])
        for k in b["needs"]:
            assert b["needs"][k] == R.digest(there, *k.split(":")[:1], REC, k.split(":")[1])
        same(dict(a, needs=0), dict(b, needs=0))
    print("[T91a] %d records, %d arrays equal bit for bit" % (len(names), n))
    # again: nothing to do; one of them asked for once more
    before = {(lay, s): R.digest(there, lay, REC, s) for lay, s in names}
    out, _err = steps("run", "processing", "--project", there.folder, "--subject", REC, "--steps",
                      ",".join(TPR.ORDER))
    assert last(out) == "STEPS OK: processing %s: 0 run, 8 already done" % REC
    assert before == {(lay, s): R.digest(there, lay, REC, s) for lay, s in names}
    out, _err = steps("run", "processing", "--project", there.folder, "--subject", REC, "--steps",
                      "hist", "--again", "--route", "local")
    assert last(out).endswith("1 run, 0 already done")
    assert R.read_record(there, "processing", REC, "hist")["route"] == "local"
    # values laid over the configuration: not done for these; the project's file is not changed
    p = {"processing.histograms.kde_factor": 0.7}
    with open(os.path.join(there.folder, "config", "sbitool.json"), "rb") as fh:
        cfg = fh.read()
    for k in (1, 0):
        out, _err = steps("run", "processing", "--project", there.folder, "--subject", REC,
                          "--steps", "hist", "--params", json_file(p))
        assert last(out).endswith("%d run, %d already done" % (k, 1 - k)), out
    assert R.read_record(there, "processing", REC, "hist")["params"][next(iter(p))] == 0.7
    with open(os.path.join(there.folder, "config", "sbitool.json"), "rb") as fh:
        assert fh.read() == cfg


# ------------------------------------------------------------------ T91b
def test_t91b_codes():
    TPR._need()
    prj = TPR._project("t91b")
    who = ("--project", prj.folder, "--subject", REC)
    env = environment()

    def code(want, *args):
        return steps(*args, code=want, env=env)
    code(2)
    for args in (("fly",), ("run", "moon") + who + ("--steps", "det"),
                 ("run", "processing") + who + ("--steps", "det,nope"),
                 ("run", "processing") + who,
                 ("run", "processing", "--project", prj.folder, "--steps", "det"),
                 ("run", "diagnostics") + who + ("--steps", "sbc"),
                 ("part", "posteriors") + who + ("--step", "sample", "--part", 3, "--n-parts", 3),
                 ("part", "posteriors") + who + ("--step", "sample", "--part", -1, "--n-parts", 3),
                 ("part", "processing") + who + ("--step", "det", "--part", 0, "--n-parts", 1),
                 ("merge", "processing") + who + ("--step", "det"),
                 ("run", "processing") + who + ("--steps", "det", "--params", "/no/such"),
                 ("run", "processing") + who + ("--steps", "det", "--params", json_file([1])),
                 ("run", "processing") + who + ("--steps", "det", "--evaluation", "/x"),
                 ("run", "diagnostics", "--project", prj.folder, "--steps", "heldout",
                  "--rows-per-network", "2"),
                 ("run", "processing") + who + ("--steps", "det", "--threads", 0)):
        out, err = code(2, *args)
        assert err.strip() and "Traceback" not in err, (args, err)
    # 3: the engine's own words
    _out, err = code(3, "run", "processing", *who, "--steps", "win")
    assert err.strip() == "STEPS REFUSE: Subregions and windows: Processing, Detection: not run: " \
                          "Run that step first.", err
    _out, err = code(3, "run", "processing", "--project", "/no/such", "--subject", REC, "--steps",
                     "det")
    assert err.startswith("STEPS REFUSE: Open a project: Folder: /no/such does not exist: "), err
    _out, err = code(3, "run", "posteriors", *who, "--steps", "ppc")
    assert err.startswith("STEPS REFUSE: "), err            # block 89's words, until block 92
    _out, err = code(3, "run", "processing", *who, "--steps", "filt", "--params",
                     json_file({"no.such.key": 1}))
    assert err.startswith("STEPS REFUSE: Configuration: "), err
    _out, err = code(3, "run", "diagnostics", "--project", prj.folder, "--steps", "sbc")
    assert err.startswith("STEPS REFUSE: No model: "), err
    # every problem of a refusal has its line
    _out, err = code(3, "run", "processing", *who, "--steps", "filt", "--params", json_file(
        {TPR.THR: 1e9, "processing.windows.window_bins": -1}))
    assert len([x for x in err.splitlines() if x.startswith("STEPS REFUSE: ")]) == 2, err
    _out, err = code(3, "check", "--job", prj.folder)
    assert err.startswith("STEPS REFUSE: The job: no plan.json in "), err
    # 1: anything else, with its traceback (here a record folder that is a file)
    top = os.path.join(prj.folder, "analysis", "batch1", "rec_A")
    os.makedirs(top)
    with open(os.path.join(top, "processing"), "w"):
        pass
    _out, err = code(1, "run", "processing", *who, "--steps", "filt")
    assert "Traceback (most recent call last)" in err, err


def _drawn(tag):
    """Block 89's project with the step `node` of the well A1 done on the stand-in density."""
    prj = TP.clone(tag)
    with TP.cheap():
        nid = PO.run(prj, TP.WELL, "node", CC)["summary"]["id"]
    return prj, "node:" + nid


def test_t91b_stopped():
    if os.name == "nt":
        raise unittest.SkipTest("Windows: another process cannot be sent a SIGTERM that it can handle")
    prj, node = _drawn("t91b_stop")
    whole, p = copy_of(prj, "t91b_whole"), json_file(CC)

    def args(project):
        return ["part", "posteriors", "--project", project.folder, "--subject", node, "--step",
                "sample", "--part", "0", "--n-parts", "3", "--params", p]
    steps(*args(whole), env=environment(cheap=2))
    top = os.path.join(prj.folder, "results", "nodes", node[5:], "parts")
    # 2 ms a call, some 2500 calls: seconds are left when the first checkpoint is seen
    q = subprocess.Popen(["python3", "-m", "sbitool", "steps"] + args(prj), cwd=_REPO,
                         env=environment(cheap=2, slow=0.002), stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True)
    t0 = time.time()
    while not (os.path.isdir(top) and any(f.startswith("part-") for _d, _s, fs in os.walk(top)
                                          for f in fs)):
        assert q.poll() is None and time.time() - t0 < TIMEOUT_S, q.communicate()
        time.sleep(0.02)
    q.send_signal(signal.SIGTERM)
    out, err = q.communicate(timeout=TIMEOUT_S)
    assert q.returncode == ST.EXIT_STOPPED, (q.returncode, out[-1000:], err[-2000:])
    assert err.startswith("STEPS STOPPED: sample: ") and "parts" in err and " OK: " not in out
    with TP.cheap():
        units = PO._under_checks(prj, node, "sample", CC, PO._units)
        n_it = units.iterations(0)[0]
        assert 0 < n_it < 125 and not units.done(0), "stopped inside the first group: %d" % n_it
    out, _err = steps(*args(prj), env=environment(cheap=2))
    assert last(out) == "STEPS PART OK: sample part 0 of 3: 1 of 3 units there", out
    a, b = (PO._Part(units.file(0).replace(prj.folder, d.folder)).load() for d in (prj, whole))
    for k in ("draws", "log_joint", "calls", "phase", "done"):
        assert TP.bits(a[k], b[k]), k
    print("[T91b] stopped after %d iterations of 125, went on: the unit equal bit for bit" % n_it)


# ------------------------------------------------------------------ T91c
def test_t91c_parts():
    prj, node = _drawn("t91c")
    there, p, env = copy_of(prj, "t91c_cmd"), json_file(CC), environment(cheap=2)
    who = ("--project", there.folder, "--subject", node, "--params", p)
    with TP.cheap():
        for s in ("sample", "ccorr"):
            PO.run(prj, node, s, CC)
    for step, K, n in (("sample", 3, 3), ("ccorr", 2, 5)):
        _out, err = steps("merge", "posteriors", *who, "--step", step, code=3, env=env)
        assert err.strip().startswith("STEPS REFUSE: %s: %d of %d parts are not there: "
                                      % ({"sample": "Draws of the node"}.get(
                                          step, "Conditional correlations"), n, n)), err
        for k in reversed(range(K)):
            out, _err = steps("part", "posteriors", *who, "--step", step, "--part", k,
                              "--n-parts", K, env=env)
        assert last(out) == "STEPS PART OK: %s part 0 of %d: %d of %d units there" % (step, K, n, n)
        out, _err = steps("merge", "posteriors", *who, "--step", step, env=env)
        assert last(out) == "STEPS MERGE OK: " + step
        a, b = PO.read(prj, node, step), PO.read(there, node, step)
        assert b["route"] == "hpc" and set(a["needs"]) == set(b["needs"])
        same(dict(a, needs=0), dict(b, needs=0))
        dg = b["digest"]
        out, _err = steps("merge", "posteriors", *who, "--step", step, env=env)
        assert "[%s] already done" % step in out and last(out) == "STEPS MERGE OK: " + step
        assert R.digest(there, "posteriors", node, step) == dg
    out, _err = steps("run", "posteriors", *who, "--steps", "ccorr,node,sample", env=env)
    assert last(out) == "STEPS OK: posteriors %s: 0 run, 3 already done" % node
    print("[T91c] sample in 3 parts and ccorr in 2, merged: equal to run, bit for bit")


# ------------------------------------------------------------------ the held-out arrays
def test_t91a_heldout():
    from sbitool import diagnostics as D
    from sbitool.tests import test_smoke_tool_diagnostics as TD
    T41 = TD._t41()
    c = T41._ctx()
    name = T41.ENSEMBLES[0]
    sim, samples = os.path.dirname(c["view"].sim_glob), os.path.join(c["out_root"], "samples")
    here = TD._fixture_project("t91_held", c["bundles"][name][0], sim)
    _TMP.append(os.path.dirname(here.folder))
    there = copy_of(here, "t91_held_cmd")
    env = environment()

    def run(*more, k, m):
        out, _err = steps("run", "diagnostics", "--project", there.folder, "--steps",
                          "heldout,logprob", *more, env=env)
        assert last(out) == "STEPS OK: diagnostics model: %d run, %d already done" % (k, m), out

    def equal():
        for s in ("heldout", "logprob"):
            a, b = D.read(here, None, s), D.read(there, None, s)
            same(dict(a, needs=0), dict(b, needs=0))
    D.load_evaluation(here, samples)
    D.run(here, None, "logprob")
    run("--evaluation", samples, k=2, m=0)
    equal()
    run("--evaluation", samples, k=0, m=2)
    run(k=0, m=2)                               # no source named: the record there is taken
    D.compute_heldout(here, "sims", 1)
    D.run(here, None, "logprob")
    run("--simulations", "sims", "--rows-per-network", 1, k=2, m=0)
    equal()
    run("--simulations", "sims", "--rows-per-network", 1, k=0, m=2)
    # every row, and more rows than any network has: each recognises its own record, not the other's
    for rows in ("all", 10 ** 6):
        run("--simulations", "sims", "--rows-per-network", rows, k=2, m=0)
        digest = R.digest(there, "diagnostics", None, "logprob")
        run("--simulations", "sims", "--rows-per-network", rows, k=0, m=2)
        assert R.digest(there, "diagnostics", None, "logprob") == digest


CHECKS = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_t91")]


def run_checks(checks, clean):
    """The suites' table; 1 when a check failed."""
    rows, bad = [], 0
    t0, only = time.time(), set(sys.argv[1:])
    try:
        for name, fn in checks:
            if only and name not in only:
                continue
            t1 = time.time()
            try:
                fn()
                rows.append((name, "PASS", "", time.time() - t1))
            except unittest.SkipTest as exc:
                rows.append((name, "SKIP", str(exc), time.time() - t1))
            except AssertionError:
                bad += 1
                rows.append((name, "FAIL", traceback.format_exc()[-4000:], time.time() - t1))
            except Exception:
                bad += 1
                rows.append((name, "ERROR", traceback.format_exc()[-4000:], time.time() - t1))
            print("%s %s" % (name, rows[-1][1]), flush=True)
    finally:
        clean()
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
    sys.exit(run_checks(CHECKS, cleanup))
