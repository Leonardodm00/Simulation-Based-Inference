"""traces.py -- Block H1 of specs/GCREDITS_TIMINGS.md: the LindDUP search
traces, the convergence rule, the five best configurations (G0, G1) and the
two sigmas (sigma_seed from the A1 best fit's members, sigma_trial from the
seed repeats of the finalist). D-294 (3), (4); D-149; D-136 (ddof 1).

The mathematics is sec. 3 of the spec; read it there. In short, for one
search with trials tau_1..tau_T in proposal order:
    L*(t) = min_{u <= t} l(tau_u)          (finite values; NaN before any)
    converged at t  <=>  L*(t - 20) - L*(t) < sigma   (both finite, t > 20)
with l = l_sel (best epoch's selection NLL) or l_rep (the ledger's `nll`,
the report split), in nats per window.

Formats read (the writers, not a guess): `pipeline_rounds.json`,
`SEARCH_COMPLETE.json` and the folder layout from hpc/pipeline/stages/
search.py (`_rounds_file`, `_start_round`, `_save_rounds_file`, `_finish`,
`_dirs`); the ledger record from hpc/joint/stage4/npe_tune_joint.py
(`cmd_evaluate`, `write_record`; status absent = ok); the runner record
from hpc/joint/stage3/run_joint_arms.py (`rec`, `stem_name`) and its
`history` from hpc/joint/stage2/joint_train.py (`train_joint`); the best
fit's member folders from hpc/pipeline/stages/best_fit.py (`_member_dir`,
`_member_record`).

In the dicts this module returns, a missing score is None (so that the
harvest's JSON holds null, sec. 3 "NaN (None in JSON)"); the arrays given to
best_so_far hold NaN in its place.

Pure ASCII, LF only; stdlib + numpy only; Python 3.8 syntax.
"""

import csv
import glob
import math
import operator
import os
import re

import numpy as np

import gc_common as GC

LAG = 20          # the handoff's rule: L*(t - 20) - L*(t) < sigma
T_MIN = 70        # D-294 (4): the rule read at round ends from t = 70
T_PROTOCOL = 100  # v8's protocol: 50 starting configurations + 5 guided rounds of 10
TRACE_COLUMNS = ("t", "round", "trial_id", "status", "l_sel", "l_rep", "Lstar_sel",
                 "Lstar_rep", "best_epoch", "epochs_run", "wall_h", "n_jobs")
RAN = ("ok", "failed", "killed")   # statuses of a trial that ran (complete rounds)
SCHEMA = "gc_trace/1"
ROUNDS_FILE = "pipeline_rounds.json"     # search.py ROUNDS_FILE
COMPLETE_FILE = "SEARCH_COMPLETE.json"   # search.py COMPLETE_FILE
LEDGER_DIR = "trials"                    # search.py _dirs()["ledger"]
RUNS_DIR = "runs"                        # search.py _dirs()["runs"]
RULE_FIELDS = ("first_t_round_end", "holds_at_100", "first_t_from_100", "first_t_any",
               "max_drop_round_end", "candidates")
UNIT_NLL = "nats per window"

_MEMBER_DIR = re.compile(r"^member_seed(\d+)$")   # best_fit.py _member_dir
_SEED_TAIL = re.compile(r"seed(\d+)$")            # make_runs.py's sigma_seed<k> folders
_DATE = re.compile(r"^(\d{4}-\d{2}-\d{2})")


# ---------------------------------------------------------------- helpers ---

def _num(v):
    """v as a float when it is a finite real number (bool and str excluded),
    else None."""
    if isinstance(v, bool) or not isinstance(v, (int, float, np.integer, np.floating)):
        return None
    f = float(v)
    return f if math.isfinite(f) else None


def _int_or_none(v):
    """v as an int when it is an integral number (bool excluded), else None."""
    f = _num(v)
    if f is None or f != int(f):
        return None
    return int(f)


def _check_sigma(sigma):
    """sigma as a float; ValueError unless it is a real number > 0."""
    if isinstance(sigma, bool) or not isinstance(sigma, (int, float, np.integer, np.floating)):
        raise ValueError("sigma must be a real number > 0, got %r" % (sigma,))
    s = float(sigma)
    if not s > 0.0:                      # NaN fails this test too
        raise ValueError("sigma must be > 0, got %r" % (sigma,))
    return s


def _valid_sigma(sigma):
    try:
        _check_sigma(sigma)
    except ValueError:
        return False
    return True


def _check_lag(lag):
    lag = operator.index(lag)
    if lag < 1:
        raise ValueError("lag must be >= 1, got %d" % lag)
    return lag


def _vector(lstar):
    a = np.asarray(lstar, dtype=np.float64)
    if a.ndim != 1:
        raise ValueError("L* must be one-dimensional, got shape %r" % (a.shape,))
    return a


def _one_record(folder, seed=None):
    """(path, None) or (None, why): the one runner record in `folder`,
    `*_seed<seed>.json` (seed None: `*_seed*.json`), not `*_probe.json`
    (run_joint_arms.py writes `<stem>.json` and, in probe mode,
    `<stem>_probe.json`; stem `<arm>[_split<s>]_seed<k>`)."""
    if not folder or not os.path.isdir(folder):
        return None, "no folder %s" % folder
    pat = ("*_seed%d.json" % seed) if seed is not None else "*_seed*.json"
    found = sorted(p for p in glob.glob(os.path.join(glob.escape(folder), pat))
                   if not p.endswith("_probe.json") and os.path.isfile(p))
    if not found:
        return None, "no %s (other than *_probe.json) in %s" % (pat, folder)
    if len(found) > 1:
        return None, "%d files match %s in %s (%s): ambiguous" % (
            len(found), pat, folder, ", ".join(os.path.basename(p) for p in found))
    return found[0], None


def _read_object(path, cfg=None):
    """(dict, None) or (None, why): a JSON object, as the pipeline reads a
    record (common.try_read_json: anything else is unreadable)."""
    obj, why = GC.read_json(path, cfg)
    if obj is None:
        return None, why
    if not isinstance(obj, dict):
        return None, "not a JSON object: %s" % GC.resolve(path, cfg)
    return obj, None


def _l_sel(record):
    """(l_sel, best_epoch, epochs_run, why) of a runner record (sec. 3):
    l_sel = the minimum of the finite `val_npe` over `history`, best_epoch
    that entry's `epoch` field (the first entry when two are equal, as
    joint_train.train_joint keeps the first), epochs_run = len(history)."""
    hist = record.get("history")
    if not isinstance(hist, list):
        return None, None, None, "no history list in the runner record"
    vals = np.array([_num(h.get("val_npe")) if isinstance(h, dict) else None for h in hist],
                    dtype=np.float64)                   # None -> NaN
    if not np.any(np.isfinite(vals)):
        return None, None, len(hist), "no finite val_npe in the history (%d epochs)" % len(hist)
    i = int(np.nanargmin(vals))                         # first occurrence of the minimum
    epoch = _int_or_none(hist[i].get("epoch"))
    why = None if epoch is not None else "history entry %d has no integer epoch field" % i
    return float(vals[i]), epoch, len(hist), why


def _cell(v):
    """A CSV field: empty for None or NaN; floats by repr; ints as ints."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, (float, np.floating)):
        f = float(v)
        return "" if math.isnan(f) else repr(f)
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    return str(v)


def _date_of(text):
    m = _DATE.match(text) if isinstance(text, str) else None
    return m.group(1) if m else None


# --------------------------------------------------------------- the rule ---

def best_so_far(scores):
    """L*(t) for t = 1..T.

    scores: (T,) float, NaN where a trial has no score. Returns a new (T,)
    float64 array: element t-1 is the minimum of the finite scores among the
    first t, NaN while none of them is finite. The input is not modified."""
    a = np.array(scores, dtype=np.float64)        # a copy; None -> NaN
    if a.ndim != 1:
        raise ValueError("scores must be one-dimensional, got shape %r" % (a.shape,))
    a[~np.isfinite(a)] = np.nan                   # finite values only: +-inf count as no score
    if a.size == 0:
        return a
    # numpy.fmin ignores NaN: the running minimum of the finite values, NaN until the first
    return np.fmin.accumulate(a)


# Custom: the handoff's convergence rule (sec. 3); no library computes it.
# Checked: numpy and scipy have no such rule (numpy is used for L* above).
def rule_holds(lstar, t, sigma, lag=LAG):
    """The handoff's rule at 1-based t: True when t - lag >= 1, L*(t - lag)
    and L*(t) are both finite, and L*(t - lag) - L*(t) < sigma; else False.
    lstar: (T,) float64 from best_so_far; sigma: float > 0 (ValueError
    otherwise); t: int in 1..T (IndexError otherwise)."""
    a = _vector(lstar)
    s = _check_sigma(sigma)
    lag = _check_lag(lag)
    t = operator.index(t)
    if t < 1 or t > a.shape[0]:
        raise IndexError("t = %d is outside 1..%d" % (t, a.shape[0]))
    if t - lag < 1:
        return False
    before, now = a[t - lag - 1], a[t - 1]
    if not (np.isfinite(before) and np.isfinite(now)):
        return False
    return bool(before - now < s)


def first_t(lstar, sigma, candidates, lag=LAG):
    """The smallest t in `candidates` (iterable of 1-based ints; sorted here)
    at which rule_holds(lstar, t, sigma, lag); None when there is none.
    candidates None = every t from lag + 1 to T."""
    a = _vector(lstar)
    _check_sigma(sigma)
    lag = _check_lag(lag)
    if candidates is None:
        ts = range(lag + 1, a.shape[0] + 1)
    else:
        ts = sorted(set(operator.index(c) for c in candidates))
    for t in ts:
        if rule_holds(a, t, sigma, lag):
            return int(t)
    return None


def round_ends(round_sizes):
    """Cumulative ends of the rounds: [s_0, s_0 + s_1, ...] (1-based t of
    each round's last trial). round_sizes: list of ints >= 0."""
    out, total = [], 0
    for s in round_sizes:
        n = operator.index(s)
        if n < 0:
            raise ValueError("a round size must be >= 0, got %d" % n)
        total += n
        out.append(total)
    return out


# Custom: the t at which the rule is read (D-294 (4)); no library function.
def rule_candidates(ends, complete, lag=LAG, t_min=T_MIN):
    """The t at which the rule is read (sec. 3): the ends e of complete
    rounds (complete[r] True) with e >= t_min and e - lag also the end of a
    complete round. ends, complete: same length. Returns a sorted list."""
    ends = [operator.index(e) for e in ends]
    complete = [bool(c) for c in complete]
    if len(ends) != len(complete):
        raise ValueError("ends (%d) and complete (%d) differ in length"
                         % (len(ends), len(complete)))
    lag = _check_lag(lag)
    done = set(e for e, c in zip(ends, complete) if c)
    return sorted(e for e in done if e >= t_min and (e - lag) in done)


# ------------------------------------------------------------- one search ---

def _trial_runner_record(search_dir, tid, rec, cfg):
    """(path, notes): the ledger's `runner_record`, resolved; when that does
    not exist, the one `<search>/runs/<id>/*_seed*.json` that is not
    `*_probe.json` (sec. 3)."""
    notes = []
    named = rec.get("runner_record") if isinstance(rec, dict) else None
    if named:
        p = GC.resolve(str(named), cfg)
        if os.path.isfile(p):
            return p, notes
        notes.append("the ledger's runner_record %s does not exist" % named)
    folder = GC.resolve(os.path.join(search_dir, RUNS_DIR, tid), cfg)
    path, why = _one_record(folder)
    if path is None:
        notes.append("runner record: %s" % why)
        return None, notes
    notes.append("runner record found in %s (the ledger names none that exists)" % folder)
    return path, notes


def _read_trial(search_dir, ledger, t, rnd, tid, status_by_trial, wall_by_trial, cfg):
    """One trial of the trace (sec. 3, sec. 4 H1)."""
    notes = []
    rec_path = GC.resolve(os.path.join(ledger, tid + ".json"), cfg)
    rec, rwhy = _read_object(rec_path, cfg)
    if rec is not None:
        status = str(rec.get("status", "ok"))        # the tuner's reading: absent = ok
    elif tid in status_by_trial and status_by_trial[tid] is not None:
        status = str(status_by_trial[tid])
        notes.append("ledger record %s; status from the pipeline's state" % rwhy)
    else:
        status = "no_record"
        notes.append("ledger record %s; no status in the pipeline's state" % rwhy)

    l_rep = None
    if rec is not None:
        if rec.get("nll") is None:
            notes.append("no nll in the ledger record (status %s)" % status)
        else:
            l_rep = _num(rec.get("nll"))
            if l_rep is None:
                notes.append("the ledger's nll is not a finite number: %r" % (rec.get("nll"),))

    l_sel = best_epoch = epochs_run = None
    rr_path, rr_notes = _trial_runner_record(search_dir, tid, rec, cfg)
    notes.extend(rr_notes)
    if rr_path is not None:
        run, why = _read_object(rr_path)
        if run is None:
            notes.append("runner record %s" % why)
        else:
            l_sel, best_epoch, epochs_run, why = _l_sel(run)
            if why:
                notes.append(why)

    wall_s = n_jobs = None
    w = wall_by_trial.get(tid)
    if isinstance(w, dict):
        wall_s = _num(w.get("wall_s"))
        n_jobs = _int_or_none(w.get("n_jobs"))
        if wall_s is None:
            notes.append("wall time not recorded%s" % (": %s" % w["why"] if w.get("why") else ""))
    elif wall_by_trial:
        notes.append("no wall time: the trial is not in the pipeline's state")

    return {"t": t, "round": rnd, "trial_id": tid, "status": status, "l_sel": l_sel,
            "l_rep": l_rep, "best_epoch": best_epoch, "epochs_run": epochs_run,
            "wall_s": wall_s, "n_jobs": n_jobs,
            "record": rec_path if os.path.isfile(rec_path) else None,
            "runner_record": rr_path, "config": rec.get("config") if rec is not None else None,
            "why": "; ".join(notes) or None}


def read_search(search_dir, name, status_by_trial=None, wall_by_trial=None, cfg=None):
    """One search's trace (sec. 3, sec. 4 H1).

    search_dir: the search's folder (pipeline_rounds.json, trials/, runs/,
    SEARCH_COMPLETE.json). name: "A1", "A2" or "A5". status_by_trial:
    {trial id: status} from the pipeline's state (records.trial_status), used
    when a trial has no readable ledger record. wall_by_trial: {trial id:
    {"wall_s": float | None, "n_jobs": int, ...}} (records.trial_walltimes).
    cfg: the kit's configuration, for gc_common.resolve.

    Returns {"schema": "gc_trace/1", "name", "search_dir", "trials": [...],
    "round_sizes", "round_complete", "ends", "finalist", "ended_by",
    "orphans", "counts", "why"} as sec. 4 H1 states; never raises for a
    missing file (an absent rounds file gives trials [] and a why)."""
    status_by_trial = status_by_trial or {}
    wall_by_trial = wall_by_trial or {}
    out = {"schema": SCHEMA, "name": name, "search_dir": search_dir, "trials": [],
           "round_sizes": [], "round_complete": [], "ends": [], "finalist": None,
           "ended_by": None, "orphans": [], "counts": {}, "why": None}
    if not search_dir:
        out["why"] = "no search folder given"
        return out
    sd = GC.resolve(search_dir, cfg)
    out["search_dir"] = sd
    whys = []
    if sd != search_dir:
        whys.append("read from %s (keep_root fallback of %s)" % (sd, search_dir))
    if not wall_by_trial:
        whys.append("no wall times given (records.trial_walltimes)")

    # the rounds, in the file's order (search.py _start_round appends them)
    rf, why = _read_object(os.path.join(sd, ROUNDS_FILE), cfg)
    rounds = []
    if rf is None:
        whys.append("no rounds: %s" % why)
    elif not isinstance(rf.get("rounds"), list):
        whys.append("%s has no rounds list" % ROUNDS_FILE)
    else:
        for i, r in enumerate(rf["rounds"]):
            if not isinstance(r, dict) or not isinstance(r.get("trial_ids"), list):
                whys.append("round entry %d of %s is malformed: the trace stops before it"
                            % (i, ROUNDS_FILE))
                break
            rnd = r.get("round")
            rnd = rnd if (isinstance(rnd, int) and not isinstance(rnd, bool)) else i
            ids = [str(x) for x in r["trial_ids"]]
            if ids != sorted(ids):
                whys.append("round %s lists its trial ids out of id order; t follows the file"
                            % rnd)
            rounds.append((rnd, ids))

    ledger = GC.resolve(os.path.join(sd, LEDGER_DIR), cfg)
    t = 0
    for rnd, ids in rounds:
        for tid in ids:
            t += 1
            out["trials"].append(_read_trial(sd, ledger, t, rnd, tid, status_by_trial,
                                             wall_by_trial, cfg))
        out["round_sizes"].append(len(ids))
        out["round_complete"].append(all(tr["status"] in RAN
                                         for tr in out["trials"][t - len(ids):t]))
    out["ends"] = round_ends(out["round_sizes"])

    # ledger records no round lists (tagged records, orphans): not in the trace;
    # `<id>.json.<suffix><k>` (set aside) does not match *.json
    listed = set(tr["trial_id"] for tr in out["trials"])
    for p in sorted(glob.glob(os.path.join(glob.escape(ledger), "*.json"))):
        tid = os.path.basename(p)[:-len(".json")]
        if tid in listed:
            continue
        rec, _why = _read_object(p)
        out["orphans"].append({"trial_id": tid, "record": p,
                               "tag": rec.get("tag") if rec is not None else None,
                               "status": str(rec.get("status", "ok")) if rec is not None
                               else None})

    sc, why = _read_object(os.path.join(sd, COMPLETE_FILE), cfg)
    if sc is not None:
        fin = sc.get("finalist")
        if isinstance(fin, dict) and fin.get("trial_id"):
            out["finalist"] = {"trial_id": str(fin["trial_id"]), "nll": _num(fin.get("nll"))}
        else:
            whys.append("%s names no finalist" % COMPLETE_FILE)
        out["ended_by"] = sc.get("ended_by")
    else:
        whys.append("no finalist: %s" % why)
        if rf is not None and rf.get("ended_by") is not None:
            out["ended_by"] = rf.get("ended_by")
            whys.append("ended_by from %s" % ROUNDS_FILE)

    counts = {}
    for tr in out["trials"]:
        counts[tr["status"]] = counts.get(tr["status"], 0) + 1
    out["counts"] = dict(sorted(counts.items()))
    out["why"] = "; ".join(whys) or None
    return out


def write_trace_csv(trace, path):
    """The trace as CSV, columns TRACE_COLUMNS in that order (sec. 4 H1):
    Lstar_* from best_so_far over the trace's own order; wall_h = wall_s /
    3600; empty field for None or NaN; floats written with repr."""
    trials = trace.get("trials") or []
    lstar_sel = best_so_far([tr.get("l_sel") for tr in trials])
    lstar_rep = best_so_far([tr.get("l_rep") for tr in trials])
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(TRACE_COLUMNS)
        for i, tr in enumerate(trials):
            wall = _num(tr.get("wall_s"))
            w.writerow([_cell(v) for v in (
                tr.get("t"), tr.get("round"), tr.get("trial_id"), tr.get("status"),
                tr.get("l_sel"), tr.get("l_rep"), lstar_sel[i], lstar_rep[i],
                tr.get("best_epoch"), tr.get("epochs_run"),
                None if wall is None else wall / 3600.0, tr.get("n_jobs"))])


def top_k(trace, k=5, by="l_rep"):
    """The k trials of status ok with the smallest finite `by` ("l_rep" or
    "l_sel"), ties broken by trial id: [{"rank", "trial_id", "round",
    "l_rep", "l_sel", "config", "arm"}]. `arm` is the ledger record's (read
    from the trial's `record`)."""
    if by not in ("l_rep", "l_sel"):
        raise ValueError("by must be 'l_rep' or 'l_sel', got %r" % (by,))
    k = operator.index(k)
    if k < 0:
        raise ValueError("k must be >= 0, got %d" % k)
    pool = [tr for tr in (trace.get("trials") or [])
            if tr.get("status") == "ok" and _num(tr.get(by)) is not None]
    pool.sort(key=lambda tr: (_num(tr[by]), str(tr["trial_id"])))
    out = []
    for rank, tr in enumerate(pool[:k], 1):
        rec = _read_object(tr["record"])[0] if tr.get("record") else None
        out.append({"rank": rank, "trial_id": tr["trial_id"], "round": tr.get("round"),
                    "l_rep": _num(tr.get("l_rep")), "l_sel": _num(tr.get("l_sel")),
                    "config": tr.get("config"),
                    "arm": rec.get("arm") if rec is not None else None})
    return out


# -------------------------------------------------------------- the sigmas ---

def sd_ddof1(values):
    """Sample SD (ddof 1) of the finite values; None when fewer than 2."""
    vals = [] if values is None else [f for f in (_num(v) for v in values) if f is not None]
    if len(vals) < 2:
        return None
    return float(np.std(np.asarray(vals, dtype=np.float64), ddof=1))


def members_sigma(best_fit_root, cfg=None):
    """sigma_seed (sec. 3): the best fit's member records
    `<root>/member_seed<k>/*_seed<k>.json` (not *_probe.json) -> {"n",
    "seeds", "L", "sd", "mean", "min", "max", "split_seeds", "epochs_run",
    "best_epoch", "n_train", "records", "why"}; sd None when n < 2.

    One entry per member folder found (seeds ascending) in every list; n is
    the number of members with a finite L, over which sd, mean, min and max
    are taken."""
    out = {"n": 0, "seeds": [], "L": [], "sd": None, "mean": None, "min": None, "max": None,
           "split_seeds": [], "epochs_run": [], "best_epoch": [], "n_train": [],
           "records": [], "why": None}
    if not best_fit_root:
        out["why"] = "no best-fit root given"
        return out
    root = GC.resolve(best_fit_root, cfg)
    if not os.path.isdir(root):
        out["why"] = "absent: %s" % root
        return out
    whys = []
    members = []
    for p in glob.glob(os.path.join(glob.escape(root), "member_seed*")):
        m = _MEMBER_DIR.match(os.path.basename(p))
        if m and os.path.isdir(p):
            members.append((int(m.group(1)), p))
    members.sort()
    if not members:
        whys.append("no member_seed<k> folder in %s" % root)
    for k, folder in members:
        L = split_seed = epochs_run = best_epoch = n_train = None
        path, why = _one_record(folder, k)
        if path is None:
            whys.append("member seed %d: %s" % (k, why))
        else:
            rec, why = _read_object(path)
            if rec is None:
                whys.append("member seed %d: %s" % (k, why))
            else:
                L = _num(rec.get("L"))
                if L is None:
                    whys.append("member seed %d: L is not a finite number (%r)"
                                % (k, rec.get("L")))
                split_seed = rec.get("split_seed")
                n_train = rec.get("n_train")
                _ls, best_epoch, epochs_run, why = _l_sel(rec)
                if why:
                    whys.append("member seed %d: %s" % (k, why))
        out["seeds"].append(k)
        out["L"].append(L)
        out["split_seeds"].append(split_seed)
        out["epochs_run"].append(epochs_run)
        out["best_epoch"].append(best_epoch)
        out["n_train"].append(n_train)
        out["records"].append(path)
    finite = [v for v in out["L"] if v is not None]
    out["n"] = len(finite)
    out["sd"] = sd_ddof1(finite)
    if finite:
        out["mean"] = float(np.mean(np.asarray(finite, dtype=np.float64)))
        out["min"] = min(finite)
        out["max"] = max(finite)
    if out["n"] < 2:
        whys.append("sd needs at least 2 members with a finite L (%d)" % out["n"])
    out["why"] = "; ".join(whys) or None
    return out


def sigma_trial(run_dirs, cfg=None):
    """sigma_trial (sec. 3): each run folder's runner record
    (`*_seed<k>.json`, not *_probe.json) -> l_sel (best epoch's val_npe) and
    l_rep (`L`); {"n", "seeds", "l_sel", "l_rep", "sd_sel", "sd_rep",
    "records", "why"}; a folder without a record is skipped with a why.

    k is the folder name's trailing `seed<k>` (make_runs.py's
    `sigma_seed<k>`); a folder named otherwise is searched for
    `*_seed*.json`. `seeds` are the records' own `seed` fields; n is the
    number of records read; each SD is over its finite values."""
    out = {"n": 0, "seeds": [], "l_sel": [], "l_rep": [], "sd_sel": None, "sd_rep": None,
           "records": [], "why": None}
    whys = []
    run_dirs = list(run_dirs or [])
    if not run_dirs:
        whys.append("no seed-repeat run folder given")
    for d0 in run_dirs:
        d = GC.resolve(d0, cfg)
        m = _SEED_TAIL.search(os.path.basename(os.path.normpath(d)))
        k = int(m.group(1)) if m else None
        path, why = _one_record(d, k)
        if path is None:
            whys.append("%s skipped: %s" % (d, why))
            continue
        rec, why = _read_object(path)
        if rec is None:
            whys.append("%s skipped: %s" % (d, why))
            continue
        l_sel, _be, _er, why = _l_sel(rec)
        if l_sel is None or why:
            whys.append("%s: %s" % (path, why))
        l_rep = _num(rec.get("L"))
        if l_rep is None:
            whys.append("%s: L is not a finite number (%r)" % (path, rec.get("L")))
        seed = rec.get("seed")
        out["seeds"].append(seed if seed is not None else k)
        out["l_sel"].append(l_sel)
        out["l_rep"].append(l_rep)
        out["records"].append(path)
    out["n"] = len(out["records"])
    out["sd_sel"] = sd_ddof1(out["l_sel"])
    out["sd_rep"] = sd_ddof1(out["l_rep"])
    if out["sd_sel"] is None or out["sd_rep"] is None:
        whys.append("an SD needs at least 2 finite values (l_sel %d, L %d)"
                    % (sum(v is not None for v in out["l_sel"]),
                       sum(v is not None for v in out["l_rep"])))
    out["why"] = "; ".join(whys) or None
    return out


# -------------------------------------------------------------- the report ---

def _rule_fields(lstar, sigma, candidates, lag=LAG):
    """The five fields of sec. 3 (and the candidates) for one split."""
    drops = []
    for t in candidates:
        if t - lag < 1:
            continue                     # no L*(t - lag) (a negative index would wrap)
        d = lstar[t - lag - 1] - lstar[t - 1]
        if np.isfinite(d):
            drops.append(float(d))
    return {"first_t_round_end": first_t(lstar, sigma, candidates, lag),
            "holds_at_100": (rule_holds(lstar, T_PROTOCOL, sigma, lag)
                             if T_PROTOCOL in candidates else None),
            "first_t_from_100": first_t(lstar, sigma, [t for t in candidates if t >= T_PROTOCOL],
                                        lag),
            "first_t_any": first_t(lstar, sigma, None, lag),
            "max_drop_round_end": max(drops) if drops else None,
            "candidates": list(candidates)}


def rule_report(trace, sigmas):
    """{sigma name: {"sigma": v, "sel": R, "rep": R}} with R = {"first_t_round_end",
    "holds_at_100", "first_t_from_100", "first_t_any", "max_drop_round_end",
    "candidates"} (sec. 3); every field None when v is None.

    A v that is not a number > 0 (the rule is defined for sigma > 0) gives
    None fields too, as a None does."""
    trials = trace.get("trials") or []
    lstar = {"sel": best_so_far([tr.get("l_sel") for tr in trials]),
             "rep": best_so_far([tr.get("l_rep") for tr in trials])}
    cands = rule_candidates(trace.get("ends") or [], trace.get("round_complete") or [])
    out = {}
    for name, v in (sigmas or {}).items():
        entry = {"sigma": v}
        for split in ("sel", "rep"):
            entry[split] = (_rule_fields(lstar[split], v, cands) if _valid_sigma(v)
                            else dict((f, None) for f in RULE_FIELDS))
        out[name] = entry
    return out


def _search_date(search_dir):
    """(YYYY-MM-DD, note): SEARCH_COMPLETE.json's finished_utc, else
    pipeline_rounds.json's updated_utc, else the rounds file's mtime."""
    if not search_dir:
        return "", ""
    sc, _w = _read_object(os.path.join(search_dir, COMPLETE_FILE))
    if sc is not None and _date_of(sc.get("finished_utc")):
        return _date_of(sc.get("finished_utc")), "date: finished_utc of %s" % COMPLETE_FILE
    rf_path = os.path.join(search_dir, ROUNDS_FILE)
    rf, _w = _read_object(rf_path)
    if rf is not None and _date_of(rf.get("updated_utc")):
        return (_date_of(rf.get("updated_utc")),
                "date: updated_utc of %s (no %s)" % (ROUNDS_FILE, COMPLETE_FILE))
    d = GC.file_date(rf_path)
    return d, ("date: the file mtime of %s" % ROUNDS_FILE) if d else ""


def _records_date(paths):
    dates = [GC.file_date(p) for p in paths if p]
    dates = [d for d in dates if d]
    return (max(dates), "date: the newest record's file mtime") if dates else ("", "")


def _join_note(*parts):
    return "; ".join(p for p in parts if p)


def _fmt(v):
    """A short text for a value in a note ("not recorded" for None, sec. 2)."""
    if v is None:
        return GC.NOT_RECORDED
    f = _num(v)
    return "%.6g" % f if f is not None else str(v)


def _fmt_list(values):
    """[a, b, None] as "a, b, None" with numbers by _fmt."""
    return ", ".join(_fmt(v) for v in (values or [])) or "none"


def _rows_trace(name, tr, csv_path):
    trials = tr.get("trials") or []
    src = csv_path or tr.get("search_dir") or ""
    date, dnote = _search_date(tr.get("search_dir"))
    counts = ", ".join("%s %d" % kv for kv in sorted((tr.get("counts") or {}).items()))
    sizes = tr.get("round_sizes") or []
    orphans = tr.get("orphans") or []
    tagged = sum(1 for o in orphans if o.get("tag"))
    rows = [GC.row("G0", "%s: trials in the trace (every trial the rounds list, proposal order)"
                   % name, len(trials), "trials", src, "", date,
                   _join_note("by status: %s" % (counts or "none"),
                              "%d round(s), sizes %s, %d complete" % (
                                  len(sizes), _fmt_list(sizes),
                                  sum(1 for c in tr.get("round_complete") or [] if c)),
                              "ended_by %s" % _fmt(tr.get("ended_by")),
                              "%d ledger record(s) outside the rounds (%d tagged), not in the "
                              "trace" % (len(orphans), tagged),
                              tr.get("why"), dnote))]
    for key, label in (("l_sel", "best l_sel (selection split, best epoch's val_npe)"),
                       ("l_rep", "best l_rep (report split, the ledger's nll; D-149)")):
        best = None
        for x in trials:
            v = _num(x.get(key))
            if v is not None and (best is None or v < _num(best.get(key))):
                best = x
        fin = tr.get("finalist") or {}
        note = (_join_note("trial %s, t = %s, round %s, status %s" % (
            best["trial_id"], best["t"], best["round"], best["status"]),
            ("the search's finalist %s, nll %s" % (fin.get("trial_id"), _fmt(fin.get("nll"))))
            if key == "l_rep" and fin else "", dnote)
            if best is not None else _join_note("no trial with a finite %s" % key, dnote))
        rows.append(GC.row("G0", "%s: %s" % (name, label),
                           _num(best[key]) if best is not None else None, UNIT_NLL, src, "",
                           date, note))
    walls = [_num(x.get("wall_s")) for x in trials]
    walls = [w / 3600.0 for w in walls if w is not None]
    wnote = _join_note("over %d of %d trials with a wall time (the sum of each trial's finished "
                       "jobs' walltime_s, records.trial_walltimes)" % (len(walls), len(trials)),
                       dnote)
    for stat, fn in (("median", np.median), ("min", np.min), ("max", np.max)):
        rows.append(GC.row("G0", "%s: trial wall time, %s" % (name, stat),
                           float(fn(np.asarray(walls))) if walls else None, "h", src, "", date,
                           wnote))
    return rows


def _rows_sigma_seed(members):
    q = "sigma_seed: SD (ddof 1) of the A1 best fit's members' report-split L"
    if members is None:
        return [GC.row("G0", q, None, UNIT_NLL, "", "", "", "members_sigma gave no result "
                       "(see the ERR rows)")]
    recs = [p for p in members.get("records") or [] if p]
    src = os.path.dirname(os.path.dirname(recs[0])) if recs else ""
    date, dnote = _records_date(recs)
    note = _join_note("n = %d member(s) with a finite L, of seeds %s"
                      % (members.get("n", 0), _fmt_list(members.get("seeds"))),
                      "L: %s" % _fmt_list(members.get("L")),
                      "mean %s, min %s, max %s" % (_fmt(members.get("mean")),
                                                   _fmt(members.get("min")),
                                                   _fmt(members.get("max"))),
                      "split seed(s) %s (the best fit's, not the search's)"
                      % _fmt_list(sorted(set(str(s) for s in members.get("split_seeds") or []))),
                      members.get("why"), dnote)
    return [GC.row("G0", q, members.get("sd"), UNIT_NLL, src, "", date, note)]


def _rows_sigma_trial(repeats):
    rows = []
    for key, sd_key, label in (("l_sel", "sd_sel", "selection split, best epoch's val_npe; "
                                "D-294 (3)"),
                               ("l_rep", "sd_rep", "report split, L")):
        q = "sigma_trial (%s): SD (ddof 1) over the A1 finalist's seed repeats" % label
        if repeats is None:
            rows.append(GC.row("G0", q, None, UNIT_NLL, "", "", "", "sigma_trial gave no result "
                               "(see the ERR rows)"))
            continue
        recs = [p for p in repeats.get("records") or [] if p]
        src = os.path.dirname(os.path.dirname(recs[0])) if recs else ""
        date, dnote = _records_date(recs)
        note = _join_note("n = %d repeat(s) read, seeds %s" % (repeats.get("n", 0),
                                                                _fmt_list(repeats.get("seeds"))),
                          "%s: %s" % (key, _fmt_list(repeats.get(key))),
                          repeats.get("why"), dnote)
        rows.append(GC.row("G0", q, repeats.get(sd_key), UNIT_NLL, src, "", date, note))
    return rows


def _rows_rule(name, tr, rep, csv_path):
    src = csv_path or tr.get("search_dir") or ""
    date, dnote = _search_date(tr.get("search_dir"))
    T = len(tr.get("trials") or [])
    if rep is None:
        return [GC.row("G0", "%s: convergence rule" % name, None, "", src, "", date,
                       "rule_report gave no result (see the ERR rows)")]
    rows = []
    for split in ("sel", "rep"):
        for sname, entry in rep.items():
            v = entry.get("sigma")
            head = "%s rule, %s split, %s" % (name, split, sname)
            if not _valid_sigma(v):
                why = ("%s not available" % sname if v is None else
                       "%s = %r is not a number > 0 (the rule is defined for sigma > 0)"
                       % (sname, v))
                rows.append(GC.row("G0", "%s: L*(t - %d) - L*(t) < sigma (all fields)"
                                   % (head, LAG), None, "", src, "", date, why))
                continue
            R = entry.get(split) or {}
            cands = R.get("candidates") or []
            base = _join_note("sigma %s = %s %s" % (sname, _fmt(v), UNIT_NLL),
                              "T = %d; candidates (complete-round ends t >= %d with t - %d also "
                              "one): %s" % (T, T_MIN, LAG, _fmt_list(cands)), dnote)
            ft = R.get("first_t_round_end")
            rows.append(GC.row("G0", "%s: first candidate t with L*(t - %d) - L*(t) < sigma"
                               % (head, LAG),
                               ft if ft is not None else ("not reached" if cands
                                                          else "no candidate"),
                               "trials", src, "", date, base))
            h = R.get("holds_at_100")
            rows.append(GC.row("G0", "%s: converged at t = %d" % (head, T_PROTOCOL),
                               h if h is not None else "not a candidate", "", src, "", date,
                               "%d is %sa candidate" % (T_PROTOCOL,
                                                        "" if h is not None else "not ")))
            f100 = R.get("first_t_from_100")
            rows.append(GC.row("G0", "%s: first candidate t >= %d converged (v8's stop)"
                               % (head, T_PROTOCOL),
                               f100 if f100 is not None else (
                                   "not reached" if any(c >= T_PROTOCOL for c in cands)
                                   else "no candidate"), "trials", src, "", date, ""))
            fa = R.get("first_t_any")
            rows.append(GC.row("G0", "%s: first t in %d..T converged (any trial; order within a "
                               "round matters)" % (head, LAG + 1),
                               fa if fa is not None else "not reached", "trials", src, "", date,
                               ""))
            md = R.get("max_drop_round_end")
            rows.append(GC.row("G0", "%s: max over candidates of L*(t - %d) - L*(t)"
                               % (head, LAG),
                               md if md is not None else ("no finite drop" if cands
                                                          else "no candidate"),
                               UNIT_NLL, src, "", date, ""))
    return rows


def _rows_top5(top5, trace, top5_path):
    if not top5 or "by_rep" not in top5:
        return [GC.row("G1", "A1: the five best configurations", None, "", top5_path or "", "",
                       "", "no A1 trace")]
    date, dnote = _search_date((trace or {}).get("search_dir"))
    src = top5_path or ""
    rows = []
    for key, by, label in (("by_rep", "l_rep", "report split, D-149"),
                           ("by_sel", "l_sel", "selection split")):
        entries = top5.get(key) or []
        if not entries:
            rows.append(GC.row("G1", "A1: best by %s (%s)" % (by, label), None, UNIT_NLL, src,
                               "", date, "no trial of status ok with a finite %s" % by))
        for e in entries:
            other = "l_sel" if by == "l_rep" else "l_rep"
            rows.append(GC.row("G1", "A1 rank %s by %s (%s): trial %s" % (e.get("rank"), by,
                                                                         label, e.get("trial_id")),
                               e.get(by), UNIT_NLL, src, "", date,
                               _join_note("%s %s, round %s, arm %s" % (
                                   other, _fmt(e.get(other)), e.get("round"),
                                   _fmt(e.get("arm"))),
                                   "configuration verbatim in %s (%s)" % (
                                       os.path.basename(src) if src else "top5_A1.json", key),
                                   dnote)))
        if key == "by_rep":
            rows.append(GC.row("G1", "A1: rank 1 by l_rep against the search's finalist (%s)"
                               % COMPLETE_FILE, top5.get("finalist_check"), "", src, "", date,
                               "a mismatch is reported, not hidden (sec. 3)"))
    return rows


def rows_g0_g1(traces, top5, members, repeats, rules, files):
    """Rows of the reply table for G0 and G1 (gc_common.row), in this order:
    per search the trials and their status counts, the best l_sel and l_rep,
    the median and range of the trials' wall time; sigma_seed; sigma_trial
    (sel, rep); per search, split and sigma the rule's fields; G1 the top 5
    (one row per rank, the configuration in the JSON file named in source).
    traces: {name: trace}; top5: {"by_rep": [...], "by_sel": [...],
    "finalist_check": str}; members: members_sigma(...); repeats:
    sigma_trial(...); rules: {name: rule_report(...)}; files: {name: path of
    the file written} (traces_<S>.csv, top5_A1.json).

    The range is given as two rows (min, max). A rule answer that was
    computed and is None reads "not reached", or "no candidate" when no t
    could be read ("not a candidate" for t = 100, "no finite drop" for a
    drop with candidates but no finite L*), so that "not recorded" stays for
    what no record holds (sec. 2)."""
    traces = traces or {}
    rules = rules or {}
    files = files or {}
    rows = []
    for name in sorted(traces):
        rows.extend(_rows_trace(name, traces[name], files.get(name)))
    rows.extend(_rows_sigma_seed(members))
    rows.extend(_rows_sigma_trial(repeats))
    for name in sorted(traces):
        rows.extend(_rows_rule(name, traces[name], rules.get(name), files.get(name)))
    rows.extend(_rows_top5(top5, traces.get("A1"), files.get("top5")))
    return rows
