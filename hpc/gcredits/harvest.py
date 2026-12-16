#!/usr/bin/env python3
"""harvest.py -- the entry point of the gcredits kit (specs/GCREDITS_TIMINGS.md
sec. 6; the orchestrator's file): read what davinci records, and what the
new runs wrote, and write the search traces, the five best configurations
and the reply table for the Google-credits thread (items G0-G10; D-294).

    python3 hpc/gcredits/harvest.py [--config hpc/gcredits/gc_davinci.json]
        [--qstat] [--sigma V ...] [--out DIR]

Read-only everywhere except DIR (default $GC_ROOT/harvest). --qstat asks PBS
(`qstat -x -f`) for the jobs the records name; without it nothing touches
the scheduler. --sigma adds a fixed sigma to the rule's sensitivity rows.
Last line: `HARVEST OK: <n> row(s), <m> not recorded[, with <k> error(s)];
wrote <DIR>`.

Pure ASCII, LF only; stdlib + numpy only; Python 3.8 syntax.
"""

import argparse
import datetime
import glob
import json
import os
import re
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import gc_common as GC          # noqa: E402
import records as H2            # noqa: E402
import runs_summary as KS       # noqa: E402
import traces as H1             # noqa: E402

GPU_CHECK = "docs/project/HANDOFF_2026-11-27_SBI_GPU_check_results.md"

# What the code and the earlier records answer (this chat's reading of
# 2026-12-16, sec. 1 of the spec): items that no run measures here.
STATIC_ROWS = [
    GC.row("G4", "largest batch that fits one A100 40 GB (costliest A1 configuration, NPE term)",
           "512 fits (27.1 GiB peak allocated, 28.7 reserved); 1,024 runs out of memory", "",
           GPU_CHECK, "sci/device 8607e5c", "2026-11-27",
           "a linear fit of the two measured peaks (0.0521 GiB per window + 0.40 GiB) puts the "
           "limit near 750 windows: extrapolated, not measured"),
    GC.row("G4", "training set held in memory or streamed",
           "streamed: a rolling buffer of 4 shards (loader.buffer_shards 4) in every search and "
           "best fit; --buffer-shards 0 holds the whole set", "",
           "hpc/pipeline/projects/linddup/linddup.json; hpc/joint/stage3/run_joint_arms.py",
           "sci/pipeline b4584cf", "",
           "the G2 run g2_c12_mem measures the in-memory mode"),
    GC.row("G4", "host memory of a streamed GPU run (probes, full bank, batch 256-512)",
           "3.2-3.6", "GiB", GPU_CHECK, "sci/device 8607e5c", "2026-11-27",
           "ru_maxrss / 1024^2 of 20- and 200-step probes; the full trials of G2 measure it"),
    GC.row("G4", "float32 windows of 18,000 samples held in memory",
           "13.41 GiB at N = 200,000; 14.08 at 210,000; 20.12 at 300,000", "GiB",
           "N x 18,000 x 4 bytes", "", "2026-12-16",
           "the windows alone; the loading overhead is what g2_c12_mem measures"),
    GC.row("G8", "formats the extractor reads today",
           "per-electrode spike trains in MATLAB .mat only: 3Brain's dense raster export "
           "(ptrain_format raster) or SpyCode-style sparse peak trains (sparse_peaks); no reader "
           "for MCS HDF5, Axion .raw/.spk or 3Brain .brw (spike detection is done before the "
           "extractor)", "",
           "Sbi-extractor extractor/channel_subset_extraction.py; EXTRACTOR_USAGE.md sec. 15",
           "Sbi-extractor sci/coarse 220d97f", "",
           "the known-answer recordings can be read without new code only as such .mat files"),
    GC.row("G9", "extend a finished search by more guided rounds",
           "not through the pipeline; yes through the tuner", "",
           "hpc/pipeline/stages/search.py (start, _finish; stages/__init__.py artefact "
           "SEARCH_COMPLETE.json); hpc/joint/stage4/npe_tune_joint.py (propose, evaluate)",
           "sci/pipeline b4584cf", "",
           "the stage is done while SEARCH_COMPLETE.json exists and a restart with ended_by set "
           "only rewrites it; `npe_tune_joint.py propose` refits the GP on every completed, "
           "untagged record and `evaluate --pending-id` runs the round; the pipeline's rounds "
           "file and best fit would not see those trials"),
    GC.row("G9", "retrain one configuration at trial length with new seeds on demand",
           "yes: npe_tune_joint.py evaluate --config-json <cfg> --seed k --split-seed 0 --tag "
           "<name>", "",
           "hpc/joint/stage4/npe_tune_joint.py (evaluate, load_observations); "
           "hpc/joint/stage3/run_joint_arms.py (--split-seed defaults to --seed)",
           "sci/pipeline b4584cf", "",
           "--split-seed 0 keeps the search's donor split; a tagged record never enters the GP; "
           "make_runs.py's sigma runs do the same through the runner directly"),
    GC.row("G10", "per-window posterior medians with well and plate labels",
           "yes for well and batch, in the unit box (metrics/<ensemble>_<bank>.npz: per window "
           "and axis mhat, sigma, q05, q50, q95, with well, batch, subregion, window_idx, cls, "
           "donor, rep_group); no plate label; no physical units per window", "",
           "hpc/pipeline/evaluation/ev_rec_metrics.py (window_summary, _bank_metrics)",
           "sci/tool 54a74ad", "",
           "the report tabulates wells, not windows; physical units are written per well "
           "(first look, posterior_wells.csv)"),
]


class _PrefixWalls(dict):
    """records.trial_walltimes keyed as returned. Without `sub.trials` in
    the state it keys the trials by the 12-character prefix of their role
    (the full ids are not in the state, H2's accepted deviation); a lookup
    by full id then falls back to the id's first 12 characters, so that
    traces.read_search finds them (amendment 2, plumbing)."""

    def get(self, key, default=None):
        if key in self:
            return dict.__getitem__(self, key)
        short = str(key)[:12]
        if short != key and short in self:
            return dict.__getitem__(self, short)
        return default


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Harvest(object):
    """Runs every reader, keeps going when one raises (sec. 6)."""

    def __init__(self, cfg, out):
        self.cfg = cfg
        self.out = out
        self.errors = []

    def guard(self, label, fn, *a, **kw):
        try:
            return fn(*a, **kw)
        except Exception as exc:          # a reader's failure is reported, not fatal
            last = traceback.format_exc().strip().splitlines()[-1]
            self.errors.append({"where": label, "error": last,
                                "traceback": traceback.format_exc()})
            print("[harvest] ERROR in %s: %s" % (label, last), flush=True)
            return None


def _job_ids(obj):
    """Every `job_ids` list found in a nested report."""
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "job_ids" and isinstance(v, (list, tuple)):
                out.extend(str(x) for x in v if x)
            else:
                out.extend(_job_ids(v))
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            out.extend(_job_ids(v))
    return out


def _records(h, cfg, states, qstat):
    """H2's reports for both projects (sec. 4 H2)."""
    L, C = cfg["linddup"], cfg["linddupcoarse"]
    st_l, st_c = states["linddup"], states["linddupcoarse"]
    rep = {"members": {}, "bank": {}, "eval": {}, "redetect": {}, "extract": {}}
    rep["members"]["linddup"] = h.guard(
        "members linddup", H2.members_report, L["best_fit"]["root"], st_l,
        L["best_fit"]["stage"], L["best_fit"]["device"], cfg, qstat)
    rep["members"]["linddupcoarse"] = h.guard(
        "members linddupcoarse", H2.members_report, C["best_fit"]["root"], st_c,
        C["best_fit"]["stage"], C["best_fit"]["device"], cfg, qstat)
    for proj, P, st in (("linddup", L, st_l), ("linddupcoarse", C, st_c)):
        rep["bank"][proj] = h.guard("bank %s" % proj, H2.bank_report, P["bank"]["task_logs"],
                                    P["bank"]["bank_root"], st, P["bank"]["stage"], cfg, qstat)
        rep["eval"][proj] = h.guard("eval %s" % proj, H2.eval_report, P["evaluation"]["root"],
                                    cfg, qstat)
        rep["redetect"][proj] = h.guard("redetect %s" % proj, H2.redetect_report,
                                        P["redetection"]["out_root"], cfg)
    rep["extract"]["linddupcoarse"] = h.guard(
        "extract linddupcoarse", H2.extract_report, st_c, C["real_extraction"]["stage"],
        C["real_extraction"]["out_root"], cfg, qstat)
    return rep


def _error(h, where):
    """The last line of the exception a guarded block raised, or None."""
    for e in h.errors:
        if e["where"] == where:
            return e["error"]
    return None


def _failed_trace_rows(h, L, traces, rows):
    """Sec. 6 (amendment 6, F1; amendment 7, F9, F10): the rows of G0 and G1
    with the searches whose trace raised. Such a search keeps one G0 row,
    "not recorded" with the exception's last line in Note (its
    traces_<S>.csv is not written); for A1 the G1 row rows_g0_g1 writes for
    a missing trace carries the exception too (one G1 row; one is added only
    when there is none). When rows_g0_g1 itself
    raised (rows None), one G0 row and one G1 row, each with that exception
    (one row per item it fills, sec. 6)."""
    names = sorted(L["searches"])
    if rows is None:
        err = "the rows of G0 and G1 failed: %s" % _error(h, "rows G0 G1")
        return [GC.row("G0", "the searches' traces, sigmas and rule (%s)"
                       % (", ".join(names) or "no search"), None, "", "", "", "", err),
                GC.row("G1", "A1: the five best configurations", None, "", "", "", "", err)]
    out = list(rows)
    for name in names:
        err = _error(h, "trace %s" % name)
        if err is None:
            continue
        err = "the trace reader failed: %s (traces_%s.csv not written)" % (err, name)
        out.append(GC.row("G0", "%s: trace l(tau), L*(t) and the rule" % name, None, "", "", "",
                          "", err))
        if name == "A1":
            g1 = [r for r in out if r["item"] == "G1" and r["value"] is None]
            for r in g1:
                r["note"] = "%s; %s" % (err, r["note"]) if r["note"] else err
            if not g1:
                out.append(GC.row("G1", "A1: the five best configurations", None, "", "", "",
                                  "", err))
    return out


# records.rows_records' item per report kind (sec. 4 H2)
_KIND_ITEM = {"members": "G3", "redetect": "G5", "bank": "G6", "eval": "G7", "extract": "G8"}


def _records_errors(h, rows):
    """Sec. 6 (amendment 6, F2): the rows of an H2 report that raised carry
    the exception's last line in Note (records.NO_REPORT is replaced); when
    rows_records itself raised, one "not recorded" row per item it fills."""
    if rows is None:
        err = _error(h, "rows records")
        return [GC.row(item, "the records' rows (%s)" % kind, None, "", "", "", "",
                       "the rows of the records failed: %s" % err)
                for kind, item in sorted(_KIND_ITEM.items(), key=lambda kv: kv[1])]
    for kind, item in _KIND_ITEM.items():
        for proj in ("linddup", "linddupcoarse"):
            err = _error(h, "%s %s" % (kind, proj))
            if err is None:
                continue
            word = re.compile(r"\b%s\b" % re.escape(proj))
            for r in rows:
                if r["item"] == item and H2.NO_REPORT in str(r["note"]) and \
                        word.search(str(r["quantity"])):
                    r["note"] = str(r["note"]).replace(
                        H2.NO_REPORT, "the reader failed: %s" % err)
    return rows


def _runs_errors(h, rows):
    """Sec. 6 (amendment 6, F2; amendment 7, F8): when the run summary raised,
    every row of the new runs is "not recorded" (value None), its Note the
    exception's last line alone (what rows_runs wrote for runs it could not
    see does not apply); when rows_runs itself raised, one "not recorded" row
    per item it fills."""
    if rows is None:
        err = _error(h, "rows runs")
        return [GC.row(item, "the new runs' rows", None, "", "", "", "",
                       "the rows of the runs failed: %s" % err)
                for item in ("G2", "G3", "G4", "G5", "G8", "SIGMA")]
    err = _error(h, "runs")
    if err is not None:
        for r in rows:
            r["value"] = None
            r["note"] = "the run summary failed: %s" % err
    return rows

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default=os.path.join(HERE, "gc_davinci.json"))
    ap.add_argument("--qstat", action="store_true",
                    help="ask PBS (qstat -x -f) for the jobs the records name")
    ap.add_argument("--sigma", type=float, action="append", default=[],
                    help="a fixed sigma for the rule's sensitivity rows (repeatable)")
    ap.add_argument("--out", default=None, help="the output folder (default $GC_ROOT/harvest)")
    args = ap.parse_args(argv)

    cfg = GC.load_config(args.config)
    out = os.path.abspath(args.out or os.path.join(cfg["gc_root"], "harvest"))
    os.makedirs(out, exist_ok=True)
    h = Harvest(cfg, out)
    L = cfg["linddup"]
    report = {"schema": "gc_harvest/1", "config": cfg["_path"], "kit_commit": GC.git_commit(HERE),
              "created_utc": _now(), "out": out}

    # the pipelines' states (read only)
    states, state_why = {}, {}
    for proj in ("linddup", "linddupcoarse"):
        states[proj], state_why[proj] = GC.load_state(cfg[proj]["work_root"], cfg)
    report["state_why"] = state_why

    # H1: the traces, the sigmas, the rule, the five best
    traces, files, rules = {}, {}, {}
    for name in sorted(L["searches"]):
        s = L["searches"][name]
        status = h.guard("status %s" % name, H2.trial_status, states["linddup"], s["stage"]) or {}
        walls = h.guard("walls %s" % name, H2.trial_walltimes, states["linddup"], s["stage"]) or {}
        tr = h.guard("trace %s" % name, H1.read_search, s["dir"], name, status,
                     _PrefixWalls(walls), cfg)
        if tr is not None:
            traces[name] = tr
            path = os.path.join(out, "traces_%s.csv" % name)
            if os.path.exists(path):
                os.remove(path)               # never report a stale file of an earlier harvest
            h.guard("csv %s" % name, H1.write_trace_csv, tr, path)
            if os.path.isfile(path):
                files[name] = path
    members = h.guard("sigma_seed", H1.members_sigma, L["best_fit"]["root"], cfg)
    sigma_dirs = sorted(glob.glob(os.path.join(cfg["gc_root"], "runs", "sigma_seed*")))
    repeats = h.guard("sigma_trial", H1.sigma_trial, sigma_dirs, cfg)
    sigmas = {"sigma_trial_sel": (repeats or {}).get("sd_sel"),
              "sigma_seed": (members or {}).get("sd")}
    for v in args.sigma:
        sigmas["sigma_fixed_%g" % v] = float(v)
    for name, tr in sorted(traces.items()):
        rules[name] = h.guard("rule %s" % name, H1.rule_report, tr, sigmas)
    top5 = {}
    if "A1" in traces:
        top5["by_rep"] = h.guard("top5 rep", H1.top_k, traces["A1"], 5, "l_rep") or []
        top5["by_sel"] = h.guard("top5 sel", H1.top_k, traces["A1"], 5, "l_sel") or []
        fin = (traces["A1"].get("finalist") or {}).get("trial_id")
        first = top5["by_rep"][0]["trial_id"] if top5["by_rep"] else None
        top5["finalist"] = fin
        top5["finalist_check"] = ("rank 1 by l_rep is the search's finalist %s" % fin
                                  if fin and first == fin else
                                  "MISMATCH: rank 1 by l_rep is %s, the search's finalist %s"
                                  % (first, fin))
        path = os.path.join(out, "top5_A1.json")
        with open(path, "w") as fh:
            json.dump(top5, fh, indent=1, sort_keys=True, default=str)
        files["top5"] = path
    rows = h.guard("rows G0 G1", H1.rows_g0_g1, traces, top5, members, repeats, rules,
                   files)
    rows = _failed_trace_rows(h, L, traces, rows)
    report.update(traces=traces, sigmas=sigmas, members=members, repeats=repeats,
                  rules=rules, top5=top5, files=files)

    # H2 and the runs: once without PBS, then (with --qstat) once with its records
    recs = _records(h, cfg, states, None)
    runs = h.guard("runs", KS.summarise, cfg["gc_root"], cfg, None) or []
    qstat = None
    if args.qstat:
        ids = sorted(set(_job_ids(recs) + _job_ids(runs)))
        print("[harvest] qstat -x -f on %d job(s)" % len(ids), flush=True)
        qstat = GC.qstat_fields(ids, enabled=True)
        h.errors = [e for e in h.errors if not (e["where"].startswith(("members", "bank", "eval",
                                                                         "redetect", "extract"))
                                                 or e["where"] == "runs")]
        recs = _records(h, cfg, states, qstat)
        runs = h.guard("runs", KS.summarise, cfg["gc_root"], cfg, qstat) or []
    report.update(records=recs, runs=runs, qstat=qstat)
    run_rows = h.guard("rows runs", KS.rows_runs, runs)
    rec_rows = h.guard("rows records", H2.rows_records, recs)
    run_rows = _runs_errors(h, run_rows)
    rec_rows = _records_errors(h, rec_rows)

    # the order of sec. 6: G0, G1, then G2 .. G10
    order = ["G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9", "G10", "SIGMA"]
    every = rows + run_rows + rec_rows + STATIC_ROWS
    for e in h.errors:
        every.append(GC.row("ERR", "reader failed: %s" % e["where"], None, "", "", "", "",
                            e["error"]))
    rank = dict((k, i) for i, k in enumerate(order))
    every = sorted(enumerate(every), key=lambda iv: (rank.get(iv[1]["item"], len(order)), iv[0]))
    every = [r for _i, r in every]
    report["rows"] = every
    report["errors"] = h.errors

    with open(os.path.join(out, "harvest.json"), "w") as fh:
        json.dump(report, fh, indent=1, sort_keys=True, default=str)
    lines = ["# Reply table -- davinci timings for the Google-credits proposal (v8)", "",
             "Written by `hpc/gcredits/harvest.py` (kit %s) on %s; sources read-only%s." %
             (report["kit_commit"] or "?", report["created_utc"],
              "; PBS records from qstat -x -f" if args.qstat else "; PBS not queried"), "",
             "| Item | Quantity | Value | Unit | Source | Commit | Date | Note |",
             "|---|---|---|---|---|---|---|---|"]
    n_missing = 0
    for r in every:
        v = GC.fmt_value(r["value"])
        if r["value"] is None:
            n_missing += 1
        cells = [r["item"], r["quantity"], v, r["unit"], r["source"], r["commit"], r["date"],
                 r["note"]]
        lines.append("| " + " | ".join(str(c).replace("|", "\\|").replace("\n", " ")
                                        for c in cells) + " |")
    with open(os.path.join(out, "REPLY_TABLE.md"), "w") as fh:
        fh.write("\n".join(lines) + "\n")
    tail = (", with %d error(s)" % len(h.errors)) if h.errors else ""
    print("HARVEST OK: %d row(s), %d not recorded%s; wrote %s" % (len(every), n_missing, tail, out),
          flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
