"""Block 55: `python3 -m sbitool run <configuration>.json` (specs/SPEC.md
block 55; D-206).

One call takes a project from its configuration to its results in three
stages run in order, each stopping the next when it fails:

  1 "smoke"  the package's smoke suites, `sbitool.smoke.run(with_pipeline=)`
             (block 57); PASS when no suite is FAIL or TIMEOUT.
  2 "dry"    `bash hpc/pipeline/run_pipeline.sh --config <config> --dry-run
             [passthrough]`; PASS when the exit status is 0 and no output
             line is a REFUSE line (see "The entry point's lines" below). It
             trains nothing: the stage table, every submission line, every
             refusal.
  3 "chain"  the same call without --dry-run; PASS when the exit status is 0
             and the output holds `SUBMITTED the sequencer: job <id>` (the id
             in the stage's detail). The sequencer then runs as its own chain
             of jobs; `run` returns. With `follow`, `run_pipeline.sh --config
             <config> --status` is polled every `poll_s` s (at most
             `timeout_s` s) until it reports that the sequencer ended; PASS
             only when it ended done.

A stage's result: "PASS", "FAIL", "SKIPPED" (named in `skip`), "NOT RUN" (an
earlier stage failed, or the stage comes after `until`). The overall result
is "PASS" only when every stage that was asked for passed. The report
`{"config", "started_utc", "local", "stages": [{"name", "result",
"seconds", "log", "detail"}], "result"}` is written atomically to
`<out_dir>/report.json` (after each stage, and at the end); each stage that
ran keeps its whole output in `<out_dir>/<k>_<name>.log` ("log" is None for
a stage that did not run).

Local mode (`local=True`; block 56): the runner's four commands are
installed in `<spool>/bin` and every call of the entry point gets
`runner_local.environment(<spool>/bin, <spool>, cores)` on top of the
caller's environment (`spool` defaults to `<out_dir>/local_scheduler`).
Stage "chain" then does not submit the sequencer as a job (block 56, known
limit (1): the driver job would hold cores while it waits for its own
jobs): it starts `run_pipeline.sh --config <config> --foreground
[passthrough]` as a detached process (its own session, stdin from
/dev/null, its output to `<out_dir>/3_chain.log`, its process id in the
detail and in `<out_dir>/sequencer.pid`); PASS when that process is still
alive, or has ended with status 0, START_WAIT_S = 5 s after its start. With
`follow`, `run` waits for it (at most `timeout_s` s; on the timeout it is
left running and the stage FAILs) and PASS needs exit status 0 and
`PIPELINE DONE` in its log.

The entry point's lines (read at the contract commit c1e5ad1 in
hpc/pipeline/run_pipeline.sh and hpc/pipeline/pipeline.py):

  * The pipeline's messages go through pipeline.Log, which prefixes every
    line with the local time `YYYY-MM-DD HH:MM:SS `; only a configuration
    refused by `config.load_config` prints `REFUSE:` at the start of the
    line. A REFUSE line is therefore read as a line that starts with
    `REFUSE`, after that optional time prefix (_REFUSE_LINE).
  * `--status` (pipeline.cmd_status) never prints the log's end lines
    (`PIPELINE DONE: every stage done or skipped`, `STOP: stage <name>
    failed: ...`); they go to the pipeline's log. It reports the
    sequencer's end through the chain's deliberate-end record (D-111,
    `driver/CHAIN_END`, written by the last driver job and removed by every
    submission): the line `chain: ended on purpose at <utc> by <job>: <why>
    (exit <rc>)[: <how>] (D-111)`, where <why> is "done" exactly when that
    driver's run logged PIPELINE DONE, and "failed", "refused", "stopped",
    "tick limit", or "the unclean limit ..." otherwise. So the sequencer
    has ended when that line appears (_CHAIN_END_LINE), and it ended done
    when <why> is "done". A status output that held the log's own lines
    would be read the same way: a `PIPELINE DONE` line is done, a `STOP:`
    line an end that is not. A status call that exits non-zero is logged
    and the polling goes on (a scheduler that did not answer); only the
    timeout ends it.

Custom code: none (subprocess, argparse, json).

Pure ASCII, LF only.
"""

import argparse
import json
import math
import os
import re
import subprocess
import sys
import time

from sbitool import runner_local as _runner
from sbitool import smoke as _smoke

START_WAIT_S = 5.0

EXIT_OK, EXIT_FAIL, EXIT_ARGS, EXIT_MISSING = 0, 1, 2, 3

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# The module's one private hook: the entry point's path (the tests point it
# at a stub; nothing else changes it).
_ENTRY = os.path.join(_REPO, "hpc", "pipeline", "run_pipeline.sh")

_TIME_PREFIX = r"(?:\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} )?"
_REFUSE_LINE = re.compile(r"^" + _TIME_PREFIX + r"REFUSE")
_SUBMITTED = re.compile(r"SUBMITTED the sequencer: job (\S+)")
_CHAIN_END_LINE = re.compile(r"chain: ended on purpose at (\S+) by (\S+): (.*?) \(D-111\)\s*$")
_DONE_LINE = re.compile(r"PIPELINE DONE")
_STOP_LINE = re.compile(r"^" + _TIME_PREFIX + r"STOP:")

REPORT_FILE = "report.json"
PID_FILE = "sequencer.pid"


class RunError(ValueError):
    """A configuration or an entry point that cannot be run."""


def stages():
    """("smoke", "dry", "chain")."""
    return ("smoke", "dry", "chain")


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------

def _utc_now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _write_json_atomic(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", newline="\n") as fh:
        json.dump(data, fh, indent=1, sort_keys=False)
        fh.write("\n")
    os.replace(tmp, path)


def _read_text(path):
    with open(path, "rb") as fh:
        return fh.read().decode("utf-8", errors="replace")


def refuse_lines(text):
    """The REFUSE lines of an output (the entry point's own refusals)."""
    return [ln for ln in text.splitlines() if _REFUSE_LINE.match(ln)]


def submitted_job(text):
    """The sequencer's job id from `SUBMITTED the sequencer: job <id>`, or None."""
    m = _SUBMITTED.search(text)
    return m.group(1) if m else None


def status_end(text):
    """How a `--status` output reports the sequencer's end: None (not ended),
    or (done, reason). See the module's docstring."""
    ended, done, reason = False, True, ""
    for ln in text.splitlines():
        m = _CHAIN_END_LINE.search(ln)
        if m:
            ended, reason = True, m.group(3)
            if not reason.startswith("done"):
                done = False
        elif _STOP_LINE.match(ln):
            ended, done, reason = True, False, ln.strip()
        elif _DONE_LINE.search(ln):
            ended = True
            reason = reason or ln.strip()
    return (done, reason) if ended else None


# ---------------------------------------------------------------------------
# the calls of the entry point
# ---------------------------------------------------------------------------

def _entry_argv(config, mode, passthrough=()):
    argv = ["bash", _ENTRY, "--config", config]
    if mode:
        argv.append(mode)
    return argv + list(passthrough)


def _call(argv, env, log_path, header=None, append=False):
    """Run `argv` to its end, its output (stdout and stderr) to `log_path`;
    returns (exit status, the output of this call)."""
    with open(log_path, "ab" if append else "wb") as fh:
        start = fh.tell()
        if header:
            fh.write((header + "\n").encode("ascii", errors="replace"))
        fh.write(("$ %s\n" % " ".join(argv)).encode("utf-8", errors="replace"))
        fh.flush()
        rc = subprocess.call(argv, env=env, stdin=subprocess.DEVNULL, stdout=fh,
                             stderr=subprocess.STDOUT)
        fh.write(("[exit status %d]\n" % rc).encode("ascii"))
    with open(log_path, "rb") as fh:
        fh.seek(start)
        text = fh.read().decode("utf-8", errors="replace")
    return rc, text


def _stage_smoke(log_path, with_pipeline):
    with open(log_path, "w", newline="\n") as fh:
        try:
            results = _smoke.run(with_pipeline=with_pipeline, out=fh)
        except _smoke.SmokeError as exc:
            fh.write("smoke: %s\n" % exc)
            return "FAIL", "smoke refused: %s" % exc
    bad = [r["name"] for r in results if r["result"] in ("FAIL", "TIMEOUT")]
    if bad:
        return "FAIL", "%d of %d suites FAIL or TIMEOUT: %s" % (len(bad), len(results),
                                                               ", ".join(bad))
    return "PASS", "%d suites, none FAIL or TIMEOUT" % len(results)


def _stage_dry(config, env, log_path, passthrough):
    rc, text = _call(_entry_argv(config, "--dry-run", passthrough), env, log_path)
    refused = refuse_lines(text)
    if rc != 0 or refused:
        why = "exit status %d" % rc
        if refused:
            why += "; %d REFUSE line(s), the first: %s" % (len(refused), refused[0].strip())
        return "FAIL", why
    return "PASS", "exit status 0, no REFUSE line"


def _stage_chain(config, env, log_path, passthrough, follow, poll_s, timeout_s, log):
    rc, text = _call(_entry_argv(config, None, passthrough), env, log_path)
    job = submitted_job(text)
    if rc != 0 or job is None:
        return "FAIL", "exit status %d; %s" % (
            rc, "job %s" % job if job else "no `SUBMITTED the sequencer: job <id>` line")
    if not follow:
        return "PASS", "job %s" % job
    log("[run] chain: following the sequencer %s (--status every %g s%s)"
        % (job, poll_s, ", at most %g s" % timeout_s if timeout_s is not None else ""))
    t0 = time.monotonic()
    k = 0
    while True:
        k += 1
        src, stext = _call(_entry_argv(config, "--status"), env, log_path, append=True,
                           header="\n== status poll %d at %s" % (k, _utc_now()))
        end = status_end(stext) if src == 0 else None
        if end is not None:
            done, reason = end
            if done:
                return "PASS", "job %s; followed: the sequencer ended done (%s)" % (job, reason)
            return "FAIL", "job %s; followed: the sequencer ended, not done (%s)" % (job, reason)
        left = None if timeout_s is None else timeout_s - (time.monotonic() - t0)
        if left is not None and left <= 0:
            return "FAIL", ("job %s; followed: the sequencer had not ended after %g s (%d "
                            "status polls)" % (job, timeout_s, k))
        time.sleep(poll_s if left is None else min(poll_s, left))


def _stage_chain_local(config, env, out_dir, log_path, passthrough, follow, timeout_s, log):
    argv = _entry_argv(config, "--foreground", passthrough)
    with open(log_path, "wb") as fh:
        fh.write(("$ %s\n" % " ".join(argv)).encode("utf-8", errors="replace"))
        fh.flush()
        proc = subprocess.Popen(argv, env=env, stdin=subprocess.DEVNULL, stdout=fh,
                                stderr=subprocess.STDOUT, start_new_session=True)
    pid = proc.pid
    with open(os.path.join(out_dir, PID_FILE), "w", newline="\n") as fh:
        fh.write("%d\n" % pid)
    log("[run] chain (local): the sequencer runs in the foreground as process %d, its output "
        "in %s" % (pid, log_path))
    t0 = time.monotonic()
    try:
        rc = proc.wait(timeout=START_WAIT_S)
    except subprocess.TimeoutExpired:
        rc = None
    if rc is not None and rc != 0:
        return "FAIL", "pid %d; ended with exit status %d within %g s" % (pid, rc, START_WAIT_S)
    if not follow:
        if rc is None:
            return "PASS", "pid %d; alive after %g s" % (pid, START_WAIT_S)
        return "PASS", "pid %d; ended with exit status 0 within %g s" % (pid, START_WAIT_S)
    if rc is None:
        left = None if timeout_s is None else max(0.0, timeout_s - (time.monotonic() - t0))
        log("[run] chain (local): waiting for process %d%s" % (
            pid, "" if left is None else " (at most %g s more)" % left))
        try:
            rc = proc.wait(timeout=left)
        except subprocess.TimeoutExpired:
            return "FAIL", ("pid %d; followed: still running after %g s (left running)"
                            % (pid, timeout_s))
    done = _DONE_LINE.search(_read_text(log_path)) is not None
    if rc == 0 and done:
        return "PASS", "pid %d; followed: exit status 0, PIPELINE DONE" % pid
    return "FAIL", "pid %d; followed: exit status %d, %s" % (
        pid, rc, "PIPELINE DONE in its log" if done else "no PIPELINE DONE in its log")


# ---------------------------------------------------------------------------
# run
# ---------------------------------------------------------------------------

def run(config, out_dir, local=False, cores=None, spool=None, until="chain", skip=(),
        follow=False, poll_s=60.0, timeout_s=None, with_pipeline=False, passthrough=(),
        log=print):
    """The three stages in order; the report (block 55). Raises RunError for
    a configuration or an entry point that is not found, ValueError for
    arguments that cannot be run."""
    names = stages()
    if until not in names:
        raise ValueError("until must be one of %s, not %r" % (", ".join(names), until))
    skip = tuple(skip)
    for s in skip:
        if s not in names:
            raise ValueError("skip names unknown stage %r (the stages: %s)"
                             % (s, ", ".join(names)))
    if not (isinstance(poll_s, (int, float)) and math.isfinite(poll_s) and poll_s > 0):
        raise ValueError("poll_s must be a positive number of seconds, not %r" % (poll_s,))
    if timeout_s is not None and not (isinstance(timeout_s, (int, float))
                                      and math.isfinite(timeout_s) and timeout_s > 0):
        raise ValueError("timeout_s must be a positive number of seconds or None, not %r"
                         % (timeout_s,))
    config = os.path.abspath(config)
    if not os.path.isfile(config):
        raise RunError("no configuration at %s" % config)
    if not os.path.isfile(_ENTRY):
        raise RunError("no entry point at %s" % _ENTRY)
    out_dir = os.path.abspath(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    spool = os.path.abspath(spool if spool is not None else
                            os.path.join(out_dir, "local_scheduler"))
    env = None
    if local:
        extra = _runner.environment(os.path.join(spool, "bin"), spool, cores)  # checks cores
    passthrough = list(passthrough)

    report = {"config": config, "started_utc": _utc_now(), "local": bool(local),
              "stages": [], "result": None}
    report_path = os.path.join(out_dir, REPORT_FILE)
    last = names.index(until)
    failed = False
    try:
        for k, name in enumerate(names, 1):
            entry = {"name": name, "result": None, "seconds": 0.0, "log": None, "detail": ""}
            report["stages"].append(entry)
            if name in skip:
                entry["result"], entry["detail"] = "SKIPPED", "named in skip"
            elif k - 1 > last:
                entry["result"], entry["detail"] = "NOT RUN", "after until=%s" % until
            elif failed:
                entry["result"], entry["detail"] = "NOT RUN", "an earlier stage failed"
            else:
                log_path = os.path.join(out_dir, "%d_%s.log" % (k, name))
                entry["log"] = log_path
                if name != "smoke" and local and env is None:
                    _runner.install(os.path.join(spool, "bin"))
                    env = dict(os.environ)
                    env.update(extra)
                log("[run] stage %d %s: started, its output in %s" % (k, name, log_path))
                t0 = time.monotonic()
                if name == "smoke":
                    res, detail = _stage_smoke(log_path, with_pipeline)
                elif name == "dry":
                    res, detail = _stage_dry(config, env, log_path, passthrough)
                elif local:
                    res, detail = _stage_chain_local(config, env, out_dir, log_path,
                                                     passthrough, follow, timeout_s, log)
                else:
                    res, detail = _stage_chain(config, env, log_path, passthrough, follow,
                                               poll_s, timeout_s, log)
                entry["seconds"] = round(time.monotonic() - t0, 3)
                entry["result"], entry["detail"] = res, detail
                failed = res != "PASS"
                log("[run] stage %d %s: %s (%s) in %.1f s"
                    % (k, name, res, detail, entry["seconds"]))
            _write_json_atomic(report_path, report)
        asked = [e for e in report["stages"] if e["result"] != "SKIPPED"
                 and names.index(e["name"]) <= last]
        report["result"] = "PASS" if all(e["result"] == "PASS" for e in asked) else "FAIL"
    finally:
        if report["result"] is None:
            report["result"] = "FAIL"
        _write_json_atomic(report_path, report)
    log("[run] %s; the report %s" % (report["result"], report_path))
    return report


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def _positive(kind):
    def parse(text):
        v = kind(text)
        if not (math.isfinite(v) and v > 0):
            raise argparse.ArgumentTypeError("must be positive, got %r" % text)
        return v
    return parse


def _parser():
    p = argparse.ArgumentParser(
        prog="python3 -m sbitool run",
        description="Run a project: the smoke tests, the dry run, the whole chain (block 55).",
        epilog="Arguments after `--` go to run_pipeline.sh (the dry run and the chain).")
    p.add_argument("config", help="the project's configuration (.json)")
    p.add_argument("--out", metavar="DIR",
                   help="the report's folder (default: <the configuration's folder>/sbitool_run/"
                        "<UTC stamp>)")
    p.add_argument("--local", action="store_true",
                   help="run on this computer through the local runner (block 56)")
    p.add_argument("--cores", type=_positive(int), metavar="N",
                   help="the local runner's core cap (default: every core)")
    p.add_argument("--spool", metavar="DIR",
                   help="the local runner's spool (default: <out>/local_scheduler)")
    p.add_argument("--until", choices=stages(), default="chain",
                   help="the last stage to run (default %(default)s)")
    p.add_argument("--skip", choices=stages(), nargs="+", action="append", default=[],
                   metavar="STAGE", help="stages not to run")
    p.add_argument("--follow", action="store_true",
                   help="after the chain started, wait for the sequencer's end")
    p.add_argument("--poll-seconds", type=_positive(float), default=60.0, metavar="S",
                   help="seconds between status polls with --follow (default %(default)s)")
    p.add_argument("--timeout", type=_positive(float), default=None, metavar="S",
                   help="the most seconds --follow waits (default: no limit)")
    p.add_argument("--with-pipeline", action="store_true",
                   help="the smoke stage also runs the pipeline's suites")
    return p


def main(argv=None):
    """run <config> [--out DIR] [--local] [--cores N] [--spool DIR] [--until STAGE]
    [--skip STAGE ...] [--follow] [--poll-seconds S] [--timeout S] [--with-pipeline]
    [-- <arguments for the entry point>] -> exit code."""
    argv = list(sys.argv[1:] if argv is None else argv)
    passthrough = []
    if "--" in argv:
        i = argv.index("--")
        argv, passthrough = argv[:i], argv[i + 1:]
    try:
        args = _parser().parse_args(argv)
    except SystemExit as exc:      # argparse: --help (0) or bad arguments (2)
        return EXIT_OK if exc.code in (0, None) else EXIT_ARGS
    config = os.path.abspath(args.config)
    if not os.path.isfile(config):
        sys.stderr.write("run: no configuration at %s\n" % config)
        return EXIT_MISSING
    out = args.out or os.path.join(os.path.dirname(config), "sbitool_run",
                                   time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
    skip = [s for group in args.skip for s in group]
    try:
        report = run(config, out, local=args.local, cores=args.cores, spool=args.spool,
                     until=args.until, skip=skip, follow=args.follow,
                     poll_s=args.poll_seconds, timeout_s=args.timeout,
                     with_pipeline=args.with_pipeline, passthrough=passthrough)
    except RunError as exc:
        sys.stderr.write("run: %s\n" % exc)
        return EXIT_MISSING
    except ValueError as exc:
        sys.stderr.write("run: %s\n" % exc)
        return EXIT_ARGS
    out_s = sys.stdout
    out_s.write("\n| stage | result | seconds | detail |\n|---|---|---|---|\n")
    for e in report["stages"]:
        out_s.write("| %s | %s | %.1f | %s |\n" % (e["name"], e["result"], e["seconds"],
                                                  e["detail"].replace("|", "/")))
    out_s.write("\n%s: %s\n" % (report["result"], os.path.join(os.path.abspath(out),
                                                                REPORT_FILE)))
    out_s.flush()
    return EXIT_OK if report["result"] == "PASS" else EXIT_FAIL


if __name__ == "__main__":
    sys.exit(main())
