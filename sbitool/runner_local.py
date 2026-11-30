"""The local runner (specs/SPEC.md block 56, D-206): PBS Pro's four commands
over local processes, so that the pipeline's sequencer runs on the user's
computer unchanged.

The sequencer talks to its scheduler through `qsub`, `qstat -x -f`,
`qselect` and `qdel` only (hpc/pipeline/pbs.py, and the chain's helpers in
hpc/pipeline/jobs/chain.sh). `install(folder)` writes those four commands
into `folder`; `environment(folder, spool, cores)` gives the variables that
put them first on PATH; each command runs `python3 -m sbitool.runner_local
<command> ...`, which answers as PBS Pro does and runs every job script with
bash as a detached local process.

The semantics follow the pipeline's test scheduler
(hpc/pipeline/tests/fake_pbs/fake_pbs.py, written against davinci's measured
behaviour), without any of its fault switches:

  * `-W depend=afterok:<id>[:<id>...]` on a PLAIN job that did not exit 0
    (or that ended unrun, or an id the spool does not know) ends the
    dependent unrun: state F, Exit_status -1, a comment. On an ARRAY
    (`<n>[]`) the dependency is ordering only (D-006): the dependent runs
    once the array finished, whatever its elements' exit codes.
    `afterany:` runs once every named job finished, whatever its status.
  * `-h` submits the job held (state H) until a qdel; `-a <time>` holds it
    in state W until that local time, then Q.
  * `qdel <id>` ends a queued, held or waiting job unrun (state F, no
    Exit_status, comment `Job deleted by user`), kills a running one (its
    process group; Exit_status 271); a finished job: nothing, exit 0; an
    unknown id: `qdel: Unknown Job Id <id>`, exit 153.
  * A job ends when its script ends: whatever of its process group is still
    alive then is killed before the job is recorded finished.
  * A job past its `-l walltime=` is killed (its process group, SIGTERM then
    SIGKILL) and finishes with Exit_status 271; for an array, per element.
  * `qselect` without -x lists no finished job.

The start rule (the core cap, SBITOOL_LOCAL_CORES; None: os.cpu_count()): a
job, or an element of an array, starts when its holds and dependencies are
met and the cores of the running jobs plus its own ncpus do not exceed the
cap; the jobs that may start are taken in job-number order (an array's
elements in index order), each started if it fits. A job asking more cores
than the cap counts as the whole cap, so it runs alone; its record says so.

Options supported (a command-line option outside them is refused with exit
status 2 and a message naming it). This list was read at the contract
commit de0abc4 from hpc/pipeline and at Sbi-extractor 0ff531d from the
launchers the pipeline starts:

  qsub
    -N <name>            pipeline (stages/common.qsub_line, evaluation/
                         ev_submit.py, ev_rec_submit.py), launchers
    -q <queue>           recorded, not enforced (no queues here)
    -l select=1:ncpus=<c>[:mem=<m>][:ngpus=<g>]
                         pipeline, launchers; mem and ngpus recorded, not
                         enforced
    -l walltime=<hh:mm:ss>
                         pipeline, launchers; also joined with the select
                         in one -l (`select=1:ncpus=8,walltime=06:00:00`,
                         launch_sim_reextract.sh)
    -j oe                pipeline, launch_bank.sh
    -o <path>            `^array_index^` replaced by the element's index
                         (launch_stage_d.sh, launch_bank.sh)
    -v <k=v,...>         pipeline, launchers
    -W depend=afterok:<id>[:<id>...] | depend=afterany:<id>[:<id>...]
                         pipeline (afterok: the evaluation's launcher;
                         afterany: the sequencer's driver chain), launchers
    -a <[[[[CC]YY]MM]DD]hhmm[.SS]>
                         jobs/chain.sh (a replacement driver, delayed)
    -J <a>-<b>[:<s>][%<c>]
                         launch_stage_d.sh (`0-<n-1>`), launch_bank.sh and
                         launch_sim_reextract.sh (`0-<N-1>%<C>`: at most C
                         elements run at once, honoured)
    -h                   the block's own oracles (not passed by the pipeline)
    script [-- args]     the script is copied into the spool at submission,
                         as PBS Pro does; the args after `--` are passed to it
  #PBS directives        read at qsub as PBS Pro reads them: the lines starting
                         with `#PBS` before the first line that is neither
                         blank nor a comment, each as the options it holds; an
                         option on the command line takes precedence over the
                         same option in the script, `-l` by resource (a
                         command-line walltime does not hide the script's
                         select; a command-line -v hides the script's -v).
                         Every option above, plus:
    -e <path>            the error file when -j oe is absent (default
                         <workdir>/<name>.e<n>[.<index>])
    -S /bin/bash         accepted for /bin/bash only (sim_reextract/run_mea_task.pbs)
    -k <eo|...>          accepted and recorded: the files are written at their
                         final place while the job runs (run_mea_task.pbs)
                         Counted at sci/tool 8b22e0a and Sbi-extractor 0ff531d:
                         hpc/ and the launchers' scripts carry -l select, -l
                         walltime, -N, -j, -o, -e, -J, -k, -S; any other
                         directive (`#PBS -m abe`) is refused as an option is.
  qstat -x -f <id>...    pbs.status
  qstat -u <user>        tools/inputs_check.py (a NOTE): one line per job of the
                         user not finished, its id, name and state, under PBS's
                         two-line header; exit 0
  qselect [-u <user>] [-N <name>] [-s <states>] [-x]
                         pbs.select (-u, -N), jobs/chain.sh (-u, -N, -s)
  qdel <id>...           pbs.delete

The job's environment: the environment of the qsub that submitted it (so a
job finds this runner first on PATH, as the chain's jobs need), then the -v
variables, then PBS_JOBID (`<n>.local`, an element `<n>[<i>].local`),
PBS_O_WORKDIR (qsub's working folder, where the job also runs),
PBS_ARRAY_INDEX (an element) and NCPUS (the ncpus asked).

Spool (SBITOOL_LOCAL_SPOOL): `counter`, `lock` (fcntl.flock), `jobs/<n>.json`
(one record per job), `jobs/<n>.sh` (the script as submitted), `active/<n>`
(a job not yet finished). Each job has a detached manager process
(`python3 -m sbitool.runner_local _run <spool> <n>`) that starts its job or
its elements when the start rule allows, waits for them, enforces the
walltime and records the end.

Pure ASCII, LF only; stdlib only; Python 3.8+.
"""

import errno
import fcntl
import getpass
import json
import os
import re
import shlex
import signal
import socket
import subprocess
import sys
import time

__all__ = ["install", "environment", "main", "COMMANDS", "SERVER"]

COMMANDS = ("qsub", "qstat", "qselect", "qdel")
SERVER = "local"                 # the job ids' server part: `<n>.local`
SPOOL_VAR = "SBITOOL_LOCAL_SPOOL"
CORES_VAR = "SBITOOL_LOCAL_CORES"
_WRAPPED_VAR = "SBITOOL_LOCAL_WRAPPED"   # set by the installed commands only

_POLL_S = 0.1                    # the managers' polling interval
_TERM_GRACE_S = 2.0              # SIGTERM -> SIGKILL at a walltime or a qdel
WALLTIME_EXIT = 271              # PBS Pro's Exit_status of a job killed (256 + SIGTERM)
UNRUN_EXIT = -1                  # a dependent ended unrun (fake_pbs.py's model)
_ID = re.compile(r"^([0-9]+)(\[([0-9]*)\])?(\..*)?$")
_ARRAY = re.compile(r"^([0-9]+)-([0-9]+)(?::([0-9]+))?(?:%([0-9]+))?$")
_WALL = re.compile(r"^([0-9]+):([0-5][0-9]):([0-5][0-9])$")


class Refused(Exception):
    """A command line this runner does not support: exit status 2."""


class Invalid(Exception):
    """A supported option with a value PBS Pro would reject: exit status 1."""


# ---------------------------------------------------------------------------
# install, environment
# ---------------------------------------------------------------------------

def install(folder):
    """Write the four commands into `folder` (created): each a two-line
    bash script exec'ing this module under this interpreter with the
    package's parent folder on PYTHONPATH. Returns their paths."""
    folder = os.path.abspath(folder)
    if not os.path.isdir(folder):
        os.makedirs(folder)
    parent = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    paths = []
    for cmd in COMMANDS:
        p = os.path.join(folder, cmd)
        text = ("#!/bin/bash\n"
                "%s=1 PYTHONPATH=%s${PYTHONPATH:+:$PYTHONPATH} exec %s -m sbitool.runner_local "
                "%s \"$@\"\n"
                % (_WRAPPED_VAR, shlex.quote(parent), shlex.quote(sys.executable), cmd))
        tmp = p + ".tmp"
        with open(tmp, "w", newline="\n") as fh:
            fh.write(text)
        os.chmod(tmp, 0o755)
        os.replace(tmp, p)
        paths.append(p)
    return paths


def _cap_of(value):
    """A positive integer of cores, or ValueError."""
    n = int(str(value).strip())
    if n < 1:
        raise ValueError("the core cap must be a positive integer, not %r" % (value,))
    return n


def environment(folder, spool, cores=None):
    """{name: value} to add to a process's environment so that the
    sequencer uses this runner: PATH with `folder` first, the spool, the
    core cap (None: os.cpu_count())."""
    cap = _cap_of(os.cpu_count() or 1 if cores is None else cores)
    path = os.environ.get("PATH", "")
    return {"PATH": os.path.abspath(folder) + (os.pathsep + path if path else ""),
            SPOOL_VAR: os.path.abspath(spool),
            CORES_VAR: str(cap)}


# ---------------------------------------------------------------------------
# the spool
# ---------------------------------------------------------------------------

# Custom: a spool folder, a lock and detached processes. No library offers
# PBS's command line over local processes (checked: multiprocessing,
# concurrent.futures, sched -- in-process pools, none survives its caller or
# speaks qsub/qstat).

def _spool():
    s = os.environ.get(SPOOL_VAR, "")
    if not s:
        raise Refused("%s is unset: no spool for the local runner" % SPOOL_VAR)
    s = os.path.abspath(s)
    for d in (s, os.path.join(s, "jobs"), os.path.join(s, "active")):
        if not os.path.isdir(d):
            try:
                os.makedirs(d)
            except OSError as exc:
                if exc.errno != errno.EEXIST:
                    raise
    return s


def _cap():
    v = os.environ.get(CORES_VAR, "")
    if not v.strip():
        return os.cpu_count() or 1
    try:
        return _cap_of(v)
    except ValueError:
        raise Refused("%s=%r is not a positive integer" % (CORES_VAR, v))


class _Lock(object):
    """The spool's exclusive lock (fcntl.flock), held for every change."""

    def __init__(self, spool):
        self.path = os.path.join(spool, "lock")
        self.fh = None

    def __enter__(self):
        self.fh = open(self.path, "a")
        fcntl.flock(self.fh.fileno(), fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc):
        fcntl.flock(self.fh.fileno(), fcntl.LOCK_UN)
        self.fh.close()
        return False


def _rec_path(spool, num):
    return os.path.join(spool, "jobs", "%d.json" % int(num))


def _load(spool, num):
    """The record of job `num`, or None."""
    try:
        with open(_rec_path(spool, num)) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _save(spool, rec):
    p = _rec_path(spool, rec["num"])
    tmp = "%s.tmp.%d" % (p, os.getpid())
    with open(tmp, "w") as fh:
        json.dump(rec, fh, indent=1, sort_keys=True)
    os.replace(tmp, p)
    act = os.path.join(spool, "active", str(rec["num"]))
    if rec["state"] == "F":
        try:
            os.remove(act)
        except OSError:
            pass
    elif not os.path.exists(act):
        open(act, "w").close()


def _active(spool):
    """The records of the jobs not finished, in job-number order."""
    out = []
    for name in os.listdir(os.path.join(spool, "active")):
        if name.isdigit():
            r = _load(spool, int(name))
            if r is not None and r["state"] != "F":
                out.append(r)
    return sorted(out, key=lambda r: r["num"])


def _all(spool):
    out = []
    for name in os.listdir(os.path.join(spool, "jobs")):
        if name.endswith(".json") and name[:-5].isdigit():
            r = _load(spool, int(name[:-5]))
            if r is not None:
                out.append(r)
    return sorted(out, key=lambda r: r["num"])


def _next_num(spool):
    p = os.path.join(spool, "counter")
    n = 0
    if os.path.isfile(p):
        with open(p) as fh:
            n = int(fh.read().strip() or 0)
    n += 1
    with open(p + ".tmp", "w") as fh:
        fh.write("%d\n" % n)
    os.replace(p + ".tmp", p)
    return n


def _parse_id(text):
    """(number, element index or None, is the array's own id) of a job id."""
    m = _ID.match(str(text).strip())
    if not m:
        return None
    idx = m.group(3)
    return int(m.group(1)), (int(idx) if idx else None), m.group(2) == "[]"


# ---------------------------------------------------------------------------
# qsub
# ---------------------------------------------------------------------------

def _parse_exec_time(text):
    """`-a [[[[CC]YY]MM]DD]hhmm[.SS]` as an epoch (local time), or None."""
    s = str(text).strip()
    secs = 0
    if "." in s:
        s, ss = s.split(".", 1)
        if not ss.isdigit():
            return None
        secs = int(ss)
    if not s.isdigit() or len(s) not in (4, 6, 8, 10, 12):
        return None
    full = time.strftime("%Y%m%d%H%M", time.localtime())
    s = full[:12 - len(s)] + s
    try:
        tm = time.strptime(s, "%Y%m%d%H%M")
    except ValueError:
        return None
    return time.mktime(tm) + secs


def _walltime_s(text):
    m = _WALL.match(text.strip())
    if not m:
        raise Invalid("qsub: illegal attribute or resource value for walltime: %s" % text)
    h, mi, s = (int(x) for x in m.groups())
    return h * 3600 + mi * 60 + s


def _parse_resources(value, res):
    """One `-l` value (comma-separated resources) into `res`."""
    for part in value.split(","):
        part = part.strip()
        if not part:
            continue
        key, eq, val = part.partition("=")
        if not eq:
            raise Refused("qsub: -l %s: not supported by the local runner" % part)
        if key == "walltime":
            res["walltime"] = _walltime_s(val)
            res["walltime_text"] = val.strip()
        elif key == "select":
            chunks = val.split("+")
            fields = chunks[0].split(":")
            if len(chunks) != 1 or fields[0] != "1":
                raise Refused("qsub: -l select=%s: the local runner supports one chunk "
                              "(select=1:ncpus=<c>[:mem=...][:ngpus=...])" % val)
            ncpus = None
            for f in fields[1:]:
                k, e, v = f.partition("=")
                if k == "ncpus" and e and v.isdigit() and int(v) >= 1:
                    ncpus = int(v)
                elif k in ("mem", "ngpus") and e and v:
                    res[k] = v           # recorded, not enforced
                else:
                    raise Refused("qsub: -l select=...:%s: not supported by the local runner" % f)
            if ncpus is None:
                raise Refused("qsub: -l select=%s: names no ncpus" % val)
            res["ncpus"] = ncpus
            res["select"] = val
        else:
            raise Refused("qsub: -l %s: not supported by the local runner" % part)


def _parse_depend(value):
    """`depend=afterok|afterany:<id>[:<id>...]` -> (kind, [ids])."""
    m = re.match(r"^depend=(afterok|afterany):(.+)$", value)
    if not m or "," in m.group(2):
        raise Refused("qsub: -W %s: the local runner supports depend=afterok:<id>[:<id>...] "
                      "or depend=afterany:<id>[:<id>...]" % value)
    ids = [x for x in m.group(2).split(":") if x]
    for x in ids:
        if _parse_id(x) is None:
            raise Invalid("qsub: illegally formed job identifier: %s" % x)
    return m.group(1), ids


_TAKES = ("-N", "-q", "-l", "-J", "-j", "-a", "-o", "-e", "-v", "-W", "-S", "-k")


def _options(tokens, where):
    """[(option, value or None)] of a run of qsub options; the index where
    they stop (the script, on the command line)."""
    out, i = [], 0
    while i < len(tokens):
        a = tokens[i]
        if a == "--":
            raise Refused("qsub: `-- executable`: the local runner runs a script "
                          "(qsub [options] script [-- args])")
        if not a.startswith("-"):
            break
        if a == "-h":
            out.append((a, None))
            i += 1
            continue
        if a not in _TAKES:
            raise Refused("qsub: option %s%s is not supported by the local runner" % (a, where))
        if i + 1 >= len(tokens):
            raise Invalid("qsub: option %s needs a value%s" % (a, where))
        out.append((a, tokens[i + 1]))
        i += 2
    return out, i


def _directives(script):
    """The options of a script's `#PBS` lines, read as PBS Pro reads them:
    the lines starting with `#PBS` before the first line that is neither
    blank nor a comment."""
    out = []
    with open(script, "rb") as fh:
        text = fh.read().decode("ascii", "replace")
    for line in text.splitlines():
        st = line.strip()
        if st and not st.startswith("#"):
            break
        if not line.startswith("#PBS"):
            continue
        try:
            tokens = shlex.split(line[len("#PBS"):], comments=False)
        except ValueError:
            raise Refused("qsub: the directive %r cannot be read" % line)
        opts, k = _options(tokens, " (a #PBS directive of %s)" % script)
        if k != len(tokens):
            raise Refused("qsub: the directive %r: %s is not an option" % (line, tokens[k]))
        out += opts
    return out


def _merge(header, cli):
    """The effective options: an option on the command line takes precedence
    over the same option in the script; `-l` by resource (a command-line
    walltime does not hide the script's select). Command-line -l values are
    applied after the script's, so a resource named in both is the command
    line's."""
    cli_opts = set(o for o, _ in cli if o != "-l")
    return [(o, v) for o, v in header if o == "-l" or o not in cli_opts] + list(cli)


def _parse_qsub(argv, environ):
    """The record fields of a qsub command line and its script's `#PBS`
    directives."""
    o = {"name": None, "queue": "", "out": "", "err": "", "join": False, "vars": {},
         "depend_kind": None, "depend": [], "array_spec": None, "indices": None,
         "array_limit": None, "held": False, "exec_time": None, "res": {}, "script": None,
         "args": [], "keep": None, "shell": None}
    cli, k = _options(list(argv), "")
    if k >= len(argv):
        raise Refused("qsub: no script: the local runner does not read a script from stdin")
    o["script"] = argv[k]
    rest = argv[k + 1:]
    if rest and rest[0] == "--":
        o["args"] = rest[1:]
    elif rest:
        raise Refused("qsub: arguments after the script must follow `--`: %s" % " ".join(rest))
    if not os.path.isfile(o["script"]):
        raise Invalid("qsub: script file:: No such file or directory: %s" % o["script"])
    opts = _merge(_directives(o["script"]), cli)
    vs = []
    for a, v in opts:
        if a == "-N":
            o["name"] = v
        elif a == "-q":
            o["queue"] = v               # recorded, not enforced
        elif a == "-l":
            _parse_resources(v, o["res"])
        elif a == "-J":
            m = _ARRAY.match(v.strip())
            if not m:
                raise Invalid("qsub: Invalid Job Array Range: %s" % v)
            lo, hi, step = int(m.group(1)), int(m.group(2)), int(m.group(3) or 1)
            idx = list(range(lo, hi + 1, step)) if step >= 1 else []
            if len(idx) < 2:
                raise Invalid("qsub: Invalid Job Array Range: %s" % v)
            o["array_spec"], o["indices"] = v.strip(), idx
            o["array_limit"] = int(m.group(4)) if m.group(4) else None
            if o["array_limit"] is not None and o["array_limit"] < 1:
                raise Invalid("qsub: Invalid Job Array Range: %s" % v)
        elif a == "-j":
            if v != "oe":
                raise Refused("qsub: -j %s: the local runner supports -j oe" % v)
            o["join"] = True
        elif a == "-h":
            o["held"] = True
        elif a == "-a":
            t = _parse_exec_time(v)
            if t is None:
                raise Invalid("qsub: illegal -a value %s" % v)
            o["exec_time"] = t
        elif a == "-o":
            o["out"] = v
        elif a == "-e":
            o["err"] = v
        elif a == "-S":
            if v != "/bin/bash":
                raise Refused("qsub: -S %s: the local runner runs scripts with bash "
                              "(-S /bin/bash only)" % v)
            o["shell"] = v
        elif a == "-k":
            o["keep"] = v                # recorded: the files are written in place anyway
        elif a == "-v":
            vs.append(v)
        elif a == "-W":
            o["depend_kind"], o["depend"] = _parse_depend(v)
    for v in vs:
        for kv in v.split(","):
            if "=" in kv:
                key, val = kv.split("=", 1)
                o["vars"][key] = val
            elif kv:
                o["vars"][kv] = environ.get(kv, "")
    return o


def _submitter_pythonpath():
    """The submitter's PYTHONPATH (None: unset): the installed commands
    prepend the package's parent folder, which the job must not inherit."""
    pp = os.environ.get("PYTHONPATH")
    if os.environ.get(_WRAPPED_VAR) == "1" and pp is not None:
        parts = pp.split(os.pathsep)
        rest = os.pathsep.join(parts[1:])
        return rest if rest else None
    return pp


def _spawn_manager(spool, num, cwd, env):
    """The job's manager, detached (its own session, no stdio)."""
    parent = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = dict(env)
    pp = env.get("PYTHONPATH", "")
    if parent not in pp.split(os.pathsep):
        env["PYTHONPATH"] = parent + (os.pathsep + pp if pp else "")
    subprocess.Popen([sys.executable, "-m", "sbitool.runner_local", "_run", spool, str(num)],
                     cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)


def cmd_qsub(argv):
    spool = _spool()
    cap = _cap()
    o = _parse_qsub(argv, os.environ)
    cwd = os.getcwd()
    script = os.path.abspath(o["script"])
    ncpus = int(o["res"].get("ncpus", 1))     # PBS Pro's default: one core
    with _Lock(spool):
        num = _next_num(spool)
        copy = os.path.join(spool, "jobs", "%d.sh" % num)
        with open(script, "rb") as src, open(copy, "wb") as dst:
            dst.write(src.read())
        name = o["name"] or os.path.basename(script)
        job_id = ("%d[].%s" if o["indices"] else "%d.%s") % (num, SERVER)
        rec = {"num": num, "id": job_id, "name": name, "queue": o["queue"],
               "owner": getpass.getuser(), "host": socket.gethostname(),
               "script": copy, "script_submitted": script, "args": o["args"], "cwd": cwd,
               "pythonpath": _submitter_pythonpath(),
               "out": o["out"], "err": o["err"], "join": o["join"], "vars": o["vars"],
               "keep": o["keep"], "shell": o["shell"],
               "depend_kind": o["depend_kind"], "depend": o["depend"], "dep_ok": not o["depend"],
               "indices": o["indices"], "array_spec": o["array_spec"],
               "array_limit": o["array_limit"],
               "held": o["held"], "exec_time": o["exec_time"],
               "ncpus": ncpus, "cap_at_submit": cap, "over_cap": ncpus > cap,
               "mem": o["res"].get("mem"), "ngpus": o["res"].get("ngpus"),
               "select": o["res"].get("select"),
               "walltime": o["res"].get("walltime"), "walltime_text": o["res"].get("walltime_text"),
               "state": "H" if o["held"] else "Q", "exit_status": None, "comment": "",
               "submitted": time.time(), "started": None, "finished": None,
               "granted": False, "pgid": None, "deleted": False, "killed_walltime": False,
               "elements": ({str(k): {"state": "Q", "granted": False, "exit_status": None,
                                      "started": None, "finished": None, "pgid": None,
                                      "killed_walltime": False}
                             for k in o["indices"]} if o["indices"] else {})}
        if rec["over_cap"]:
            rec["comment"] = ("asks %d cores, more than the local cap of %d: counted as the whole "
                              "cap, it runs alone" % (ncpus, cap))
        _save(spool, rec)
    _spawn_manager(spool, num, cwd, os.environ)
    sys.stdout.write(job_id + "\n")
    return 0


# ---------------------------------------------------------------------------
# the start rule
# ---------------------------------------------------------------------------

def _eff(rec, cap):
    """The cores one unit (a job, or an element) holds under the cap."""
    return min(int(rec["ncpus"]), cap)


def _units_holding(rec):
    """The units of `rec` granted or running (not finished)."""
    if rec["indices"]:
        return sum(1 for e in rec["elements"].values() if e["state"] == "R" or
                   (e["state"] == "Q" and e["granted"]))
    if rec["state"] == "R" or (rec["state"] == "Q" and rec["granted"]):
        return 1
    return 0


def _dep_status(spool, rec):
    """'ok', 'wait' or 'fail' of the record's dependencies."""
    for d in rec["depend"]:
        p = _parse_id(d)
        dep = _load(spool, p[0]) if p else None
        if dep is None:
            return "fail"
        if dep["state"] != "F":
            return "wait"
        if rec["depend_kind"] == "afterok" and not dep["indices"] and dep["exit_status"] != 0:
            return "fail"
    return "ok"


def _dispatch(spool, cap, now=None):
    """Under the lock: move every job not finished on by the start rule --
    W to Q at its time, a failed dependency ends its dependent unrun, and
    the units that may start are granted their cores, lowest job number
    first. The managers launch what is granted to their job."""
    now = time.time() if now is None else now
    recs = _active(spool)
    used = sum(_eff(r, cap) * _units_holding(r) for r in recs)
    for rec in recs:
        if rec["state"] == "F" or rec["deleted"] or rec["state"] == "H":
            continue
        changed = False
        if rec["exec_time"] and now < float(rec["exec_time"]):
            if rec["state"] != "W":
                rec["state"] = "W"
                _save(spool, rec)
            continue
        if rec["state"] == "W":
            rec["state"], changed = "Q", True
        if not rec["dep_ok"]:
            st = _dep_status(spool, rec)
            if st == "wait":
                if changed:
                    _save(spool, rec)
                continue
            if st == "fail":
                rec["state"], rec["exit_status"] = "F", UNRUN_EXIT
                rec["comment"] = ("dependency %s:%s did not finish with exit 0"
                                  % (rec["depend_kind"], ":".join(rec["depend"])))
                rec["started"] = rec["finished"] = now
                _save(spool, rec)
                continue
            rec["dep_ok"], changed = True, True
        e = _eff(rec, cap)
        if rec["indices"]:
            holding = _units_holding(rec)
            for k in rec["indices"]:
                el = rec["elements"][str(k)]
                if el["state"] != "Q" or el["granted"]:
                    continue
                if rec["array_limit"] is not None and holding >= rec["array_limit"]:
                    break
                if used + e > cap:
                    break
                el["granted"], changed = True, True
                used += e
                holding += 1
        elif rec["state"] == "Q" and not rec["granted"] and used + e <= cap:
            rec["granted"], changed = True, True
            used += e
        if changed:
            _save(spool, rec)
    return recs


def _granted_unlaunched(rec):
    if rec["state"] == "F" or rec["deleted"]:
        return False
    if rec["indices"]:
        return any(e["state"] == "Q" and e["granted"] for e in rec["elements"].values())
    return rec["state"] == "Q" and rec["granted"]


# ---------------------------------------------------------------------------
# the manager of one job
# ---------------------------------------------------------------------------

def _output_paths(rec, index):
    """(stdout path, stderr path or None) of a unit: -o with ^array_index^
    replaced by the element's index, else PBS Pro's default
    <workdir>/<name>.o<n>[.<index>]. For an array's own record (index None)
    the template, ^array_index^ kept."""
    num, cwd = rec["num"], rec["cwd"]
    if index is not None:
        sub = str(index)
    else:
        sub = "^array_index^" if rec["indices"] else ""
    suffix = "" if not sub else "." + sub
    if rec["out"]:
        out = rec["out"].replace("^array_index^", sub)
        out = out if os.path.isabs(out) else os.path.join(cwd, out)
    else:
        out = os.path.join(cwd, "%s.o%d%s" % (rec["name"], num, suffix))
    err = None
    if not rec["join"]:
        if rec.get("err"):
            err = rec["err"].replace("^array_index^", sub)
            err = err if os.path.isabs(err) else os.path.join(cwd, err)
        else:
            err = os.path.join(cwd, "%s.e%d%s" % (rec["name"], num, suffix))
    return out, err


def _open_log(path, spool, fallback):
    d = os.path.dirname(path)
    try:
        if d and not os.path.isdir(d):
            os.makedirs(d)
        return open(path, "wb"), None
    except OSError as exc:
        fb = os.path.join(spool, fallback)
        return open(fb, "wb"), "could not open %s (%s): wrote %s" % (path, exc, fb)


def _launch(spool, rec, index):
    """Start one unit: bash <script copy> [args] in its own process group."""
    env = dict(os.environ)
    env.pop(_WRAPPED_VAR, None)
    if rec.get("pythonpath") is None:
        env.pop("PYTHONPATH", None)
    else:
        env["PYTHONPATH"] = rec["pythonpath"]
    env.update(rec["vars"])
    if index is None:
        env["PBS_JOBID"] = rec["id"]
        env.pop("PBS_ARRAY_INDEX", None)
    else:
        env["PBS_JOBID"] = "%d[%d].%s" % (rec["num"], index, SERVER)
        env["PBS_ARRAY_INDEX"] = str(index)
    env["PBS_O_WORKDIR"] = rec["cwd"]
    env["NCPUS"] = str(rec["ncpus"])
    out, err = _output_paths(rec, index)
    tag = "%d%s" % (rec["num"], "" if index is None else "_%d" % index)
    fo, note = _open_log(out, spool, "jobs/%s.o" % tag)
    fe, note_e = (None, None) if err is None else _open_log(err, spool, "jobs/%s.e" % tag)
    try:
        proc = subprocess.Popen(["bash", rec["script"]] + list(rec["args"]), cwd=rec["cwd"],
                                env=env, stdin=subprocess.DEVNULL, stdout=fo,
                                stderr=subprocess.STDOUT if fe is None else fe,
                                start_new_session=True, close_fds=True)
    finally:
        fo.close()
        if fe is not None:
            fe.close()
    return proc, note or note_e


def _signal_group(pgid, sig):
    try:
        os.killpg(int(pgid), sig)
        return True
    except OSError:
        return False


def _end_group(pgid):
    """Kill what is left of a unit's process group; wait until it is gone."""
    if not _signal_group(pgid, signal.SIGKILL):
        return
    for _ in range(200):
        if not _signal_group(pgid, 0):
            return
        time.sleep(0.05)


def _code(rc):
    """A Popen return code as PBS Pro reports it (a signal s: 256 + s)."""
    return 256 - rc if rc < 0 else rc


def _finish_if_done(rec):
    """An array whose elements all ended is finished; its Exit_status the
    largest of its elements' (fake_pbs.py's model of davinci's record)."""
    if not rec["indices"] or rec["state"] == "F":
        return
    els = rec["elements"].values()
    if any(e["state"] in ("Q", "R") for e in els):
        return
    codes = [e["exit_status"] for e in els if e["exit_status"] is not None]
    rec["exit_status"] = WALLTIME_EXIT if rec["deleted"] else (max(codes) if codes else None)
    rec["state"], rec["finished"] = "F", time.time()


def _run_manager(spool, num):
    cap = _cap()
    procs = {}     # key ("" or str(index)) -> [Popen, start time, term sent at or None]
    need_dispatch = True
    while True:
        if need_dispatch or not procs:
            with _Lock(spool):
                recs = _dispatch(spool, cap)
                rec = _load(spool, num)
                if rec is None or (rec["state"] == "F" and not procs):
                    return 0
                changed = False
                # units launch in the order they were granted: a lower job
                # number granted and not yet launched goes first
                first = not any(r["num"] < num and _granted_unlaunched(r) for r in recs)
                keys = ([str(k) for k in rec["indices"]] if rec["indices"] else [""])
                for key in keys:
                    unit = rec["elements"][key] if key else rec
                    if not first or not (unit["state"] == "Q" and unit["granted"]) \
                            or rec["deleted"]:
                        continue
                    proc, note = _launch(spool, rec, int(key) if key else None)
                    now = time.time()
                    unit["state"], unit["started"], unit["pgid"] = "R", now, proc.pid
                    if note:
                        rec["comment"] = (rec["comment"] + "; " if rec["comment"] else "") + note
                    if key:
                        rec["state"] = "B"
                    if rec["started"] is None:
                        rec["started"] = now
                    procs[key] = [proc, now, None]
                    changed = True
                if changed:
                    _save(spool, rec)
                waiting = not first or (bool(rec["indices"]) and any(
                    e["state"] == "Q" for e in rec["elements"].values()))
            need_dispatch = waiting
        time.sleep(_POLL_S)
        limit = rec.get("walltime")
        ended = []
        for key, item in procs.items():
            proc, t0, term = item
            if proc.poll() is not None:
                ended.append(key)
                continue
            now = time.time()
            if limit is not None and term is None and now - t0 > limit:
                item[2] = now
                _signal_group(proc.pid, signal.SIGTERM)
                with _Lock(spool):
                    r = _load(spool, num)
                    (r["elements"][key] if key else r)["killed_walltime"] = True
                    _save(spool, r)
            elif term is not None and now - term > _TERM_GRACE_S:
                _signal_group(proc.pid, signal.SIGKILL)
        for key in ended:
            proc = procs.pop(key)[0]
            _end_group(proc.pid)                  # the leftovers of the unit
            with _Lock(spool):
                r = _load(spool, num)
                unit = r["elements"][key] if key else r
                code = _code(proc.returncode)
                if unit.get("killed_walltime"):
                    code = WALLTIME_EXIT
                    msg = "job killed: walltime %d exceeded limit %d" % (
                        int(time.time() - unit["started"]), int(r["walltime"]))
                    r["comment"] = msg if not r["comment"] else r["comment"] + "; " + msg
                elif r["deleted"]:
                    code = WALLTIME_EXIT
                unit["exit_status"], unit["finished"] = code, time.time()
                unit["state"] = "X" if key else "F"
                _finish_if_done(r)
                _save(spool, r)
                _dispatch(spool, cap)
            need_dispatch = True
        if not procs:
            need_dispatch = True


# ---------------------------------------------------------------------------
# qdel, qselect
# ---------------------------------------------------------------------------

def cmd_qdel(argv):
    spool = _spool()
    ids = []
    for a in argv:
        if a.startswith("-"):
            raise Refused("qdel: option %s is not supported by the local runner" % a)
        ids.append(a)
    if not ids:
        raise Refused("qdel: give a job id")
    rc, groups = 0, []
    for job_id in ids:
        p = _parse_id(job_id)
        if p is not None and p[1] is not None:
            raise Refused("qdel: %s: deleting one element of an array is not supported by "
                          "the local runner" % job_id)
    for job_id in ids:
        p = _parse_id(job_id)
        with _Lock(spool):
            rec = _load(spool, p[0]) if p else None
            if rec is None:
                sys.stderr.write("qdel: Unknown Job Id %s\n" % job_id)
                rc = 153
                continue
            if rec["state"] == "F":
                continue
            rec["deleted"] = True
            units = [rec] if not rec["indices"] else list(rec["elements"].values())
            running = [u for u in units if u["state"] == "R"]
            for el in rec["elements"].values():
                if el["state"] == "Q":           # never started: never will
                    el["state"], el["granted"] = "D", False
            if not running:
                if rec["started"] is None:
                    rec["exit_status"] = None
                    rec["comment"] = "Job deleted by user"
                else:                            # an array between its elements
                    rec["exit_status"] = WALLTIME_EXIT
                    rec["comment"] = "Job deleted by user (running)"
                rec["state"], rec["granted"], rec["finished"] = "F", False, time.time()
            else:
                rec["comment"] = "Job deleted by user (running)"
                groups += [u["pgid"] for u in running]
            _save(spool, rec)
            _dispatch(spool, _cap())
    # as PBS Pro: SIGTERM, then SIGKILL after a grace; the managers record 271
    for g in groups:
        _signal_group(g, signal.SIGTERM)
    end = time.time() + _TERM_GRACE_S
    while groups and time.time() < end:
        groups = [g for g in groups if _signal_group(g, 0)]
        time.sleep(0.05)
    for g in groups:
        _signal_group(g, signal.SIGKILL)
    return rc


def cmd_qselect(argv):
    spool = _spool()
    name, states, user, history, i = None, None, None, False, 0
    while i < len(argv):
        a = argv[i]
        if a in ("-N", "-s", "-u"):
            if i + 1 >= len(argv):
                raise Refused("qselect: option %s needs a value" % a)
            if a == "-N":
                name = argv[i + 1]
            elif a == "-s":
                states = argv[i + 1]
            else:
                user = argv[i + 1]
            i += 2
        elif a == "-x":
            history, i = True, i + 1
        else:
            raise Refused("qselect: %s is not supported by the local runner" % a)
    with _Lock(spool):
        recs = _all(spool) if history else _active(spool)
    for rec in recs:
        if name is not None and rec["name"] != name:
            continue
        if user is not None and rec["owner"] != user.split("@")[0]:
            continue
        if states is not None and rec["state"] not in states:
            continue
        if not history and rec["state"] in ("F", "X"):
            continue
        sys.stdout.write(rec["id"] + "\n")
    return 0


# ---------------------------------------------------------------------------
# qstat
# ---------------------------------------------------------------------------

def _hms(seconds):
    s = int(round(max(0.0, seconds)))
    return "%02d:%02d:%02d" % (s // 3600, (s % 3600) // 60, s % 60)


def _wrapped(key, value):
    """A `key = value` line wrapped as PBS Pro wraps long values."""
    parts = [value[i:i + 54] for i in range(0, len(value), 54)] or [""]
    return "    %s = %s" % (key, "\n\t".join(parts))


def _record_text(rec, index=None):
    """`qstat -x -f` of a job, or of one element of an array."""
    unit = rec if index is None else rec["elements"][str(index)]
    state = unit["state"]
    if index is not None and state == "D":
        state = "X"
    jid = rec["id"] if index is None else "%d[%d].%s" % (rec["num"], index, SERVER)
    lines = ["Job Id: %s" % jid,
             "    Job_Name = %s" % rec["name"],
             "    Job_Owner = %s@%s" % (rec["owner"], rec["host"])]
    if unit["started"]:
        end = unit["finished"] or time.time()
        lines.append("    resources_used.walltime = %s" % _hms(end - unit["started"]))
    lines += ["    job_state = %s" % state, "    queue = %s" % rec["queue"]]
    ran = (unit["pgid"] is not None if (index is not None or not rec["indices"])
           else any(e["pgid"] is not None for e in rec["elements"].values()))
    if ran:
        lines.append("    exec_host = %s/0*%d" % (rec["host"], int(rec["ncpus"])))
    if state in ("F", "X") and unit["exit_status"] is not None:
        lines.append("    Exit_status = %d" % unit["exit_status"])
    out, err = _output_paths(rec, index)
    lines.append(_wrapped("Output_Path", "%s:%s" % (rec["host"], out)))
    if err:
        lines.append(_wrapped("Error_Path", "%s:%s" % (rec["host"], err)))
    lines.append("    Join_Path = %s" % ("oe" if rec["join"] else "n"))
    if rec.get("keep"):
        lines.append("    Keep_Files = %s" % rec["keep"])
    if rec.get("shell"):
        lines.append("    Shell_Path_List = %s" % rec["shell"])
    lines.append("    Resource_List.ncpus = %d" % int(rec["ncpus"]))
    if rec["select"]:
        lines.append("    Resource_List.select = %s" % rec["select"])
    if rec["walltime_text"]:
        lines.append("    Resource_List.walltime = %s" % rec["walltime_text"])
    if rec["held"]:
        lines.append("    Hold_Types = u")
    if rec["exec_time"]:
        lines.append("    Execution_Time = %s" % time.ctime(float(rec["exec_time"])))
    if rec["depend"]:
        lines.append("    depend = %s:%s" % (rec["depend_kind"], ":".join(rec["depend"])))
    if rec["indices"] and index is None:
        els = list(rec["elements"].values())
        q = sum(1 for e in els if e["state"] == "Q")
        r = sum(1 for e in els if e["state"] == "R")
        f = sum(1 for e in els if e["state"] in ("X", "D"))
        lines.append("    array = True")
        lines.append("    array_indices_submitted = %s" % rec["array_spec"])
        lines.append("    array_state_count = Queued:%d Running:%d Exiting:0 Expired:0 "
                     "Finished:%d" % (q, r, f))
    if rec["comment"]:
        lines.append(_wrapped("comment", rec["comment"]))
    if rec["vars"]:
        lines.append(_wrapped("Variable_List",
                              ",".join("%s=%s" % kv for kv in sorted(rec["vars"].items()))))
    return "\n".join(lines) + "\n"


def _qstat_user(spool, user):
    """`qstat -u <user>`: the user's jobs not finished, one line each, under
    the two-line header PBS Pro's qstat prints."""
    lines = ["%-17s %-16s %-16s  %-8s %s %s" % ("Job id", "Name", "User", "Time Use", "S", "Queue"),
             "%s  %s %s  %s %s %s" % ("-" * 16, "-" * 16, "-" * 16, "-" * 8, "-", "-" * 5)]
    with _Lock(spool):
        recs = _active(spool)
    for rec in recs:
        if rec["owner"] != user.split("@")[0] or rec["state"] == "F":
            continue
        used = _hms(time.time() - rec["started"]) if rec["started"] else "0"
        lines.append("%-17s %-16s %-16s  %8s %s %s" % (rec["id"][:17], rec["name"][:16],
                                                        rec["owner"][:16], used, rec["state"],
                                                        rec["queue"]))
    sys.stdout.write("\n".join(lines) + "\n")
    return 0


def cmd_qstat(argv):
    spool = _spool()
    ids, flags, user, i = [], set(), None, 0
    while i < len(argv):
        a = argv[i]
        if a == "-u":
            if i + 1 >= len(argv):
                raise Refused("qstat: option -u needs a user")
            user, i = argv[i + 1], i + 2
            continue
        if a.startswith("-"):
            for ch in a[1:]:
                if ch not in "xf":
                    raise Refused("qstat: option %s is not supported by the local runner "
                                  "(qstat -x -f <id>, qstat -u <user>)" % a)
                flags.add(ch)
        else:
            ids.append(a)
        i += 1
    if user is not None:
        if ids or flags:
            raise Refused("qstat: the local runner answers `qstat -u <user>` alone")
        return _qstat_user(spool, user)
    if "f" not in flags or not ids:
        raise Refused("qstat: the local runner answers `qstat -x -f <id>` or "
                      "`qstat -u <user>` only")
    rc, texts = 0, []
    with _Lock(spool):
        for job_id in ids:
            p = _parse_id(job_id)
            rec = _load(spool, p[0]) if p else None
            if rec is not None and p[1] is not None and (
                    not rec["indices"] or str(p[1]) not in rec["elements"]):
                rec = None
            if rec is None:
                sys.stderr.write("qstat: Unknown Job Id %s\n" % job_id)
                rc = 153
                continue
            if rec["state"] == "F" and "x" not in flags:
                # as PBS Pro: a finished job is history, shown with -x only
                sys.stderr.write("qstat: %s Job has finished, use -x or -H to obtain "
                                 "historical job information\n" % job_id)
                rc = rc or 35
                continue
            texts.append(_record_text(rec, p[1]))
    if texts:
        sys.stdout.write("\n".join(texts))
    return rc


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main(argv):
    """`<command> <its arguments>`; the module runs as `python3 -m
    sbitool.runner_local`. Returns the exit status."""
    argv = list(argv)
    if not argv:
        sys.stderr.write("runner_local: qsub ... | qstat -x -f <id> | qselect ... | qdel <id>\n")
        return 2
    cmd, rest = argv[0], argv[1:]
    try:
        if cmd == "_run":
            os.environ[SPOOL_VAR] = rest[0]
            return _run_manager(_spool(), int(rest[1]))
        fn = {"qsub": cmd_qsub, "qstat": cmd_qstat, "qselect": cmd_qselect,
              "qdel": cmd_qdel}.get(cmd)
        if fn is None:
            sys.stderr.write("runner_local: unknown command %s (qsub, qstat, qselect, qdel)\n"
                             % cmd)
            return 2
        return fn(rest)
    except Refused as exc:
        sys.stderr.write("%s\n" % exc)
        return 2
    except Invalid as exc:
        sys.stderr.write("%s\n" % exc)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
