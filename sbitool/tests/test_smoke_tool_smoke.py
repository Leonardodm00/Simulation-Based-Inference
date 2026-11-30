#!/usr/bin/env python3
"""Smoke test of block 57: `python3 -m sbitool smoke`, the one command for
the smoke suites (specs/SPEC.md block 57, "Test oracles", checks T57*).

Every check is written from the oracle of the same name in specs/SPEC.md. A
check that cannot run here is not deleted: it raises
unittest.SkipTest("<reason>"), so the summary shows why. The fake suites
live in a temporary folder laid out as a repository (sbitool/tests/,
hpc/), written and removed by this file; none of the repository's own
suites is started (T57d only lists them). No comparison has a tolerance
except the wall-clock bounds of the timeout, justified where they stand.

Checks
    test_t57a_suites      the set of a fake repository: groups, order, its own suite left out
    test_t57b_run_suite   the four fake suites: result, counts, skip reason, tail, env and folder
    test_t57c_main        main: the table's rows, exit statuses, --list, unknown suites refused
    test_t57d_repo        this repository's default set: every test_smoke_tool_*.py but this one

Run
    PYTHONDONTWRITEBYTECODE=1 python3 sbitool/tests/test_smoke_tool_smoke.py [check ...]
        (about 5 s: two fake suites are killed after a 1 s timeout)
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full
        message of every failure. Exit 1 if any check failed, errored or
        is still TODO.

Pure ASCII, LF only.
"""

import contextlib
import io
import os
import shutil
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


from sbitool import smoke as SM  # noqa: E402


# ------------------------------------------------------------ the fake repository
# Each fake suite prints its table in the package's format (see
# test_smoke_tool_schema.py main): "| check | result | seconds |", rows, then
# "\n== <check>: <result>\n<message>" per message, then "N of M checks pass".

_PRELUDE = '''import os, sys, time
def table(rows, msgs):
    print("| check | result | seconds |")
    print("|---|---|---|")
    for name, res in rows:
        print("| %s | %s | 0.0 |" % (name, res))
    for name, res, msg in msgs:
        print("\\n== %s: %s\\n%s" % (name, res, msg))
    print("\\n%d of %d checks pass in 0 s" % (sum(1 for r in rows if r[1] == "PASS"), len(rows)))
'''

FAKE = {
    # all pass; records its environment and working folder for T57b
    "test_smoke_tool_aaa_pass": _PRELUDE + '''
rec = os.environ.get("T57_RECORD")
if rec:
    with open(rec, "w") as f:
        f.write("%s\\n%s\\n%s\\n" % (os.environ.get("PYTHONDONTWRITEBYTECODE"),
                                  os.environ.get("T57_EXTRA"), os.getcwd()))
table([("test_a1", "PASS"), ("test_a2", "PASS"), ("test_a3", "PASS")], [])
sys.exit(0)
''',
    # one check fails; 30 lines of noise, then 9 lines of table: the tail (last 20 lines)
    # starts at "noise line 19"
    "test_smoke_tool_bbb_fail": _PRELUDE + '''
for k in range(30):
    print("noise line %d" % k)
table([("test_b1", "PASS"), ("test_b2", "FAIL")], [("test_b2", "FAIL", "b2 went wrong")])
sys.exit(1)
''',
    # sleeps past a 1 s timeout
    "test_smoke_tool_ccc_sleep": _PRELUDE + '''
print("ccc started", flush=True)
time.sleep(60)
table([("test_c1", "PASS")], [])
''',
    # a SKIP with a two-line reason, another without one; exits 0
    "test_smoke_tool_ddd_skip": _PRELUDE + '''
table([("test_d1", "PASS"), ("test_d2", "SKIP"), ("test_d3", "SKIP")],
      [("test_d2", "SKIP", "torch is not installed\\nsecond line of the reason")])
sys.exit(0)
''',
    # block 57's own suite, in the fake repository: never listed, never run
    "test_smoke_tool_smoke": '''import os
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "SELF_RAN"), "w").close()
''',
}
FAKE_HPC = {
    "hpc/smoke_test_zeta.py": "print('no table here')\n",
    "hpc/sub/test_smoke_alpha.py": "print('no table here')\n",
    "hpc/sub/deeper/smoke_test_beta.py": "print('no table here')\n",
    "hpc/not_a_smoke.py": "raise SystemExit(5)\n",
    "hpc/smoke_witness.py": "raise SystemExit(5)\n",      # neither pattern
    "sbitool/tests/test_smoke_other.py": "raise SystemExit(5)\n",  # not test_smoke_tool_*
    "sbitool/tests/test_smoke_tool_notes.txt": "not python\n",
}
PACKAGE_NAMES = ["test_smoke_tool_aaa_pass", "test_smoke_tool_bbb_fail",
                 "test_smoke_tool_ccc_sleep", "test_smoke_tool_ddd_skip"]
PIPELINE_NAMES = ["smoke_test_beta", "smoke_test_zeta", "test_smoke_alpha"]

_FAKE_ROOT = []


def _fake_repo():
    if _FAKE_ROOT:
        return _FAKE_ROOT[0]
    root = _tmpdir("t57")
    tests = os.path.join(root, "sbitool", "tests")
    os.makedirs(tests)
    for name, src in FAKE.items():
        with open(os.path.join(tests, name + ".py"), "w") as f:
            f.write(src)
    for rel, src in FAKE_HPC.items():
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(src)
    _FAKE_ROOT.append(root)
    return root


@contextlib.contextmanager
def _rooted(root):
    """smoke's default root pointed at the fake repository (run and main
    have no root argument)."""
    saved = SM._default_root
    SM._default_root = lambda: root
    try:
        yield
    finally:
        SM._default_root = saved


def _main(argv):
    o, e = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
        code = SM.main(argv)
    return code, o.getvalue(), e.getvalue()


def _rows(text, ncol):
    """The data rows of the first |-table of `text` with `ncol` columns."""
    out = []
    for line in text.splitlines():
        if line.startswith("|") and not line.startswith("|---"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == ncol:
                out.append(cells)
    return out[1:]   # the header row dropped


def _assert_self_not_run(root):
    assert not os.path.exists(os.path.join(root, "sbitool", "tests", "SELF_RAN")), \
        "the suite of block 57 was run"


# ------------------------------------------------------------ checks

def test_t57a_suites():
    """The set: package suites only by default, pipeline ones opt-in; sorted by group then
    name; block 57's own suite never listed (specs/SPEC.md block 57)."""
    root = _fake_repo()
    got = SM.suites(root=root)
    assert [s["name"] for s in got] == PACKAGE_NAMES, got
    for s in got:
        assert set(s) == {"name", "path", "group"}, s
        assert s["group"] == "package"
        assert s["path"] == os.path.join(root, "sbitool", "tests", s["name"] + ".py"), s
    got = SM.suites(with_pipeline=True, root=root)
    assert [(s["group"], s["name"]) for s in got] == \
        [("package", n) for n in PACKAGE_NAMES] + [("pipeline", n) for n in PIPELINE_NAMES], got
    paths = {s["name"]: s["path"] for s in got}
    assert paths["smoke_test_beta"] == os.path.join(root, "hpc", "sub", "deeper",
                                                    "smoke_test_beta.py")
    assert "test_smoke_tool_smoke" not in paths
    _assert_self_not_run(root)
    print("[T57a] 4 package suites, 3 pipeline suites (nested folders), sorted; own suite, "
          "other patterns and non-.py files left out")


def test_t57b_run_suite():
    """run_suite on the four fake suites: result, counts, skip reasons, tail, environment,
    working folder (specs/SPEC.md block 57)."""
    root = _fake_repo()
    by = {s["name"]: s for s in SM.suites(root=root)}
    rec = os.path.join(_tmpdir("t57rec"), "record.txt")
    saved = os.environ.pop("PYTHONDONTWRITEBYTECODE", None)
    try:   # the variable is set by run_suite, not inherited
        r = SM.run_suite(by["test_smoke_tool_aaa_pass"], timeout_s=60.0,
                         env={"T57_RECORD": rec, "T57_EXTRA": "on-top"})
    finally:
        if saved is not None:
            os.environ["PYTHONDONTWRITEBYTECODE"] = saved
    assert set(r) == {"name", "group", "result", "passed", "total", "skipped", "seconds",
                      "tail"}, r
    assert (r["name"], r["group"], r["result"]) == ("test_smoke_tool_aaa_pass", "package",
                                                    "PASS"), r
    assert (r["passed"], r["total"], r["skipped"], r["tail"]) == (3, 3, [], ""), r
    assert r["seconds"] >= 0.0
    with open(rec) as f:
        assert f.read().splitlines() == ["1", "on-top", os.path.realpath(root)]

    r = SM.run_suite(by["test_smoke_tool_bbb_fail"], timeout_s=60.0)
    assert (r["result"], r["passed"], r["total"], r["skipped"]) == ("FAIL", 1, 2, []), r
    tail = r["tail"].splitlines()
    assert len(tail) == 20, tail
    assert tail[0] == "noise line 19" and tail[-1] == "1 of 2 checks pass in 0 s", tail
    assert "b2 went wrong" in tail

    # timeout 1 s; the suite would sleep 60 s. Bound 20 s: the start of a Python process
    # on a loaded 2-core machine, far below the 60 s the suite would take if not killed.
    t0 = time.monotonic()
    r = SM.run_suite(by["test_smoke_tool_ccc_sleep"], timeout_s=1.0)
    wall = time.monotonic() - t0
    assert r["result"] == "TIMEOUT", r
    assert 1.0 <= r["seconds"] < 20.0 and wall < 20.0, (r["seconds"], wall)
    assert (r["passed"], r["total"], r["skipped"]) == (None, None, []), r
    assert "ccc started" in r["tail"], r

    r = SM.run_suite(by["test_smoke_tool_ddd_skip"], timeout_s=60.0)
    assert (r["result"], r["passed"], r["total"], r["tail"]) == ("PASS", 1, 3, ""), r
    assert r["skipped"] == [("test_d2", "torch is not installed\nsecond line of the reason"),
                            ("test_d3", "")], r["skipped"]
    print("[T57b] PASS 3/3; FAIL 1/2 with a 20-line tail; TIMEOUT at 1 s (%.1f s) with its "
          "partial output; PASS 1/3 with two skips, reasons read; env and folder as specified"
          % wall)


def test_t57c_main():
    """main on the fake repository: the table's rows, exit statuses, --list, an unknown suite
    refused naming the known ones (specs/SPEC.md block 57)."""
    root = _fake_repo()
    with _rooted(root):
        code, out, err = _main(["--timeout", "1"])
        assert code == 1, (code, out, err)
        rows = _rows(out, 6)
        assert [r[:5] for r in rows] == [
            ["test_smoke_tool_aaa_pass", "package", "PASS", "3/3", "0"],
            ["test_smoke_tool_bbb_fail", "package", "FAIL", "1/2", "0"],
            ["test_smoke_tool_ccc_sleep", "package", "TIMEOUT", "-", "-"],
            ["test_smoke_tool_ddd_skip", "package", "PASS", "1/3", "2"]], rows
        for r in rows:
            float(r[5])
        assert "== test_smoke_tool_bbb_fail: FAIL" in out and "noise line 29" in out, out
        assert "== test_smoke_tool_ccc_sleep: TIMEOUT" in out and "ccc started" in out, out
        assert "test_smoke_tool_ddd_skip / test_d2: torch is not installed" in out, out
        assert "test_smoke_tool_ddd_skip / test_d3: (no reason printed)" in out, out
        assert "== test_smoke_tool_aaa_pass" not in out and "noise line 9\n" not in out, out
        assert "2 of 4 suites pass" in out, out

        # only passing suites (one with skips): exit 0
        code, out, err = _main(["test_smoke_tool_ddd_skip", "test_smoke_tool_aaa_pass"])
        assert code == 0, (code, out, err)
        assert [r[0] for r in _rows(out, 6)] == ["test_smoke_tool_aaa_pass",
                                                 "test_smoke_tool_ddd_skip"] \
            or [r[0] for r in _rows(out, 6)] == ["test_smoke_tool_ddd_skip",
                                                 "test_smoke_tool_aaa_pass"], out
        code, out, err = _main(["test_smoke_tool_bbb_fail"])
        assert code == 1, (code, out, err)

        # --list: nothing run
        code, out, err = _main(["--list"])
        assert code == 0, (code, err)
        assert [r[0] for r in _rows(out, 3)] == PACKAGE_NAMES, out
        code, out, err = _main(["--list", "--with-pipeline"])
        assert code == 0 and [r[0] for r in _rows(out, 3)] == PACKAGE_NAMES + PIPELINE_NAMES, out

        # unknown suite: SmokeError naming the known ones; main exits 3
        try:
            SM.run(names=["no_such_suite"], out=io.StringIO())
            raise AssertionError("an unknown suite was accepted")
        except SM.SmokeError as exc:
            msg = str(exc)
        assert "no_such_suite" in msg and all(n in msg for n in PACKAGE_NAMES), msg
        code, out, err = _main(["no_such_suite"])
        assert code == 3 and all(n in err for n in PACKAGE_NAMES), (code, err)
        code, out, err = _main(["smoke_test_zeta"])          # pipeline suite without the flag
        assert code == 3, (code, err)
        code, out, err = _main(["test_smoke_tool_smoke"])    # its own suite: unknown
        assert code == 3, (code, err)

        # arguments: exit 2
        for argv in (["--timeout", "x"], ["--timeout", "0"], ["--timeout", "-3"],
                     ["--timeout", "nan"], ["--no-such-flag"]):
            code, out, err = _main(argv)
            assert code == 2, (argv, code, err)
    _assert_self_not_run(root)
    print("[T57c] table rows exact; exit 1 / 0 / 1; --list (with and without pipeline); "
          "unknown, pipeline-without-flag and own suite refused with 3; 5 bad arguments 2")


def test_t57d_repo():
    """This repository's default set: every sbitool/tests/test_smoke_tool_*.py but this one;
    listed, never run (specs/SPEC.md block 57)."""
    expect = sorted(f[:-3] for f in os.listdir(_HERE)
                    if f.startswith("test_smoke_tool_") and f.endswith(".py")
                    and f != "test_smoke_tool_smoke.py")
    got = SM.suites()
    assert [s["name"] for s in got] == expect, ([s["name"] for s in got], expect)
    assert all(s["group"] == "package" and os.path.dirname(s["path"]) == _HERE for s in got)
    allp = SM.suites(with_pipeline=True)
    assert "test_smoke_tool_smoke" not in {s["name"] for s in allp}
    assert [s for s in allp if s["group"] == "package"] == got
    pipe = [s for s in allp if s["group"] == "pipeline"]
    for s in pipe:
        rel = os.path.relpath(s["path"], os.path.join(_REPO, "hpc"))
        assert not rel.startswith(".."), s
    code, out, err = _main(["--list"])
    assert code == 0 and [r[0] for r in _rows(out, 3)] == expect, (code, out, err)
    print("[T57d] %d package suites listed (own left out); %d pipeline suites listed, none run"
          % (len(got), len(pipe)))


CHECKS = [("test_t57a_suites", test_t57a_suites),
          ("test_t57b_run_suite", test_t57b_run_suite),
          ("test_t57c_main", test_t57c_main),
          ("test_t57d_repo", test_t57d_repo)]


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
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
