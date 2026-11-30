#!/usr/bin/env python3
"""Smoke test of block 56: the local runner (specs/SPEC.md block 56, "Test
oracles", checks T56*).

Every check is written from the oracles of the block's entry. The commands
are the ones install() writes, run as the pipeline runs them (subprocesses,
the runner's folder first on PATH), on a temporary spool with a core cap of
2; every record is read back through the pipeline's own parser,
hpc/pipeline/pbs.parse_qstat. Job scripts sleep a fraction of a second.
Times are compared with a slack of 0.05 s where two processes' clocks
meet (the scripts' `date +%s.%N` against each other: one clock, so the slack
only covers the write order of two lines).

Checks
    test_t56a_install          install(): four executable two-line LF ASCII bash files;
                               environment(): PATH first, spool, cap
    test_t56b_cap_order        cap 2, three one-core jobs: never more than two at once,
                               starts in submission order
    test_t56c_over_cap         a 4-core job under a cap of 2 runs alone; its record says so
    test_t56d_dependencies     afterok after a failed job ends unrun (F, Exit_status -1);
                               after a passed one runs; afterany runs after both
    test_t56e_array            -J 0-3: every element with its PBS_ARRAY_INDEX and its own
                               output file; array_state_count; -J 0-3%1 one at a time
    test_t56f_variables        -v variables, PBS_JOBID, PBS_O_WORKDIR, NCPUS reach the script
    test_t56g_walltime         a job past a 1 s walltime finishes with 271
    test_t56h_hold_qdel        -h then qdel ends it unrun; qdel of a running job: 271
    test_t56i_qselect          qselect -N lists the live jobs of a name; -x the finished too
    test_t56j_unknown          qstat of an unknown id: 153, `Unknown Job Id`; pbs.status unknown
    test_t56k_refused          unsupported options refused with exit 2, naming them; nothing recorded
    test_t56l_exec_time        -a: state W until its time, then runs (fake_pbs.py's semantics)
    test_t56m_leftovers        a finished job's leftover processes are killed (fake_pbs.py)
    test_t56o_directives       #PBS lines: a header ncpus=2 under a cap of 2 keeps a one-core
                               job waiting; a header walltime of 1 s kills with 271; the
                               command line's -N, -o, -l select override the header's (its
                               walltime kept); a header -J runs an array; -e the error file;
                               -S /bin/bash and -k eo accepted; `#PBS -m abe` refused (2,
                               naming it); a #PBS line after the first command not read
    test_t56p_qstat_user       qstat -u lists a running and a held job, not a finished one;
                               the two-line header alone when there is none
    test_t56n_end_to_end       the sequencer on the synthetic graph (hpc/pipeline/tests/
                               synthetic_graph.py), the runner first on PATH: test_smoke_pipeline's
                               test_contract run, to its end state (A, B done, C skipped, 2 jobs);
                               then the driver chain (`submit`, test_smoke_block1b's project):
                               PIPELINE DONE, the chain ends (done, exit 0), one job per stage

Run
    PYTHONDONTWRITEBYTECODE=1 python3 sbitool/tests/test_smoke_tool_runner_local.py [check ...]
        About 1 minute; stdlib only (T56n loads hpc/pipeline, stdlib too).
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full
        message of every failure. Exit 1 if any check failed, errored or
        is still TODO. Every job is deleted and every temporary folder
        removed at the end.

Pure ASCII, LF only.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
_PIPE = os.path.join(_REPO, "hpc", "pipeline")
_PIPE_TESTS = os.path.join(_PIPE, "tests")
for _p in (_REPO, _PIPE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from sbitool import runner_local as RL  # noqa: E402
import pbs as PBS  # noqa: E402  (the pipeline's own scheduler adapter)

CAP = 2
_TMP = []
_SPOOLS = []


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


class Runner(object):
    """A fresh spool and the installed commands, driven as subprocesses."""

    def __init__(self, tag, cap=CAP):
        self.root = _tmpdir(tag)
        self.bin = os.path.join(self.root, "bin")
        self.spool = os.path.join(self.root, "spool")
        RL.install(self.bin)
        self.env = dict(os.environ)
        for k in list(self.env):
            if k.startswith("PBS_") or k.startswith("FAKE_PBS_"):
                del self.env[k]
        self.env.update(RL.environment(self.bin, self.spool, cap))
        _SPOOLS.append(self)

    def run(self, *argv, **kw):
        p = subprocess.run(list(argv), cwd=kw.get("cwd", self.root), env=kw.get("env", self.env),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           universal_newlines=True, timeout=60)
        return p.returncode, p.stdout, p.stderr

    def script(self, name, body):
        p = os.path.join(self.root, name)
        with open(p, "w") as fh:
            fh.write("#!/bin/bash\n" + body)
        return p

    def qsub(self, *argv, **kw):
        rc, out, err = self.run("qsub", *argv, **kw)
        assert rc == 0, "qsub %s: rc %d %s" % (" ".join(argv), rc, err)
        return out.strip()

    def status(self, job_id):
        rc, out, err = self.run("qstat", "-x", "-f", job_id)
        assert rc == 0, (job_id, rc, err)
        return PBS.parse_qstat(job_id, out), out

    def wait(self, job_id, timeout=30.0):
        end = time.time() + timeout
        while time.time() < end:
            js, raw = self.status(job_id)
            if js.state == "F":
                return js, raw
            time.sleep(0.1)
        raise AssertionError("%s not finished after %.0f s:\n%s" % (job_id, timeout, raw))

    def wait_state(self, job_id, state, timeout=15.0):
        end = time.time() + timeout
        while time.time() < end:
            js, raw = self.status(job_id)
            if js.state == state:
                return js, raw
            time.sleep(0.05)
        raise AssertionError("%s never in state %s:\n%s" % (job_id, state, raw))

    def counter(self):
        try:
            with open(os.path.join(self.spool, "counter")) as fh:
                return int(fh.read().strip() or 0)
        except OSError:
            return 0

    def delete_all(self):
        rc, out, _ = self.run("qselect")
        ids = out.split()
        if ids:
            self.run("qdel", *ids)


def _cleanup():
    for r in _SPOOLS:
        try:
            r.delete_all()
        except Exception:
            pass
    # the managers exit once their job is finished: wait for them
    end = time.time() + 10
    while time.time() < end and _managers():
        time.sleep(0.2)
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)


def _managers():
    p = subprocess.run(["ps", "-eo", "pid,args"], stdout=subprocess.PIPE,
                       universal_newlines=True)
    return [ln for ln in p.stdout.splitlines()
            if "sbitool.runner_local _run" in ln and any(r.spool in ln for r in _SPOOLS)]


def _times(path):
    """(start, end) a timing job wrote: `S <t>` and `E <t>` lines."""
    s = e = None
    with open(path) as fh:
        for ln in fh:
            if ln.startswith("S "):
                s = float(ln.split()[1])
            elif ln.startswith("E "):
                e = float(ln.split()[1])
    assert s is not None and e is not None, open(path).read()
    return s, e


def _timing_body(sleep):
    return ("echo \"S $(date +%%s.%%N)\"\nsleep %s\necho \"E $(date +%%s.%%N)\"\n" % sleep)


def _max_overlap(intervals):
    """The largest number of intervals open at one instant."""
    ev = sorted([(s, 1) for s, _ in intervals] + [(e, -1) for _, e in intervals],
                key=lambda x: (x[0], x[1]))
    cur = best = 0
    for _, d in ev:
        cur += d
        best = max(best, cur)
    return best


# ------------------------------------------------------------------ checks

def test_t56a_install():
    r = Runner("inst")
    paths = RL.install(os.path.join(r.root, "bin2"))
    assert [os.path.basename(p) for p in paths] == ["qsub", "qstat", "qselect", "qdel"], paths
    for p in paths:
        with open(p, "rb") as fh:
            raw = fh.read()
        assert os.access(p, os.X_OK), p
        assert b"\r" not in raw and all(b < 128 for b in raw), p
        lines = raw.decode("ascii").split("\n")
        assert len(lines) == 3 and lines[2] == "" and lines[0] == "#!/bin/bash", lines
        assert "exec %s -m sbitool.runner_local %s" % (sys.executable, os.path.basename(p)) \
            in lines[1], lines[1]
        assert "PYTHONPATH=%s" % _REPO in lines[1], lines[1]
    env = RL.environment("/x/bin", "/x/spool", 3)
    assert env["PATH"].split(os.pathsep)[0] == "/x/bin", env
    assert env["SBITOOL_LOCAL_SPOOL"] == "/x/spool" and env["SBITOOL_LOCAL_CORES"] == "3", env
    assert RL.environment("/x/bin", "/x/spool")["SBITOOL_LOCAL_CORES"] == str(os.cpu_count())
    for bad in (0, -1, "two"):
        try:
            RL.environment("/x/bin", "/x/spool", bad)
        except ValueError:
            continue
        raise AssertionError("cap %r accepted" % (bad,))
    # the command found on PATH is the runner's
    rc, out, _ = r.run("bash", "-c", "command -v qsub")
    assert out.strip() == os.path.join(r.bin, "qsub"), out


def test_t56b_cap_order():
    r = Runner("cap")
    sc = r.script("t.sh", _timing_body("0.6"))
    ids = [r.qsub("-N", "c%d" % k, "-l", "select=1:ncpus=1:mem=1gb", "-j", "oe",
                  "-o", os.path.join(r.root, "c%d.log" % k), sc) for k in range(3)]
    assert ids == ["1.local", "2.local", "3.local"], ids
    for j in ids:
        js, raw = r.wait(j)
        assert js.exit_status == 0 and js.walltime_s is not None, raw
        assert js.exec_host and js.output_path == os.path.join(r.root, "c%s.log"
                                                                % (int(j[0]) - 1)), raw
    iv = [_times(os.path.join(r.root, "c%d.log" % k)) for k in range(3)]
    assert _max_overlap(iv) == 2, ("never more than two, and two did run together", iv)
    starts = [s for s, _ in iv]
    assert starts[0] <= starts[1] + 0.05 and starts[1] <= starts[2] + 0.05, starts
    assert starts[2] >= min(iv[0][1], iv[1][1]) - 0.05, ("the third waits for a core", iv)


def test_t56c_over_cap():
    r = Runner("over")
    a = r.qsub("-N", "a", "-l", "select=1:ncpus=1", "-j", "oe", "-o",
               os.path.join(r.root, "a.log"), r.script("a.sh", _timing_body("0.8")))
    b = r.qsub("-N", "b", "-l", "select=1:ncpus=4:mem=2gb", "-j", "oe", "-o",
               os.path.join(r.root, "b.log"), r.script("b.sh", _timing_body("0.4")))
    c = r.qsub("-N", "c", "-l", "select=1:ncpus=1", "-j", "oe", "-o",
               os.path.join(r.root, "c.log"), r.script("c.sh", _timing_body("0.4")))
    jb, raw = r.wait(b)
    for j in (a, c):
        r.wait(j)
    assert jb.exit_status == 0, raw
    assert "more than the local cap of 2" in raw and "exec_host = " in raw, raw
    assert re.search(r"exec_host = \S+/0\*4", raw), raw
    ia, ib, ic = (_times(os.path.join(r.root, n + ".log")) for n in "abc")
    for other in (ia, ic):
        assert other[1] <= ib[0] + 0.05 or other[0] >= ib[1] - 0.05, \
            ("the 4-core job ran beside another", ia, ib, ic)


def test_t56d_dependencies():
    r = Runner("dep")
    fail = r.qsub("-N", "fail", "-j", "oe", r.script("f.sh", "sleep 0.2\nexit 3\n"))
    ok = r.qsub("-N", "ok", "-j", "oe", r.script("o.sh", "sleep 0.2\nexit 0\n"))
    mark = r.script("m.sh", "touch \"$MARK\"\n")
    deps = {}
    for kind, dep, tag in (("afterok", fail, "ok_after_fail"), ("afterok", ok, "ok_after_ok"),
                           ("afterany", fail, "any_after_fail"),
                           ("afterany", ok, "any_after_ok")):
        deps[tag] = r.qsub("-N", tag, "-W", "depend=%s:%s" % (kind, dep), "-j", "oe",
                           "-v", "MARK=%s" % os.path.join(r.root, tag + ".done"), mark)
    js, raw = r.status(deps["ok_after_fail"])
    assert js.state in ("Q", "F"), raw          # waiting for its dependency (or ended)
    jf, _ = r.wait(fail)
    assert jf.exit_status == 3
    js, raw = r.wait(deps["ok_after_fail"])
    assert js.exit_status == -1 and "dependency" in raw and js.exec_host is None, raw
    assert not os.path.exists(os.path.join(r.root, "ok_after_fail.done")), "it ran"
    for tag in ("ok_after_ok", "any_after_fail", "any_after_ok"):
        js, raw = r.wait(deps[tag])
        assert js.exit_status == 0, (tag, raw)
        assert os.path.exists(os.path.join(r.root, tag + ".done")), tag
    # several ids, and an array dependency is ordering only (D-006)
    arr = r.qsub("-N", "arr", "-J", "0-1", "-j", "oe", r.script("x.sh", "exit 1\n"))
    after = r.qsub("-N", "after_arr", "-W", "depend=afterok:%s:%s" % (ok, arr), "-j", "oe",
                   "-v", "MARK=%s" % os.path.join(r.root, "after_arr.done"), mark)
    js, raw = r.wait(after)
    ja, rawa = r.wait(arr)
    assert ja.exit_status == 1, rawa
    assert js.exit_status == 0 and os.path.exists(os.path.join(r.root, "after_arr.done")), raw


def test_t56e_array():
    r = Runner("arr")
    sc = r.script("e.sh", "echo \"IDX $PBS_ARRAY_INDEX ID $PBS_JOBID\"\n" + _timing_body("0.3"))
    a = r.qsub("-N", "arr", "-l", "select=1:ncpus=1,walltime=00:01:00", "-J", "0-3", "-j", "oe",
               "-o", os.path.join(r.root, "out_^array_index^.log"), sc)
    assert a == "1[].local", a
    seen = set()
    end = time.time() + 20
    while time.time() < end:
        js, raw = r.status(a)
        assert "array_state_count = " in raw, raw
        assert set(js.array_counts) >= {"Queued", "Running", "Finished"}, js.array_counts
        assert js.array_counts["Running"] <= CAP, raw
        seen.add(js.state)
        if js.state == "F":
            break
        time.sleep(0.05)
    assert js.state == "F" and js.exit_status == 0, raw
    assert js.array_counts["Finished"] == 4 and js.array_counts["Queued"] == 0, raw
    assert "B" in seen, ("state B while elements ran", seen)
    iv = []
    for k in range(4):
        p = os.path.join(r.root, "out_%d.log" % k)
        with open(p) as fh:
            first = fh.readline().split()
        assert first == ["IDX", str(k), "ID", "1[%d].local" % k], first
        iv.append(_times(p))
    assert _max_overlap(iv) <= CAP, iv
    je, rawe = r.status("1[2].local")
    assert je.state == "X" and je.exit_status == 0, rawe
    # %1: one element at a time
    b = r.qsub("-N", "lim", "-J", "0-2%1", "-j", "oe",
               "-o", os.path.join(r.root, "lim_^array_index^.log"),
               r.script("l.sh", _timing_body("0.3")))
    r.wait(b)
    iv = [_times(os.path.join(r.root, "lim_%d.log" % k)) for k in range(3)]
    assert _max_overlap(iv) == 1, iv
    # PBS Pro refuses a one-element array
    rc, _, err = r.run("qsub", "-J", "0-0", sc)
    assert rc == 1 and "Invalid Job Array Range" in err, (rc, err)


def test_t56f_variables():
    r = Runner("vars")
    sub = os.path.join(r.root, "sub")
    os.makedirs(sub)
    sc = r.script("v.sh", "echo \"A=$A B=$B C=$C ID=$PBS_JOBID WD=$PBS_O_WORKDIR "
                          "N=$NCPUS PWD=$(pwd) ARGS=$*\"\n")
    env = dict(r.env, C="from_env")
    j = r.qsub("-N", "vars", "-l", "select=1:ncpus=2:mem=1gb", "-j", "oe",
               "-o", "v.log", "-v", "A=1,B=two,C", sc, "--", "x", "y", cwd=sub, env=env)
    js, raw = r.wait(j)
    with open(os.path.join(sub, "v.log")) as fh:
        line = fh.read().strip()
    assert line == ("A=1 B=two C=from_env ID=%s WD=%s N=2 PWD=%s ARGS=x y" % (j, sub, sub)), line
    assert js.output_path == os.path.join(sub, "v.log"), raw
    assert re.search(r"Variable_List = .*A=1", raw.replace("\n\t", "")), raw
    # the script is the one submitted (PBS Pro copies it): a change after qsub changes nothing
    blk = r.qsub("-N", "blk", r.script("blk.sh", "sleep 0.5\n"))
    sc2 = r.script("v2.sh", "echo ORIGINAL\n")
    dep = r.qsub("-W", "depend=afterany:" + blk, "-j", "oe", "-o", os.path.join(r.root, "v2.log"),
                 sc2)
    with open(sc2, "a") as fh:
        fh.write("echo CHANGED\n")
    r.wait(dep)
    with open(os.path.join(r.root, "v2.log")) as fh:
        assert fh.read() == "ORIGINAL\n"


def test_t56g_walltime():
    r = Runner("wall")
    t0 = time.time()
    j = r.qsub("-N", "wt", "-l", "walltime=00:00:01", "-j", "oe",
               "-o", os.path.join(r.root, "w.log"), r.script("w.sh", "sleep 20\n"))
    js, raw = r.wait(j, timeout=15)
    assert js.exit_status == 271, raw
    assert time.time() - t0 < 1 + 2.0 + 3.0, "killed late: SIGTERM at 1 s, SIGKILL after 2 s"
    assert "walltime" in raw, raw


def test_t56h_hold_qdel():
    r = Runner("hold")
    j = r.qsub("-h", "-N", "held", "-j", "oe", "-v", "MARK=%s" % os.path.join(r.root, "h.done"),
               r.script("h.sh", "touch \"$MARK\"\n"))
    time.sleep(0.5)
    js, raw = r.status(j)
    assert js.state == "H", raw
    rc, _, err = r.run("qdel", j)
    assert rc == 0, err
    js, raw = r.status(j)
    assert js.state == "F" and js.exit_status is None and "Job deleted by user" in raw, raw
    time.sleep(0.5)
    assert not os.path.exists(os.path.join(r.root, "h.done"))
    # a running job: killed, 271
    k = r.qsub("-N", "run", "-j", "oe", r.script("r.sh", "sleep 20\n"))
    r.wait_state(k, "R")
    t0 = time.time()
    rc, _, err = r.run("qdel", k)
    js, raw = r.wait(k, timeout=10)
    assert rc == 0 and js.exit_status == 271 and time.time() - t0 < 5, raw
    # a finished job: nothing (exit 0, fake_pbs.py); an unknown one: 153
    assert r.run("qdel", k)[0] == 0
    rc, _, err = r.run("qdel", "77.local")
    assert rc == 153 and "Unknown Job Id 77.local" in err, err


def test_t56i_qselect():
    r = Runner("qsel")
    sc = r.script("s.sh", "sleep 0.3\n")
    a = r.qsub("-N", "nameA", "-h", sc)
    b = r.qsub("-N", "nameB", sc)
    c = r.qsub("-N", "nameA", sc)
    rc, out, _ = r.run("qselect", "-u", os.environ.get("USER") or __import__("getpass").getuser(),
                       "-N", "nameA")
    assert rc == 0 and out.split() == [a, c], out
    r.wait(c)
    r.wait(b)
    assert r.run("qselect", "-N", "nameA")[1].split() == [a]
    assert r.run("qselect", "-N", "nameA", "-s", "HQRSTUW")[1].split() == [a]
    assert r.run("qselect", "-N", "nameA", "-s", "Q")[1].split() == []
    assert r.run("qselect", "-N", "nameA", "-x")[1].split() == [a, c]
    assert r.run("qselect", "-N", "nameA", "-u", "nobody_else")[1].split() == []
    # pbs.select through the runner
    old = os.environ.copy()
    try:
        os.environ.update(r.env)
        assert PBS.select("nameA") == [a]
    finally:
        os.environ.clear()
        os.environ.update(old)
    r.run("qdel", a)


def test_t56j_unknown():
    r = Runner("unk")
    rc, out, err = r.run("qstat", "-x", "-f", "123.local")
    assert rc == 153 and "qstat: Unknown Job Id 123.local" in err, (rc, out, err)
    old = os.environ.copy()
    try:
        os.environ.update(r.env)
        js = PBS.status("123.local", retries=1, retry_wait_s=0)
    finally:
        os.environ.clear()
        os.environ.update(old)
    assert js.state == "unknown" and js.finished, js


def test_t56k_refused():
    r = Runner("ref")
    sc = r.script("x.sh", "exit 0\n")
    for argv, word in ((["qsub", "-Z", sc], "-Z"),
                       (["qsub", "-l", "place=scatter", sc], "place=scatter"),
                       (["qsub", "-l", "select=2:ncpus=1", sc], "select=2:ncpus=1"),
                       (["qsub", "-l", "select=1:ncpus=1:host=x", sc], "host=x"),
                       (["qsub", "-W", "group_list=g", sc], "group_list=g"),
                       (["qsub", "-W", "depend=afternotok:1.local", sc], "afternotok"),
                       (["qsub", "-j", "eo", sc], "-j eo"),
                       (["qsub", "-V", sc], "-V"),
                       (["qstat", "-B"], "-B"),
                       (["qstat", "-u", "me", "-f", "1.local"], "-u"),
                       (["qselect", "-q", "cpu"], "-q"),
                       (["qdel", "-W", "force", "1.local"], "-W")):
        rc, out, err = r.run(*argv)
        assert rc == 2 and word in err, (argv, rc, err)
    assert r.counter() == 0, "a refused qsub recorded a job"


def test_t56l_exec_time():
    r = Runner("atime")
    when = time.time() + 2.5
    stamp = time.strftime("%Y%m%d%H%M", time.localtime(when)) + \
        ".%02d" % time.localtime(when).tm_sec
    t_at = time.mktime(time.strptime(stamp.split(".")[0], "%Y%m%d%H%M")) + int(stamp[-2:])
    j = r.qsub("-N", "later", "-a", stamp, "-j", "oe", "-o", os.path.join(r.root, "a.log"),
               r.script("a.sh", _timing_body("0.1")))
    js, raw = r.wait_state(j, "W", timeout=5)
    js, raw = r.wait(j, timeout=15)
    assert js.exit_status == 0, raw
    s, _ = _times(os.path.join(r.root, "a.log"))
    assert s >= t_at - 0.05, (s, t_at)
    rc, _, err = r.run("qsub", "-a", "notatime", r.script("b.sh", "exit 0\n"))
    assert rc == 1 and "-a" in err, err


def test_t56m_leftovers():
    r = Runner("left")
    pidf = os.path.join(r.root, "child.pid")
    j = r.qsub("-N", "left", "-j", "oe",
               r.script("l.sh", "sleep 30 &\necho $! > %s\nsleep 0.2\nexit 0\n" % pidf))
    js, raw = r.wait(j)
    assert js.exit_status == 0, raw
    with open(pidf) as fh:
        pid = int(fh.read().strip())
    try:
        os.kill(pid, 0)
        alive = True
    except OSError:
        alive = False
    assert not alive, "the job's leftover sleep %d survived its end" % pid


def test_t56o_directives():
    r = Runner("dir")
    # the cap counts the header's cores: a 2-core header job keeps a 1-core job waiting
    big = r.script("big.sh", "#PBS -l select=1:ncpus=2:mem=1gb\n#PBS -j oe\n"
                             "#PBS -o %s\n\n" % os.path.join(r.root, "big.log")
                   + _timing_body("0.6"))
    a = r.qsub(big)
    b = r.qsub("-j", "oe", "-o", os.path.join(r.root, "one.log"),
               r.script("one.sh", _timing_body("0.2")))
    ja, raw = r.wait(a)
    r.wait(b)
    assert re.search(r"exec_host = \S+/0\*2", raw) and ja.exit_status == 0, raw
    assert ja.output_path == os.path.join(r.root, "big.log"), raw
    ia, ib = _times(os.path.join(r.root, "big.log")), _times(os.path.join(r.root, "one.log"))
    assert ib[0] >= ia[1] - 0.05, ("the one-core job ran beside the 2-core header job", ia, ib)
    # a header walltime of 1 s kills with 271
    w = r.qsub(r.script("w.sh", "#!/bin/bash\n#PBS -l walltime=00:00:01\nsleep 20\n"))
    js, raw = r.wait(w, timeout=15)
    assert js.exit_status == 271, raw
    # the command line's -N, -o and -l select override the header's; its walltime stays
    hdr = r.script("h.sh", "#PBS -N hdrname\n#PBS -o %s\n#PBS -l select=1:ncpus=2\n"
                           "#PBS -l walltime=00:00:01\n#PBS -j oe\nsleep 20\n"
                   % os.path.join(r.root, "hdr.log"))
    c = r.qsub("-N", "cliname", "-o", os.path.join(r.root, "cli.log"),
               "-l", "select=1:ncpus=1", hdr)
    js, raw = r.wait(c, timeout=15)
    assert "Job_Name = cliname" in raw and js.output_path == os.path.join(r.root, "cli.log"), raw
    assert re.search(r"exec_host = \S+/0\*1", raw), raw
    assert js.exit_status == 271, ("the header's walltime is kept", raw)
    assert os.path.isfile(os.path.join(r.root, "cli.log"))
    assert not os.path.exists(os.path.join(r.root, "hdr.log"))
    assert r.run("qselect", "-N", "cliname", "-x")[1].split() == [c]
    # a header -J runs as an array; -e gives the error file; -S /bin/bash and -k eo accepted
    arr = r.script("arr.sh", "#!/bin/bash\n# a comment\n\n#PBS -J 0-2\n#PBS -S /bin/bash\n"
                             "#PBS -k eo\n#PBS -o %s\n#PBS -e %s\n"
                             "echo out $PBS_ARRAY_INDEX\necho err $PBS_ARRAY_INDEX >&2\n"
                   % (os.path.join(r.root, "ao_^array_index^.log"),
                      os.path.join(r.root, "ae_^array_index^.log")))
    j = r.qsub(arr)
    assert j.endswith("[].local"), j
    js, raw = r.wait(j)
    assert js.exit_status == 0 and js.array_counts.get("Finished") == 3, raw
    assert "Keep_Files = eo" in raw, raw
    for k in range(3):
        with open(os.path.join(r.root, "ao_%d.log" % k)) as fh:
            assert fh.read() == "out %d\n" % k
        with open(os.path.join(r.root, "ae_%d.log" % k)) as fh:
            assert fh.read() == "err %d\n" % k
    # refused directives, named; nothing recorded
    n0 = r.counter()
    for body, word in (("#PBS -m abe\n", "-m"), ("#PBS -S /bin/sh\n", "-S /bin/sh"),
                       ("#PBS -l place=scatter\n", "place=scatter")):
        rc, _, err = r.run("qsub", r.script("bad.sh", "#!/bin/bash\n" + body + "exit 0\n"))
        assert rc == 2 and word in err, (body, rc, err)
    assert r.counter() == n0
    # a #PBS line after the first command is not read
    late = r.qsub(r.script("late.sh", "#!/bin/bash\necho hi\n#PBS -m abe\n#PBS -N late\n"))
    js, raw = r.wait(late)
    assert js.exit_status == 0 and "Job_Name = late.sh\n" in raw, raw


def test_t56p_qstat_user():
    import getpass
    r = Runner("qsu")
    me = getpass.getuser()
    rc, out, err = r.run("qstat", "-u", me)
    lines = out.splitlines()
    assert rc == 0 and len(lines) == 2 and lines[0].startswith("Job id"), (rc, out, err)
    assert set(lines[1].replace(" ", "")) == {"-"}, lines
    done = r.qsub("-N", "done", r.script("d.sh", "exit 0\n"))
    r.wait(done)
    run = r.qsub("-N", "running", "-q", "cpu", r.script("r.sh", "sleep 20\n"))
    held = r.qsub("-h", "-N", "held", "-q", "cpu", r.script("h.sh", "exit 0\n"))
    r.wait_state(run, "R")
    rc, out, err = r.run("qstat", "-u", me)
    rows = [ln.split() for ln in out.splitlines()[2:]]
    assert rc == 0, err
    got = sorted((x[0], x[1], x[-2]) for x in rows)
    assert got == sorted([(run, "running", "R"), (held, "held", "H")]), out
    assert r.run("qstat", "-u", "nobody_else")[1].count("\n") == 2
    r.run("qdel", run, held)


def test_t56n_end_to_end():
    if not os.path.isfile(os.path.join(_PIPE_TESTS, "synthetic_graph.py")):
        raise unittest.SkipTest("hpc/pipeline/tests/synthetic_graph.py not found")
    if _PIPE_TESTS not in sys.path:
        sys.path.insert(0, _PIPE_TESTS)
    import test_smoke_pipeline as TSP     # its configuration helper only
    from state import State
    r = Runner("e2e")
    path, cfg = TSP._synthetic_config(r.root)
    env = dict(r.env)
    env["PYTHONPATH"] = _PIPE_TESTS + (os.pathsep + env["PYTHONPATH"]
                                       if env.get("PYTHONPATH") else "")
    rc, out, err = r.run("bash", "-c", "command -v qsub qstat qselect qdel", env=env)
    assert out.split() == [os.path.join(r.bin, c) for c in RL.COMMANDS], out
    cmd = [sys.executable, os.path.join(_PIPE_TESTS, "synthetic_graph.py"), "--config", path,
           "--poll-seconds", "0.2", "--pre-make", "C"]
    p = subprocess.run(cmd, cwd=r.root, env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True, timeout=120)
    assert p.returncode == 0, p.stdout
    st = State.load(cfg["paths"]["work_root"])
    assert st.statuses() == {"A": "done", "B": "done", "C": "skipped"}, st.statuses()
    assert r.counter() == 2, "A and B submit one job each"
    assert "PIPELINE DONE" in p.stdout, p.stdout
    # the jobs ran under this runner: their records, read by the pipeline's parser
    for j in ("1.local", "2.local"):
        js, raw = r.status(j)
        assert js.state == "F" and js.exit_status == 0, raw
    # a re-run after completion: nothing submitted, exit 0
    p = subprocess.run(cmd[:-2], cwd=r.root, env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True, timeout=60)
    assert p.returncode == 0 and r.counter() == 2, p.stdout
    # the driver chain (block 1 amended 2026-10-18): `submit`, the sequencer itself a job
    # of this runner, its successor afterany, its stage jobs through run_argv.pbs's
    # qselect -s; test_smoke_block1b's project, to the end state its test expects
    import test_smoke_block1b as TB       # its project helper only
    r2 = Runner("chain")
    path2, cfg2 = TB._project(r2.root, walltime="00:01:00", poll=1)
    env2 = dict(r2.env, PIPELINE_SKIP_CONDA="1", PIPELINE_PYTHON=sys.executable,
                SYNTH_JOB_SLEEP="0.3")
    env2["PYTHONPATH"] = _PIPE_TESTS + (os.pathsep + env2["PYTHONPATH"]
                                        if env2.get("PYTHONPATH") else "")
    p = subprocess.run([sys.executable, os.path.join(_PIPE_TESTS, "synthetic_graph.py"), "submit",
                        "--config", path2], cwd=r2.root, env=env2, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True, timeout=60)
    assert p.returncode == 0 and "SUBMITTED the sequencer: job 1.local (pl_synth)" in p.stdout, \
        p.stdout
    log_path = os.path.join(cfg2["paths"]["work_root"], "pipeline.log")
    end, log = time.time() + 90, ""
    while time.time() < end and "the chain ends" not in log:
        time.sleep(0.5)
        if os.path.isfile(log_path):
            with open(log_path) as fh:
                log = fh.read()
    assert "PIPELINE DONE: every stage done or skipped" in log, log
    assert "the chain ends (done, exit 0)" in log, log
    end = time.time() + 20
    while time.time() < end and r2.run("qselect")[1].split():
        time.sleep(0.2)
    assert not r2.run("qselect")[1].split(), "jobs still live"
    names = {}
    for line in r2.run("qselect", "-x")[1].split():
        js, raw = r2.status(line)
        name = re.search(r"Job_Name = (\S+)", raw).group(1)
        names.setdefault(name, []).append((js.state, js.exit_status))
    for name in ("synth_A", "synth_B", "synth_C"):
        assert names.get(name) == [("F", 0)], (name, names)
    assert names["pl_synth"][0] == ("F", 0), names


CHECKS = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_t56")]


def main():
    rows, bad = [], 0
    t0 = time.time()
    only = set(sys.argv[1:])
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
    left = _managers()
    if left:
        print("WARNING: %d manager process(es) still running" % len(left))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
