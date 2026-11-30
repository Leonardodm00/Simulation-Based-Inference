"""Block 57: `python3 -m sbitool smoke` (specs/SPEC.md block 57).

Runs smoke suites one after the other, each as its own process, and prints
one table `| suite | group | result | checks | skipped | seconds |`; under it
the last lines of every failed suite and every SKIP with its reason. Exit 0
only when no suite is FAIL or TIMEOUT (D-206; built under D-226).

The suites: group "package", every sbitool/tests/test_smoke_tool_*.py but
this block's own; group "pipeline" (opt-in), every test_smoke_*.py and
smoke_test_*.py under hpc/. A suite's result is its exit status; its counts
and skips are read from the table it prints (`| <check> | PASS/FAIL/ERROR/
TODO/SKIP | <seconds> |`, the package's format; the reason of a SKIP from
its `== <check>: SKIP` section).

Custom code: none (subprocess and a table parser).

Pure ASCII, LF only.
"""

import argparse
import math
import os
import re
import signal
import subprocess
import sys
import time

DEFAULT_TIMEOUT_S = 900.0
TAIL_LINES = 20            # lines of output kept for a FAIL or a TIMEOUT
SELF_FILE = "test_smoke_tool_smoke.py"
EXIT_OK, EXIT_FAIL, EXIT_ARGS, EXIT_REFUSE = 0, 1, 2, 3

_ROW = re.compile(r"^\|\s*(?P<check>[^|]*?)\s*\|\s*(?P<res>PASS|FAIL|ERROR|TODO|SKIP)\s*\|"
                  r"\s*(?P<sec>[-+0-9.eEinfa]+)\s*\|\s*$")
_SECTION = re.compile(r"^== (?P<check>.+): (?P<res>PASS|FAIL|ERROR|TODO|SKIP)\s*$")
_SUMMARY = re.compile(r"^\d+ of \d+ checks pass")


class SmokeError(ValueError):
    """An unknown suite, or arguments that cannot be run."""


def _default_root():
    """The repository's folder: the parent of the package's folder."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def suites(with_pipeline=False, root=None):
    """[{"name", "path", "group"}], sorted by group then name (block 57)."""
    root = os.path.abspath(_default_root() if root is None else root)
    found = []
    tests = os.path.join(root, "sbitool", "tests")
    if os.path.isdir(tests):
        for fname in os.listdir(tests):
            if (fname.startswith("test_smoke_tool_") and fname.endswith(".py")
                    and fname != SELF_FILE and os.path.isfile(os.path.join(tests, fname))):
                found.append({"name": fname[:-3], "path": os.path.join(tests, fname),
                              "group": "package"})
    if with_pipeline:
        hpc = os.path.join(root, "hpc")
        for dirpath, dirnames, filenames in os.walk(hpc):
            dirnames.sort()
            for fname in filenames:
                if fname.endswith(".py") and (fname.startswith("test_smoke_")
                                              or fname.startswith("smoke_test_")):
                    found.append({"name": fname[:-3], "path": os.path.join(dirpath, fname),
                                  "group": "pipeline"})
    found.sort(key=lambda s: (s["group"], s["name"], s["path"]))
    return found


def _suite_root(suite):
    """The repository folder a suite belongs to, read from its path: the
    suite dict carries name, path and group only (see the report of block 57)."""
    path = os.path.abspath(suite["path"])
    if suite.get("group") == "package":
        return os.path.dirname(os.path.dirname(os.path.dirname(path)))
    d = os.path.dirname(path)
    while True:
        parent = os.path.dirname(d)
        if os.path.basename(d) == "hpc":
            return parent
        if parent == d:
            return _default_root()
        d = parent


def parse_table(text):
    """(passed, total, skipped) from a suite's output; (None, None, []) when
    it holds no `| <check> | <RESULT> | <seconds> |` row."""
    lines = text.splitlines()
    rows = []
    for line in lines:
        m = _ROW.match(line.strip())
        if m:
            rows.append((m.group("check"), m.group("res")))
    if not rows:
        return None, None, []
    reasons = {}
    i = 0
    while i < len(lines):
        m = _SECTION.match(lines[i].rstrip())
        if m and m.group("res") == "SKIP":
            body = []
            j = i + 1
            while j < len(lines) and not _SECTION.match(lines[j].rstrip()) \
                    and not _SUMMARY.match(lines[j]):
                body.append(lines[j])
                j += 1
            reasons.setdefault(m.group("check"), "\n".join(body).strip())
            i = j
        else:
            i += 1
    passed = sum(1 for _, r in rows if r == "PASS")
    skipped = [(c, reasons.get(c, "")) for c, r in rows if r == "SKIP"]
    return passed, len(rows), skipped


def _kill_group(proc):
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, AttributeError):
        proc.kill()


def run_suite(suite, timeout_s=DEFAULT_TIMEOUT_S, env=None):
    """One suite as a subprocess; {"name", "group", "result", "passed",
    "total", "skipped", "seconds", "tail"} (block 57)."""
    full_env = dict(os.environ)
    full_env["PYTHONDONTWRITEBYTECODE"] = "1"
    if env:
        full_env.update(env)
    t0 = time.monotonic()
    proc = subprocess.Popen([sys.executable, suite["path"]], cwd=_suite_root(suite),
                            env=full_env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, start_new_session=True)
    timed_out = False
    try:
        raw, _ = proc.communicate(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        timed_out = True
        _kill_group(proc)
        raw, _ = proc.communicate()
    seconds = time.monotonic() - t0
    text = (raw or b"").decode("utf-8", errors="replace")
    if timed_out:
        result = "TIMEOUT"
    else:
        result = "PASS" if proc.returncode == 0 else "FAIL"
    passed, total, skipped = parse_table(text)
    tail = "\n".join(text.splitlines()[-TAIL_LINES:]) if result != "PASS" else ""
    return {"name": suite["name"], "group": suite["group"], "result": result,
            "passed": passed, "total": total, "skipped": skipped, "seconds": seconds,
            "tail": tail}


def _select(names, with_pipeline):
    known = suites(with_pipeline=with_pipeline)
    if names is None:
        return known
    by_name = {}
    for s in known:
        by_name.setdefault(s["name"], []).append(s)
    unknown = [n for n in names if n not in by_name]
    if unknown:
        raise SmokeError("unknown suite(s) %s; the known ones: %s"
                         % (", ".join(unknown), ", ".join(sorted(by_name))))
    chosen, seen = [], set()
    for n in names:
        for s in by_name[n]:      # a stem held by two pipeline files names both
            if s["path"] not in seen:
                seen.add(s["path"])
                chosen.append(s)
    return chosen


def _cell(v):
    return "-" if v is None else str(v)


def write_table(results, out):
    """The table of block 57, then the tails and the skips."""
    out.write("| suite | group | result | checks | skipped | seconds |\n")
    out.write("|---|---|---|---|---|---|\n")
    for r in results:
        checks = "-" if r["total"] is None else "%d/%d" % (r["passed"], r["total"])
        nskip = "-" if r["total"] is None else str(len(r["skipped"]))
        out.write("| %s | %s | %s | %s | %s | %.1f |\n"
                  % (r["name"], r["group"], r["result"], checks, nskip, r["seconds"]))
    for r in results:
        if r["result"] in ("FAIL", "TIMEOUT"):
            out.write("\n== %s: %s, the last %d lines of its output\n%s\n"
                      % (r["name"], r["result"], TAIL_LINES, r["tail"]))
    skips = [(r["name"], c, why) for r in results for c, why in r["skipped"]]
    if skips:
        out.write("\nskipped checks\n")
        for name, check, why in skips:
            out.write("  %s / %s: %s\n" % (name, check, why if why else "(no reason printed)"))
    npass = sum(1 for r in results if r["result"] == "PASS")
    out.write("\n%d of %d suites pass in %.0f s\n"
              % (npass, len(results), sum(r["seconds"] for r in results)))


def run(names=None, with_pipeline=False, timeout_s=DEFAULT_TIMEOUT_S, out=None):
    """The suites named (all when None), one after the other, and the table."""
    out = sys.stdout if out is None else out
    chosen = _select(None if names is None else list(names), with_pipeline)
    results = []
    for s in chosen:
        results.append(run_suite(s, timeout_s=timeout_s))
    write_table(results, out)
    out.flush()
    return results


def _parser():
    p = argparse.ArgumentParser(prog="python3 -m sbitool smoke",
                                description="Run the smoke suites and print one table.")
    p.add_argument("--list", action="store_true", help="list the suites and exit")
    p.add_argument("--with-pipeline", action="store_true",
                   help="also the pipeline's suites under hpc/ (some need the cluster)")
    p.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_S, metavar="S",
                   help="seconds per suite before it is killed (default %(default)s)")
    p.add_argument("suite", nargs="*", help="suite names (default: all of the set)")
    return p


def main(argv=None):
    """smoke [--list] [--with-pipeline] [--timeout S] [SUITE ...] -> exit code."""
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        args = _parser().parse_args(argv)
    except SystemExit as exc:      # argparse: --help (0) or bad arguments (2)
        return EXIT_OK if exc.code in (0, None) else EXIT_ARGS
    if not (math.isfinite(args.timeout) and args.timeout > 0):
        sys.stderr.write("smoke: --timeout must be a positive number of seconds, got %r\n"
                         % args.timeout)
        return EXIT_ARGS
    names = args.suite or None
    try:
        if args.list:
            chosen = _select(names, args.with_pipeline)
            out = sys.stdout
            out.write("| suite | group | path |\n|---|---|---|\n")
            for s in chosen:
                out.write("| %s | %s | %s |\n" % (s["name"], s["group"], s["path"]))
            out.write("\n%d suites\n" % len(chosen))
            return EXIT_OK
        results = run(names=names, with_pipeline=args.with_pipeline, timeout_s=args.timeout)
    except SmokeError as exc:
        sys.stderr.write("smoke: %s\n" % exc)
        return EXIT_REFUSE
    bad = any(r["result"] in ("FAIL", "TIMEOUT") for r in results)
    return EXIT_FAIL if bad else EXIT_OK
