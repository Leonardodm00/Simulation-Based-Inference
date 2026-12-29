"""Block E5: the pipeline from the tool (specs/SPEC.md block E5; D-335,
D-336): the search, the training and what follows them started on this
computer, followed, stopped, handed to a cluster as a folder, and their model
brought back.

The tool trains with the pipeline's own code: this module starts, reads and
stops hpc/pipeline through its entry point (blocks 55 and 56) and computes
nothing of its own. It never connects to a cluster.

Files, all in the project's folder
    config/pipeline.json            the pipeline's configuration (block 95)
    logs/pipeline/<UTC stamp>/      one per start, the run's `out_dir`: block
                                    55's report.json and stage logs, and
                                    pipeline.json, the configuration as it
                                    was at that start (`load` finds it there)
    logs/pipeline/local_scheduler/  the local runner's spool, ONE for the
                                    project: the pipeline's state names its
                                    jobs by number, and a spool that began
                                    again at 1 would answer for other jobs
    logs/pipeline/running.json      the detached run: {"route", "pid",
                                    "started_utc", "out_dir", "until", "cores"}
    exports/<dataset>_<ensemble>.sbibundle    a model `load` exported
The pipeline itself writes where its configuration says (paths.*).

How a detached run is found again. `start` opens running.json, takes an
exclusive flock on it and starts `python3 -m sbitool run ... --local --follow`
in its own session with that open file: the lock belongs to the open file, so
it lasts exactly as long as that process, whatever becomes of the server, and
a process number used again is never taken for it. Beside it the pipeline's
own lock (<work_root>/pipeline.lock) says whether a sequencer ticks, also one
that the tool did not start.

The pipeline's state is read in a process of its own (`_inspect`): its modules
have names (config, state, stages) that others in the server use too.

Pure ASCII, LF only.
"""

import argparse
import calendar
import fcntl
import glob
import hashlib
import json
import math
import os
import re
import shlex
import shutil
import signal
import socket
import statistics
import subprocess
import sys
import threading
import time
import zipfile

from sbitool import _sources, results, runner_local
from sbitool import progress as PG
from sbitool import run as RUN
from sbitool.problems import Refusal, problem

ROUTES = ("local", "cluster")
UNTIL = ("dry", "chain")            # the package's own smoke suites are not a user's run
NOT_RUN, RUNNING, DONE, FAILED = "not run", "running", "done", "failed"

CONFIG_FILE = ("config", "pipeline.json")
RUNS_DIR = ("logs", "pipeline")
SPOOL, RUNNING_FILE, CONFIG_COPY = "local_scheduler", "running.json", "pipeline.json"
COMMANDS_FILE = "COMMANDS.txt"
EVAL_SUFFIX = "_rec_eval.json"      # the pipeline's name: <dataset>_rec_eval.json
STATE_FILE, WORK_ROOT = "state.json", "work_root"

PIPELINE_DIR = os.path.join(_sources.REPO, "hpc", "pipeline")
ENTRY = "hpc/pipeline/run_pipeline.sh"
EVALUATION = "hpc/pipeline/evaluation/submit_rec_eval.sh"

START_WAIT_S = 120.0                # `start` waits at most this for the sequencer to tick
STOP_WAIT_S = 30.0                  # `stop` waits at most this for it to end
POLL_S = 0.25
LOCK_TRIES = 8                      # a reader holds running.json's lock for an instant
HEARTBEAT_S = 600.0                 # the pipeline's own limit (PIPELINE_HEARTBEAT_QUIET_S)
# the folders the pipeline makes itself; every other path of its schema must be there
OUTPUT_PATHS = ("paths.work_root", "paths.banks_root", "paths.runs_root", "paths.tune_root",
                "real.extract_root", "sim.out_root")

NAME = "Search and training"
ADVICE = "The cluster is the recommended place for the search and the training"


class PipelineRefused(Refusal):
    """Anything block E5 refuses (a problems.Refusal)."""


# ------------------------------------------------------------------ small helpers
def _now_utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _epoch(utc):
    return calendar.timegm(time.strptime(utc, "%Y-%m-%dT%H:%M:%SZ"))


def _read_json(path):
    """The JSON object of `path`, or None (absent, being written, not one)."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _read_text(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def default_cores():
    """Every core of this computer but one, at least 1."""
    return max(1, (os.cpu_count() or 1) - 1)


def duration(seconds):
    """'45 s', '12 min', '3 h 20 min', '2 d 4 h'."""
    s = int(round(seconds))
    if s < 60:
        return "%d s" % s
    m = int(round(s / 60.0))
    if m < 60:
        return "%d min" % m
    h, m = divmod(m, 60)
    if h < 24:
        return "%d h %d min" % (h, m) if m else "%d h" % h
    return "%d d %d h" % divmod(h, 24)


def config_path(project):
    """config/pipeline.json of the project; None when it is not there."""
    path = project.path_for(*CONFIG_FILE)
    return path if os.path.isfile(path) else None


def _runs_dir(project, *parts, parents=False):
    return project.path_for(*(RUNS_DIR + parts), parents=parents)


# ------------------------------------------------------------------ the pipeline's own reading
# These functions run in the process `_inspect` starts, where the names config,
# pipeline, stages and state are hpc/pipeline's.

def _alive(lock_file, state_dir, PL):
    """The pipeline's lock as {"holder", "host", "since_utc", "pid", "here",
    "alive"}, or None. A pid of this computer is asked for; any other holder
    counts as alive while the state was written within HEARTBEAT_S."""
    lock = PL.read_lock(os.path.dirname(lock_file))
    if lock is None:
        return None
    holder, host = lock
    tokens = _read_text(lock_file).split()
    num = holder[4:] if holder.startswith("pid:") else holder
    pid = int(num) if num.isdigit() else None
    here = pid is not None and host == socket.gethostname()
    if here:
        alive = PL._pid_alive(pid)
    else:
        try:
            alive = time.time() - os.stat(os.path.join(state_dir, STATE_FILE)).st_mtime \
                < HEARTBEAT_S
        except OSError:
            alive = True
    return {"holder": holder, "host": host, "pid": pid, "here": here, "alive": alive,
            "since_utc": tokens[2] if len(tokens) > 2 else None}


def _ledger(view):
    """[(status, nll or None)] of the search's trial records, one file each
    (the files the pipeline's stages/search.py completed_trials reads)."""
    d = view.data
    folder = os.path.join(d["paths"]["tune_root"], d["search"]["campaign"], "trials")
    out = []
    for path in sorted(glob.glob(os.path.join(glob.escape(folder), "*.json"))):
        rec = _read_json(path)
        if rec is None:
            continue
        nll = rec.get("nll")
        ok = isinstance(nll, (int, float)) and not isinstance(nll, bool) and math.isfinite(nll)
        out.append([str(rec.get("status", "ok")), float(nll) if ok else None])
    return out


def _counts(C, cfg, graph, views):
    """What the configuration says the run will do."""
    d, s, b = cfg.data, cfg.data["search"], cfg.data["best_fit"]
    rounds = [s["n_initial_points"]] + [s["trials_per_round"]] * s["gp_rounds"]
    sims = None
    if C.is_synthetic(d):
        q = d["synthetic"]
        sims = q["sim"]["n_theta"] * q["sim"]["n_windows"] * q["builder"]["wells_per_donor"]
    return {"rounds": rounds, "searches": len(views), "simulations": sims,
            "best_fits": sum(1 for g in graph if g.name.startswith("best_fit")),
            "members": len(b["member_seeds"]),
            "trial": {k: s["trial"][k] for k in ("epochs", "passes", "ncpus")},
            "best_fit": {k: b[k] for k in ("epochs", "passes", "ncpus")},
            "max_concurrent": s["max_concurrent_trials"],
            "stage_cores": d["resources"]["max_cores"] - d["driver"]["ncpus"]}


def _inspect_here(path, state_dir=None):
    """The whole reading of a configuration and of its run's state, as JSON
    data. {"problems": [...]} alone when the pipeline refuses the file."""
    sys.path.insert(0, PIPELINE_DIR)
    import config as C
    import pipeline as PL
    import stages as S
    from stages import runs
    from state import State
    try:
        cfg = C.load_config(path, synthetic_ok=True)
    except C.ConfigError as exc:
        return {"problems": exc.problems}
    d = cfg.data
    work_root = d["paths"]["work_root"]
    state_dir = state_dir or work_root
    out = {"problems": [], "dataset": d["dataset"], "sha256": cfg.sha256, "work_root": work_root,
           "sbi_dir": d["paths"]["sbi_dir"], "envs": d["envs"],
           "poll_seconds": d["driver"]["poll_seconds"], "state": None, "state_problem": None}
    schema = C.SCHEMA_SYNTHETIC if C.is_synthetic(d) else C.SCHEMA
    out["paths"] = {k: cfg.get(k) for k, kind in schema
                    if kind.startswith("abspath") and cfg.get(k) is not None}
    graph = S.topological_order(S.default_graph(cfg))
    views = runs.search_views(cfg)
    out["counts"] = _counts(C, cfg, graph, views)
    state = None
    try:
        state = State.load(state_dir)
    except ValueError as exc:
        out["state_problem"] = str(exc)
    if state is not None:
        out["state"] = {k: state.data.get(k) for k in ("config_sha256", "host", "started_utc",
                                                       "updated_utc")}
    out["lock"] = _alive(os.path.join(state_dir, PL.LOCK_FILE), state_dir, PL)
    out["stages"] = []
    for g in graph:
        st = (state.data["stages"].get(g.name) if state is not None else None) or {}
        there, why = (False, "") if st.get("status") in ("done", "skipped") else g.is_done(cfg)
        out["stages"].append({
            "name": g.name, "status": st.get("status", "pending"), "there": bool(there),
            "why": why, "note": st.get("note") or st.get("waiting_note") or "",
            "phase": (st.get("sub") or {}).get("phase"),
            "n_rows": ((st.get("sub") or {}).get("identity") or {}).get("n_rows"),
            "jobs": [{k: j.get(k) for k in ("id", "role", "finished", "exit_status", "walltime_s")}
                     for j in st.get("jobs", [])]})
    out["searches"] = [{"name": n, "stage": "search" if n is None else "search_" + n,
                        "trials": _ledger(v)} for n, v in views]
    return out


# ------------------------------------------------------------------ reading a run
def _inspect(path, state_dir=None):
    """`_inspect_here` in a process of its own."""
    argv = [sys.executable, "-B", "-m", "sbitool.pipeline_run", "_inspect", path]
    proc = subprocess.run(argv + ([state_dir] if state_dir else []), cwd=_sources.REPO,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, encoding="utf-8")
    if proc.returncode != 0:
        lines = proc.stderr.strip().splitlines() or ["no message"]
        raise PipelineRefused(NAME, "The pipeline's state cannot be read", lines[-1])
    return json.loads(proc.stdout)


def _held_file(project):
    """The tool's detached run: the content of running.json while its process
    holds the lock ({} before it is written), or None."""
    path = _runs_dir(project, RUNNING_FILE)
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return None
    try:
        fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        return None
    except BlockingIOError:
        return _read_json(path) or {}
    finally:
        os.close(fd)


def _out_dirs(project):
    """The folders of the project's runs, oldest first (their names are UTC stamps)."""
    root = _runs_dir(project)
    if not os.path.isdir(root):
        return []
    return [os.path.join(root, n) for n in sorted(os.listdir(root))
            if n != SPOOL and os.path.isdir(os.path.join(root, n))]


def _last_report(project):
    for d in reversed(_out_dirs(project)):
        rep = _read_json(os.path.join(d, RUN.REPORT_FILE))
        if rep is not None:
            return rep
    return None


def _out_dir_of(project, pid):
    """The run whose sequencer is process `pid`, or None."""
    for d in reversed(_out_dirs(project)):
        if _read_text(os.path.join(d, RUN.PID_FILE)).strip() == str(pid):
            return d
    return None


def _running(project, info):
    """describe's `running`: the tool's detached process, else a sequencer
    that holds the pipeline's lock, else None."""
    own = _held_file(project)
    if own is not None:
        return {"route": own.get("route", "local"), "pid": own.get("pid"),
                "started_utc": own.get("started_utc"), "out_dir": own.get("out_dir")}
    lock = (info or {}).get("lock")
    if lock is None or not lock["alive"]:
        return None
    return {"route": "local" if lock["here"] else "cluster",
            "pid": lock["pid"] if lock["here"] else None, "started_utc": lock["since_utc"],
            "out_dir": _out_dir_of(project, lock["pid"]) if lock["here"] else None}


def _scheduler(project, command, *args):
    """The output of one of the local runner's commands on the project's
    spool; "" when the runner was never used."""
    spool = _runs_dir(project, SPOOL)
    exe = os.path.join(spool, "bin", command)
    if not os.path.isfile(exe):
        return ""
    env = dict(os.environ, **runner_local.environment(os.path.dirname(exe), spool))
    return subprocess.run([exe] + list(args), env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          encoding="utf-8").stdout


def _stage_state(row, ticking, live):
    """(state, detail) of one stage. `ticking`: a sequencer runs; `live`: the
    ids of the local runner's jobs that have not ended."""
    status, jobs = row["status"], row["jobs"]
    if status in ("done", "skipped"):
        return DONE, row["note"]
    if status == "failed":
        return FAILED, row["note"]
    if status == "running":
        if ticking:
            return RUNNING, "Phase: %s." % row["phase"] if row["phase"] else ""
        n = sum(1 for j in jobs if j["id"] in live)
        if n:
            return RUNNING, "The run was stopped; %d job%s still to end." % (
                n, "" if n == 1 else "s")
        return NOT_RUN, "Stopped half way. A new start goes on from here."
    if row["there"]:
        return DONE, "Already there: %s" % row["why"]
    return NOT_RUN, row["note"]


def _search_of(info):
    """({trials_done, trials_total, best} or None, {stage: its sentence}).
    A trial is done when it has its record, whatever its status; best: the
    smallest negative log-likelihood of an ok trial, nats per simulated
    window of the search's report split (the pipeline's own ranking)."""
    per = sum(info["counts"]["rounds"])
    status = {s["name"]: s["status"] for s in info["stages"]}
    texts, done, values = {}, 0, []
    started = False
    for q in info["searches"]:
        ok = [v for st, v in q["trials"] if st == "ok" and v is not None]
        n = len(q["trials"])
        started = started or n > 0 or status.get(q["stage"], "pending") != "pending"
        if n:
            texts[q["stage"]] = "%d of %d trials" % (n, per) + (
                ", best %.4g nats per window." % min(ok) if ok else ".")
        done, values = done + n, values + ok
    return ({"trials_done": done, "trials_total": per * len(info["searches"]),
             "best": min(values) if values else None} if started else None), texts


def _model(project):
    """{found, path, exported_utc} of the project's model file; the date from
    its manifest (the file is not checked here: `load` and block 80 do)."""
    m = project.describe(list_sources=False)["model"]
    made = None
    if m["found"]:
        try:
            with zipfile.ZipFile(m["path"]) as zf:
                made = json.loads(zf.read("manifest.json").decode("utf-8")).get("created")
        except (OSError, KeyError, ValueError, zipfile.BadZipFile):
            made = None
    return {"found": m["found"], "path": m["path"], "exported_utc": made}


def _described(project, info, cfg):
    run = _running(project, info)
    out = {"config": cfg, "work_root": (info or {}).get("work_root"), "stages": [],
           "search": None, "running": run, "model": _model(project),
           "last_report": _last_report(project)}
    if not info or info["problems"]:
        return out
    lock = info["lock"]
    ticking = lock is not None and lock["alive"]
    halted = not ticking and any(s["status"] == "running" for s in info["stages"])
    live = set(_scheduler(project, "qselect").split()) if halted else set()
    out["search"], texts = _search_of(info)
    for row in info["stages"]:
        state, detail = _stage_state(row, ticking, live)
        out["stages"].append({
            "name": row["name"], "state": state,
            "jobs_done": sum(1 for j in row["jobs"] if j["finished"]),
            "jobs_total": len(row["jobs"]),
            "detail": " ".join(t for t in (texts.get(row["name"]), detail) if t)})
    return out


def describe(project):
    """Where the project's search and training stand; nothing is started.

    {"config": path or None, "work_root", "stages": [{"name", "state" (NOT_RUN,
    RUNNING, DONE, FAILED), "jobs_done", "jobs_total" (the jobs submitted so
    far), "detail"}] in the pipeline's order, "search": {"trials_done",
    "trials_total", "best"} over every search or None before the first,
    "running": {"route", "pid", "started_utc", "out_dir"} or None, "model":
    {"found", "path", "exported_utc"}, "last_report": block 55's report of the
    last start, or None}. `stages` is [] without a configuration, and with one
    that the pipeline refuses (`problems` says why)."""
    cfg = config_path(project)
    return _described(project, None if cfg is None else _inspect(cfg), cfg)


def progress_record(desc, started_utc=None):
    """Block 71's progress record of a `describe`."""
    rows = desc["stages"]
    k = next((i for i, s in enumerate(rows) if s["state"] == RUNNING),
             min(sum(s["state"] == DONE for s in rows), len(rows) - 1)) if rows else None
    row = None if k is None else rows[k]
    done, total = (0, None) if row is None else (row["jobs_done"], row["jobs_total"] or None)
    search = desc["search"]
    if row is not None and row["name"].startswith("search") and search:
        done, total = search["trials_done"], search["trials_total"]
    t0 = started_utc or (desc["running"] or {}).get("started_utc")
    values = ("pipeline", None if row is None else row["name"], 0 if k is None else k + 1,
              len(rows), done, total, False,
              0.0 if t0 is None else max(0.0, time.time() - _epoch(t0)), None,
              {"search": search, "text": "" if row is None else row["detail"]})
    return dict(zip(PG.RECORD_KEYS, values))


# ------------------------------------------------------------------ the estimate
def _walltimes(info, prefix):
    """The wall times (s) of the finished jobs whose role starts with `prefix`."""
    return [j["walltime_s"] for s in info["stages"] for j in s["jobs"]
            if (j["role"] or "").startswith(prefix) and j["finished"] and j["exit_status"] == 0
            and j["walltime_s"]]


def _seconds(info, cores):
    """(seconds, None) or (None, why): the search and the training on `cores`
    cores, from the median time of a trial that an earlier run recorded.

    With a the jobs that fit at once and t the median job time, a round of n
    trials takes ceil(n / a) t and a best fit of M members ceil(M / a) t_m;
    the searches and the best fits are added, as if one followed the other.
    Without a finished member, t_m is t times the ratio of the passes over
    the training rows. The banks' stages are not in it."""
    c, st = info["counts"], info["state"]
    if st is None:
        return None, "No earlier run of this project recorded the time of a trial."
    if st["host"] != socket.gethostname():
        return None, "The earlier run was on another computer (%s)." % st["host"]
    if st["config_sha256"] != info["sha256"]:
        return None, "The configuration changed since the earlier run."
    trial, member = _walltimes(info, "trial "), _walltimes(info, "member ")
    if not trial:
        return None, "The earlier run finished no trial."
    room = min(cores, c["stage_cores"])

    def at_once(ncpus):
        return max(1, room // ncpus)
    t = statistics.median(trial)
    t_m = statistics.median(member) if member else \
        t * c["best_fit"]["passes"] / c["trial"]["passes"]
    a, b = min(c["max_concurrent"], at_once(c["trial"]["ncpus"])), at_once(c["best_fit"]["ncpus"])
    return float(c["searches"] * sum(math.ceil(n / a) for n in c["rounds"]) * t
                 + c["best_fits"] * math.ceil(c["members"] / b) * t_m), None


def _estimate(info, cores):
    c = info["counts"]
    trials = c["searches"] * sum(c["rounds"])
    n_rows = next((s["n_rows"] for s in info["stages"] if s["n_rows"]), None)
    seconds, why = _seconds(info, cores)
    return {"trials": trials,
            "epochs": trials * c["trial"]["epochs"]
            + c["best_fits"] * c["members"] * c["best_fit"]["epochs"],
            "simulations": c["simulations"] if c["simulations"] is not None else n_rows,
            "cores": cores, "seconds": seconds, "why_none": why}


def estimate(project):
    """What the run will do and, when known, how long it takes here.

    {"trials": of every search, "epochs": of every trial and every member of
    every best fit, at most (a training may stop early), "simulations": the
    simulated windows (a recorded data set's configuration does not say: the
    count of its bank once a search has read it, else None), "cores": what
    `start` uses, "seconds": of the search and the training or None,
    "why_none": the reason, or None}."""
    cores = default_cores()
    cfg = config_path(project)
    info = None if cfg is None else _inspect(cfg)
    if info is None or info["problems"]:
        return {"trials": None, "epochs": None, "simulations": None, "cores": cores,
                "seconds": None, "why_none": "The project has no pipeline file."
                if info is None else "The pipeline refuses the project's pipeline file."}
    return _estimate(info, cores)


# ------------------------------------------------------------------ the problems
def _check_route(route):
    if route not in ROUTES:
        raise PipelineRefused(NAME, "Route: %s is not one of %s" % (route, ", ".join(ROUTES)),
                              "The search and the training run on this computer or on a cluster.",
                              key="route")


def _path_problems(info):
    """The paths of the configuration that are not on this computer. A folder
    the pipeline makes itself needs an existing folder above it, other than
    the root, where it may write."""
    out = []
    for key, path in info["paths"].items():
        if os.path.exists(path):
            continue
        if key in OUTPUT_PATHS:
            up = os.path.dirname(path)
            while not os.path.exists(up):
                up = os.path.dirname(up)
            if up != os.path.dirname(up) and os.access(up, os.W_OK):
                continue
            what = "The pipeline cannot make this folder here."
        else:
            what = "The pipeline reads it."
        out.append(problem("Paths", "%s: %s does not exist" % (key, path),
                           what + " Change the path in the pipeline file, or use the cluster.",
                           key=key))
    return out


def _search_problems(project):
    """The saved search's problems, by the pipeline's own check (block 95)."""
    from sbitool import builder
    try:
        saved = builder.read_search(project)
        if saved is None:
            return []
        out = builder.validate_search(project, saved["block"])
    except Refusal as exc:
        return exc.problems or [exc.as_problem()]
    if saved["pipeline_current"] is False:
        out = out + [problem("Pipeline file", "The saved search is newer than the pipeline file",
                             "The run follows the pipeline file. Write it again to use the "
                             "saved search.", key="search", severity="advise")]
    return out


def _advice(est):
    """D-336: advice, never a refusal."""
    here = ("About %s on %d core%s of this computer." % (
        duration(est["seconds"]), est["cores"], "" if est["cores"] == 1 else "s")
        if est["seconds"] is not None else "Time on this computer: not known. " + est["why_none"])
    return problem(ADVICE, "%d trials, at most %d epochs" % (est["trials"], est["epochs"]),
                   here + " You can start it here, or write the folder for the cluster.",
                   key="route", severity="advise",
                   values={k: est[k] for k in ("trials", "epochs", "cores", "seconds")})


def _lock_problem(run, route):
    where = "on this computer" if run["route"] == "local" else "elsewhere"
    return problem("A run is in progress", "Started %s %s" % (run["started_utc"] or "earlier",
                                                              where),
                   "Wait for its end, or stop it first.",
                   severity="refuse" if route == "local" else "advise")


def _problems(project, route, cfg, info):
    if cfg is None:
        return [problem("Pipeline file", "the project has no pipeline file",
                        "Save a search in the Builder and write the pipeline file.",
                        key="config")]
    out = [problem("Pipeline file", line, "The pipeline refuses this configuration.",
                   key=line.split(":")[0]) for line in info["problems"]]
    out += _search_problems(project)
    run = _running(project, info)
    if run is not None:
        out.append(_lock_problem(run, route))
    if info["problems"]:
        return out
    if info["state_problem"]:
        out.append(problem(NAME, "The pipeline's state cannot be read", info["state_problem"]))
    if route == "cluster":
        return out
    out += _path_problems(info)
    for s in info["stages"]:
        if s["status"] == "failed":
            out.append(problem("A stage failed", "%s: %s" % (s["name"], s["note"] or "no reason"),
                               "The pipeline stops at this stage until it is told to try it "
                               "again: run_pipeline.sh with --retry %s." % s["name"],
                               severity="advise"))
    return out + [_advice(_estimate(info, default_cores()))]


def problems(project, route="local"):
    """The engine's problems for a run by `route` ("local" or "cluster"). The
    paths are looked for on this computer, so only for "local"."""
    _check_route(route)
    cfg = config_path(project)
    return _problems(project, route, cfg, None if cfg is None else _inspect(cfg))


def _refuse_first(probs, ignore=()):
    bad = [p for p in probs if p["severity"] == "refuse" and p["name"] not in ignore]
    if bad:
        p = bad[0]
        raise PipelineRefused(p["name"], p["line"], p["what"], key=p["key"], problems=probs)


# ------------------------------------------------------------------ start
def _environment():
    """This process's environment for the pipeline's entry point: this Python
    first on PATH, and the conda activation skipped where there is no conda
    (the tool's own environment then trains)."""
    env = dict(os.environ)
    if "SKIP_CONDA" not in env and shutil.which("conda") is None:
        env["SKIP_CONDA"] = "1"
    if env.get("SKIP_CONDA") == "1":
        env["PATH"] = os.path.dirname(sys.executable) + os.pathsep + env.get("PATH", "")
    return env


def _take(project):
    """running.json opened with its lock held, emptied; refused when a run
    holds it."""
    path = _runs_dir(project, RUNNING_FILE, parents=True)
    fh = open(path, "a", encoding="ascii")
    for _ in range(LOCK_TRIES):
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fh.truncate(0)
            return fh
        except BlockingIOError:
            time.sleep(0.05)
    fh.close()
    raise PipelineRefused("A run is in progress", "this project's run has not ended",
                          "Wait for its end, or stop it first.")


def _new_out_dir(project):
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    for k in range(100):
        path = _runs_dir(project, stamp + ("" if k == 0 else "_%02d" % k), parents=True)
        try:
            os.mkdir(path)
            return path
        except FileExistsError:
            continue
    raise PipelineRefused(NAME, "%s exists already" % path, "Start again in a second.")


def _launch(project, cfg, poll_seconds, until, cores):
    """The detached process (block 55's command); returns running.json's
    content. The process keeps the lock's open file; its children do not."""
    with _take(project) as fh:
        out_dir = _new_out_dir(project)
        shutil.copyfile(cfg, os.path.join(out_dir, CONFIG_COPY))
        argv = [sys.executable, "-m", "sbitool", "run", cfg, "--out", out_dir, "--local",
                "--cores", str(cores), "--spool", _runs_dir(project, SPOOL), "--skip", "smoke",
                "--until", until, "--follow", "--", "--poll-seconds", str(poll_seconds)]
        with open(os.path.join(out_dir, "run.log"), "wb") as log:
            proc = subprocess.Popen(argv, cwd=_sources.REPO, env=_environment(),
                                    stdin=subprocess.DEVNULL, stdout=log,
                                    stderr=subprocess.STDOUT, start_new_session=True,
                                    pass_fds=(fh.fileno(),))
        rec = {"route": "local", "pid": proc.pid, "started_utc": _now_utc(), "out_dir": out_dir,
               "until": until, "cores": cores}
        fh.write(json.dumps(rec, indent=1) + "\n")
    # while this server lives, it takes its child's exit status
    threading.Thread(target=proc.wait, name="sbitool-pipeline-run", daemon=True).start()
    return rec


def _failure(out_dir):
    """(line, what) of the stage that failed in the run's report, or None."""
    rep = _read_json(os.path.join(out_dir, RUN.REPORT_FILE)) or {}
    bad = next((s for s in rep.get("stages", ()) if s["result"] == "FAIL"), None)
    if bad is None:
        return None
    text = _read_text(bad["log"])
    said = RUN.refuse_lines(text) or [ln for ln in text.splitlines()
                                      if re.search(r"\b(STOP|ABORT):", ln)]
    line = re.sub(r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d ", "", said[0].strip()) if said else \
        bad["detail"]
    return line, "The pipeline did not start. Its messages: %s" % bad["log"]


def start(project, route="local", until="chain", cores=None, progress=None):
    """Starts the pipeline on this computer in a process that survives this
    one, and returns `describe`'s `running` for it.

    until  "chain" (the dry run, then the whole pipeline) or "dry" (the dry
           run alone: what would run and what is refused; it trains nothing)
    cores  the most the jobs hold at once; None: default_cores()

    The answer comes when the sequencer ticks (or the run has already ended),
    after at most START_WAIT_S; a refusal of the pipeline in that time is
    raised here, its text in the run's logs. From then on `describe` follows
    the run. An earlier run is gone on with, not begun again: that is the
    pipeline's rule."""
    _check_route(route)
    if route != "local":
        raise PipelineRefused(NAME, "The tool does not connect to a cluster",
                              "Write the folder for the cluster, copy it there and run its "
                              "commands.", key="route")
    if until not in UNTIL:
        raise PipelineRefused(NAME, "Until: %s is not one of %s" % (until, ", ".join(UNTIL)),
                              "Run the dry run alone, or the whole pipeline.", key="until")
    cores = default_cores() if cores is None else cores
    if isinstance(cores, bool) or not isinstance(cores, int) or cores < 1:
        raise PipelineRefused(NAME, "Cores: %r is not a whole number of at least 1" % (cores,),
                              "Give the number of cores the run may use.", key="cores")
    cfg = config_path(project)
    info = None if cfg is None else _inspect(cfg)
    _refuse_first(_problems(project, route, cfg, info))
    rec = _launch(project, cfg, info["poll_seconds"], until, cores)
    t_end = time.monotonic() + START_WAIT_S
    while time.monotonic() < t_end:
        ended = _held_file(project) is None
        bad = _failure(rec["out_dir"])
        if bad is not None:
            raise PipelineRefused("The pipeline", bad[0], bad[1])
        now = _inspect(cfg)
        if progress is not None:
            progress(progress_record(_described(project, now, cfg), rec["started_utc"]))
        lock = now.get("lock")
        if ended or (until == "chain" and lock is not None and lock["alive"]):
            break
        time.sleep(POLL_S)
    return {k: rec[k] for k in ("route", "pid", "started_utc", "out_dir")}


# ------------------------------------------------------------------ stop
def _until(test, wait_s):
    """test() asked until it is true, at most `wait_s` seconds; its last answer."""
    t_end = time.monotonic() + wait_s
    while True:
        got = test()
        if got or time.monotonic() >= t_end:
            return got
        time.sleep(POLL_S)


def _end_before_the_chain(project, own):
    """Ends the tool's own detached process while it has not started a
    sequencer (its dry run runs in its process group). The number is that of
    a process that holds running.json's lock, so it is the tool's."""
    if own.get("pid") and _held_file(project) is not None:
        try:
            os.killpg(own["pid"], signal.SIGTERM)
        except ProcessLookupError:
            pass


def _delete_queued(project):
    """qdel of what still waits in the project's spool: jobs that have not
    started, and arrays with elements that have not (the runner deletes an
    array whole)."""
    ids = _scheduler(project, "qselect", "-s", "QHW").split()
    for jid in _scheduler(project, "qselect", "-s", "B").split():
        m = re.search(r"array_state_count = Queued:(\d+)",
                      _scheduler(project, "qstat", "-x", "-f", jid))
        if m and int(m.group(1)):
            ids.append(jid)
    if ids:
        _scheduler(project, "qdel", *ids)
    return ids


def stop(project):
    """Stops the project's run on this computer: the pipeline's own stop
    request, then the runner's qdel of what still waits. {"stopped": True}
    when the sequencer has ended (a job that already runs goes on to its end,
    and `describe` says so); False when nothing ran, or when it had not ended
    after STOP_WAIT_S: the request stands and it ends at its next tick, but
    what waits is then deleted only by a second call. No process that the
    tool did not start is killed."""
    cfg = config_path(project)
    if cfg is None:
        return {"stopped": False}

    def ticking():
        lock = _inspect(cfg).get("lock")
        return lock if lock is not None and lock["alive"] else None
    own, lock = _held_file(project), ticking()
    if lock is None and own is not None:
        pid_file = os.path.join(own.get("out_dir") or "", RUN.PID_FILE)
        if not os.path.isfile(pid_file):
            _end_before_the_chain(project, own)
            _until(lambda: _held_file(project) is None, STOP_WAIT_S)
        if os.path.isfile(pid_file):        # started, and not yet at its lock
            lock = _until(ticking, POLL_S * 20)
    if lock is not None:
        if not lock["here"]:
            raise PipelineRefused(NAME, "The run is not on this computer (%s)" % lock["host"],
                                  "Stop it there: run_pipeline.sh with --stop.")
        spool = _runs_dir(project, SPOOL)
        runner_local.install(os.path.join(spool, "bin"))
        env = _environment()
        env["PATH"] = os.path.join(spool, "bin") + os.pathsep + env["PATH"]
        env[runner_local.SPOOL_VAR] = spool
        got = subprocess.run(["bash", os.path.join(_sources.REPO, ENTRY), "--config", cfg,
                              "--stop"], env=env, stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
        if got.returncode != 0:
            raise PipelineRefused(NAME, "The stop request was not accepted",
                                  (got.stdout.strip().splitlines() or ["no message"])[-1])
        if not _until(lambda: ticking() is None and _held_file(project) is None, STOP_WAIT_S):
            return {"stopped": False}
    deleted = _delete_queued(project)
    return {"stopped": own is not None or lock is not None or bool(deleted)}


# ------------------------------------------------------------------ the cluster's folder
def _evaluation_file(project, dataset):
    """The evaluation's configuration <dataset>_rec_eval.json: in the
    project's config/, else beside the file the pipeline file was written
    from; None when there is none."""
    from sbitool import builder
    folders = [os.path.dirname(project.path_for(*CONFIG_FILE))]
    try:
        saved = builder.read_search(project)
    except Refusal:
        saved = None
    if saved is not None and saved["pipeline"]:
        folders.append(os.path.dirname(saved["pipeline"]["base"]))
    for d in folders:
        path = os.path.join(d, dataset + EVAL_SUFFIX)
        if os.path.isfile(path):
            return path
    return None


def _commands(info, with_eval):
    """The text of COMMANDS.txt."""
    tag = info["dataset"]
    cfg = '--config "$FOLDER/%s.json"' % tag
    ecfg = '--eval-config "$FOLDER/%s%s"' % (tag, EVAL_SUFFIX)
    lines = [
        "# The search and the training of %s on the cluster." % tag,
        "# Copy this folder to the cluster, open a shell on its login node, go into the",
        "# folder, and run these commands one at a time, in this order.",
        "",
        'FOLDER="$PWD"',
        "cd %s" % shlex.quote(info["sbi_dir"]),
        "",
        "# 1. The dry run. It submits nothing. Go on only if no line says REFUSE.",
        "bash %s %s --dry-run" % (ENTRY, cfg),
        "",
        "# 2. The run. It prints: SUBMITTED the sequencer: job <id>",
        "bash %s %s" % (ENTRY, cfg),
        "",
        "# Where it stands, whenever you like:",
        "bash %s %s --status" % (ENTRY, cfg),
        "",
        "# 3. When the pipeline's log ends with PIPELINE DONE: the evaluation."]
    if not with_eval:
        lines.append("# It needs its configuration, %s%s: put it in this folder first." % (
            tag, EVAL_SUFFIX))
    lines += [
        "bash %s %s %s" % (EVALUATION, cfg, ecfg),
        "",
        "# 4. When the evaluation's jobs have ended: the model file. Replace SEARCH:ARM by the",
        "# name after sample: in the evaluation's messages.",
        "conda activate %s" % shlex.quote(info["envs"]["train"]),
        "python3 -m sbitool export %s %s --ensemble SEARCH:ARM --out \"$FOLDER/%s.sbibundle\"" % (
            cfg, ecfg, tag),
        "cp %s \"$FOLDER/\"" % shlex.quote(os.path.join(info["work_root"], STATE_FILE)),
        "",
        "# 5. Copy this folder back to your computer and load it in the tool."]
    return "\n".join(lines) + "\n"


def _cluster_bytes(name, data):
    """`data` as the cluster gets it: LF, and refused unless pure ASCII."""
    data = data.replace(b"\r\n", b"\n")
    if not data.isascii() or b"\r" in data:
        raise PipelineRefused("Cluster folder", "%s: a character that is not plain ASCII" % name,
                              "Some clusters cannot read it. Use plain letters in the file and "
                              "in its paths.")
    return data


def job_folder(project, dest):
    """Writes the folder for the cluster and returns the paths written:
    <dataset>.json, <dataset>_rec_eval.json when the project has the
    evaluation's configuration, COMMANDS.txt. dest: an absolute path ("~/"
    accepted) of a new or empty folder whose parent exists; nothing is
    written over. The tool connects to nothing."""
    dest = os.path.expanduser(dest) if isinstance(dest, str) else ""

    def no(line, what):
        raise PipelineRefused("Cluster folder", line, what, key="dest")
    if not os.path.isabs(dest):
        no("not an absolute path", "Give the whole path of a new folder.")
    dest = os.path.normpath(dest)
    if os.path.exists(dest) and (not os.path.isdir(dest) or os.listdir(dest)):
        no("%s is not empty" % dest, "Give a new folder: nothing is written over.")
    if not os.path.isdir(os.path.dirname(dest)):
        no("%s does not exist" % os.path.dirname(dest), "Choose a folder that exists.")
    cfg = config_path(project)
    info = None if cfg is None else _inspect(cfg)
    _refuse_first(_problems(project, "cluster", cfg, info))
    ev = _evaluation_file(project, info["dataset"])
    files = {}
    for name, src in ((info["dataset"] + ".json", cfg), (info["dataset"] + EVAL_SUFFIX, ev)):
        if src is not None:
            with open(src, "rb") as fh:
                files[name] = _cluster_bytes(name, fh.read())
    files[COMMANDS_FILE] = _cluster_bytes(COMMANDS_FILE,
                                          _commands(info, ev is not None).encode("utf-8"))
    os.makedirs(dest, exist_ok=True)
    out = []
    for name, data in files.items():
        out.append(os.path.join(dest, name))
        results._write_atomic(out[-1], data)
    return out


# ------------------------------------------------------------------ load
def _json_files(folder):
    return [os.path.join(folder, n) for n in sorted(os.listdir(folder))
            if n.endswith(".json") and os.path.isfile(os.path.join(folder, n))]


def _sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _finished_run(folder):
    """(configuration, its reading) of the finished run in `folder`. The
    state: state.json in the folder or in its work_root/, else in the work
    root that a configuration of the folder names; the configuration: the
    file of the folder with the sha256 the state records. Refused when either
    is missing, and when a stage is not done."""
    def no(line, what):
        raise PipelineRefused("The run's folder", line, what, key="folder")
    files = _json_files(folder)
    dirs = [folder, os.path.join(folder, WORK_ROOT)]
    for f in files:
        paths = (_read_json(f) or {}).get("paths")
        if isinstance(paths, dict) and isinstance(paths.get(WORK_ROOT), str):
            dirs.append(paths[WORK_ROOT])
    states = [d for d in dict.fromkeys(dirs) if os.path.isfile(os.path.join(d, STATE_FILE))]
    if not states:
        no("%s holds no pipeline run" % folder, "There is no state.json. Copy it from the "
           "pipeline's work folder into this one.")
    sha = {_sha256(f): f for f in files}
    pair = next(((sha[s["config_sha256"]], d) for d in states
                 for s in [_read_json(os.path.join(d, STATE_FILE)) or {}]
                 if s.get("config_sha256") in sha), None)
    if pair is None:
        no("the run's configuration is not in %s" % folder,
           "No file there is the one that the pipeline's state names. Put it in the folder.")
    info = _inspect(*pair)
    if info["problems"] or info["state"] is None:
        no("the run cannot be read", (info["problems"] or [info["state_problem"]])[0])
    left = [s["name"] for s in info["stages"] if s["status"] not in ("done", "skipped")]
    if left:
        no("the run is not finished", "Still to do: %s." % ", ".join(left))
    return pair[0], info


def _free_name(project, stem, provenance):
    """(path in exports/, whether the model there is already this one)."""
    from sbitool import bundle
    k = 1
    while True:
        path = project.path_for("exports", "%s%s%s" % (stem, "" if k == 1 else "_%d" % k,
                                                      bundle.EXTENSION), parents=True)
        if not os.path.exists(path):
            return path, False
        try:
            got = bundle.read(path).manifest["provenance"]
            if all(got[key] == v for key, v in provenance.items()):
                return path, True
        except (bundle.BundleError, OSError):
            pass
        k += 1


def _export(project, folder, cfg, info, log):
    """(the bundle's path, [the other ensembles of the run]) of the first
    ensemble, in the configuration's order, that `sbitool.export` accepts."""
    from sbitool import export, schema
    P = export._pipeline()
    refusals = (export.ExportRefused, export.B.BundleError, P.ev_plan.RefuseError,
                P.ev_rec_config.RecEvalConfigError, P.C.ConfigError, OSError)

    def no(line, what):
        raise PipelineRefused("The model file", line, what, key="folder")
    evals, extraction = [], None
    beside = _evaluation_file(project, info["dataset"])
    for f in _json_files(folder) + ([beside] if beside else []):
        if schema.validate_extraction(_read_json(f)) == []:
            extraction = f
            continue
        try:
            evals.append((P.ev_rec_config.load(f), f))
        except refusals:
            continue
    why = []
    for ecfg, f in evals:
        try:
            names = [e.name for e in P.ev_rec_plan.load_view(cfg, ecfg).ensembles]
        except refusals as exc:
            why.append(str(exc))
            continue
        for name in names:
            try:
                e = P.ev_rec_plan.find(P.ev_rec_plan.load_view(cfg, ecfg), name)
                sample = P.ev_rec_plan.sample_json(ecfg, e.stem)
                if not os.path.isfile(sample):
                    why.append("%s has not been evaluated (%s is not there)" % (name, sample))
                    continue
                out, same = _free_name(project, "%s_%s" % (info["dataset"], e.stem), {
                    "sample_json_sha256": _sha256(sample),
                    "best_fit_complete_sha256": _sha256(
                        os.path.join(e.folder, "BEST_FIT_COMPLETE.json"))})
                if not same:
                    export.run(cfg, f, name, out, extraction=extraction, log=log)
                return out, [n for n in names if n != name]
            except refusals as exc:
                why.append(str(exc))
    if not evals or not why:
        no("the run has not been evaluated", "The model file needs the evaluation's results and "
           "its configuration, %s%s, in this folder. Run %s, then load the folder again."
           % (info["dataset"], EVAL_SUFFIX, EVALUATION))
    no("the model file cannot be made from this run", why[0])


def load(project, folder, progress=None):
    """Brings a finished run back: its model becomes the project's.

    folder  a run's folder: a local run's `out_dir`, or the cluster's folder
            copied back. It is only read, and must stay when the model file is
            in it: the project names that file where it is.

    The run must be complete by the pipeline's own state. The model file is
    the folder's one .sbibundle, else it is exported into exports/ from the
    run's files, which must then be on this computer, evaluated. Network
    diagnostics reads the training and the search from the model file itself
    (diagnostics.training), so registering it places them.

    {"model": {"path", "name", "ensemble", "exported"}, "records":
    {"training": {"members", "epochs": [per member]} or None, "search":
    {"trials", "chosen"} or None}, "problems": what the user should know,
    none of it a refusal}. Refused, nothing registered: anything else."""
    from sbitool import bundle
    folder = os.path.expanduser(folder) if isinstance(folder, str) else ""
    if not os.path.isabs(folder) or not os.path.isdir(folder):
        raise PipelineRefused("The run's folder", "%s is not a folder" % (folder or "it"),
                              "Give the whole path of the run's folder.", key="folder")
    rep = PG.Reporter("pipeline:load", ("run", "model", "records"), callback=progress)
    rep.start("run", total=1)
    cfg, info = _finished_run(folder)
    rep.update(advance=1)
    rep.start("model", total=1)
    found = [os.path.join(folder, n) for n in sorted(os.listdir(folder))
             if n.endswith(bundle.EXTENSION)]
    if len(found) > 1:
        raise PipelineRefused("The model file", "%d model files in %s" % (len(found), folder),
                              "Leave the one to load in the folder.", key="folder")
    others = []
    if found:
        path = found[0]
    else:
        path, others = _export(project, folder, cfg, info, lambda t: None)
    try:
        b = bundle.read(path)
    except (bundle.BundleError, OSError) as exc:
        raise PipelineRefused("The model file", "%s cannot be read" % path, str(exc)) from exc
    man = b.manifest
    if man["provenance"]["project"] != info["dataset"]:
        raise PipelineRefused("The model file", "it is of the data set %s, the run of %s" % (
            man["provenance"]["project"], info["dataset"]), "Put the run's own model file in "
            "the folder.", key="folder")
    rep.update(advance=1)
    rep.start("records", total=1)
    tr = b.training() or {}
    members, search = tr.get("members"), tr.get("search")
    records = {"training": members and {"members": len(members),
                                        "epochs": [len(m["epoch"]) for m in members]},
               "search": search and {"trials": search["n_trials"], "chosen": search["chosen"]}}
    notes = []

    def note(line, what):
        notes.append(problem("The model file", line, what, severity="report"))
    if others:
        note("The run has %d more model%s: %s" % (len(others), "" if len(others) == 1 else "s",
                                                 ", ".join(others)),
             "%s was loaded. For another, export it with `python3 -m sbitool export` and choose "
             "its file on the front page." % man["provenance"]["ensemble"])
    for key, what in (("training", "the training curves"), ("search", "the search's trials")):
        if records[key] is None:
            note("It does not hold %s" % what, "Network diagnostics cannot show them.")
    if man["extraction"] is None:
        note("It does not say how recordings are cut into windows", "The model cannot be applied "
             "to a recording. Export it again with --extraction.")
    project.set_model(path)
    rep.update(advance=1)
    rep.finish()
    return {"model": {"path": path, "name": man["name"],
                      "ensemble": man["provenance"]["ensemble"], "exported": not found},
            "records": records, "problems": notes}


# ------------------------------------------------------------------ the reading's process
def main(argv=None):
    """`python3 -m sbitool.pipeline_run _inspect <configuration> [<state folder>]`:
    the module's own reading process; not a command for the user."""
    ap = argparse.ArgumentParser(prog="python3 -m sbitool.pipeline_run")
    ap.add_argument("command", choices=("_inspect",))
    ap.add_argument("config")
    ap.add_argument("state_dir", nargs="?")
    args = ap.parse_args(argv)
    json.dump(_inspect_here(args.config, args.state_dir), sys.stdout, allow_nan=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
