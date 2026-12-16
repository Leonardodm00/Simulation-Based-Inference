"""gc_common.py -- shared plumbing of the gcredits kit (specs/GCREDITS_TIMINGS.md
sec. 2; the orchestrator's file, like a config module).

Configuration, path fallback, JSON and state reading, the qsub select
parser, PBS memory units, qstat queries, the device_check GPU log, and the
row of the reply table. No science here: every function either reads a file
or formats a value, and returns None with a reason when the value is not
there (sec. 2, "Not recorded").

Units: PBS memory ("kb", "mb", "gb", "tb") is binary in PBS Pro (1 kb =
1024 bytes) and is returned in GiB; nvidia-smi's memory.used is MiB.

Pure ASCII, LF only; stdlib only; Python 3.8 syntax.
"""

import datetime
import json
import os
import re
import statistics
import subprocess

NOT_RECORDED = "not recorded"
NOT_MEASURED = "not measured"

_SELECT = re.compile(r"select=([^\s,]+)")
_MEM = re.compile(r"^\s*([0-9]*\.?[0-9]+)\s*([kmgtp]?b?|[kmgtp]w)?\s*$", re.I)
_GPU_CHOICE = re.compile(r"^gpu choice\s*:\s*index\s+(\d+)", re.M)


# ----------------------------------------------------------------- config ---

def load_config(path):
    """The kit's configuration (gc_davinci.json): a dict; SystemExit when it
    does not load or is not schema gc_config/1."""
    try:
        with open(path, "r") as fh:
            cfg = json.load(fh)
    except (OSError, ValueError) as exc:
        raise SystemExit("the configuration %s does not load: %s" % (path, exc))
    if cfg.get("schema") != "gc_config/1":
        raise SystemExit("the configuration %s is not gc_config/1 (schema %r)"
                         % (path, cfg.get("schema")))
    cfg["_path"] = os.path.abspath(path)
    # amendment 6 (F4): gc_root, home and keep_root normalised (no trailing
    # slash, no `.` or `..`), so that every folder built from them compares
    # equal wherever it is built (make_runs.py, launch_runs.sh)
    for key in ("gc_root", "home", "keep_root"):
        if isinstance(cfg.get(key), str) and cfg[key]:
            cfg[key] = os.path.normpath(cfg[key])
    return cfg


def resolve(path, cfg=None):
    """The path itself when it exists; else, when cfg names an existing
    keep_root, the same path re-rooted from cfg['home'] under keep_root if
    that exists; else the original path (which does not exist)."""
    if path is None:
        return None
    if os.path.exists(path) or not cfg:
        return path
    home = cfg.get("home")
    keep = cfg.get("keep_root")
    if not home or not keep or not os.path.isdir(keep):
        return path
    home = home.rstrip("/") + "/"
    if not path.startswith(home):
        return path
    alt = os.path.join(keep, path[len(home):])
    return alt if os.path.exists(alt) else path


# ------------------------------------------------------------------ files ---

def read_json(path, cfg=None):
    """(object, None) or (None, why). Never raises for a missing or bad
    file."""
    p = resolve(path, cfg)
    if p is None:
        return None, "no path given"
    if not os.path.isfile(p):
        return None, "absent: %s" % p
    try:
        with open(p, "r") as fh:
            return json.load(fh), None
    except (OSError, ValueError) as exc:
        return None, "unreadable: %s (%s)" % (p, exc)


def read_text(path, cfg=None):
    """(text, None) or (None, why)."""
    p = resolve(path, cfg)
    if p is None:
        return None, "no path given"
    if not os.path.isfile(p):
        return None, "absent: %s" % p
    try:
        with open(p, "r", errors="replace") as fh:
            return fh.read(), None
    except OSError as exc:
        return None, "unreadable: %s (%s)" % (p, exc)


def load_state(work_root, cfg=None):
    """(state dict, None) or (None, why): `<work_root>/state.json`, else
    `state.json.prev` (the pipeline keeps the previous copy; hpc/pipeline/
    state.py). Read only."""
    if not work_root:
        return None, "no work root"
    for name in ("state.json", "state.json.prev"):
        obj, why = read_json(os.path.join(work_root, name), cfg)
        if obj is not None:
            return obj, None
    return None, "no readable state.json or state.json.prev under %s" % work_root


def file_date(path):
    """YYYY-MM-DD of the file's modification time, or ""."""
    try:
        return datetime.date.fromtimestamp(os.path.getmtime(path)).isoformat()
    except OSError:
        return ""


def git_commit(path):
    """The short commit of the git checkout holding `path`, or ""."""
    d = path if os.path.isdir(path) else os.path.dirname(path)
    try:
        out = subprocess.run(["git", "-C", d, "rev-parse", "--short", "HEAD"],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             universal_newlines=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return ""
    return out.stdout.strip() if out.returncode == 0 else ""


# -------------------------------------------------------------------- PBS ---

def pbs_mem_to_gib(text):
    """A PBS memory value ("120gb", "16000mb", "10467392kb", "512b") in GiB,
    PBS's binary units; None when it does not parse."""
    if text is None:
        return None
    m = _MEM.match(str(text))
    if not m:
        return None
    v = float(m.group(1))
    unit = (m.group(2) or "b").lower().rstrip("b") or ""
    if unit.endswith("w"):
        return None                      # words: not used on davinci
    power = {"": 0, "k": 1, "m": 2, "g": 3, "t": 4, "p": 5}.get(unit)
    if power is None:
        return None
    return v * (1024.0 ** power) / (1024.0 ** 3)


def parse_select(cmd):
    """{"ncpus", "ngpus", "mem_gib"} from a qsub command line (a list of
    arguments or one string) holding `-l select=[N:]ncpus=C[:ngpus=G][:mem=M]`,
    chunks joined by `+`: the totals over the chunks, each chunk's values
    times its count N (1 when absent), as PBS allocates them (amendment 6,
    F6). Only the values the chunks name count: a chunk that names no value
    of a key adds nothing to it (PBS's per-chunk defaults are not read), and
    a key no chunk names is None. A value that does not parse makes that
    key's total None: it is not known (amendment 7, S9)."""
    text = " ".join(str(a) for a in cmd) if isinstance(cmd, (list, tuple)) else str(cmd or "")
    out = {"ncpus": None, "ngpus": None, "mem_gib": None}
    m = _SELECT.search(text)
    if not m:
        return out
    bad = set()
    for chunk in m.group(1).split("+"):
        parts = chunk.split(":")
        count = 1
        if parts and parts[0].isdigit():
            count = int(parts[0])
            parts = parts[1:]
        for part in parts:
            if "=" not in part:
                continue
            k, v = part.split("=", 1)
            if k in ("ncpus", "ngpus"):
                if v.isdigit():
                    out[k] = (out[k] or 0) + count * int(v)
                else:
                    bad.add(k)
            elif k == "mem":
                g = pbs_mem_to_gib(v)
                if g is None:
                    bad.add("mem_gib")
                else:
                    out["mem_gib"] = (out["mem_gib"] or 0.0) + count * g
    for k in bad:
        out[k] = None
    return out


def parse_qstat_text(text):
    """{field: value} of one `qstat -x -f` record; wrapped values (newline +
    tab) rejoined first, as hpc/pipeline/pbs.py parse_qstat does."""
    fields = {}
    for line in text.replace("\n\t", "").splitlines():
        if " = " in line:
            k, v = line.split(" = ", 1)
            fields[k.strip()] = v.strip()
    return fields


def walltime_to_s(text):
    """'HH:MM:SS' (or 'MM:SS', 'SS') in seconds; None when it does not
    parse."""
    if text is None:
        return None
    parts = str(text).strip().split(":")
    try:
        nums = [float(p) for p in parts]
    except ValueError:
        return None
    s = 0.0
    for n in nums:
        s = s * 60.0 + n
    return s


def qstat_fields(job_ids, enabled=True, timeout=120):
    """{job id: {field: value}} from `qstat -x -f <id>` per job; a job PBS no
    longer knows (purged history) maps to {"_error": ...}. Not enabled: {}
    (the harvest queries the scheduler only with --qstat)."""
    if not enabled:
        return {}
    out = {}
    for jid in job_ids:
        if not jid:
            continue
        try:
            proc = subprocess.run(["qstat", "-x", "-f", str(jid)], stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, universal_newlines=True,
                                  timeout=timeout)
        except (OSError, subprocess.SubprocessError) as exc:
            out[jid] = {"_error": "qstat could not run: %s" % exc}
            continue
        if proc.returncode != 0 or not proc.stdout.strip():
            out[jid] = {"_error": (proc.stderr or proc.stdout or "no output").strip()[-300:]}
            continue
        out[jid] = parse_qstat_text(proc.stdout)
    return out


def qstat_usage(fields):
    """{"walltime_s", "cput_s", "mem_gib", "ncpus", "exit_status"} from one
    record of qstat_fields; Nones where absent."""
    if not fields or "_error" in fields:
        return {"walltime_s": None, "cput_s": None, "mem_gib": None, "ncpus": None,
                "exit_status": None}
    ncpus = fields.get("resources_used.ncpus") or fields.get("Resource_List.ncpus")
    ex = fields.get("Exit_status")
    return {"walltime_s": walltime_to_s(fields.get("resources_used.walltime")),
            "cput_s": walltime_to_s(fields.get("resources_used.cput")),
            "mem_gib": pbs_mem_to_gib(fields.get("resources_used.mem")),
            "ncpus": int(ncpus) if ncpus and str(ncpus).isdigit() else None,
            "exit_status": int(ex) if ex is not None and re.match(r"^-?\d+$", ex) else None}


# ---------------------------------------------------------------- the GPU ---

def gpu_index_from_log(log_path, cfg=None):
    """The GPU index device_check.pbs chose (its `gpu choice : index <i>`
    line), or None."""
    text, _why = read_text(log_path, cfg)
    if text is None:
        return None
    m = _GPU_CHOICE.search(text)
    return int(m.group(1)) if m else None


def _num(cell):
    m = re.match(r"\s*(-?[0-9]*\.?[0-9]+)", cell or "")
    return float(m.group(1)) if m else None


def gpu_util_summary(csv_path, index=None, cfg=None):
    """The nvidia-smi log device_check.pbs writes every 5 s
    (`timestamp, index, utilization.gpu [%], memory.used [MiB]`), for one GPU
    index (None: every row): {"n_samples", "mean_util", "median_util",
    "max_util", "max_mem_mib", "first", "last", "why"}; Nones when there is no
    row."""
    out = {"n_samples": 0, "mean_util": None, "median_util": None, "max_util": None,
           "max_mem_mib": None, "first": None, "last": None, "why": None}
    text, why = read_text(csv_path, cfg)
    if text is None:
        out["why"] = why
        return out
    utils, mems, stamps = [], [], []
    for line in text.splitlines():
        cells = [c.strip() for c in line.split(",")]
        if len(cells) < 4 or cells[0].lower().startswith("timestamp"):
            continue
        idx = _num(cells[1])
        if idx is None or (index is not None and int(idx) != int(index)):
            continue
        u, mm = _num(cells[2]), _num(cells[3])
        if u is None:
            continue
        utils.append(u)
        if mm is not None:
            mems.append(mm)
        stamps.append(cells[0])
    if not utils:
        out["why"] = "no sample%s in %s" % ("" if index is None else " for GPU %s" % index,
                                             csv_path)
        return out
    n = len(utils)
    out.update(n_samples=n, mean_util=sum(utils) / n, median_util=statistics.median(utils),
               max_util=max(utils),
               max_mem_mib=(max(mems) if mems else None), first=stamps[0], last=stamps[-1])
    return out


# ------------------------------------------------------------------ a row ---

def row(item, quantity, value, unit="", source="", commit="", date="", note=""):
    """One row of the reply table (sec. 2). value None = not recorded."""
    return {"item": str(item), "quantity": str(quantity), "value": value, "unit": str(unit),
            "source": str(source), "commit": str(commit or ""), "date": str(date or ""),
            "note": str(note or "")}


def fmt_value(v):
    """A value as the table prints it."""
    if v is None:
        return NOT_RECORDED
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, int):
        return "{:,}".format(v)
    if isinstance(v, float):
        if v != v:
            return NOT_RECORDED
        a = abs(v)
        if a != 0.0 and (a < 1e-3 or a >= 1e6):
            return "%.3e" % v
        if a >= 100:
            return "{:,.1f}".format(v)
        return "%.4g" % v
    return str(v)
