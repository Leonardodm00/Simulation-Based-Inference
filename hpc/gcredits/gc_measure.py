#!/usr/bin/env python3
"""gc_measure.py -- part of Block K of specs/GCREDITS_TIMINGS.md: run one
command as a child process and record its wall time, user and system CPU
time and peak resident memory (gc_measure/1).

    python3 gc_measure.py --json <path> [--label L] -- <command...>

Exits with the child's status; the JSON is written whatever the status.

The child's stdout is copied to this process's stdout line by line (the
last 40 lines are kept for the JSON); its stderr is this process's own
stderr (inherited, passed through unchanged). Times: time.perf_counter
around the child (wall_s); resource.getrusage(RUSAGE_CHILDREN) after minus
before (user_s, sys_s: the child and the descendants it waited for);
ru_maxrss of RUSAGE_CHILDREN, KiB on Linux, / 1024^2 (maxrss_gib_children:
the largest of them). A SIGTERM or SIGINT this process receives is passed
to the child, so a job killed at its walltime still writes the JSON.

`exit_code` is the child's return code as Python gives it (-N when a
signal N ended it; 127 when the command cannot be found, 126 when it cannot
be executed); the process exits with that code, or 128 + N for a signal.
The last line printed: `GC_MEASURE <label>: exit <n>, wall <s> s, user <s>
s, sys <s> s, maxrss <g> GiB; wrote <json>`.

Pure ASCII, LF only; stdlib only; Python 3.8 syntax.
"""

import argparse
import collections
import datetime
import json
import os
import resource
import signal
import subprocess
import sys
import time

SCHEMA = "gc_measure/1"
TAIL_LINES = 40


def _utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _write_json(path, doc):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(doc, fh, indent=1, sort_keys=True)
        fh.write("\n")
    os.replace(tmp, path)


def _parse(argv):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" not in argv:
        raise SystemExit("gc_measure.py: usage: --json <path> [--label L] -- <command...>")
    k = argv.index("--")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", required=True, help="where the gc_measure/1 record is written")
    ap.add_argument("--label", default=None)
    opts = ap.parse_args(argv[:k])
    cmd = argv[k + 1:]
    if not cmd:
        raise SystemExit("gc_measure.py: no command after --")
    return opts, cmd


def main(argv=None):
    """Run the command, write the JSON (sec. 4 K, Measure), return the
    child's exit status."""
    opts, cmd = _parse(argv)
    tail = collections.deque(maxlen=TAIL_LINES)
    out = getattr(sys.stdout, "buffer", None)
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    t_start_utc = _utc()
    t0 = time.perf_counter()
    proc = None
    error = None
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    except FileNotFoundError as exc:
        code, error = 127, "cannot be found: %s" % exc
    except (PermissionError, OSError) as exc:
        code, error = 126, "cannot be executed: %s" % exc
    if proc is not None:
        def forward(signum, _frame):
            if proc.poll() is None:
                proc.send_signal(signum)
        old = {}
        for s in (signal.SIGTERM, signal.SIGINT):
            old[s] = signal.signal(s, forward)
        passing = True
        try:
            for line in iter(proc.stdout.readline, b""):
                if passing:
                    try:
                        if out is not None:
                            out.write(line)
                            out.flush()
                        else:
                            sys.stdout.write(line.decode("utf-8", "replace"))
                            sys.stdout.flush()
                    except OSError:
                        passing = False      # our stdout is gone: keep reading, keep the tail
                tail.append(line.decode("utf-8", "replace").rstrip("\r\n"))
            proc.stdout.close()
            code = proc.wait()
        finally:
            for s, h in old.items():
                signal.signal(s, h)
    wall = time.perf_counter() - t0
    t_end_utc = _utc()
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    doc = {"schema": SCHEMA, "label": opts.label, "argv": cmd, "exit_code": int(code),
           "t_start_utc": t_start_utc, "t_end_utc": t_end_utc, "wall_s": wall,
           "user_s": after.ru_utime - before.ru_utime,
           "sys_s": after.ru_stime - before.ru_stime,
           "maxrss_gib_children": after.ru_maxrss / 1024.0 ** 2,
           "stdout_tail": list(tail)}
    _write_json(opts.json, doc)
    if error:
        print("gc_measure.py: the command %s" % error, file=sys.stderr, flush=True)
    print("GC_MEASURE %s: exit %d, wall %.3f s, user %.3f s, sys %.3f s, maxrss %.3f GiB; wrote %s"
          % (opts.label if opts.label is not None else "-", code, wall, doc["user_s"],
             doc["sys_s"], doc["maxrss_gib_children"], opts.json), flush=True)
    return 128 - code if code < 0 else code


if __name__ == "__main__":
    sys.exit(main())
