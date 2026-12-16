"""runs_summary.py -- part of Block K of specs/GCREDITS_TIMINGS.md: what the
new runs measured (G2, G3, G4's host memory, G5, G8 high-density), read
from their folders under $GC_ROOT/runs/ (run.json, the timing and measure
JSONs, the GPU log, the run log, the runner record) and, when given, from
PBS's records.

Read-only. A value no file holds is None with a `why` (sec. 2); a run that
was never submitted is "not measured" in the rows.

What is read, per run folder (the formats of their writers):
- run.json (make_runs.py, gc_run/1);
- the run log `run.log` (hpc/joint/stage3/jobs/device_check.pbs): `job :
  <id>` (the PBS job id, `none` outside PBS), `repo : <path> (<commit>)`,
  `host : <name>`, `gpu choice : index <i> ...`, `DEVICE_CHECK EXIT: <n>`;
  the submission marker `run.jobid` (launch_runs.sh submit);
- the timing JSON (timed_run.py, gc_timing/1; sec. 4 T);
- the GPU log `run.gpu_util.csv` (device_check.pbs, nvidia-smi every 5 s),
  summarised for the GPU of the `gpu choice` line only;
- the runner record `<run>/*_seed<k>.json`, not *_probe.json
  (run_joint_arms.py): n_train, n_sel, n_report, steps_per_epoch_effective,
  passes, history (epochs run, best epoch = the epoch of the smallest
  finite val_npe), L; epochs and b_sim from its `config` (vars(args));
- the measure JSONs (gc_measure.py, gc_measure/1); for G5 the line
  `[mea] <t> topos, <d>/<n> iters processed in <X> s` of
  process_campaign.py in the stdout tail: s_per_sim = X / d (one worker);
  electrodes = n_side^2 (ANN's mea_probe.py builds square grids);
- for G8, the extraction's own fragment `<run>/out/traces_meta.json`
  (run_channel_subset_extraction.py): T_rec, n_present, extractor_commit.

Per pass made (amendment 3, D-296), for every training run (kinds trial
and member): passes_run = epochs_run * passes / epochs (epochs_run =
len(history), passes the record's `passes`, epochs its top-level `epochs`,
else config.epochs) -- fewer than `passes` when the run stopped early --
and wall_per_pass_s = total_s / passes_run (the timed runner's total).
u_N = wall_h / (passes_run * N) and u_train = wall_h / (passes_run *
n_train) (G2), in GPU-h per window per pass on one GPU: wall_h is total_s /
3600, N the subset's windows (run.json), n_train the record's; both divide
by the whole set's size, as v8's u does. Each is None, with a why, when an
input is missing or a divisor is 0.

Pure ASCII, LF only; stdlib + numpy only; Python 3.8 syntax.
"""

import glob
import math
import os
import re

import gc_common as GC

# the runs of make_runs.RUN_NAMES (the same tuple; the smoke test holds the
# two equal)
RUN_NAMES = ("g2_c12", "g2_c24", "g2_c48", "g2_c12_mem", "g3_c12",
             "sigma_seed1", "sigma_seed2", "sigma_seed3", "sigma_seed4", "sigma_seed5",
             "g5", "g8_hd")
SUBMIT_MARKER = "run.jobid"
TIMING_FIELDS = ("exit_code", "error", "t_start_utc", "t_end_utc", "total_s", "setup_s",
                 "train_joint_s", "train_joint_calls", "scoring_total_s", "training_s", "post_s",
                 "epochs_scored", "host_maxrss_gib", "torch_threads", "device", "gpu_name",
                 "gpu_peak_allocated_gib", "gpu_peak_reserved_gib", "cuda_visible_devices")
U_UNIT = "GPU-h per window per pass"

_JOB = re.compile(r"^job\s*:\s*(\S+)", re.M)
_EXIT = re.compile(r"^DEVICE_CHECK EXIT:\s*(-?\d+)\s*$", re.M)
_REPO = re.compile(r"^repo\s*:\s*(.*?)\s*\(([0-9a-fA-F]*)\)\s*$", re.M)
_HOST = re.compile(r"^host\s*:\s*(\S+)", re.M)
_MEA = re.compile(r"\[mea\]\s+(\d+)\s+topos?,\s+(\d+)/(\d+)\s+iters\s+processed\s+in\s+"
                  r"([0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?)\s+s")


def _num(v):
    """A finite float, else None."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    v = float(v)
    return v if math.isfinite(v) else None


def _ratio(a, b):
    a, b = _num(a), _num(b)
    if a is None or b is None or b == 0.0:
        return None
    return a / b


def _arg(argv, flag):
    if isinstance(argv, list) and flag in argv:
        i = argv.index(flag)
        if i + 1 < len(argv):
            return argv[i + 1]
    return None


def _day(stamp):
    """YYYY-MM-DD from an ISO or nvidia-smi time stamp, else ""."""
    m = re.match(r"^(\d{4})[-/](\d{2})[-/](\d{2})", str(stamp or ""))
    return "%s-%s-%s" % m.groups() if m else ""


def _unique(seq):
    out = []
    for x in seq:
        if x and x not in out:
            out.append(x)
    return out


# --------------------------------------------------------------- readers ---

def log_facts(log, cfg=None):
    """What device_check.pbs printed in the run log: {"path", "exists",
    "job_ids", "exit", "repo", "repo_commit", "host", "gpu_index", "why"}."""
    out = {"path": log, "exists": False, "job_ids": [], "exit": None, "repo": None,
           "repo_commit": None, "host": None, "gpu_index": None, "why": None}
    text, why = GC.read_text(log, cfg)
    if text is None:
        out["why"] = why
        return out
    exits = _EXIT.findall(text)
    repo = _REPO.search(text)
    host = _HOST.search(text)
    out.update(exists=True, job_ids=_unique(j for j in _JOB.findall(text) if j != "none"),
               exit=(int(exits[-1]) if exits else None),
               repo=(repo.group(1) if repo else None),
               repo_commit=(repo.group(2) or None) if repo else None,
               host=(host.group(1) if host else None),
               gpu_index=GC.gpu_index_from_log(log, cfg))
    return out


def timing_facts(path, cfg=None):
    """(dict, None) from a gc_timing/1 JSON, with scoring_share =
    scoring_total_s / train_joint_s; (None, why) when absent."""
    doc, why = GC.read_json(path, cfg)
    if doc is None:
        return None, why
    out = dict((k, doc.get(k)) for k in TIMING_FIELDS)
    out["path"] = path
    out["scoring_share"] = _ratio(doc.get("scoring_total_s"), doc.get("train_joint_s"))
    return out, None


def runner_record(run_dir, seed=None, cfg=None):
    """(dict, None) from the runner record in a run folder; (None, why) when
    there is none or more than one."""
    found = []
    for p in sorted(glob.glob(os.path.join(run_dir, "*_seed*.json"))):
        m = re.search(r"_seed(\d+)\.json$", os.path.basename(p))
        if p.endswith("_probe.json") or not m:
            continue
        if seed is not None and int(m.group(1)) != int(seed):
            continue
        found.append(p)
    if not found:
        return None, "no runner record (*_seed%s.json) in %s" % ("<k>" if seed is None else seed,
                                                                run_dir)
    if len(found) > 1:
        return None, "%d runner records in %s: %s" % (len(found), run_dir, ", ".join(found))
    rec, why = GC.read_json(found[0], cfg)
    if rec is None:
        return None, why
    hist = [h for h in (rec.get("history") or []) if isinstance(h, dict)]
    best = None
    for h in hist:
        v = _num(h.get("val_npe"))
        if v is not None and (best is None or v < best[0]):
            best = (v, h.get("epoch"))
    conf = rec.get("config") if isinstance(rec.get("config"), dict) else {}
    epochs = rec.get("epochs", conf.get("epochs"))
    return {"path": found[0], "n_train": rec.get("n_train"), "n_sel": rec.get("n_sel"),
            "n_report": rec.get("n_report"),
            "steps_per_epoch_effective": rec.get("steps_per_epoch_effective"),
            "passes": rec.get("passes"), "epochs": epochs, "b_sim": conf.get("b_sim"),
            "epochs_run": len(hist), "best_epoch": best[1] if best else None,
            "l_sel": best[0] if best else None, "L": rec.get("L"), "seed": rec.get("seed"),
            "split_seed": rec.get("split_seed"), "threads": rec.get("threads"),
            "loader": rec.get("loader"), "date": GC.file_date(found[0])}, None


def measure_facts(path, cfg=None):
    """One gc_measure/1 JSON: wall, user, sys, core seconds (user + sys),
    peak RSS; for a process_campaign.py command its `[mea]` line, n_side,
    electrodes (n_side^2), workers and s_per_sim."""
    out = {"path": path, "label": None, "exit_code": None, "t_start_utc": None, "wall_s": None,
           "user_s": None, "sys_s": None, "core_s": None, "maxrss_gib": None, "mea": None,
           "n_side": None, "electrodes": None, "workers": None, "s_per_sim": None, "why": None}
    doc, why = GC.read_json(path, cfg)
    if doc is None:
        out["why"] = why
        return out
    argv = doc.get("argv") if isinstance(doc.get("argv"), list) else []
    user, sys_ = _num(doc.get("user_s")), _num(doc.get("sys_s"))
    out.update(label=doc.get("label"), exit_code=doc.get("exit_code"),
               t_start_utc=doc.get("t_start_utc"), wall_s=_num(doc.get("wall_s")),
               user_s=user, sys_s=sys_,
               core_s=(user + sys_) if user is not None and sys_ is not None else None,
               maxrss_gib=_num(doc.get("maxrss_gib_children")))
    n_side = _arg(argv, "--n_side")
    if n_side is not None and re.match(r"^\d+$", str(n_side)):
        out["n_side"] = int(n_side)
        out["electrodes"] = int(n_side) ** 2
    workers = _arg(argv, "--workers")
    if workers is not None and re.match(r"^\d+$", str(workers)):
        out["workers"] = int(workers)
    lines = doc.get("stdout_tail") if isinstance(doc.get("stdout_tail"), list) else []
    hits = [m for m in (_MEA.search(str(x)) for x in lines) if m]
    if hits:
        topos, done, total, secs = hits[-1].groups()
        out["mea"] = {"topos": int(topos), "done": int(done), "total": int(total),
                      "seconds": float(secs)}
        if int(done) > 0:
            out["s_per_sim"] = float(secs) / int(done)
        else:
            out["why"] = "the [mea] line reports 0 simulations processed"
    elif any("process_campaign.py" in str(a) for a in argv):
        out["why"] = "no `[mea] ... processed in X s` line in the stdout tail of %s" % path
    return out


# ---------------------------------------------------------- per pass made ---

def per_pass(run, timing, record, why):
    """The derived quantities of a training run (sec. 4 K, amendments 2 and
    3): wall_h; passes_run = epochs_run * passes / epochs; wall_per_pass_s
    = total_s / passes_run; for G2 u_N = wall_h / (passes_run * N) and
    u_train = wall_h / (passes_run * n_train). A quantity whose input is
    missing, or whose divisor is 0, is None and `why` (a dict) says so."""
    t, r = timing or {}, record or {}
    total = _num(t.get("total_s"))
    passes, epochs = _num(r.get("passes")), _num(r.get("epochs"))
    epochs_run = r.get("epochs_run") if record else None
    d = {"wall_h": _ratio(total, 3600.0), "passes": passes, "epochs": r.get("epochs"),
         "epochs_run": epochs_run, "N": run.get("N"), "n_train": r.get("n_train"),
         "passes_run": None, "wall_per_pass_s": None}
    if record is None:
        why["passes_run"] = "no runner record"
    elif passes is None:
        why["passes_run"] = "the runner record has no passes (%r)" % (r.get("passes"),)
    elif not epochs:
        why["passes_run"] = "the runner record's epochs is %r" % (r.get("epochs"),)
    else:
        d["passes_run"] = epochs_run * passes / epochs
    if d["passes_run"] is None:
        why["wall_per_pass_s"] = "passes_run is not known"
    elif total is None:
        why["wall_per_pass_s"] = "no total_s (the timing JSON)"
    elif d["passes_run"] == 0.0:
        why["wall_per_pass_s"] = "passes_run is 0 (no epoch in the history)"
    else:
        d["wall_per_pass_s"] = total / d["passes_run"]
    if run.get("item") == "G2":
        for key, size, what in (("u_N", _num(run.get("N")), "N (run.json)"),
                                ("u_train", _num(r.get("n_train")), "n_train (the record)")):
            missing = [n for n, v in (("wall_h", d["wall_h"]), ("passes_run", d["passes_run"]),
                                      (what, size)) if v is None]
            if missing:
                why[key] = "%s not known" % ", ".join(missing)
                d[key] = None
            elif d["passes_run"] * size == 0.0:
                why[key] = "passes_run x %s is 0" % what
                d[key] = None
            else:
                d[key] = d["wall_h"] / (d["passes_run"] * size)
    return d


# -------------------------------------------------------------- one run ---

def _order(name):
    return (RUN_NAMES.index(name) if name in RUN_NAMES else len(RUN_NAMES), name)


def summarise_run(run_dir, cfg=None, qstat=None):
    """One run folder (sec. 4 K, Runs summary); never raises for a missing
    file."""
    rj = os.path.join(run_dir, "run.json")
    run, why = GC.read_json(rj, cfg)
    name = os.path.basename(os.path.normpath(run_dir))
    s = {"name": name, "folder": run_dir, "run_json": rj, "item": None, "kind": None,
         "config_label": None, "device": None, "queue": None, "ncpus": None, "ngpus": None,
         "env": None, "repo": None, "N": None, "subset": None, "seed": None, "split_seed": None,
         "buffer_shards": None, "status": None, "job_ids": [], "log": None, "commit": "",
         "date": "", "timing": None, "gpu": None, "record": None, "measures": [],
         "fragment": None, "qstat": None, "derived": {}, "why": {}, "sources": []}
    if run is None:
        s["status"] = "no readable run.json"
        s["why"]["run_json"] = why
        return s
    s["sources"].append(rj)
    for k in ("name", "item", "kind", "config_label", "device", "queue", "ncpus", "ngpus", "env",
              "repo", "N", "subset", "seed", "split_seed", "buffer_shards"):
        if run.get(k) is not None:
            s[k] = run.get(k)
    log = log_facts(run.get("log") or os.path.join(run_dir, "run.log"), cfg)
    s["log"] = log
    if log["exists"]:
        s["sources"].append(log["path"])
    marker, _w = GC.read_text(os.path.join(run_dir, SUBMIT_MARKER), cfg)
    marker_ids = [ln.split()[0] for ln in (marker or "").splitlines() if ln.strip()]
    s["job_ids"] = _unique(log["job_ids"] + marker_ids)
    if log["exit"] is not None:
        s["status"] = "ok" if log["exit"] == 0 else "failed (exit %d)" % log["exit"]
    elif log["exists"]:
        s["status"] = "no DEVICE_CHECK EXIT line in the log (running, or ended without it)"
    elif marker_ids:
        s["status"] = "submitted"
    else:
        s["status"] = "planned"

    if run.get("timing_json"):
        s["timing"], w = timing_facts(run["timing_json"], cfg)
        if w:
            s["why"]["timing"] = w
        else:
            s["sources"].append(run["timing_json"])
    if run.get("gpu_util_csv"):
        if not log["exists"]:
            s["why"]["gpu"] = "no run log (%s): the GPU this run used is not known" % log["why"]
        elif log["gpu_index"] is None:
            s["why"]["gpu"] = ("no `gpu choice : index <i>` line in %s: the GPU this run used is "
                               "not known" % log["path"])
        else:
            g = GC.gpu_util_summary(run["gpu_util_csv"], log["gpu_index"], cfg)
            g["index"] = log["gpu_index"]
            g["path"] = run["gpu_util_csv"]
            s["gpu"] = g
            if g.get("why"):
                s["why"]["gpu"] = g["why"]
            else:
                s["sources"].append(run["gpu_util_csv"])
    if run.get("kind") in ("trial", "member", "seed_repeat"):
        s["record"], w = runner_record(run_dir, run.get("seed"), cfg)
        if w:
            s["why"]["record"] = w
        else:
            s["sources"].append(s["record"]["path"])
    mj = run.get("measure_json")
    for p in ([mj] if isinstance(mj, str) else (mj or [])):
        m = measure_facts(p, cfg)
        s["measures"].append(m)
        if m["why"]:
            s["why"]["measure %s" % os.path.basename(p)] = m["why"]
        if m["label"] is not None or m["exit_code"] is not None:
            s["sources"].append(p)
    if run.get("kind") == "extract":
        frag, w = GC.read_json(os.path.join(run_dir, "out", "traces_meta.json"), cfg)
        if frag is not None:
            s["fragment"] = {"path": os.path.join(run_dir, "out", "traces_meta.json"),
                             "T_rec": frag.get("T_rec"), "n_present": frag.get("n_present"),
                             "extractor_commit": frag.get("extractor_commit")}
        else:
            s["why"]["fragment"] = w

    # the commit of the code that produced the values
    if run.get("kind") in ("trial", "member", "seed_repeat"):
        s["commit"] = log["repo_commit"] or ""
    elif s["fragment"] and s["fragment"].get("extractor_commit") not in (None, "unknown"):
        s["commit"] = s["fragment"]["extractor_commit"]
    elif run.get("repo") and os.path.isdir(run["repo"]):
        s["commit"] = GC.git_commit(run["repo"])
    stamps = [(s["timing"] or {}).get("t_start_utc")] + [m["t_start_utc"] for m in s["measures"]]
    s["date"] = next((_day(t) for t in stamps if _day(t)), "")
    if not s["date"] and log["exists"]:
        s["date"] = GC.file_date(log["path"])

    if qstat is not None:
        s["qstat"] = dict((j, GC.qstat_usage(qstat.get(j))) for j in s["job_ids"])

    if run.get("kind") in ("trial", "member"):
        s["derived"] = per_pass(run, s["timing"], s["record"], s["why"])
    return s


def summarise(gc_root, cfg=None, qstat=None):
    """[one dict per run folder with a run.json], sec. 4 K (Runs summary).
    qstat: {job id: fields} or None."""
    found = []
    for d in glob.glob(os.path.join(gc_root, "runs", "*")):
        if os.path.isfile(os.path.join(d, "run.json")):
            found.append(d)
    found.sort(key=lambda d: _order(os.path.basename(os.path.normpath(d))))
    return [summarise_run(d, cfg, qstat) for d in found]


# ------------------------------------------------------------------ rows ---

def _not_measured(item, name, what, s):
    if s is None:
        return [GC.row(item, "%s: %s" % (name, what), GC.NOT_MEASURED, "", "", "", "",
                       "no run folder %s under $GC_ROOT/runs (make_runs.py plan)" % name)]
    status = s.get("status") or ""
    value = GC.NOT_MEASURED if status in ("planned", "submitted") else None
    why = "; ".join("%s: %s" % kv for kv in sorted((s.get("why") or {}).items()))
    return [GC.row(item, "%s: %s" % (name, what), value, "", s.get("run_json") or "",
                   s.get("commit"), s.get("date"),
                   "status %s%s" % (status, ("; " + why) if why else ""))]


def _prefix(s):
    if s.get("item") == "G3":
        head = "member seed %s" % s.get("seed")
    else:
        head = "trial"
    buf = s.get("buffer_shards")
    mode = ("streamed, %d-shard buffer" % buf) if buf else "in memory"
    return "%s (%s, %s cores, %s)" % (s["name"], head, s.get("ncpus"), mode)


def _qstat_rows(item, s, pre):
    rows = []
    for jid, u in sorted((s.get("qstat") or {}).items()):
        note = "PBS qstat -x -f %s" % jid
        rows.append(GC.row(item, "%s: PBS resources_used.walltime" % pre, u.get("walltime_s"), "s",
                           jid, s.get("commit"), s.get("date"), note))
        rows.append(GC.row(item, "%s: PBS resources_used.cput" % pre, u.get("cput_s"), "s", jid,
                           s.get("commit"), s.get("date"), note))
        rows.append(GC.row(item, "%s: PBS resources_used.mem" % pre, u.get("mem_gib"), "GiB", jid,
                           s.get("commit"), s.get("date"), note))
    return rows


def _training_rows(item, name, s):
    if s is None or (s.get("timing") is None and s.get("record") is None):
        return _not_measured(item, name, "the timed run", s)
    pre = _prefix(s)
    t, g, r, d = s.get("timing") or {}, s.get("gpu") or {}, s.get("record") or {}, s["derived"]
    why = s.get("why") or {}
    c, day = s.get("commit"), s.get("date")
    tp, gp, rp = t.get("path", ""), g.get("path", ""), r.get("path", "")
    tn = why.get("timing", "")
    gn = why.get("gpu", "nvidia-smi every 5 s, GPU %s (the log's gpu choice)" % g.get("index"))
    rn = why.get("record", "")
    if t.get("exit_code") not in (None, 0):
        tn = "the runner ended with exit code %s (%s)" % (t.get("exit_code"), t.get("error"))
    rows = [
        GC.row(item, "%s: wall of the run (the timed runner, start to end)" % pre,
               d.get("wall_h"), "h", tp, c, day, tn),
        GC.row(item, "%s: set-up (start to the first train_joint call)" % pre, t.get("setup_s"),
               "s", tp, c, day, tn),
        GC.row(item, "%s: training (train_joint minus scoring)" % pre, t.get("training_s"), "s",
               tp, c, day, tn),
        GC.row(item, "%s: scoring of the selection split (per epoch)" % pre,
               t.get("scoring_total_s"), "s", tp, c, day, tn),
        GC.row(item, "%s: scoring share of train_joint" % pre,
               (100.0 * t["scoring_share"]) if t.get("scoring_share") is not None else None, "%",
               tp, c, day, tn or "scoring_total_s / train_joint_s"),
        GC.row(item, "%s: after training (final scoring and diagnostics)" % pre, t.get("post_s"),
               "s", tp, c, day, tn),
        GC.row(item, "%s: epochs scored" % pre, t.get("epochs_scored"), "epochs", tp, c, day, tn),
        GC.row(item, "%s: host peak RSS (ru_maxrss)" % pre, t.get("host_maxrss_gib"), "GiB", tp,
               c, day, tn),
        GC.row(item, "%s: GPU peak allocated (torch)" % pre, t.get("gpu_peak_allocated_gib"),
               "GiB", tp, c, day, tn or str(t.get("gpu_name") or "")),
        GC.row(item, "%s: GPU peak reserved (torch)" % pre, t.get("gpu_peak_reserved_gib"), "GiB",
               tp, c, day, tn),
        GC.row(item, "%s: GPU utilisation, mean" % pre, g.get("mean_util"), "%", gp, c,
               _day(g.get("first")) or day, gn),
        GC.row(item, "%s: GPU utilisation, median" % pre, g.get("median_util"), "%", gp, c,
               _day(g.get("first")) or day, gn),
        GC.row(item, "%s: GPU memory used, max (nvidia-smi)" % pre, g.get("max_mem_mib"), "MiB",
               gp, c, _day(g.get("first")) or day, gn),
        GC.row(item, "%s: n_train (training split)" % pre, r.get("n_train"), "windows", rp, c,
               r.get("date", day), rn or "the runner record's file date"),
        GC.row(item, "%s: n_sel (selection split)" % pre, r.get("n_sel"), "windows", rp, c,
               r.get("date", day), rn),
        GC.row(item, "%s: steps per epoch" % pre, r.get("steps_per_epoch_effective"), "steps", rp,
               c, r.get("date", day), rn),
        GC.row(item, "%s: epochs run" % pre, r.get("epochs_run"), "epochs", rp, c,
               r.get("date", day),
               rn or "of %s planned; passes %s" % (r.get("epochs"), r.get("passes"))),
        GC.row(item, "%s: best epoch (smallest val_npe; 0-based)" % pre, r.get("best_epoch"), "",
               rp, c, r.get("date", day), rn),
    ]
    # per pass made (amendment 3, D-296); the early stop is information
    made = "%s of %s epochs run, %s passes requested" % (d.get("epochs_run"), d.get("epochs"),
                                                         d.get("passes"))
    if (d.get("epochs_run") is not None and _num(d.get("epochs")) is not None
            and d["epochs_run"] < d["epochs"]):
        made += "; stopped early (no better selection score for `patience` epochs)"
    asks = {"passes": "", "wall": ""}
    if item == "G3":
        asks = {"passes": " -- the handoff's passes before early stopping",
                "wall": " -- the handoff's wall time per pass"}
    rows += [
        GC.row(item, "%s: passes run (epochs_run x passes / epochs)%s" % (pre, asks["passes"]),
               d.get("passes_run"), "passes", rp, c, r.get("date", day),
               why.get("passes_run") or made),
        GC.row(item, "%s: wall per pass (the timed runner's total / passes run)%s"
               % (pre, asks["wall"]), d.get("wall_per_pass_s"), "s", tp, c, day,
               why.get("wall_per_pass_s") or tn or made),
    ]
    if item == "G2":
        rows += [
            GC.row(item, "%s: u_N = wall_h / (passes_run x N)" % pre, d.get("u_N"), U_UNIT, tp, c,
                   day, why.get("u_N") or tn or "N = %s windows (the whole subset), passes run "
                   "%s (%s), one GPU" % (d.get("N"), d.get("passes_run"), made)),
            GC.row(item, "%s: u_train = wall_h / (passes_run x n_train)" % pre, d.get("u_train"),
                   U_UNIT, tp, c, day,
                   why.get("u_train") or tn or "n_train = %s windows, passes run %s (%s), one GPU"
                   % (d.get("n_train"), d.get("passes_run"), made)),
        ]
    return rows + _qstat_rows(item, s, pre)


def _g4_rows(by_name):
    rows = []
    for name, mode in (("g2_c12", "streamed"), ("g2_c12_mem", "in memory")):
        s = by_name.get(name)
        t = (s or {}).get("timing")
        if t is None:
            rows += _not_measured("G4", name, "host memory, %s" % mode, s)
            continue
        pre = _prefix(s)
        rows.append(GC.row("G4", "host memory, %s: peak RSS of %s" % (mode, pre),
                           t.get("host_maxrss_gib"), "GiB", t.get("path", ""), s.get("commit"),
                           s.get("date"), (s.get("why") or {}).get("timing", "ru_maxrss / 1024^2")))
        for jid, u in sorted((s.get("qstat") or {}).items()):
            rows.append(GC.row("G4", "host memory, %s: PBS resources_used.mem of %s" % (mode, pre),
                               u.get("mem_gib"), "GiB", jid, s.get("commit"), s.get("date"),
                               "PBS qstat -x -f %s" % jid))
    return rows


def _g5_rows(s):
    if s is None or not any(m.get("label") is not None or m.get("exit_code") is not None
                            for m in s.get("measures") or []):
        return _not_measured("G5", "g5", "re-detection per n_side", s)
    rows = []
    c = s.get("commit")
    for m in s["measures"]:
        k = m.get("n_side")
        pre = ("re-detection, n_side %s (%s electrodes), %s worker(s)"
               % (k, m.get("electrodes"), m.get("workers")))
        day = _day(m.get("t_start_utc")) or s.get("date")
        why = m.get("why") or ""
        if m.get("exit_code") not in (None, 0):
            why = ("exit code %s; " % m["exit_code"]) + why
        mea = m.get("mea") or {}
        rows += [
            GC.row("G5", "%s: seconds per simulation" % pre, m.get("s_per_sim"), "s", m["path"], c,
                   day, why or "%s s for %s of %s simulation(s) of %s topology (the [mea] line; "
                   "start-up and library load excluded)" % (mea.get("seconds"), mea.get("done"),
                                                           mea.get("total"), mea.get("topos"))),
            GC.row("G5", "%s: simulations processed" % pre, mea.get("done"), "simulations",
                   m["path"], c, day, why),
            GC.row("G5", "%s: wall of the command" % pre, m.get("wall_s"), "s", m["path"], c, day,
                   why or "start-up and library load included"),
            GC.row("G5", "%s: peak RSS" % pre, m.get("maxrss_gib"), "GiB", m["path"], c, day, why),
        ]
    return rows + _qstat_rows("G5", s, "re-detection job g5")


def _g8_rows(s):
    ms = [m for m in (s or {}).get("measures") or []
          if m.get("label") is not None or m.get("exit_code") is not None]
    if s is None or not ms:
        return _not_measured("G8", "g8_hd", "extraction of one high-density well", s)
    m = ms[0]
    c, day = s.get("commit"), _day(m.get("t_start_utc")) or s.get("date")
    why = m.get("why") or ""
    if m.get("exit_code") not in (None, 0):
        why = ("exit code %s; " % m["exit_code"]) + why
    pre = "%s: %s" % (s.get("name"), s.get("config_label") or "extraction of one well")
    f = s.get("fragment") or {}
    fn = (s.get("why") or {}).get("fragment", "")
    rows = [
        GC.row("G8", "%s: wall" % pre, m.get("wall_s"), "s", m["path"], c, day, why),
        GC.row("G8", "%s: core seconds (user + sys)" % pre, m.get("core_s"), "s", m["path"], c,
               day, why or "user %s s + sys %s s, one core" % (m.get("user_s"), m.get("sys_s"))),
        GC.row("G8", "%s: peak RSS" % pre, m.get("maxrss_gib"), "GiB", m["path"], c, day, why),
        GC.row("G8", "%s: recording length T_rec" % pre, f.get("T_rec"), "s", f.get("path", ""),
               c, day, fn),
        GC.row("G8", "%s: electrodes present" % pre, f.get("n_present"), "electrodes",
               f.get("path", ""), c, day, fn),
    ]
    return rows + _qstat_rows("G8", s, "extraction job g8_hd")


def _sigma_rows(name, s):
    if s is None:
        return _not_measured("SIGMA", name, "seed repeat", s)
    c, day = s.get("commit"), s.get("date")
    rows = [GC.row("SIGMA", "%s: status" % name, s.get("status"), "", s.get("run_json") or "",
                   c, day, "sigma_trial itself is H1's (traces.sigma_trial)")]
    q = s.get("qstat") or {}
    if not q:
        rows.append(GC.row("SIGMA", "%s: wall (PBS resources_used.walltime)" % name, None, "h",
                           s.get("run_json") or "", c, day,
                           "PBS not queried (--qstat), or no job id yet; the repeats run "
                           "without the timed wrapper"))
    for jid, u in sorted(q.items()):
        rows.append(GC.row("SIGMA", "%s: wall (PBS resources_used.walltime)" % name,
                           _ratio(u.get("walltime_s"), 3600.0), "h", jid, c, day,
                           "PBS qstat -x -f %s" % jid))
    return rows


def rows_runs(summary):
    """Rows of the reply table (gc_common.row) for G2, G3 (the new member),
    G4 (host memory streamed and in memory), G5 (new), G8 (high-density),
    and the seed repeats' wall times, in that order."""
    by_name = dict((s.get("name"), s) for s in (summary or []))
    rows = []
    for name in RUN_NAMES:
        if name.startswith("g2_"):
            rows += _training_rows("G2", name, by_name.get(name))
    for name in RUN_NAMES:
        if name.startswith("g3_"):
            rows += _training_rows("G3", name, by_name.get(name))
    rows += _g4_rows(by_name)
    rows += _g5_rows(by_name.get("g5"))
    rows += _g8_rows(by_name.get("g8_hd"))
    for name in RUN_NAMES:
        if name.startswith("sigma_seed"):
            rows += _sigma_rows(name, by_name.get(name))
    return rows
