"""records.py -- Block H2 of specs/GCREDITS_TIMINGS.md: what davinci's
pipelines already record about time and memory -- the search trials' jobs,
the best fits' members (G3, CPU and GPU), the bank builds (G6), the
recordings evaluations (G7), the re-detections (G5) and the LindDUPCoarse
real extraction (G8). D-294 (1).

Read-only: every source is opened for reading; the scheduler is never
queried here -- the caller passes the records of gc_common.qstat_fields
(`qstat`: {job id: fields}) or None.
A value no source holds is None with a `why`; nothing is estimated (sec. 2).

Every report (and every member, task, ensemble and well in one) carries
`why`, a dict {field: reason} naming each None (and the caveats of a
value), `sources`, the files it read, and `job_ids`, the PBS job ids it
found (the harvest queries those with --qstat and calls the report again).
Units (sec. 2): seconds `_s`, hours `_h`, GiB `_gib` (PBS's binary units,
gc_common.pbs_mem_to_gib), nvidia-smi's MiB `_mib`.

The formats read are those of their writers (cited at each pattern):
SBI hpc/pipeline (state.py, stages/), hpc/joint (run_joint_arms.py,
joint_train.py, stage3/jobs/device_check.pbs), hpc/pipeline/evaluation;
Sbi-extractor (export_windows/, sim_reextract/, extractor/,
cohort_manifest.py); Astro-Neuron-Network "hpc/MEA Traces"
(submit_mea_array.sh, process_campaign.py).

Pure ASCII, LF only; stdlib + numpy only; Python 3.8 syntax.
"""

import datetime
import glob
import os
import re
import statistics
import time

import gc_common as GC

# ---------------------------------------------------------- the patterns ---
# Custom: log-line parsers. No library parses these project logs; each
# pattern is the writer's format string, cited.

# state.json: roles of the best fit's member jobs (best_fit.py:528) and their
# file names <root>/jobs/member_seed<k>.<n>.{argv,log} (best_fit.py:458,525)
_MEMBER_ROLE = re.compile(r"^member seed (\d+)(?: resume)?$")
_MEMBER_FILE = re.compile(r"^member_seed(\d+)\.(\d+)\.(?:log|argv)$")
_MEMBER_DIR = re.compile(r"^member_seed(\d+)$")
# joint_train.py:396: "epoch %2d | npe %.4f | dsn ..." (the runner's print)
_EPOCH_LINE = re.compile(r"^epoch\s+(\d+)\s+\|\s+npe\b", re.M)
# export_windows/bank_task.py:60-62 and :54; run_bank_task.pbs:85;
# launch_bank.sh:208 (-o "$LOGDIR/bank_task_^array_index^.log")
_TASK_READ = re.compile(r"^\[task\] read (\d+), kept (\d+), dropped by the floor (\d+) "
                        r"\(([0-9.]+)% kept\), ([0-9.]+) s\s*$", re.M)
_TASK_DONE = "[task] already complete for this plan: nothing to do"
_TASK_FAILED = re.compile(r"^FAILED: (.*)$", re.M)
_BANK_JOB = re.compile(r"^\[job\] host=(\S*) started=(\S*) task=", re.M)
_TASK_LOG = re.compile(r"^bank_task_(\d+)\.log$")
# export_windows/bank_export.py:248-249 (marker_path: tasks/task_%04d.json)
_MARKER = re.compile(r"^task_(\d{4,})\.json$")
# hpc/pipeline/evaluation: jobs/eval_run.pbs:88, ev_rec_sample.py:236 and
# :338, ev_rec_report.py:492
_EVAL_JOB = re.compile(r"^EVAL JOB: host ([^,\s]+), job ([^,\s]+), ncpus ([^,\s]+), env ", re.M)
_REC_SAMPLE_OK = re.compile(r"^REC SAMPLE OK: (\S+) \(", re.M)
_REC_BANK = re.compile(r"^\s*bank (\S+): (\d+) window\(s\) of (\d+) well\(s\)\s*$", re.M)
_REC_REPORT_OK = re.compile(r"^REC REPORT OK: ", re.M)
# Sbi-extractor sim_reextract/sim_reextract_plan.py:883 ("--n_side %d --pitch ...")
_N_SIDE = re.compile(r"--n_side\s+(\d+)")
# hpc/pipeline/jobs/stage_job.sh:45 (every job the pipeline submits through a
# launcher: "RUN_ARGV: host <h>, job <PBS_JOBID>, env <env> (...)")
_RUN_ARGV = re.compile(r"^RUN_ARGV: host ([^,\s]+), job (\S+?),", re.M)
# Sbi-extractor extractor/run_extractor_array_mea.pbs:160,162
_ARRAY_KV = re.compile(r"^\[array (\d+)\] (culture|out_dir)\s+=\s(.*?)\s*$", re.M)

HELD_EXITS = (94, 96)      # stage_job.sh / D-102, D-113: a slot held, then exit
WALL_NOTE = ("wall_s includes start-up, per-epoch scoring and the final diagnostics "
             "(sum of the member's PBS jobs)")
PROJECTS = ("linddup", "linddupcoarse")
EXTRACT_PROJECTS = ("linddupcoarse",)
NOT_QUERIED = "PBS not queried (the harvest's --qstat)"
NO_REPORT = "no report (the reader failed or was not run; see the harvest's errors)"


# ---------------------------------------------------------------- helpers ---

def _float(v):
    """A finite JSON number as float, else None (bools are not numbers)."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    v = float(v)
    return v if v == v and v not in (float("inf"), float("-inf")) else None


def _int(v):
    """A JSON integer (or an integral float) as int, else None."""
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    if isinstance(v, float) and v == v and v.is_integer():
        return int(v)
    if isinstance(v, str) and re.match(r"^-?\d+$", v.strip()):
        return int(v.strip())
    return None


def _dict(v):
    """v when it is a dict, else {} (a malformed record reads as empty)."""
    return v if isinstance(v, dict) else {}


def _day(stamp):
    """YYYY-MM-DD of an ISO time stamp, or ""."""
    m = re.match(r"^(\d{4}-\d{2}-\d{2})", str(stamp or ""))
    return m.group(1) if m else ""


def _set_why(why, fields, text):
    for f in fields:
        if text and f not in why:
            why[f] = text


def _add(seq, item):
    if item and item not in seq:
        seq.append(item)


def _stats(values):
    """{"n", "median", "min", "max", "sum"} over the values that are not
    None; Nones (and n 0) when there is none. statistics.median: the mean of
    the two middle values for an even n."""
    xs = [float(v) for v in values if v is not None]
    if not xs:
        return {"n": 0, "median": None, "min": None, "max": None, "sum": None}
    return {"n": len(xs), "median": statistics.median(xs), "min": min(xs), "max": max(xs),
            "sum": sum(xs)}


def _stats_why(entries, key, what):
    """Why a summary of `key` over `entries` (dicts with a `why` dict) has
    fewer values than entries: the count and the most frequent reason (ties:
    the first in sorted order). None when every entry has a value."""
    lacking = [e for e in entries if e.get(key) is None]
    if not lacking:
        return None
    reasons = [(e.get("why") or {}).get(key) or "not recorded" for e in lacking]
    common = max(sorted(set(reasons)), key=reasons.count)
    return "%d of %d %s without a value, e.g. %s" % (len(lacking), len(entries), what, common)


def _cause(entry, fields, default):
    """Why a value derived from `fields` of `entry` is None: the first of
    those fields that is None, with its own why; else `default`."""
    why = entry.get("why") or {}
    for f in fields:
        if entry.get(f) is None:
            return "%s: %s" % (f, why.get(f) or "not recorded")
    return default


def _stage(state, stage):
    return _dict(_dict(_dict(state).get("stages")).get(stage))


def _stage_sub(state, stage):
    sub = _stage(state, stage).get("sub")
    return sub if isinstance(sub, dict) else {}


def _raw_jobs(state, stage):
    """The stage's job records as state.py add_job wrote them (dicts only)."""
    jobs = _stage(state, stage).get("jobs")
    return [j for j in jobs if isinstance(j, dict)] if isinstance(jobs, list) else []


def _norm_job(j):
    """One job record (state.py:158-165; poll: stages/__init__.py:236-239,
    best_fit.py:818-822, bank.py:538-544, inputs.py:149-155), normalised."""
    sel = GC.parse_select(j.get("cmd") or [])
    log = j.get("log")
    return {"id": None if j.get("id") is None else str(j.get("id")),
            "role": j.get("role") if isinstance(j.get("role"), str) else None,
            "submitted_utc": j.get("submitted_utc"),
            "finished": bool(j.get("finished")),
            "exit_status": _int(j.get("exit_status")),
            "walltime_s": _float(j.get("walltime_s")),
            "host": j.get("host") if isinstance(j.get("host"), str) else None,
            "ncpus": sel["ncpus"], "ngpus": sel["ngpus"], "mem_gib": sel["mem_gib"],
            "log": log if isinstance(log, str) else None}


def _argv_file(j):
    """The ARGV_FILE a job's qsub line passes with -v (common.py:179, 218)."""
    for item in j.get("cmd") or []:
        for part in str(item).split(","):
            if part.startswith("ARGV_FILE="):
                return part[len("ARGV_FILE="):]
    return None


def _usage(qstat, job_id):
    """(gc_common.qstat_usage dict or None, why) for one job id."""
    if qstat is None:
        return None, NOT_QUERIED
    if not job_id or job_id not in qstat:
        return None, "no qstat record for %s" % job_id
    f = qstat[job_id]
    if not isinstance(f, dict):
        return None, "qstat %s: not a record" % job_id
    if "_error" in f:
        return None, "qstat %s: %s" % (job_id, f["_error"])
    return GC.qstat_usage(f), None


def _sum_walls(jobs, qstat=None):
    """(wall_s, why) for normalised jobs: the sum of the walltime_s of those
    that finished -- the state's value, else (with qstat) PBS's
    resources_used.walltime. A job the state has as running counts as
    finished when PBS gives it an exit status (a sequencer stopped before
    it polled). None when no job finished or a finished job has no
    walltime; `why` also names the jobs left out and the slots held."""
    total, n, missing, running, held = 0.0, 0, [], [], []
    for j in jobs:
        u, _w = _usage(qstat, j["id"])
        ended = j["finished"] or (u is not None and u["exit_status"] is not None)
        if not ended:
            running.append(j["id"])
            continue
        w = j["walltime_s"]
        if w is None and u is not None:
            w = u["walltime_s"]
        if w is None:
            missing.append(j["id"])
            continue
        total += w
        n += 1
        ex = j["exit_status"] if j["exit_status"] is not None else (u or {}).get("exit_status")
        if ex in HELD_EXITS:
            held.append("%s (exit %d, %.0f s)" % (j["id"], ex, w))
    notes = []
    if running:
        notes.append("%d job(s) not finished, left out: %s" % (len(running), ", ".join(running)))
    if held:
        notes.append("includes job(s) that held their slot and exited (D-102/D-113): %s"
                     % ", ".join(held))
    if missing:
        return None, "; ".join(["finished job(s) without a walltime in the state%s: %s"
                                % ("" if qstat is not None else " (PBS not queried)",
                                   ", ".join(missing))] + notes)
    if n == 0:
        return None, "; ".join(["no finished job"] + notes)
    return total, ("; ".join(notes) or None)


def _usage_over(jobs, qstat, key, how):
    """(value, why): `how` ("sum" or "max") of qstat_usage[key] over the
    jobs; None when a job has no PBS record of it."""
    vals, whys = [], []
    for j in jobs:
        u, w = _usage(qstat, j["id"])
        if u is None or u[key] is None:
            whys.append(w or "%s: no %s in its PBS record" % (j["id"], key))
            continue
        vals.append(u[key])
    if not jobs:
        return None, "no job"
    if whys:
        return None, "; ".join(sorted(set(whys)))
    return (sum(vals) if how == "sum" else max(vals)), None


def _epoch_of(stamp):
    """(epoch seconds, why) of a time stamp '%Y-%m-%dT%H:%M:%S' with a UTC
    offset (+HHMM or +HH:MM); without one, as local time (c8_diag.py's
    reading, said in why)."""
    s = str(stamp or "").strip()
    try:
        return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%S%z").timestamp(), None
    except ValueError:
        pass
    try:
        return (time.mktime(time.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")),
                "time stamp %r has no UTC offset: read as this machine's local time" % s)
    except ValueError:
        return None, "time stamp %r does not parse" % s


def _mtime(path):
    try:
        return os.path.getmtime(path)
    except (OSError, TypeError, ValueError):
        return None


# ------------------------------------------------------------ state.json ---

def stage_jobs(state, stage):
    """The stage's jobs from state.json (`stages[stage]["jobs"]`), each
    normalised to {"id", "role", "submitted_utc", "finished", "exit_status",
    "walltime_s", "host", "ncpus", "ngpus", "mem_gib", "log"} (ncpus, ngpus,
    mem_gib from the job's qsub `cmd` by gc_common.parse_select). [] when the
    state or the stage is absent."""
    return [_norm_job(j) for j in _raw_jobs(state, stage)]


def trial_status(state, stage):
    """{trial id: status} from `stages[stage]["sub"]["trials"]`; {} when
    absent."""
    trials = _stage_sub(state, stage).get("trials")
    if not isinstance(trials, dict):
        return {}
    return dict((str(t), tr["status"]) for t, tr in trials.items()
                if isinstance(tr, dict) and isinstance(tr.get("status"), str))


def trial_walltimes(state, stage):
    """{trial id: {"wall_s", "n_jobs", "hosts", "why"}}: the sum of the
    trial's finished jobs' walltime_s (sec. 4 H2); wall_s None when a
    finished job lacks it.

    The trial's jobs: the ids of `sub["trials"][id]["jobs"]` (search.py:519)
    joined with stage_jobs by id; a trial with no id listed takes the jobs
    whose role starts `trial <first 12 chars of its id>` (search.py:517).
    Without `sub["trials"]` the jobs are grouped by that role prefix and
    keyed by the 12 characters (the full ids are not in the state)."""
    jobs = stage_jobs(state, stage)
    by_id = dict((j["id"], j) for j in jobs)
    trials = _stage_sub(state, stage).get("trials")
    out = {}

    def by_role(prefix):
        return [j for j in jobs if (j["role"] or "").startswith("trial " + prefix)]

    if isinstance(trials, dict):
        for tid, tr in trials.items():
            tid = str(tid)
            ids = [str(x) for x in (tr.get("jobs") or [])] if isinstance(tr, dict) else []
            notes = []
            if ids:
                mine = [by_id[i] for i in ids if i in by_id]
                lost = [i for i in ids if i not in by_id]
            else:
                mine, lost = by_role(tid[:12]), []
                if mine:
                    notes.append("no job id in sub.trials: matched by role 'trial %s'" % tid[:12])
            wall, w = _sum_walls(mine)
            if lost:
                wall = None
                notes.append("job(s) %s of sub.trials not in the stage's jobs" % ", ".join(lost))
            if w:
                notes.append(w)
            hosts = []
            for j in mine:
                _add(hosts, j["host"])
            out[tid] = {"wall_s": wall, "n_jobs": len(ids) if ids else len(mine),
                        "hosts": hosts, "why": "; ".join(notes) or None}
        return out
    groups = {}
    for j in jobs:
        m = re.match(r"^trial (\S{1,12})", j["role"] or "")
        if m:
            groups.setdefault(m.group(1), []).append(j)
    for key, mine in groups.items():
        wall, w = _sum_walls(mine)
        hosts = []
        for j in mine:
            _add(hosts, j["host"])
        out[key] = {"wall_s": wall, "n_jobs": len(mine), "hosts": hosts,
                    "why": "; ".join([x for x in ("no sub.trials in the state: keyed by the "
                                                  "12-character role prefix", w) if x])}
    return out


# --------------------------------------------------------- G3: members ---

def _member_jobs(raw, sub_members, k):
    """(raw jobs of member k, notes, ids listed but not in the stage's
    jobs): the ids of sub.members[k].jobs (best_fit.py:530) when listed --
    the current finalist's -- else the jobs whose role is `member seed
    <k>[ resume]` or whose log or argv file is member_seed<k>.<n>.* (the
    spec's match)."""
    def named(j):
        m = _MEMBER_ROLE.match(j.get("role") or "")
        if m and int(m.group(1)) == k:
            return True
        for p in (j.get("log"), _argv_file(j)):
            m = _MEMBER_FILE.match(os.path.basename(str(p or "")))
            if m and int(m.group(1)) == k:
                return True
        return False

    rec = sub_members.get(str(k)) if isinstance(sub_members, dict) else None
    ids = [str(x) for x in ((rec or {}).get("jobs") or [])] if isinstance(rec, dict) else []
    notes = []
    if not ids:
        mine = [j for j in raw if named(j)]
        if mine:
            notes.append("matched by role / member_seed%d.<n> file names (no sub.members "
                         "record)" % k)
        return mine, notes, []
    by_id = dict((str(j.get("id")), j) for j in raw)
    mine = [by_id[i] for i in ids if i in by_id]
    lost = [i for i in ids if i not in by_id]
    other = [str(j.get("id")) for j in raw if named(j) and str(j.get("id")) not in ids]
    if other:
        notes.append("not counted: %d job(s) of the member's role or file names not in "
                     "sub.members (an earlier finalist's?): %s" % (len(other), ", ".join(other)))
    return mine, notes, lost


def _best_epoch(history):
    """(best_epoch, why): the `epoch` field of the history entry with the
    least finite val_npe (the state the runner keeps, joint_train.py:368-371,
    431; the first entry on an exact tie). None with a why when no val_npe is
    finite, or when that entry has no integer epoch field (an integral real
    number; bools and strings are not), as traces.py _l_sel reads it: the
    entry's position is never reported in its place (sec. 2; final check F5)."""
    best, at = None, None
    for i, h in enumerate(history):
        v = _float(h.get("val_npe")) if isinstance(h, dict) else None
        if v is not None and (best is None or v < best):
            best, at = v, i
    if at is None:
        return None, "no finite val_npe in the history"
    e = _float(history[at].get("epoch"))
    if e is None or not e.is_integer():
        return None, "history entry %d has no integer epoch field" % at
    return int(e), None


MEMBER_KEYS = ("seed", "dir", "split_seed", "record", "epochs_run", "best_epoch", "passes",
               "epochs", "passes_per_epoch", "passes_run", "n_train", "n_sel", "L", "wall_s",
               "wall_per_pass_s", "ncpus", "ngpus", "device", "gpu_index", "gpu", "gpu_by_job",
               "mem_gib", "cput_s", "jobs", "why", "sources", "job_ids")


def _member_template(k, d, device):
    m = dict((key, None) for key in MEMBER_KEYS)
    m.update(seed=k, dir=d, device=device, gpu_by_job=[], jobs=[], why={}, sources=[],
             job_ids=[])
    return m


def _member(root, k, raw, sub_members, device, cfg, qstat):
    d = os.path.join(root, "member_seed%d" % k)
    m = _member_template(k, d, device)
    why, sources = m["why"], m["sources"]

    # the runner record: <stem>.json, the stem ending _seed<k> (best_fit.py:115-120;
    # its fields: run_joint_arms.py:1258-1293)
    found = sorted(p for p in glob.glob(os.path.join(glob.escape(d), "*_seed%d.json" % k))
                   if not p.endswith("_probe.json"))
    obj = None
    if not found:
        why["record"] = ("no *_seed%d.json in %s: the member stopped before writing its "
                         "record" % (k, d))
    else:
        if len(found) > 1:
            why["record"] = ("%d records match; the first sorted is the stage's "
                             "(best_fit.py _member_record)" % len(found))
        obj, w = GC.read_json(found[0], cfg)
        if not isinstance(obj, dict):
            why["record"] = w or "%s is not a JSON object" % found[0]
            obj = None
        else:
            m["record"] = found[0]
            _add(sources, found[0])

    # the member's jobs in the stage
    mine, notes, lost = _member_jobs(raw, sub_members, k)
    jobs = [_norm_job(j) for j in mine]
    m["jobs"] = jobs
    m["job_ids"] = [j["id"] for j in jobs if j["id"]]
    if not jobs:
        _set_why(why, ("wall_s", "ncpus", "ngpus", "mem_gib", "cput_s"),
                 "no job of member seed %d in the stage" % k + ("; " + "; ".join(notes)
                                                                if notes else ""))
    else:
        wall, w = _sum_walls(jobs, qstat)
        if lost:
            wall, w = None, "; ".join(x for x in ("job(s) %s of sub.members not in the "
                                                  "stage's jobs" % ", ".join(lost), w) if x)
        m["wall_s"] = wall
        _set_why(why, ("wall_s",), "; ".join(x for x in (w, "; ".join(notes)) if x))
        last = jobs[-1]
        m["ncpus"], m["ngpus"] = last["ncpus"], last["ngpus"]
        _set_why(why, ("ncpus",), None if last["ncpus"] is not None else
                 "no select ncpus in the qsub line of %s" % last["id"])
        _set_why(why, ("ngpus",), None if last["ngpus"] is not None else
                 "no select ngpus in the qsub line of %s (a CPU job)" % last["id"])
        for key, how in (("mem_gib", "max"), ("cput_s", "sum")):
            v, w = _usage_over(jobs, qstat, key, how)
            m[key] = v
            _set_why(why, (key,), w)

    # the record's fields
    if obj is not None:
        hist = obj.get("history") if isinstance(obj.get("history"), list) else None
        if hist is None:
            _set_why(why, ("epochs_run", "best_epoch"), "the record has no history list")
        else:
            m["epochs_run"] = len(hist)
            m["best_epoch"], w = _best_epoch(hist)
            _set_why(why, ("best_epoch",), w)
        m["passes"] = _float(obj.get("passes"))
        # the main record has no top-level "epochs": --epochs is in its
        # "config" (vars(args), run_joint_arms.py:1291); the probe's has both
        ep = _int(obj.get("epochs"))
        if ep is None:
            ep = _int(_dict(obj.get("config")).get("epochs"))
        m["epochs"] = ep
        for f, conv in (("n_train", _int), ("n_sel", _int), ("L", _float),
                        ("split_seed", _int)):
            m[f] = conv(obj.get(f))
            _set_why(why, (f,), None if m[f] is not None else "no %s in the record" % f)
        _set_why(why, ("passes",), None if m["passes"] is not None else
                 "no passes in the record (the runner ran on --steps-per-epoch)")
        _set_why(why, ("epochs",), None if ep is not None else "no config.epochs in the record")
    else:
        _set_why(why, ("split_seed", "best_epoch", "passes", "epochs", "n_train", "n_sel", "L"),
                 "no runner record")
        counted, logs_read = set(), 0
        for j in jobs:
            text, _w = GC.read_text(j["log"], cfg)
            if text is None:
                continue
            logs_read += 1
            _add(sources, GC.resolve(j["log"], cfg))
            counted.update(int(x) for x in _EPOCH_LINE.findall(text))
        if logs_read:
            m["epochs_run"] = len(counted)
            why["epochs_run"] = ("no runner record: the distinct epochs of the 'epoch N |' "
                                 "lines of %d job log(s)" % logs_read)
        else:
            why["epochs_run"] = "no runner record and no job log to count epochs from"
    if m["passes"] is not None and m["epochs"]:
        m["passes_per_epoch"] = m["passes"] / float(m["epochs"])
    else:
        _set_why(why, ("passes_per_epoch",), _cause(m, ("passes", "epochs"), "epochs is 0"))
    if m["passes_per_epoch"] is not None and m["epochs_run"] is not None:
        m["passes_run"] = m["epochs_run"] * m["passes_per_epoch"]
    else:
        _set_why(why, ("passes_run",), _cause(m, ("epochs_run", "passes_per_epoch"), ""))
    if m["wall_s"] is not None and m["passes_run"]:
        m["wall_per_pass_s"] = m["wall_s"] / m["passes_run"]
    else:
        _set_why(why, ("wall_per_pass_s",), _cause(m, ("wall_s", "passes_run"), "passes_run is 0"))

    # the GPU (device_check.pbs:97 the choice, :132 the nvidia-smi log)
    if device != "cuda":
        _set_why(why, ("gpu_index", "gpu"), "a %s member: no GPU" % device)
        return m
    for j, rj in zip(jobs, mine):
        idx = GC.gpu_index_from_log(j["log"], cfg)
        lp = GC.resolve(j["log"], cfg)
        if lp and os.path.isfile(lp):
            _add(sources, lp)
        stem = _argv_file(rj) or (j["log"] or "")
        stem = stem[:-len(".argv")] if stem.endswith(".argv") else (
            stem[:-len(".log")] if stem.endswith(".log") else stem)
        csv = stem + ".gpu_util.csv"
        entry = {"job": j["id"], "gpu_index": idx, "csv": csv, "gpu": None, "why": None}
        if idx is None:
            entry["why"] = ("no 'gpu choice : index <i>' line in %s (absent, or "
                            "CUDA_VISIBLE_DEVICES set before the script)" % j["log"])
        else:
            entry["gpu"] = GC.gpu_util_summary(csv, idx, cfg)
            cp = GC.resolve(csv, cfg)
            if cp and os.path.isfile(cp):
                _add(sources, cp)
        m["gpu_by_job"].append(entry)
    if m["gpu_by_job"]:
        last = m["gpu_by_job"][-1]
        m["gpu_index"], m["gpu"] = last["gpu_index"], last["gpu"]
        if last["why"]:
            _set_why(why, ("gpu_index", "gpu"), last["why"])
        if len(m["gpu_by_job"]) > 1:
            why["gpu"] = "; ".join(x for x in (why.get("gpu"), "the last of %d jobs (%s); "
                                               "gpu_by_job has each" % (len(jobs), last["job"]))
                                   if x)
    else:
        _set_why(why, ("gpu_index", "gpu"), "no job of the member in the stage")
    return m


def members_report(best_fit_root, state, stage, device, cfg=None, qstat=None):
    """G3 from a best fit (sec. 4 H2): one dict per member folder
    `member_seed<k>` under best_fit_root. device: "cpu" or "cuda" (the best
    fit's). qstat: {job id: fields} from gc_common.qstat_fields, or None.

    Each dict: seed, dir, split_seed, record, epochs_run, best_epoch, passes,
    epochs, passes_per_epoch (= passes / epochs), passes_run (= epochs_run x
    passes_per_epoch), n_train, n_sel, L, wall_s, wall_per_pass_s (= wall_s
    / passes_run), ncpus, ngpus, device, gpu_index, gpu, gpu_by_job,
    mem_gib, cput_s, jobs, why, sources, job_ids. When the root is absent
    or holds no member folder: one dict with seed None and the reason."""
    root = GC.resolve(best_fit_root, cfg)
    seeds = []
    if root and os.path.isdir(root):
        for p in glob.glob(os.path.join(glob.escape(root), "member_seed*")):
            mm = _MEMBER_DIR.match(os.path.basename(p))
            if mm and os.path.isdir(p):
                seeds.append(int(mm.group(1)))
    if not seeds:
        text = ("absent: %s" % root) if not (root and os.path.isdir(root)) else (
            "no member_seed<k> folder in %s" % root)
        stub = _member_template(None, root, device)
        stub["why"]["seed"] = text
        return [stub]
    raw = _raw_jobs(state, stage)
    sub_members = _stage_sub(state, stage).get("members") or {}
    return [_member(root, k, raw, sub_members, device, cfg, qstat) for k in sorted(seeds)]


# ------------------------------------------------------------ G6: banks ---

def _iso_epoch(stamp):
    """(epoch seconds, why) of an ISO stamp with its UTC offset, as
    datetime.isoformat writes it (bank_export.py:333,411:
    .astimezone().isoformat(timespec="seconds")); a stamp without an offset
    is refused (its zone is unknown)."""
    try:
        d = datetime.datetime.fromisoformat(str(stamp))
    except (TypeError, ValueError):
        return None, "time stamp %r does not parse" % (stamp,)
    if d.tzinfo is None:
        return None, "time stamp %r has no UTC offset" % (stamp,)
    return d.timestamp(), None


def _task_log(p, t0):
    """The newest-round log of one bank task: (fields or None, why, earlier).
    fields: {"rows_read", "rows_kept", "seconds", "host", "started", "why"},
    the read line's figures None when the log has none; earlier: the log is
    an earlier round's (ignored)."""
    mt = _mtime(p)
    if t0 is not None and mt is not None and mt < t0 - 60.0:
        return None, ("%s: a log of an earlier round (older than the newest array, "
                      "sub.array_submitted): ignored" % p), True
    text, w = GC.read_text(p)
    if text is None:
        return None, w, False
    f = {"rows_read": None, "rows_kept": None, "seconds": None, "host": None, "started": None,
         "why": None}
    hm = _BANK_JOB.findall(text)
    if hm:
        f["host"], f["started"] = hm[-1][0] or None, hm[-1][1] or None
    rm = _TASK_READ.findall(text)
    if rm:
        r, k_, _dr, _pc, s = rm[-1]
        f["rows_read"], f["rows_kept"], f["seconds"] = int(r), int(k_), float(s)
    else:
        fm = _TASK_FAILED.findall(text)
        f["why"] = ("already complete for this plan in this run: no read line"
                    if _TASK_DONE in text else
                    ("FAILED: %s" % fm[-1]) if fm else "no '[task] read' line")
    return f, None, False


def _task_marker(p, plan_sha):
    """One completion marker (bank_export.py:409-418): (fields or None, why,
    other_plan). fields: {"rows_read", "rows_kept", "seconds", "host",
    "started"}, seconds = finished - started."""
    m, w = GC.read_json(p)
    if not isinstance(m, dict):
        return None, "marker %s: %s" % (p, w or "not a JSON object"), False
    if plan_sha is not None and m.get("plan_sha256") != plan_sha:
        return None, ("marker %s is of another plan (plan_sha256 %s, BANK_RECORD.json's %s): "
                      "not counted" % (p, str(m.get("plan_sha256"))[:16], plan_sha[:16])), True
    tot = _dict(m.get("totals"))
    a, wa = _iso_epoch(m.get("started"))
    b, wb = _iso_epoch(m.get("finished"))
    f = {"rows_read": _int(tot.get("read")), "rows_kept": _int(tot.get("kept")),
         "seconds": (b - a) if (a is not None and b is not None) else None,
         "host": m.get("host") if isinstance(m.get("host"), str) else None,
         "started": m.get("started")}
    lacking = [k for k in ("rows_read", "rows_kept", "seconds") if f[k] is None]
    if lacking:
        return None, "marker %s: no %s (%s)" % (p, ", ".join(lacking),
                                               "; ".join(x for x in (wa, wb) if x) or
                                               "totals.read / totals.kept"), False
    if f["seconds"] < 0:
        return None, "marker %s: finished before started" % p, False
    return f, None, False


def bank_report(task_logs_dir, bank_root, state, stage, cfg=None, qstat=None):
    """G6 from one bank build (sec. 4 H2, amendment 2, D-295).

    Per task i, its counts and seconds come from its completion marker
    `<bank_root>/tasks/task_<iiii>.json` (bank_export.py:409-418; written
    once when the task completes, kept across rounds): rows_read =
    totals.read, rows_kept = totals.kept, seconds = finished - started (ISO
    stamps with their UTC offset, 1-s resolution), host; source "marker". A
    task without a usable marker takes the read line `[task] read R, kept K,
    dropped by the floor D (...), S s` of its newest-round log
    `bank_task_<i>.log` (launch_bank.sh:208; a log older than the newest
    array, sub.array_submitted less bank.py's 60 s, is an earlier round's:
    ignored); source "log". A task with both: the log's R must equal
    totals.read, a difference goes into the task's why and the marker's
    figures stand. A marker whose plan_sha256 differs from BANK_RECORD.json's
    is not counted (why).

    rows_read, rows_kept, task_seconds: sums over the counted tasks;
    process_s_per_window = task_seconds / rows_read and
    process_s_per_window_kept = task_seconds / rows_kept; ncpus_per_task from
    the array job's qsub line, else its PBS record; core_s_per_window(_kept)
    = process_s_per_window(_kept) x ncpus_per_task; rows_written from
    BANK_RECORD.json (counts.rows_kept, bank_gate.py:181); commit the bank
    plan's `git` (the plan file BANK_RECORD.json names, bank_plan.py:379);
    verify: the last verification job (role `bank verify ...`, bank.py:742)."""
    why, sources, job_ids = {}, [], []
    out = {"task_logs_dir": None, "bank_root": None, "tasks": [], "n_logs": 0, "n_markers": 0,
           "n_from_logs": 0, "n_tasks_counted": 0, "rows_read": None, "rows_kept": None,
           "task_seconds": None, "process_s_per_window": None,
           "process_s_per_window_kept": None, "ncpus_per_task": None,
           "core_s_per_window": None, "core_s_per_window_kept": None, "rows_written": None,
           "record": None, "record_written": None, "plan": None, "plan_sha256": None,
           "commit": None, "last_task_started": None, "verify": None, "why": why,
           "sources": sources, "job_ids": job_ids}

    # BANK_RECORD.json (bank_gate.py:172-208): the rows written, the plan of the bank
    broot = GC.resolve(bank_root, cfg)
    out["bank_root"] = broot
    rp = os.path.join(broot, "BANK_RECORD.json") if broot else None
    rec, w = GC.read_json(rp, cfg)
    if isinstance(rec, dict):
        out["record"] = GC.resolve(rp, cfg)
        _add(sources, out["record"])
        out["rows_written"] = _int(_dict(rec.get("counts")).get("rows_kept"))
        out["record_written"] = rec.get("written")
        _set_why(why, ("rows_written",), None if out["rows_written"] is not None else
                 "no counts.rows_kept in %s" % rp)
        ps = rec.get("plan_sha256")
        out["plan_sha256"] = ps if isinstance(ps, str) and ps else None
        out["plan"] = rec.get("plan") if isinstance(rec.get("plan"), str) else None
    else:
        why["rows_written"] = w or "%s is not a JSON object" % rp
    if out["plan_sha256"] is None:
        why["plan_sha256"] = ("no plan_sha256 in BANK_RECORD.json (%s): the markers' plan is "
                              "not checked" % (why.get("rows_written") or rp))
    # the commit: the plan's git (bank_plan.py:104-110, 379: a short sha, or "unknown")
    if out["plan"]:
        plan, w = GC.read_json(out["plan"], cfg)
        if isinstance(plan, dict):
            _add(sources, GC.resolve(out["plan"], cfg))
            g = plan.get("git")
            if isinstance(g, str) and g.strip() and g.strip() != "unknown":
                out["commit"] = g.strip()
            else:
                why["commit"] = "the plan %s records git %r" % (out["plan"], g)
        else:
            why["commit"] = "the plan BANK_RECORD.json names: %s" % (w or "not a JSON object")
    else:
        why["commit"] = why["plan"] = ("no plan path in BANK_RECORD.json (%s)"
                                       % (why.get("rows_written") or rp))

    # the markers and the logs
    markers, logs = {}, {}
    tdir = os.path.join(broot, "tasks") if broot else None
    if tdir and os.path.isdir(tdir):
        for name in os.listdir(tdir):
            mm = _MARKER.match(name)
            if mm:
                markers[int(mm.group(1))] = os.path.join(tdir, name)
    else:
        why["markers"] = "absent: %s" % tdir
    d = GC.resolve(task_logs_dir, cfg)
    out["task_logs_dir"] = d
    if d and os.path.isdir(d):
        for name in os.listdir(d):
            mm = _TASK_LOG.match(name)
            if mm:
                logs[int(mm.group(1))] = os.path.join(d, name)
    else:
        why["logs"] = "absent: %s" % d
    out["n_logs"] = len(logs)
    if not markers and not logs:
        why["tasks"] = "no marker and no task log (%s; %s)" % (
            why.get("markers") or "no task_<iiii>.json in %s" % tdir,
            why.get("logs") or "no bank_task_<i>.log in %s" % d)
    t0 = _float(_stage_sub(state, stage).get("array_submitted"))   # bank.py:690
    n_old = n_other = n_failed = 0
    for i in sorted(set(markers) | set(logs)):
        t = {"index": i, "rows_read": None, "rows_kept": None, "seconds": None, "host": None,
             "started": None, "source": None, "marker": markers.get(i), "log": logs.get(i),
             "why": {}}
        out["tasks"].append(t)
        lg, lw, earlier = (None, None, False)
        if i in logs:
            lg, lw, earlier = _task_log(logs[i], t0)
            if lg is not None:
                _add(sources, logs[i])
        mk, mw, other = (None, None, False)
        if i in markers:
            mk, mw, other = _task_marker(markers[i], out["plan_sha256"])
            n_other += 1 if other else 0
        if mk is not None:
            _add(sources, markers[i])
            t.update(rows_read=mk["rows_read"], rows_kept=mk["rows_kept"],
                     seconds=mk["seconds"], host=mk["host"], started=mk["started"],
                     source="marker")
            if mk["host"] is None:
                t["why"]["host"] = "no host in the marker %s" % markers[i]
            if lg is not None and lg["rows_read"] is not None and \
                    lg["rows_read"] != mk["rows_read"]:
                t["why"]["rows_read"] = ("the newest log %s reads %d, the marker's totals.read %d: "
                                         "the marker's figures stand"
                                         % (logs[i], lg["rows_read"], mk["rows_read"]))
            continue
        reasons = [x for x in (mw if i in markers else "no marker %s" % os.path.join(
            tdir or "", "task_%04d.json" % i), ) if x]
        if other:
            _set_why(t["why"], ("rows_read", "rows_kept", "seconds", "host", "source"),
                     "; ".join(reasons))
            continue
        if lg is not None and lg["rows_read"] is not None:
            t.update(rows_read=lg["rows_read"], rows_kept=lg["rows_kept"],
                     seconds=lg["seconds"], host=lg["host"], started=lg["started"],
                     source="log")
            t["why"]["source"] = "; ".join(reasons + ["the newest-round log's read line"])
            if lg["host"] is None:
                t["why"]["host"] = "no '[job] host=' line in %s" % logs[i]
            continue
        if i not in logs:
            reasons.append("no task log bank_task_%d.log" % i)
        elif lg is None:
            reasons.append(lw)
        else:
            reasons.append("%s: %s" % (logs[i], lg["why"]))
        if earlier:
            n_old += 1
        elif lg is not None and str(lg["why"]).startswith("FAILED"):
            n_failed += 1
        _set_why(t["why"], ("rows_read", "rows_kept", "seconds", "host", "source"),
                 "; ".join(x for x in reasons if x))
    counted = [t for t in out["tasks"] if t["source"] is not None]
    out["n_markers"] = sum(1 for t in counted if t["source"] == "marker")
    out["n_from_logs"] = sum(1 for t in counted if t["source"] == "log")
    out["n_tasks_counted"] = len(counted)
    how = ("%d task(s) counted: %d from their markers (seconds = finished - started, 1-s "
           "resolution), %d from a newest-round log's read line (S counts from bank_task.py's "
           "start, so it includes the plan's loading)%s" % (
               len(counted), out["n_markers"], out["n_from_logs"],
               "" if len(counted) == len(out["tasks"]) else
               "; %d not counted, among them %d with a marker of another plan, %d with only an "
               "earlier round's log, %d failed (see tasks[].why)"
               % (len(out["tasks"]) - len(counted), n_other, n_old, n_failed)))
    out["counting"] = how
    if counted:
        out["rows_read"] = sum(t["rows_read"] for t in counted)
        out["rows_kept"] = sum(t["rows_kept"] for t in counted)
        out["task_seconds"] = sum(t["seconds"] for t in counted)
        stamps = []
        for t in counted:
            e, _w = _iso_epoch(t["started"])
            if e is not None:
                stamps.append((e, t["started"]))
        out["last_task_started"] = max(stamps)[1] if stamps else None
        for key, den in (("process_s_per_window", "rows_read"),
                         ("process_s_per_window_kept", "rows_kept")):
            if out[den] > 0:
                out[key] = out["task_seconds"] / float(out[den])
            else:
                why[key] = "the counted tasks have no %s" % den
    else:
        _set_why(why, ("rows_read", "rows_kept", "task_seconds", "process_s_per_window",
                       "process_s_per_window_kept"),
                 "no task counted: %s" % (why.get("tasks") or how))

    # the array job(s) (bank.py:681) and the verification job (bank.py:742)
    jobs = stage_jobs(state, stage)
    arrays = [j for j in jobs if (j["role"] or "").startswith("bank array")]
    verifies = [j for j in jobs if (j["role"] or "").startswith("bank verify")]
    for j in arrays + verifies[-1:]:
        _add(job_ids, j["id"])
    seen, per_why = [], []
    for j in arrays:
        n = j["ncpus"]
        if n is None:
            u, w = _usage(qstat, j["id"])
            n = u["ncpus"] if u is not None else None
            if n is None:
                per_why.append(w or "%s: no ncpus in its PBS record" % j["id"])
        if n is not None:
            seen.append((j["id"], n))
    if seen:
        out["ncpus_per_task"] = seen[-1][1]
        if len(set(n for _i, n in seen)) > 1:
            why["ncpus_per_task"] = "the rounds' arrays differ (%s): the last's" % ", ".join(
                "%s %d" % s for s in seen)
    elif not arrays:
        why["ncpus_per_task"] = "no 'bank array' job in stage %s of the state" % stage
    else:
        why["ncpus_per_task"] = ("the array's qsub line (launch_bank.sh, recorded as %r) names no "
                                 "ncpus; %s" % (["launch_bank.sh", "array"],
                                                "; ".join(sorted(set(per_why)))))
    for key, base in (("core_s_per_window", "process_s_per_window"),
                      ("core_s_per_window_kept", "process_s_per_window_kept")):
        if out[base] is not None and out["ncpus_per_task"] is not None:
            out[key] = out[base] * out["ncpus_per_task"]
        else:
            why[key] = _cause(out, (base, "ncpus_per_task"), "")

    v = {"job": None, "role": None, "walltime_s": None, "ncpus": None, "core_h": None,
         "why": {}}
    if not verifies:
        _set_why(v["why"], ("walltime_s", "ncpus", "core_h"),
                 "no 'bank verify' job in stage %s of the state" % stage)
    else:
        j = verifies[-1]
        v["job"], v["role"] = j["id"], j["role"]
        wall, w = _sum_walls([j], qstat)
        v["walltime_s"] = wall
        _set_why(v["why"], ("walltime_s",), w)
        n = j["ncpus"]
        if n is None:
            u, w2 = _usage(qstat, j["id"])
            n = u["ncpus"] if u is not None else None
            _set_why(v["why"], ("ncpus",), None if n is not None else (w2 or "no ncpus"))
        v["ncpus"] = n
        if wall is not None and n is not None:
            v["core_h"] = wall * n / 3600.0
        else:
            v["why"]["core_h"] = _cause(v, ("walltime_s", "ncpus"), "")
        if len(verifies) > 1:
            v["why"]["job"] = "the last of %d verification jobs" % len(verifies)
    out["verify"] = v
    return out


# ------------------------------------------------------- G7: evaluation ---

def _eval_logs(logs_dir):
    """Every job log of the evaluation (ev_rec_submit.py:404, one per unit,
    written again by each run): its EVAL JOB line, REC SAMPLE OK stems,
    bank lines and whether it is the report's."""
    out = []
    for p in sorted(glob.glob(os.path.join(glob.escape(logs_dir), "*.log"))):
        text, _w = GC.read_text(p)
        if text is None:
            continue
        ej = _EVAL_JOB.findall(text)
        host, job, ncpus = (ej[-1] if ej else (None, None, None))
        out.append({"path": p, "mtime": _mtime(p), "host": host,
                    "job": job if job and job != "<none>" else None,
                    "ncpus_pbs": _int(ncpus) if ncpus else None,
                    "stems": _REC_SAMPLE_OK.findall(text),
                    "banks": dict((b, int(n)) for b, n, _w2 in _REC_BANK.findall(text)),
                    "report_ok": bool(_REC_REPORT_OK.search(text))})
    return out


def _qstat_fields_into(e, qstat, job):
    for key in ("walltime_s", "cput_s", "mem_gib"):
        e[key] = None
    if not job:
        _set_why(e["why"], ("walltime_s", "cput_s", "mem_gib"), "no PBS job id in the job log")
        return
    u, w = _usage(qstat, job)
    for key in ("walltime_s", "cput_s", "mem_gib"):
        e[key] = None if u is None else u[key]
        _set_why(e["why"], (key,), None if e[key] is not None else
                 (w or "%s: no %s in its PBS record" % (job, key)))


def eval_report(eval_root, cfg=None, qstat=None):
    """G7 from one recordings evaluation (sec. 4 H2).

    Per ensemble (`ensembles`, by name), from its provenance
    `<eval_root>/samples/<stem>_sample.json` (ev_rec_sample.py:320-337):
    seconds, ncpus, torch_threads, core_h_allocated = seconds x ncpus /
    3600, n_post, n_draw_rows (`n_draw`), n_rows_sim (`n`), M; from the
    job log of `<eval_root>/jobs/logs/` whose `REC SAMPLE OK: <stem>` line
    names it: the job id (its `EVAL JOB:` line), and n_windows_real, the sum
    over the ensemble's recording banks of the log's `bank <r>: <n>
    window(s)` lines; with qstat walltime_s, cput_s, mem_gib. `report`: the
    report job likewise when found (its log's `REC REPORT OK` line; seconds
    the sum of REC_REPORT_COMPLETE.json's metrics, figures and report
    seconds; ncpus the PBS allocation its EVAL JOB line prints)."""
    why, sources, job_ids = {}, [], []
    root = GC.resolve(eval_root, cfg)
    out = {"eval_root": root, "ensembles": [], "report": None, "why": why,
           "sources": sources, "job_ids": job_ids}
    if not (root and os.path.isdir(root)):
        why["ensembles"] = why["report"] = "absent: %s" % root
        return out
    logs_dir = os.path.join(root, "jobs", "logs")
    logs = _eval_logs(logs_dir) if os.path.isdir(logs_dir) else []
    if not os.path.isdir(logs_dir):
        why["logs"] = "absent: %s" % logs_dir
    samples = sorted(glob.glob(os.path.join(glob.escape(os.path.join(root, "samples")),
                                            "*_sample.json")))
    if not samples:
        why["ensembles"] = "no <stem>_sample.json in %s" % os.path.join(root, "samples")
    for sp in samples:
        e = {"ensemble": None, "stem": None, "sample_json": sp, "seconds": None, "ncpus": None,
             "torch_threads": None, "core_h_allocated": None, "n_post": None,
             "n_draw_rows": None, "n_rows_sim": None, "n_windows_real": None,
             "windows_by_bank": {}, "M": None, "log": None, "job_id": None, "host": None,
             "walltime_s": None, "cput_s": None, "mem_gib": None, "why": {}}
        obj, w = GC.read_json(sp)
        if not isinstance(obj, dict):
            _set_why(e["why"], ("sample_json", "seconds", "ncpus", "core_h_allocated"),
                     w or "not a JSON object")
            out["ensembles"].append(e)
            continue
        _add(sources, sp)
        if obj.get("schema") != "rec_eval_sample/1":
            e["why"]["schema"] = "schema %r, not rec_eval_sample/1" % obj.get("schema")
        e["ensemble"] = obj.get("ensemble")
        e["stem"] = obj.get("stem") or os.path.basename(sp)[:-len("_sample.json")]
        for f, key, conv in (("seconds", "seconds", _float), ("ncpus", "ncpus", _int),
                             ("torch_threads", "torch_threads", _int),
                             ("n_post", "n_post", _int), ("n_draw_rows", "n_draw", _int),
                             ("n_rows_sim", "n", _int), ("M", "M", _int)):
            e[f] = conv(obj.get(key))
            _set_why(e["why"], (f,), None if e[f] is not None else
                     "no %s in %s" % (key, os.path.basename(sp)))
        if e["seconds"] is not None and e["ncpus"] is not None:
            e["core_h_allocated"] = e["seconds"] * e["ncpus"] / 3600.0
        else:
            e["why"]["core_h_allocated"] = _cause(e, ("seconds", "ncpus"), "")
        hits = [lg for lg in logs if e["stem"] in lg["stems"]]
        lg = max(hits, key=lambda x: x["mtime"] or 0.0) if hits else None
        banks = obj.get("banks") if isinstance(obj.get("banks"), list) else []
        if lg is None:
            _set_why(e["why"], ("log", "job_id", "n_windows_real"),
                     "no job log in %s with 'REC SAMPLE OK: %s'" % (logs_dir, e["stem"]))
        else:
            e["log"], e["job_id"], e["host"] = lg["path"], lg["job"], lg["host"]
            _add(sources, lg["path"])
            _add(job_ids, lg["job"])
            if len(hits) > 1:
                e["why"]["log"] = "%d logs name the stem: the newest" % len(hits)
            e["windows_by_bank"] = dict((b, lg["banks"][b]) for b in banks if b in lg["banks"])
            lost = [b for b in banks if b not in lg["banks"]]
            if banks and not lost:
                e["n_windows_real"] = sum(e["windows_by_bank"].values())
            else:
                e["why"]["n_windows_real"] = ("no 'bank <r>: <n> window(s)' line for %s in %s"
                                              % (", ".join(lost) if lost else "the banks",
                                                 lg["path"]))
            if lg["job"] is None:
                e["why"]["job_id"] = "no PBS job id on the EVAL JOB line of %s" % lg["path"]
        _qstat_fields_into(e, qstat, e["job_id"])
        out["ensembles"].append(e)
    out["ensembles"].sort(key=lambda x: (str(x["ensemble"]), str(x["stem"])))

    # the report job (ev_rec_report.py:492-510)
    reps = [lg for lg in logs if lg["report_ok"]]
    rcp = os.path.join(root, "REC_REPORT_COMPLETE.json")
    rc, w = GC.read_json(rcp)
    if not reps and not isinstance(rc, dict):
        why["report"] = ("no job log with 'REC REPORT OK' in %s and %s" % (logs_dir, w))
        return out
    r = {"log": None, "job_id": None, "host": None, "record": None, "finished": None,
         "seconds": None, "seconds_parts": None, "ncpus": None, "core_h_allocated": None,
         "why": {}}
    if reps:
        lg = max(reps, key=lambda x: x["mtime"] or 0.0)
        r["log"], r["job_id"], r["host"], r["ncpus"] = (lg["path"], lg["job"], lg["host"],
                                                        lg["ncpus_pbs"])
        _add(sources, lg["path"])
        _add(job_ids, lg["job"])
        _set_why(r["why"], ("ncpus",), None if r["ncpus"] is not None else
                 "no ncpus on the EVAL JOB line of %s" % lg["path"])
    else:
        _set_why(r["why"], ("log", "job_id", "ncpus"),
                 "no job log with 'REC REPORT OK' in %s" % logs_dir)
    if isinstance(rc, dict):
        r["record"], r["finished"] = rcp, rc.get("finished")
        _add(sources, rcp)
        parts = rc.get("seconds") if isinstance(rc.get("seconds"), dict) else {}
        vals = [_float(parts.get(k)) for k in ("metrics", "figures", "report")]
        r["seconds_parts"] = parts or None
        if parts and None not in vals:
            r["seconds"] = sum(vals)
        else:
            r["why"]["seconds"] = "seconds.metrics/figures/report not all in %s" % rcp
    else:
        _set_why(r["why"], ("seconds", "record"), w)
    if r["seconds"] is not None and r["ncpus"] is not None:
        r["core_h_allocated"] = r["seconds"] * r["ncpus"] / 3600.0
    else:
        r["why"]["core_h_allocated"] = _cause(r, ("seconds", "ncpus"), "")
    _qstat_fields_into(r, qstat, r["job_id"])
    out["report"] = r
    return out


# ----------------------------------------------------- G5: re-detection ---

def redetect_report(out_root, cfg=None):
    """G5 from one re-detection run's records (sec. 4 H2).

    Tasks: those of `<out_root>/REEXTRACTION_RECORD.json`
    (sim_reextract_gate.py:314-335), else every `<out_root>/<campaign>/
    <sweep>/` holding a mea_env.json or a mea_manifest.json. Per task, read
    as c8_diag.py task_facts does: workers and host from mea_env.json
    (submit_mea_array.sh:266-289), simulations = mea_manifest.json's
    total_done (process_campaign.py:474-484), seconds = the manifest's mtime
    less mea_env.json's `written` (the run's start; its UTC offset read);
    s_per_sim_per_worker = seconds x workers / simulations (one worker per
    topology, D-071). n_side from the record's extra_args (`--n_side N`,
    sim_reextract_plan.py:883; without the record, the tasks'), electrodes
    = n_side^2 (the plan's n_e, D-015). summary: n, median, min, max, sum
    of s_per_sim_per_worker over the tasks."""
    why, sources, job_ids = {}, [], []
    root = GC.resolve(out_root, cfg)
    out = {"out_root": root, "record": None, "record_written": None, "extra_args": None,
           "n_side": None, "electrodes": None, "tasks": [], "summary": _stats([]),
           "why": why, "sources": sources, "job_ids": job_ids}
    if not (root and os.path.isdir(root)):
        why["tasks"] = "absent: %s" % root
        _set_why(why, ("record", "n_side", "electrodes", "summary"), why["tasks"])
        return out
    rp = os.path.join(root, "REEXTRACTION_RECORD.json")
    rec, w = GC.read_json(rp)
    dirs = []
    if isinstance(rec, dict):
        out["record"], out["record_written"] = rp, rec.get("written")
        _add(sources, rp)
        out["extra_args"] = rec.get("extra_args")
        for t in rec.get("tasks") or []:
            if isinstance(t, dict) and t.get("out_dir"):
                name = "%s/%s" % (t.get("campaign"), t.get("sweep"))
                dirs.append((name, GC.resolve(str(t["out_dir"]), cfg), _int(t.get("n_topos"))))
    else:
        why["record"] = w or "%s is not a JSON object" % rp
        found = set()
        for f in ("mea_env.json", "mea_manifest.json"):
            for p in glob.glob(os.path.join(glob.escape(root), "*", "*", f)):
                found.add(os.path.dirname(p))
        for dd in sorted(found):
            name = "%s/%s" % (os.path.basename(os.path.dirname(dd)), os.path.basename(dd))
            dirs.append((name, dd, None))
        why["tasks"] = ("no record: every <campaign>/<sweep> folder with a mea_env.json or "
                        "mea_manifest.json (%d)" % len(dirs))
    for name, dd, n_topos in dirs:
        t = {"task": name, "out_dir": dd, "workers": None, "simulations": None,
             "n_topos": n_topos, "seconds": None, "s_per_sim_per_worker": None, "host": None,
             "job_id": None, "started": None, "why": {}}
        env, w1 = GC.read_json(os.path.join(dd, "mea_env.json"))
        man_p = os.path.join(dd, "mea_manifest.json")
        man, w2 = GC.read_json(man_p)
        start = None
        if isinstance(env, dict):
            _add(sources, os.path.join(dd, "mea_env.json"))
            t["workers"] = _int(env.get("workers"))
            t["host"] = env.get("host")
            t["job_id"] = env.get("pbs_jobid") or None
            t["started"] = env.get("written")
            _add(job_ids, t["job_id"])
            start, w3 = _epoch_of(env.get("written"))
            _set_why(t["why"], ("seconds",), w3)
            if out["extra_args"] is None and not isinstance(rec, dict):
                out["extra_args"] = env.get("extra_args")
            _set_why(t["why"], ("workers",), None if t["workers"] is not None else
                     "no workers in mea_env.json")
        else:
            _set_why(t["why"], ("workers", "seconds", "host"), w1)
        if isinstance(man, dict):
            _add(sources, man_p)
            t["simulations"] = _int(man.get("total_done"))
            if t["n_topos"] is None:
                t["n_topos"] = _int(man.get("n_topos"))
            if _int(man.get("total_done")) != _int(man.get("total_iters")):
                t["why"]["simulations"] = ("total_done %s of total_iters %s (the task did not "
                                           "finish every iteration)"
                                           % (man.get("total_done"), man.get("total_iters")))
            end = _mtime(man_p)
            if start is not None and end is not None:
                t["seconds"] = end - start
                if t["seconds"] <= 0:
                    t["seconds"] = None
                    t["why"]["seconds"] = ("mea_manifest.json's mtime is not after mea_env.json's "
                                           "written (a copied file?)")
        else:
            _set_why(t["why"], ("simulations", "seconds"),
                     "%s (without its manifest the task did not finish)" % (w2 or man_p))
        if t["seconds"] is not None and t["workers"] and t["simulations"]:
            t["s_per_sim_per_worker"] = t["seconds"] * t["workers"] / float(t["simulations"])
            if t["n_topos"] is not None and t["workers"] > t["n_topos"]:
                t["why"]["s_per_sim_per_worker"] = (
                    "%d workers for %d topologies: %d idle (process_campaign.py), counted"
                    % (t["workers"], t["n_topos"], t["workers"] - t["n_topos"]))
        else:
            _set_why(t["why"], ("s_per_sim_per_worker",),
                     _cause(t, ("seconds", "workers", "simulations"), "workers or simulations 0"))
        out["tasks"].append(t)
    out["summary"] = _stats([t["s_per_sim_per_worker"] for t in out["tasks"]])
    if not out["tasks"]:
        why["summary"] = why.get("tasks") or "no task"
    else:
        _set_why(why, ("summary",), _stats_why(out["tasks"], "s_per_sim_per_worker", "task(s)"))
    mm = _N_SIDE.search(str(out["extra_args"] or ""))
    if mm:
        out["n_side"] = int(mm.group(1))
        out["electrodes"] = out["n_side"] ** 2
        if not isinstance(rec, dict):
            why["n_side"] = "from the tasks' mea_env.json extra_args (no record)"
    else:
        _set_why(why, ("n_side", "electrodes"), "no '--n_side N' in extra_args %r"
                 % (out["extra_args"],))
    return out


# ------------------------------------------------------- G8: extraction ---

def extract_report(state, stage, out_root, cfg=None, qstat=None):
    """G8 from the LindDUPCoarse real extraction (sec. 4 H2).

    The stage's jobs (stage_jobs: the array, role `extraction array`, and
    the aggregation, inputs.py:240-244); the cohort manifest
    `<out_root>/cohort_manifest.json` (cohort_manifest.py:373-419: per well
    culture, out_dir, T_rec, n_present; preprocessing.fs_raw); without it,
    every traces_meta.json under out_root (run_channel_subset_extraction.py
    :240-243). The per-well job: the array job's logs (its recorded log
    pattern `..._<index>.log`), whose `RUN_ARGV: host <h>, job <id>` line
    (stage_job.sh:45) names the subjob and whose `[array i] culture / out_dir`
    lines name the well (run_extractor_array_mea.pbs:160,162).

    Per well: walltime_s (PBS, with qstat), ncpus (PBS; else the stage's
    sub.cores.per, the element's cores of record, inputs.py:216), core_h =
    walltime_s x ncpus / 3600, with qstat mem_gib, cput_s; electrodes
    (n_present), duration_s (T_rec), fs_hz (fs_raw) from the manifest.
    `summary`: _stats of core_h, walltime_s, electrodes, duration_s, mem_gib,
    cput_s over the wells."""
    why, sources, job_ids = {}, [], []
    root = GC.resolve(out_root, cfg)
    jobs = stage_jobs(state, stage)
    sub = _stage_sub(state, stage)
    per = _int((sub.get("cores") or {}).get("per")) if isinstance(sub.get("cores"), dict) else None
    out = {"out_root": root, "manifest": None, "manifest_created": None,
           "extractor_commit": None, "fs_hz": None, "n_wells": None, "wells": [], "jobs": jobs,
           "summary": {}, "why": why, "sources": sources, "job_ids": job_ids}

    # the wells
    mp = os.path.join(root, "cohort_manifest.json") if root else None
    man, w = GC.read_json(mp)
    wells = []
    if isinstance(man, dict):
        out["manifest"], out["manifest_created"] = mp, man.get("created_utc")
        out["extractor_commit"] = man.get("extractor_commit")
        _add(sources, mp)
        pre = man.get("preprocessing") if isinstance(man.get("preprocessing"), dict) else {}
        out["fs_hz"] = _float(pre.get("fs_raw"))
        for wl in man.get("wells") or []:
            if not isinstance(wl, dict):
                continue
            c = wl.get("culture")
            wells.append({"culture": c if isinstance(c, str) else None,
                          "out_dir": os.path.normpath(os.path.join(root, str(wl.get("out_dir")))),
                          "electrodes": _int(wl.get("n_present")),
                          "duration_s": _float(wl.get("T_rec")), "fs_hz": out["fs_hz"]})
    else:
        why["manifest"] = w or "%s is not a JSON object" % mp
        if root and os.path.isdir(root):
            for p in sorted(glob.glob(os.path.join(glob.escape(root), "**", "traces_meta.json"),
                                      recursive=True)):
                meta, _w = GC.read_json(p)
                if not isinstance(meta, dict):
                    continue
                _add(sources, p)
                wells.append({"culture": None, "out_dir": os.path.normpath(os.path.dirname(p)),
                              "electrodes": _int(meta.get("n_present")),
                              "duration_s": _float(meta.get("T_rec")),
                              "fs_hz": _float(meta.get("fs_raw"))})
            why["wells"] = ("no cohort manifest: the %d traces_meta.json under %s"
                            % (len(wells), root))
    out["n_wells"] = len(wells) if (wells or isinstance(man, dict)) else None
    _set_why(why, ("fs_hz",), None if out["fs_hz"] is not None else (
        "no manifest: per well from traces_meta.json" if wells else why.get("manifest")))

    # the per-well logs of the array job(s)
    arrays = [j for j in jobs if (j["role"] or "").startswith("extraction array")]
    by_dir, by_culture = {}, {}
    if not arrays:
        why["logs"] = "no 'extraction array' job in stage %s of the state" % stage
    for j in arrays:
        pat = j["log"] or ""
        if "<index>" not in pat:
            why["logs"] = "the array's recorded log %r has no <index>" % pat
            continue
        head, tail = os.path.basename(pat).split("<index>", 1)
        ldir = GC.resolve(os.path.dirname(pat), cfg)
        if not (ldir and os.path.isabs(ldir) and os.path.isdir(ldir)):
            why["logs"] = "absent: %s" % (ldir or pat)
            continue
        rx = re.compile("^" + re.escape(head) + r"(\d+)" + re.escape(tail) + "$")
        for p in sorted(glob.glob(os.path.join(glob.escape(ldir), glob.escape(head) + "*" +
                                               glob.escape(tail)))):
            mm = rx.match(os.path.basename(p))
            text = GC.read_text(p)[0] if mm else None
            if text is None:
                continue
            _add(sources, p)
            ra = _RUN_ARGV.findall(text)
            kv = dict((k, v) for _i, k, v in _ARRAY_KV.findall(text))
            info = {"array_index": int(mm.group(1)), "log": p,
                    "host": ra[-1][0] if ra else None,
                    "job_id": ra[-1][1] if ra and ra[-1][1] != "<none>" else None,
                    "mtime": _mtime(p)}
            if kv.get("out_dir"):
                k_ = os.path.normpath(GC.resolve(kv["out_dir"], cfg))
                if k_ not in by_dir or (by_dir[k_]["mtime"] or 0) < (info["mtime"] or 0):
                    by_dir[k_] = info
            if kv.get("culture"):
                c = kv["culture"]
                if c not in by_culture or (by_culture[c]["mtime"] or 0) < (info["mtime"] or 0):
                    by_culture[c] = info

    for wl in wells:
        e = dict(wl)
        e.update({"array_index": None, "log": None, "job_id": None, "host": None,
                  "walltime_s": None, "ncpus": None, "core_h": None, "mem_gib": None,
                  "cput_s": None, "why": {}})
        info = by_dir.get(wl["out_dir"]) or (by_culture.get(wl["culture"])
                                             if wl["culture"] else None)
        if info is None:
            _set_why(e["why"], ("array_index", "log", "host", "job_id", "walltime_s", "mem_gib",
                                "cput_s"), "no array log names this well (%s)" % wl["out_dir"])
        else:
            for k in ("array_index", "log", "job_id", "host"):
                e[k] = info[k]
            _add(job_ids, info["job_id"])
            if info["job_id"] is None:
                _set_why(e["why"], ("job_id", "host", "walltime_s", "mem_gib", "cput_s"),
                         "no RUN_ARGV job line in %s" % info["log"])
        u, w = (None, e["why"].get("job_id")) if e["job_id"] is None else _usage(qstat,
                                                                                 e["job_id"])
        for key in ("walltime_s", "mem_gib", "cput_s"):
            e[key] = None if u is None else u[key]
            _set_why(e["why"], (key,), None if e[key] is not None else (
                w or "%s: no %s in its PBS record" % (e["job_id"], key)))
        e["ncpus"] = u["ncpus"] if (u is not None and u["ncpus"] is not None) else per
        if e["ncpus"] is not None and (u is None or u["ncpus"] is None):
            e["why"]["ncpus"] = "the stage's sub.cores.per (the element's cores of record)"
        elif e["ncpus"] is None:
            e["why"]["ncpus"] = "neither a PBS record nor sub.cores.per"
        if e["walltime_s"] is not None and e["ncpus"] is not None:
            e["core_h"] = e["walltime_s"] * e["ncpus"] / 3600.0
        else:
            e["why"]["core_h"] = _cause(e, ("walltime_s", "ncpus"), "")
        for k in ("electrodes", "duration_s", "fs_hz"):
            if e[k] is None:
                e["why"][k] = "not in the %s" % ("manifest" if out["manifest"] else
                                                 "traces_meta.json")
        out["wells"].append(e)
    if not wells:
        why["wells"] = why.get("wells") or why.get("manifest") or "no well"
    for k in ("core_h", "walltime_s", "electrodes", "duration_s", "mem_gib", "cput_s"):
        out["summary"][k] = _stats([e[k] for e in out["wells"]])
        _set_why(why, ("summary." + k,), _stats_why(out["wells"], k, "well(s)") if
                 out["wells"] else why.get("wells"))
    return out


# -------------------------------------------------------------- the rows ---

def _note(*parts):
    """The parts that are not empty, each once, joined by '; '."""
    out = []
    for p in parts:
        if p and str(p) not in out:
            out.append(str(p))
    return "; ".join(out)


def _rows_members(proj, mem):
    rows = []
    mem = [m for m in mem if isinstance(m, dict)] if isinstance(mem, list) else None
    if not mem or (len(mem) == 1 and mem[0].get("seed") is None):
        text = (NO_REPORT if not mem
                else (mem[0].get("why") or {}).get("seed"))
        rows.append(GC.row("G3", "existing best fit %s: wall time per pass of a member" % proj,
                           None, "s", (mem[0].get("dir") if mem else "") or "", "", "", text))
        return rows
    for m in mem:
        w = m.get("why") or {}
        label = "existing best fit %s (%s), member seed %s" % (proj, m.get("device"), m.get("seed"))
        src = m.get("record") or m.get("dir") or ""
        if m.get("record"):
            date, dnote = GC.file_date(m["record"]), "date: the record file's mtime"
        else:
            subs = [j.get("submitted_utc") for j in m.get("jobs") or [] if j.get("submitted_utc")]
            date, dnote = (_day(subs[-1]), "date: its last job's submission") if subs else ("", "")
        size = "passes_run %s = epochs_run %s x passes/epochs %s/%s" % (
            m.get("passes_run"), m.get("epochs_run"), m.get("passes"), m.get("epochs"))
        alloc = "ncpus %s, ngpus %s, %d job(s)" % (m.get("ncpus"), m.get("ngpus"),
                                                   len(m.get("jobs") or []))
        rows.append(GC.row("G3", label + ": wall time per pass", m.get("wall_per_pass_s"), "s",
                           src, "", date, _note(WALL_NOTE, size, alloc, w.get("wall_per_pass_s"),
                                                w.get("wall_s"), w.get("epochs_run"), dnote)))
        wall = m.get("wall_s")
        rows.append(GC.row("G3", label + ": wall time", None if wall is None else wall / 3600.0,
                           "h", src, "", date, _note(WALL_NOTE, w.get("wall_s"), dnote)))
        if m.get("device") == "cuda":
            g = m.get("gpu") or {}
            gn = ("GPU index %s, %s sample(s) every 5 s, median %s %%, max %s %%" % (
                m.get("gpu_index"), g.get("n_samples"), g.get("median_util"), g.get("max_util"))
                  if g.get("n_samples") else None)
            rows.append(GC.row("G3", label + ": GPU utilisation, mean", g.get("mean_util"), "%",
                               src, "", date, _note(gn, g.get("why"), w.get("gpu"), dnote)))
            rows.append(GC.row("G3", label + ": GPU memory used, max", g.get("max_mem_mib"), "MiB",
                               src, "", date, _note("nvidia-smi memory.used of that GPU",
                                                    g.get("why"), w.get("gpu"), dnote)))
        ids = ", ".join(m.get("job_ids") or [])
        rows.append(GC.row("G3", label + ": peak host memory (PBS resources_used.mem)",
                           m.get("mem_gib"), "GiB", ids, "", date,
                           _note("max over its jobs", w.get("mem_gib"))))
        cput = m.get("cput_s")
        rows.append(GC.row("G3", label + ": CPU time (PBS resources_used.cput)",
                           None if cput is None else cput / 3600.0, "h", ids, "", date,
                           _note("sum over its jobs", w.get("cput_s"))))
    return rows


def _rows_redetect(proj, rep):
    rep = rep if isinstance(rep, dict) else None
    w = (rep or {}).get("why") or {}
    s = (rep or {}).get("summary") or _stats([])
    src = (rep or {}).get("record") or (rep or {}).get("out_root") or ""
    date = _day((rep or {}).get("record_written"))
    ns = (rep or {}).get("n_side")
    geo = ("n_side %s, %s electrodes" % (ns, (rep or {}).get("electrodes")) if ns is not None
           else "geometry not recorded")
    workers = sorted(set(t.get("workers") for t in (rep or {}).get("tasks") or []
                         if t.get("workers") is not None))
    base = _note("existing re-detection %s (%s)" % (proj, geo),
                 "%s of %d task(s); workers %s; seconds = mea_manifest.json mtime - mea_env.json "
                 "written; one worker per topology (D-071)"
                 % (s.get("n"), len((rep or {}).get("tasks") or []), workers),
                 w.get("summary"), w.get("n_side"), None if rep else NO_REPORT)
    label = "existing re-detection %s (%s): seconds per simulation per worker" % (proj, geo)
    return [GC.row("G5", label + ", median over tasks", s.get("median"), "s", src, "", date, base),
            GC.row("G5", label + ", min over tasks", s.get("min"), "s", src, "", date, base),
            GC.row("G5", label + ", max over tasks", s.get("max"), "s", src, "", date, base)]


def _rows_bank(proj, rep):
    rep = rep if isinstance(rep, dict) else None
    r = rep or {}
    w = r.get("why") or {}
    v = r.get("verify") or {}
    vw = v.get("why") or {}
    nr = None if rep else NO_REPORT
    logs = r.get("task_logs_dir") or r.get("bank_root") or ""
    commit = r.get("commit") or ""
    cn = None if commit else ("commit: %s" % w["commit"] if w.get("commit") else None)
    tdate = _day(r.get("last_task_started"))
    tnote = "date: the last counted task's start"
    how = r.get("counting")
    lab = "bank %s" % proj

    def per_window(key, what, unit):
        return GC.row("G6", "%s: %s" % (lab, what), r.get(key), unit, logs, commit, tdate,
                      _note(how, w.get(key), "ncpus per task %s" % r.get("ncpus_per_task")
                            if key.startswith("core") else None, tnote, cn, nr))

    return [
        per_window("process_s_per_window", "process seconds per window read (task seconds / "
                   "rows read)", "s"),
        per_window("core_s_per_window", "core seconds per window read", "core s"),
        per_window("process_s_per_window_kept", "process seconds per window kept (task seconds / "
                   "rows kept: the bank's windows)", "s"),
        per_window("core_s_per_window_kept", "core seconds per window kept", "core s"),
        GC.row("G6", lab + ": rows read by the counted tasks", r.get("rows_read"), "windows",
               logs, commit, tdate, _note(how, w.get("rows_read"), cn, nr)),
        GC.row("G6", lab + ": seconds of the counted tasks", r.get("task_seconds"), "s",
               logs, commit, tdate, _note(how, w.get("task_seconds"), cn, nr)),
        GC.row("G6", lab + ": rows written (BANK_RECORD.json counts.rows_kept)",
               r.get("rows_written"), "windows", r.get("record") or "", commit,
               _day(r.get("record_written")), _note(w.get("rows_written"), cn, nr)),
        GC.row("G6", lab + ": verification job core hours", v.get("core_h"), "core h",
               v.get("job") or "", "", "", _note("walltime %s s x ncpus %s"
                                                 % (v.get("walltime_s"), v.get("ncpus")),
                                                 vw.get("core_h"), vw.get("walltime_s"),
                                                 vw.get("ncpus"), vw.get("job"),
                                                 "commit: the job runs SBI's tools/bank_verify.py, "
                                                 "not the bank plan's code", nr)),
    ]


def _rows_eval(proj, rep):
    rows = []
    r = rep if isinstance(rep, dict) else {}
    w = r.get("why") or {}
    if not r.get("ensembles"):
        rows.append(GC.row("G7", "recordings evaluation %s: sampling seconds of an ensemble"
                           % proj, None, "s", r.get("eval_root") or "", "", "",
                           w.get("ensembles") or NO_REPORT))
    for e in r.get("ensembles") or []:
        ew = e.get("why") or {}
        lab = "recordings evaluation %s, ensemble %s" % (proj, e.get("ensemble") or e.get("stem"))
        src = e.get("sample_json") or ""
        date = GC.file_date(src) if src else ""
        dn = "date: the sample JSON's mtime"
        size = ("M %s members, n_post %s, %s draw row(s) of %s simulated report row(s), %s recorded "
                "window(s); ncpus %s, torch threads %s" % (
                    e.get("M"), e.get("n_post"), e.get("n_draw_rows"), e.get("n_rows_sim"),
                    e.get("n_windows_real"), e.get("ncpus"), e.get("torch_threads")))
        jid = e.get("job_id") or ""
        rows += [
            GC.row("G7", lab + ": sampling seconds", e.get("seconds"), "s", src, "", date,
                   _note(size, ew.get("seconds"), dn)),
            GC.row("G7", lab + ": core hours allocated (seconds x ncpus)",
                   e.get("core_h_allocated"), "core h", src, "", date,
                   _note(ew.get("core_h_allocated"), dn)),
            GC.row("G7", lab + ": recorded windows sampled", e.get("n_windows_real"), "windows",
                   e.get("log") or src, "", date, _note(e.get("windows_by_bank") and
                                                        "by bank %s" % e.get("windows_by_bank"),
                                                        ew.get("n_windows_real"), dn)),
            GC.row("G7", lab + ": PBS walltime", e.get("walltime_s"), "s", jid, "", date,
                   ew.get("walltime_s")),
            GC.row("G7", lab + ": PBS CPU time", None if e.get("cput_s") is None
                   else e["cput_s"] / 3600.0, "h", jid, "", date, ew.get("cput_s")),
            GC.row("G7", lab + ": PBS peak memory", e.get("mem_gib"), "GiB", jid, "", date,
                   ew.get("mem_gib")),
        ]
    rp = r.get("report")
    if rp is None:
        rows.append(GC.row("G7", "recordings evaluation %s, report job: seconds" % proj, None,
                           "s", r.get("eval_root") or "", "", "", w.get("report") or NO_REPORT))
        return rows
    rw = rp.get("why") or {}
    lab = "recordings evaluation %s, report job" % proj
    date = _day(rp.get("finished"))
    jid = rp.get("job_id") or ""
    rows += [
        GC.row("G7", lab + ": seconds (metrics + figures + report)", rp.get("seconds"), "s",
               rp.get("record") or "", "", date, _note("parts %s" % rp.get("seconds_parts"),
                                                       rw.get("seconds"))),
        GC.row("G7", lab + ": core hours allocated (seconds x ncpus)", rp.get("core_h_allocated"),
               "core h", rp.get("record") or "", "", date,
               _note("ncpus %s (PBS)" % rp.get("ncpus"), rw.get("core_h_allocated"),
                     rw.get("ncpus"))),
        GC.row("G7", lab + ": PBS walltime", rp.get("walltime_s"), "s", jid, "", date,
               rw.get("walltime_s")),
        GC.row("G7", lab + ": PBS CPU time", None if rp.get("cput_s") is None
               else rp["cput_s"] / 3600.0, "h", jid, "", date, rw.get("cput_s")),
        GC.row("G7", lab + ": PBS peak memory", rp.get("mem_gib"), "GiB", jid, "", date,
               rw.get("mem_gib")),
    ]
    return rows


def _rows_extract(proj, rep):
    rep = rep if isinstance(rep, dict) else None
    r = rep or {}
    w = r.get("why") or {}
    s = r.get("summary") or {}
    src = r.get("manifest") or r.get("out_root") or ""
    date = _day(r.get("manifest_created"))
    commit = r.get("extractor_commit") or ""
    nr = None if rep else NO_REPORT
    lab = "%s real extraction" % proj
    rows = [GC.row("G8", lab + ": wells", r.get("n_wells"), "wells", src, commit, date,
                   _note(w.get("wells"), w.get("manifest"), nr))]

    def stat_rows(key, what, unit, kinds=("median", "min", "max")):
        st = s.get(key) or _stats([])
        n = _note("over %s of %s well(s)" % (st.get("n"), r.get("n_wells")),
                  w.get("summary." + key), nr)
        return [GC.row("G8", "%s: %s per well, %s" % (lab, what, k), st.get(k), unit, src,
                       commit, date, n) for k in kinds]

    rows += stat_rows("core_h", "core hours (PBS walltime x ncpus)", "core h",
                      kinds=("median", "min", "max", "sum"))
    rows += stat_rows("walltime_s", "PBS walltime", "s")
    rows += stat_rows("mem_gib", "PBS peak memory", "GiB", kinds=("max",))
    rows += stat_rows("cput_s", "PBS CPU time", "s", kinds=("median",))
    rows += stat_rows("electrodes", "electrodes present (n_present)", "electrodes")
    rows += stat_rows("duration_s", "recording duration (T_rec)", "s")
    rows.append(GC.row("G8", lab + ": raw sampling rate (fs_raw)", r.get("fs_hz"), "Hz", src,
                       commit, date, _note(w.get("fs_hz"), nr)))
    return rows


def rows_records(reports):
    """Rows of the reply table (gc_common.row) for G3 (existing members), G5
    (existing re-detections), G6, G7 and G8 (LindDUPCoarse), in that order.
    reports: {"members": {project: [...]}, "bank": {project: {...}},
    "eval": {project: {...}}, "redetect": {project: {...}}, "extract":
    {project: {...}}}; a project absent or None gives "not recorded" rows."""
    reports = reports if isinstance(reports, dict) else {}

    def get(kind, proj):
        d = reports.get(kind)
        return d.get(proj) if isinstance(d, dict) else None

    rows = []
    for proj in PROJECTS:
        rows += _rows_members(proj, get("members", proj))
    for proj in PROJECTS:
        rows += _rows_redetect(proj, get("redetect", proj))
    for proj in PROJECTS:
        rows += _rows_bank(proj, get("bank", proj))
    for proj in PROJECTS:
        rows += _rows_eval(proj, get("eval", proj))
    for proj in EXTRACT_PROJECTS:
        rows += _rows_extract(proj, get("extract", proj))
    return rows
