"""Smoke test for traces -- Block H1 in specs/GCREDITS_TIMINGS.md.

Checks, from the strongest oracle to the weakest
    test_known_answer   L*, the rule and rule_report on hand-made traces
                        whose answers are known (by hand, and analytically
                        for l(t) = 1/t on LindDUP's rounds 50 + 10 r)
    test_reference      L* against a brute-force double loop; the rule and
                        first_t against a direct evaluation; l_sel's best
                        epoch against a replay of joint_train's own choice
    test_convergence    skipped: not a discretisation
    test_invariants     L* non-increasing, L* <= every score seen, L*
                        attained; the input not modified
    test_contract       return types, keys, shapes; the trace JSON-safe
    test_determinism    identical output for identical input
    test_edge_cases     NaN first score, all NaN, empty, T < 21, bad sigma,
                        bad t, bad sizes
    test_round_ends_and_candidates   50 + 10 r, one incomplete round
    test_search_folder_end_to_end    a synthetic search folder read whole
    test_finalist_check, test_top_k_ties, test_members_sigma,
    test_sigma_trial, test_rule_report_fields, test_write_trace_csv,
    test_rows_g0_g1, test_keep_root_fallback, test_read_only

The synthetic files follow the code that writes them on davinci; each
builder cites its writer (file and line, SBI sci/gcredits 75edbef).

Run
    python3 hpc/gcredits/tests/test_smoke_traces.py
        Prints the environment and a PASS / FAIL / ERROR / TODO / SKIP table,
        then the full message of every failure. Exit code 1 if any check
        failed, errored or is still TODO.
    python3 -m pytest hpc/gcredits/tests -q
        The same checks through pytest (TODO checks show up as failures).

Debug
    A failed check_close() saves both arrays to
        hpc/gcredits/tests/artifacts/<check name>.npz
    Inspect it with
        d = np.load("hpc/gcredits/tests/artifacts/<check name>.npz")
        diff = d["actual"] - d["expected"]
        np.unravel_index(np.argmax(np.abs(diff)), diff.shape)

Keep this file pure ASCII (no Greek letters, dashes or arrows outside ASCII)
so it survives transfer to the cluster.
"""
from __future__ import annotations

import csv
import importlib.metadata
import json
import math
import os
import platform
import re
import shutil
import statistics
import sys
import tempfile
import time
import traceback
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal  # noqa: F401

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))          # hpc/gcredits: traces, gc_common

import traces as H1  # noqa: E402

SEED = 12345  # the generator of the random reference inputs
REPORT_PACKAGES = ("numpy",)
ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"
_SAVED_ARTIFACTS = []  # files written by check_close during this run

NAN = float("nan")


# --------------------------------------------------------------- helpers ---

def make_rng(seed: int = SEED) -> np.random.Generator:
    """Fresh generator, to be passed explicitly to the code under test."""
    return np.random.default_rng(seed)


def check_close(name, actual, expected, rtol=1e-12, atol=0.0):
    """numpy.testing.assert_allclose that keeps the evidence on failure.

    On failure both arrays are saved to ARTIFACT_DIR/<name>.npz before the
    AssertionError propagates. Justify rtol and atol at the call site
    (float64 roundoff, discretisation-error estimate, statistical spread).
    """
    actual = np.asarray(actual)
    expected = np.asarray(expected)
    try:
        assert_allclose(actual, expected, rtol=rtol, atol=atol, err_msg=name)
    except AssertionError:
        ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", name)
        path = ARTIFACT_DIR / f"{safe_name}.npz"
        np.savez(path, actual=actual, expected=expected)
        _SAVED_ARTIFACTS.append(path)
        raise


def observed_order(h, err):
    """Least-squares slope p of log e(h) = log C + p * log h."""
    h = np.asarray(h, dtype=float)
    err = np.asarray(err, dtype=float)
    if np.any(err <= 0.0):
        raise ValueError("observed_order needs strictly positive errors")
    slope, _intercept = np.polyfit(np.log(h), np.log(err), 1)
    return float(slope)


def brute_lstar(scores):
    """L* by the definition, a double loop (the reference of sec. 3)."""
    out = []
    for t in range(len(scores)):
        m = NAN
        for u in range(t + 1):
            s = scores[u]
            if s is not None and math.isfinite(s) and (math.isnan(m) or s < m):
                m = s
        out.append(m)
    return np.array(out, dtype=np.float64)


def brute_rule(lstar, t, sigma, lag):
    """The rule of sec. 3 written out directly, for 1-based t."""
    if t - lag < 1:
        return False
    a, b = lstar[t - lag - 1], lstar[t - 1]
    return bool(math.isfinite(a) and math.isfinite(b) and a - b < sigma)


def write_json(path, obj, indent=1):
    """As the writers do: pipeline common.write_json (indent 1, sort_keys,
    hpc/pipeline/stages/common.py:448-460), the tuner's write_record (indent
    2, npe_tune_joint.py:357-369), the runner's record (indent 1, sort_keys,
    run_joint_arms.py:1347-1348; NaN written as the token NaN)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(obj, fh, indent=indent, sort_keys=True)


def history(val_npe):
    """A runner record's `history`, one dict per epoch as
    joint_train.train_joint appends it (joint_train.py:353-367, val_npe at
    366-367); None leaves val_npe out (no selection split)."""
    out = []
    for e, v in enumerate(val_npe):
        rec = {"epoch": e, "npe": 3.0 - 0.1 * e, "dsn": 0.0, "rep": 0.0, "T": NAN,
               "p_eff": NAN, "n_p_eff_invalid": 0, "ramp": None}
        if v is not None:
            rec["val_npe"] = v
        out.append(rec)
    return out


def runner_record(folder, arm, seed, split_seed, L, val_npe, n_train=1000):
    """The runner's record `<stem>.json` (run_joint_arms.py:1258-1293, the
    fields read here and a few beside them), stem `<arm>_seed<k>` when the
    split seed is the seed, else `<arm>_split<s>_seed<k>` (stem_name,
    run_joint_arms.py:881-882). Returns its path."""
    stem = ("%s_seed%d" % (arm, seed) if split_seed == seed
            else "%s_split%d_seed%d" % (arm, split_seed, seed))
    hist = history(val_npe)
    rec = {"arm": arm, "seed": seed, "split_seed": split_seed,
           "split_fracs": [0.85, 0.1, 0.05], "passes": 6.0, "n_train": n_train,
           "n_sel": 120, "n_report": 60, "L": L, "L0": 9.9, "delta_hat": 1.0,
           "val_npe": hist[-1].get("val_npe") if hist else None,
           "steps_per_epoch_effective": 10, "history": hist}
    path = os.path.join(folder, stem + ".json")
    write_json(path, rec)
    return path


def probe_record(folder, arm, seed):
    """A probe's `<stem>_probe.json` (run_joint_arms.py:799); never a record."""
    path = os.path.join(folder, "%s_seed%d_probe.json" % (arm, seed))
    write_json(path, {"probe_steps": 20, "first_step_seconds": 1.0, "L": -123.0})
    return path


def ledger_record(ledger, tid, status="ok", nll=None, runner_rec=None, config=None,
                  arm="A1", tag="", L=None):
    """A ledger record `trials/<id>.json` as cmd_evaluate writes it
    (npe_tune_joint.py:586-591; a failed runner: 592-597, no nll and no
    runner_record; ok: `nll` = the runner's L and `runner_record`,
    616-627; write_record: 357-369). status None leaves the field out
    (absent = ok, npe_tune_joint.py:325)."""
    rec = {"trial_id": tid, "tag": tag, "config": config if config is not None
           else {"lr": 1e-3, "b_sim": 256, "id": tid}, "campaign": "S-A1", "arm": arm,
           "seeds": [0], "split_hash": "h", "contract_digest": "c", "argv": ["python3", "x"],
           "error": ""}
    if status is not None:
        rec["status"] = status
    if nll is not None:
        rec["nll"] = nll
        rec["L"] = nll if L is None else L
    if runner_rec is not None:
        rec["runner_record"] = runner_rec
    path = os.path.join(ledger, tid + ".json")
    write_json(path, rec, indent=2)
    return path


def killed_record(ledger, tid, why="killed: 2 job(s) ended without a record"):
    """The pipeline's killed record (search.py _write_killed_record,
    608-614): no nll, no runner_record, recorded_by pipeline."""
    path = os.path.join(ledger, tid + ".json")
    write_json(path, {"trial_id": tid, "campaign": "S-A1", "config": {"id": tid},
                      "status": "killed", "error": why, "tag": "", "split_hash": "h",
                      "contract_digest": "c", "seeds": [0], "jobs": ["1.pbs", "2.pbs"],
                      "recorded_by": "pipeline"})
    return path


def rounds_file(search_dir, rounds, ended_by=None):
    """`pipeline_rounds.json` (search.py _rounds_file 292-294,
    _save_rounds_file 303-311; one entry per round as _start_round appends
    it, 456-459, trial ids sorted there by `sorted(...)` at 450)."""
    write_json(os.path.join(search_dir, "pipeline_rounds.json"), {
        "schema": "pipeline_rounds/1", "identity": {"split_hash": "h"}, "config_sha256": "s",
        "created_utc": "2026-11-20T08:00:00Z", "clock_start_utc": "2026-11-20T09:00:00Z",
        "gate": {"verdict": {"ok": True}},
        "rounds": [{"round": r, "trial_ids": list(ids), "proposed_utc": "2026-11-20T09:00:00Z",
                    "n_requested": len(ids), "orphan_pending_before": 0}
                   for r, ids in enumerate(rounds)],
        "ended_by": ended_by, "updated_utc": "2026-12-01T10:00:00Z"})


def search_complete(search_dir, finalist, nll, ended_by="rounds"):
    """`SEARCH_COMPLETE.json` (search.py _finish, 1024-1034)."""
    write_json(os.path.join(search_dir, "SEARCH_COMPLETE.json"), {
        "schema": "search_complete/1", "campaign": "S-A1", "ended_by": ended_by,
        "rounds_evaluated": 3, "gp_rounds_configured": 20,
        "n_trials": {"ok": 4, "failed": 1, "killed": 1, "running": 0, "waiting": 0},
        "elapsed_h": 10.0, "max_total_walltime_h": None,
        "clock_start_utc": "2026-11-20T09:00:00Z", "finished_utc": "2026-12-02T11:30:00Z",
        "finalists": os.path.join(search_dir, "finalists.json"),
        "finalist": {"trial_id": finalist, "nll": nll, "config": {"id": finalist}},
        "identity": {}, "gate": None,
        "rounds_file": os.path.join(search_dir, "pipeline_rounds.json"),
        "config_sha256": "s"})


def finalist_check(trace, by_rep):
    """The harvest's check, verbatim in logic (harvest.py:209-215)."""
    fin = (trace.get("finalist") or {}).get("trial_id")
    first = by_rep[0]["trial_id"] if by_rep else None
    return ("rank 1 by l_rep is the search's finalist %s" % fin if fin and first == fin else
            "MISMATCH: rank 1 by l_rep is %s, the search's finalist %s" % (first, fin))


def tree_state(root):
    """{relative path: (size, mtime_ns)} of every file and folder under root."""
    out = {}
    for d, dirs, files in os.walk(root):
        for n in dirs + files:
            p = os.path.join(d, n)
            st = os.lstat(p)
            out[os.path.relpath(p, root)] = (st.st_size, st.st_mtime_ns)
    return out


# The synthetic search of test_search_folder_end_to_end: 12-hex trial ids
# (npe_tune_ledger.trial_id, sha256 hexdigest[:12]), sorted within a round.
IDS = {"a": "0a0000000001", "b": "0b0000000002", "c": "0c0000000003", "d": "0d0000000004",
       "e": "1e0000000005", "f": "1f0000000006", "g": "2a0000000007", "h": "2b0000000008",
       "o": "9c0000000098", "p": "9d0000000099", "x": "9e0000000097"}
D_NLL = 1.9123456789012345        # a value whose repr needs 17 significant digits


def build_search(root):
    """A small search: round 0 = a b c d, round 1 = e f, round 2 = g h; the
    ledger, the runs, a set-aside record, two orphans, SEARCH_COMPLETE.json.
    Returns (search_dir, status_by_trial, wall_by_trial)."""
    sd = os.path.join(root, "tune", "A1", "S-A1")
    ledger, runs = os.path.join(sd, "trials"), os.path.join(sd, "runs")   # search.py 230-241
    i = IDS
    rounds_file(sd, [[i["a"], i["b"], i["c"], i["d"]], [i["e"], i["f"]], [i["g"], i["h"]]],
                ended_by="user_stop")
    # a: ok, the ledger names its runner record (runs/<id>/A1_seed0.json, out_dir
    # = runs/<id> at npe_tune_joint.py:571)
    ra = runner_record(os.path.join(runs, i["a"]), "A1", 0, 0, 2.0, [3.0, 2.5, 2.6])
    ledger_record(ledger, i["a"], "ok", 2.0, ra)
    # b: ok, no runner_record field (status absent = ok); the record is found by
    # the fallback glob, a probe file beside it is not a record; NaN epoch and a tie
    runner_record(os.path.join(runs, i["b"]), "A1", 0, 0, 1.8, [2.2, NAN, 2.1, 2.1])
    probe_record(os.path.join(runs, i["b"]), "A1", 0)
    ledger_record(ledger, i["b"], None, 1.8, None)
    # c: failed, no runner record, no nll (npe_tune_joint.py:592-597)
    ledger_record(ledger, i["c"], "failed", None, None)
    # d: ok, its runner_record does not exist and runs/<id> holds two records
    runner_record(os.path.join(runs, i["d"]), "A1", 0, 0, D_NLL, [2.0])
    runner_record(os.path.join(runs, i["d"]), "A1", 3, 0, D_NLL, [2.0])
    ledger_record(ledger, i["d"], "ok", D_NLL, os.path.join(runs, i["d"], "gone_seed0.json"))
    # e: no ledger record; the pipeline's state says cancelled (search.py 773)
    # f: ok, the finalist; an earlier record of it set aside as a node fault
    # (`<id>.json.nodefault1`, search.py 924 / common.set_aside 465-474)
    rf_ = runner_record(os.path.join(runs, i["f"]), "A1", 0, 0, 1.5, [1.6, 1.55])
    ledger_record(ledger, i["f"], "ok", 1.5, rf_, arm="A1")
    write_json(os.path.join(ledger, i["f"] + ".json.nodefault1"),
               {"trial_id": i["f"], "status": "failed", "error": "SIGBUS", "nll": 0.1})
    # g: the pipeline's killed record; h: no ledger record and not in the state
    killed_record(ledger, i["g"])
    # orphans: a tagged control and an untagged record no round lists; a set-aside
    # killed record of an id no round lists (search.py 585) is not a record at all
    ledger_record(ledger, i["o"], "ok", 0.5, None, tag="control")
    ledger_record(ledger, i["p"], "ok", 0.7, None)
    write_json(os.path.join(ledger, i["x"] + ".json.killed1"), {"trial_id": i["x"]})
    search_complete(sd, i["f"], 1.5, ended_by="user_stop")
    status = {i["a"]: "running", i["e"]: "cancelled", i["g"]: "killed"}
    walls = {i["a"]: {"wall_s": 7200.0, "n_jobs": 1, "hosts": ["n1"], "why": None},
             i["b"]: {"wall_s": 3600.0, "n_jobs": 2, "hosts": ["n1", "n2"], "why": None},
             i["c"]: {"wall_s": None, "n_jobs": 1, "hosts": [],
                      "why": "a finished job lacks walltime_s"}}
    return sd, status, walls


def lindup_trace(l_sel, l_rep, sizes, complete=None):
    """A hand-made trace in read_search's shape (sec. 4 H1)."""
    T = len(l_sel)
    rounds = []
    for r, s in enumerate(sizes):
        rounds.extend([r] * s)
    assert len(rounds) == T
    trials = [{"t": t + 1, "round": rounds[t], "trial_id": "%012x" % (t + 1), "status": "ok",
               "l_sel": l_sel[t], "l_rep": l_rep[t], "best_epoch": None, "epochs_run": None,
               "wall_s": None, "n_jobs": None, "record": None, "runner_record": None,
               "config": None, "why": None} for t in range(T)]
    return {"schema": "gc_trace/1", "name": "A1", "search_dir": None, "trials": trials,
            "round_sizes": list(sizes),
            "round_complete": list(complete) if complete is not None else [True] * len(sizes),
            "ends": H1.round_ends(sizes), "finalist": None, "ended_by": None, "orphans": [],
            "counts": {"ok": T}, "why": None}


# ---------------------------------------------------------------- checks ---

def test_known_answer():
    # (A) by hand, lag 2: scores [NaN, 4, 5, NaN, 2, 2, 1.5, 3]; every value is
    # exact in binary, so the comparisons below are exact.
    scores = [NAN, 4.0, 5.0, NAN, 2.0, 2.0, 1.5, 3.0]
    lstar = H1.best_so_far(scores)
    assert_array_equal(lstar, [NAN, 4.0, 4.0, 4.0, 2.0, 2.0, 1.5, 1.5])
    got = [H1.rule_holds(lstar, t, 0.75, lag=2) for t in range(1, 9)]
    assert got == [False, False, False, True, False, False, True, True], got
    assert H1.first_t(lstar, 0.75, None, lag=2) == 4
    assert H1.first_t(lstar, 0.75, [8, 5, 7, 6], lag=2) == 7
    assert H1.first_t(lstar, 0.75, [5, 6], lag=2) is None
    # the inequality is strict: a drop of exactly sigma is not converged
    assert H1.rule_holds(lstar, 7, 0.5, lag=2) is False
    assert H1.first_t(lstar, 0.5, [5, 6, 7, 8], lag=2) is None

    # (B) analytically, lag 20 on LindDUP's rounds 50 + 10 r (T = 110): with
    # l_sel(t) = 1/t, L*(t) = 1/t and the drop is 20 / (t (t - 20)); with
    # sigma = 0.004 it is < sigma iff t (t - 20) > 5000, i.e. t >= 82 (81: 4941).
    # With l_rep(t) = 2/t it is 40 / (t (t - 20)), < 0.004 iff t >= 111 > T.
    T = 110
    t = np.arange(1, T + 1, dtype=np.float64)
    tr = lindup_trace(list(1.0 / t), list(2.0 / t), [50] + [10] * 6)
    rep = H1.rule_report(tr, {"s": 0.004, "none": None})
    sel = rep["s"]["sel"]
    assert sel["candidates"] == [70, 80, 90, 100, 110], sel
    assert sel["first_t_any"] == 82, sel
    assert sel["first_t_round_end"] == 90, sel          # 80: 20/4800 = 0.00417 > 0.004
    assert sel["holds_at_100"] is True, sel              # 20/8000 = 0.0025
    assert sel["first_t_from_100"] == 100, sel
    # float64 roundoff of 1/50 - 1/70 against 20/3500: a few ulp of 0.02 over 0.0057
    check_close("known_answer.max_drop_sel", sel["max_drop_round_end"], 20.0 / 3500.0,
                rtol=1e-12)
    r = rep["s"]["rep"]
    assert r["first_t_any"] is None and r["first_t_round_end"] is None, r
    assert r["holds_at_100"] is False and r["first_t_from_100"] is None, r  # 40/8000 = 0.005
    check_close("known_answer.max_drop_rep", r["max_drop_round_end"], 40.0 / 3500.0, rtol=1e-12)
    assert rep["s"]["sigma"] == 0.004
    assert rep["none"]["sigma"] is None
    for split in ("sel", "rep"):
        assert rep["none"][split] == dict((f, None) for f in H1.RULE_FIELDS), rep["none"]


def test_reference():
    rng = make_rng()
    for trial in range(200):
        T = int(rng.integers(0, 60))
        s = rng.normal(size=T)
        mask = rng.random(T)
        s[mask < 0.25] = np.nan
        s[(mask >= 0.25) & (mask < 0.30)] = np.inf
        s[(mask >= 0.30) & (mask < 0.33)] = -np.inf
        lstar = H1.best_so_far(s)
        # exact: a running minimum involves no arithmetic
        assert_array_equal(lstar, brute_lstar(list(s)), err_msg="trial %d" % trial)
        if T == 0:
            continue
        lag = int(rng.integers(1, 25))
        sigma = float(rng.uniform(0.01, 2.0))
        for tt in range(1, T + 1):
            assert H1.rule_holds(lstar, tt, sigma, lag) == brute_rule(lstar, tt, sigma, lag)
        cands = sorted(set(int(c) for c in rng.integers(1, T + 1, size=5)))
        exp = next((c for c in cands if brute_rule(lstar, c, sigma, lag)), None)
        assert H1.first_t(lstar, sigma, cands, lag) == exp
        exp_any = next((c for c in range(lag + 1, T + 1) if brute_rule(lstar, c, sigma, lag)),
                       None)
        assert H1.first_t(lstar, sigma, None, lag) == exp_any

    # l_sel's best epoch against a replay of joint_train.train_joint's own choice
    # (joint_train.py:236, 368-371: best starts at +inf and is replaced when
    # val_npe < best - 1e-6). On histories whose distinct values are at least
    # 1e-3 apart the two definitions coincide (see test_edge_cases for the case
    # where they do not).
    for trial in range(200):
        n = int(rng.integers(1, 30))
        vals = list(np.round(rng.uniform(1.0, 2.0, size=n), 3))
        vals = [v if rng.random() > 0.15 else None for v in vals]
        hist = history(vals)
        best, best_epoch = math.inf, -1
        for h in hist:
            if "val_npe" in h and h["val_npe"] < best - 1e-6:
                best, best_epoch = h["val_npe"], h["epoch"]
        l_sel, be, er, _why = H1._l_sel({"history": hist})
        assert er == n
        if best_epoch < 0:
            assert l_sel is None and be is None
        else:
            assert be == best_epoch and l_sel == best, (vals, be, best_epoch)


def test_convergence():
    raise unittest.SkipTest("not a discretisation: no step size to refine")


def test_invariants():
    rng = make_rng(SEED + 1)
    for _ in range(100):
        T = int(rng.integers(1, 80))
        s = rng.normal(size=T)
        s[rng.random(T) < 0.3] = np.nan
        before = s.copy()
        lstar = H1.best_so_far(s)
        assert_array_equal(s, before)                    # the input is not modified
        fin = np.isfinite(lstar)
        if fin.any():
            first = int(np.argmax(fin))
            assert fin[first:].all()                     # finite from the first score on
            assert not fin[:first].any()
            assert np.all(np.diff(lstar[first:]) <= 0.0)   # non-increasing
        for t in range(T):
            seen = s[:t + 1][np.isfinite(s[:t + 1])]
            if seen.size:
                assert np.all(lstar[t] <= seen)          # <= every score seen
                assert lstar[t] in seen                  # and attained by one of them
            else:
                assert np.isnan(lstar[t])


def test_contract():
    out = H1.best_so_far([1.0, None, 0.5])
    assert isinstance(out, np.ndarray) and out.dtype == np.float64 and out.shape == (3,)
    src = np.array([3.0, 2.0])
    out = H1.best_so_far(src)
    out[0] = -1.0
    assert src[0] == 3.0                                  # a new array, not a view
    assert type(H1.rule_holds(np.array([1.0, 0.5]), 2, 1.0, lag=1)) is bool
    assert type(H1.first_t(np.array([1.0, 0.5]), 1.0, None, lag=1)) is int
    ends = H1.round_ends([50, 10, 10])
    assert ends == [50, 60, 70] and all(type(e) is int for e in ends)

    with tempfile.TemporaryDirectory() as tmp:
        sd, status, walls = build_search(tmp)
        tr = H1.read_search(sd, "A1", status, walls)
        assert set(tr) == {"schema", "name", "search_dir", "trials", "round_sizes",
                           "round_complete", "ends", "finalist", "ended_by", "orphans",
                           "counts", "why"}, sorted(tr)
        assert tr["schema"] == "gc_trace/1" and tr["name"] == "A1"
        for x in tr["trials"]:
            assert list(x) == ["t", "round", "trial_id", "status", "l_sel", "l_rep",
                               "best_epoch", "epochs_run", "wall_s", "n_jobs", "record",
                               "runner_record", "config", "why"], list(x)
        assert set(tr["finalist"]) == {"trial_id", "nll"}
        # NaN is None in the dicts (sec. 3, "NaN (None in JSON)"): the harvest's
        # json.dump must write null, never the non-standard NaN token
        json.dumps(tr, allow_nan=False)
        t5 = H1.top_k(tr, 5, "l_rep")
        assert all(list(e) == ["rank", "trial_id", "round", "l_rep", "l_sel", "config", "arm"]
                   for e in t5)
        json.dumps(t5, allow_nan=False)
        rr = H1.rule_report(tr, {"x": 0.1})
        assert set(rr["x"]) == {"sigma", "sel", "rep"}
        assert set(rr["x"]["sel"]) == set(H1.RULE_FIELDS)
    m = H1.members_sigma(None)
    assert set(m) == {"n", "seeds", "L", "sd", "mean", "min", "max", "split_seeds",
                      "epochs_run", "best_epoch", "n_train", "records", "why"}
    s = H1.sigma_trial([])
    assert set(s) == {"n", "seeds", "l_sel", "l_rep", "sd_sel", "sd_rep", "records", "why"}


def test_determinism():
    # no randomness in traces.py: identical input gives identical output
    s = make_rng().normal(size=50)
    s[::7] = np.nan
    assert_array_equal(H1.best_so_far(s), H1.best_so_far(s))
    with tempfile.TemporaryDirectory() as tmp:
        sd, status, walls = build_search(tmp)
        a = H1.read_search(sd, "A1", status, walls)
        b = H1.read_search(sd, "A1", status, walls)
        assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def test_edge_cases():
    # a NaN first score; all NaN; empty
    assert_array_equal(H1.best_so_far([NAN, 2.0, 1.0]), [NAN, 2.0, 1.0])
    allnan = H1.best_so_far([NAN] * 30)
    assert np.isnan(allnan).all() and allnan.shape == (30,)
    assert H1.first_t(allnan, 1.0, None) is None
    assert H1.rule_holds(allnan, 30, 1.0) is False
    assert H1.best_so_far([]).shape == (0,)
    assert H1.first_t(H1.best_so_far([]), 1.0, None) is None
    # T < lag + 1: no t can be read
    short = H1.best_so_far(np.linspace(2.0, 1.0, 20))
    assert H1.first_t(short, 10.0, None) is None
    assert H1.rule_holds(short, 20, 10.0) is False
    # the rule is defined for sigma > 0, t in 1..T
    for bad in (0.0, -1.0, NAN, None, True, "0.1"):
        try:
            H1.rule_holds(short, 5, bad)
        except ValueError:
            pass
        else:
            raise AssertionError("sigma %r accepted" % (bad,))
        try:
            H1.first_t(short, bad, [])
        except ValueError:
            pass
        else:
            raise AssertionError("first_t accepted sigma %r" % (bad,))
    for bad_t in (0, 21, -1):
        try:
            H1.rule_holds(short, bad_t, 1.0)
        except IndexError:
            pass
        else:
            raise AssertionError("t = %r accepted" % bad_t)
    try:
        H1.rule_holds(short, 5.0, 1.0)
    except TypeError:
        pass
    else:
        raise AssertionError("a float t accepted")
    for bad in (lambda: H1.round_ends([50, -1]), lambda: H1.rule_candidates([50], [True, False]),
                lambda: H1.best_so_far([[1.0, 2.0]]), lambda: H1.top_k({"trials": []}, 5, "nll")):
        try:
            bad()
        except ValueError:
            pass
        else:
            raise AssertionError("no ValueError")
    # a degenerate sigma in rule_report gives None fields instead of raising
    tr = lindup_trace([1.0] * 80, [1.0] * 80, [50, 10, 10, 10])
    rr = H1.rule_report(tr, {"zero": 0.0, "neg": -1.0, "ok": 0.1})
    assert rr["zero"]["sel"]["first_t_round_end"] is None and rr["neg"]["rep"]["candidates"] is None
    assert rr["ok"]["sel"]["first_t_round_end"] == 70      # a flat L*: drop 0 < 0.1
    # a candidate t <= lag has no L*(t - lag): skipped in the drop, never wrapped
    f = H1._rule_fields(H1.best_so_far([3.0] * 10 + [1.0] * 20), 0.5, [5, 30])
    assert f["max_drop_round_end"] == 2.0 and f["first_t_round_end"] is None, f
    # sd_ddof1: fewer than 2 finite values
    assert H1.sd_ddof1([]) is None and H1.sd_ddof1([1.0, NAN, None]) is None
    assert H1.sd_ddof1(None) is None
    # the spec's l_sel is the minimum over the epochs; joint_train keeps the first
    # epoch that improved the best by more than 1e-6 (joint_train.py:368). They
    # differ only when a later epoch improves by less than 1e-6 nats: then l_sel is
    # that later value (within 1e-6 of the kept state's) and best_epoch its epoch.
    l_sel, be, er, _w = H1._l_sel({"history": history([1.5, 1.0, 1.0 - 5e-7])})
    assert (l_sel, be, er) == (1.0 - 5e-7, 2, 3), (l_sel, be, er)
    # a history without any val_npe; no history
    assert H1._l_sel({"history": history([None, None])})[:3] == (None, None, 2)
    assert H1._l_sel({})[:3] == (None, None, None)
    # an absent search folder: no exception, trials [] and a why
    tr = H1.read_search("/nonexistent/gcredits/S-A1", "A1")
    assert tr["trials"] == [] and tr["why"] and "no rounds" in tr["why"], tr["why"]
    assert H1.read_search(None, "A1")["why"] == "no search folder given"


def test_round_ends_and_candidates():
    sizes = [50] + [10] * 20                        # LindDUP's design 50 + 10 r, T = 250
    ends = H1.round_ends(sizes)
    assert ends == list(range(50, 251, 10)), ends
    assert H1.rule_candidates(ends, [True] * 21) == list(range(70, 251, 10))
    # round 3 (ends at t = 80) incomplete: 80 is no candidate, nor is 100 (100 - 20 = 80)
    comp = [True] * 21
    comp[3] = False
    exp = [70, 90] + list(range(110, 251, 10))
    assert H1.rule_candidates(ends, comp) == exp, H1.rule_candidates(ends, comp)
    # round 0 incomplete: 70 goes (70 - 20 = 50)
    comp = [True] * 21
    comp[0] = False
    assert H1.rule_candidates(ends, comp) == list(range(80, 251, 10))
    # with 50 + 10 r no end below 70 has t - 20 at an end, so t_min binds only on
    # other designs: rounds of 10 from the start (ends 10, 20, ..., 100)
    ends10 = H1.round_ends([10] * 10)
    assert H1.rule_candidates(ends10, [True] * 10) == [70, 80, 90, 100]
    assert H1.rule_candidates(ends10, [True] * 10, t_min=30) == list(range(30, 101, 10))
    assert H1.rule_candidates(ends10, [True] * 10, lag=30, t_min=0) == list(range(40, 101, 10))
    # an empty round (sizes >= 0): its end repeats the previous one, listed once
    assert H1.round_ends([50, 10, 0, 10]) == [50, 60, 60, 70]
    assert H1.rule_candidates([50, 60, 60, 70], [True] * 4) == [70]
    # the same through read_search: a 50 + 10 r search whose round 3 has a cancelled trial
    with tempfile.TemporaryDirectory() as tmp:
        sd = os.path.join(tmp, "S-A1")
        ids = [["%02d%010d" % (r, j) for j in range(s)] for r, s in enumerate(sizes[:8])]
        rounds_file(sd, ids)
        status = {}
        for r, rid in enumerate(ids):
            for j, tid in enumerate(rid):
                if r == 3 and j == 4:
                    status[tid] = "cancelled"             # no ledger record (search.py 773)
                    continue
                ledger_record(os.path.join(sd, "trials"), tid, "ok", 1.0 + 0.001 * j, None)
        tr = H1.read_search(sd, "A1", status, {})
        assert tr["round_sizes"] == sizes[:8] and tr["ends"] == ends[:8]
        assert tr["round_complete"] == [True, True, True, False, True, True, True, True]
        assert H1.rule_candidates(tr["ends"], tr["round_complete"]) == [70, 90, 110, 120]
        rr = H1.rule_report(tr, {"s": 1.0})
        assert rr["s"]["rep"]["candidates"] == [70, 90, 110, 120]
        assert rr["s"]["rep"]["holds_at_100"] is None   # 100 is not a candidate


def test_search_folder_end_to_end():
    i = IDS
    with tempfile.TemporaryDirectory() as tmp:
        sd, status, walls = build_search(tmp)
        tr = H1.read_search(sd, "A1", status, walls)
        T = tr["trials"]
        assert [x["trial_id"] for x in T] == [i[k] for k in "abcdefgh"]
        assert [x["t"] for x in T] == list(range(1, 9))
        assert [x["round"] for x in T] == [0, 0, 0, 0, 1, 1, 2, 2]
        # the ledger decides (a's state "running" is not used); e from the state;
        # h has neither; b has no status field (= ok)
        assert [x["status"] for x in T] == ["ok", "ok", "failed", "ok", "cancelled", "ok",
                                            "killed", "no_record"], [x["status"] for x in T]
        assert tr["round_sizes"] == [4, 2, 2] and tr["ends"] == [4, 6, 8]
        assert tr["round_complete"] == [True, False, False]
        assert tr["counts"] == {"cancelled": 1, "failed": 1, "killed": 1, "no_record": 1,
                                "ok": 4}, tr["counts"]
        assert [x["l_rep"] for x in T] == [2.0, 1.8, None, D_NLL, None, 1.5, None, None]
        assert [x["l_sel"] for x in T] == [2.5, 2.1, None, None, None, 1.55, None, None]
        assert [x["best_epoch"] for x in T] == [1, 2, None, None, None, 1, None, None]
        assert [x["epochs_run"] for x in T] == [3, 4, None, None, None, 2, None, None]
        assert [x["wall_s"] for x in T] == [7200.0, 3600.0] + [None] * 6
        assert [x["n_jobs"] for x in T] == [1, 2, 1] + [None] * 5
        runs = os.path.join(sd, "runs")
        assert T[0]["runner_record"] == os.path.join(runs, i["a"], "A1_seed0.json")
        assert T[1]["runner_record"] == os.path.join(runs, i["b"], "A1_seed0.json")
        assert "found in" in T[1]["why"], T[1]["why"]               # by the fallback glob
        assert T[2]["runner_record"] is None and "no nll" in T[2]["why"]
        assert T[3]["runner_record"] is None and "does not exist" in T[3]["why"]
        assert "ambiguous" in T[3]["why"], T[3]["why"]              # two records in runs/d
        assert "status from the pipeline's state" in T[4]["why"]
        assert T[4]["record"] is None and T[4]["config"] is None
        assert T[7]["status"] == "no_record" and "no status in the pipeline's state" in T[7]["why"]
        assert T[0]["why"] is None, T[0]["why"]                     # nothing to say
        assert T[5]["record"] == os.path.join(sd, "trials", i["f"] + ".json")
        assert T[5]["config"] == {"lr": 1e-3, "b_sim": 256, "id": i["f"]}
        assert "wall time not recorded: a finished job lacks walltime_s" in T[2]["why"]
        assert "not in the pipeline's state" in T[3]["why"]          # no wall time for d
        # the set-aside record of f (nll 0.1) and x.json.killed1 are ignored; the
        # orphans are the records no round lists
        assert tr["orphans"] == [
            {"trial_id": i["o"], "record": os.path.join(sd, "trials", i["o"] + ".json"),
             "tag": "control", "status": "ok"},
            {"trial_id": i["p"], "record": os.path.join(sd, "trials", i["p"] + ".json"),
             "tag": "", "status": "ok"}], tr["orphans"]
        assert tr["finalist"] == {"trial_id": i["f"], "nll": 1.5}
        assert tr["ended_by"] == "user_stop"
        assert tr["search_dir"] == sd
        # without SEARCH_COMPLETE.json: no finalist, ended_by from the rounds file
        os.remove(os.path.join(sd, "SEARCH_COMPLETE.json"))
        tr2 = H1.read_search(sd, "A1", status, walls)
        assert tr2["finalist"] is None and tr2["ended_by"] == "user_stop"
        assert "no finalist" in tr2["why"] and "ended_by from" in tr2["why"], tr2["why"]


def test_finalist_check():
    i = IDS
    with tempfile.TemporaryDirectory() as tmp:
        sd, status, walls = build_search(tmp)
        tr = H1.read_search(sd, "A1", status, walls)
        by_rep = H1.top_k(tr, 5, "l_rep")
        # ok trials with a finite l_rep: f 1.5, b 1.8, d 1.912..., a 2.0 (the
        # orphans o 0.5 and p 0.7 are not in the trace)
        assert [e["trial_id"] for e in by_rep] == [i["f"], i["b"], i["d"], i["a"]], by_rep
        assert [e["rank"] for e in by_rep] == [1, 2, 3, 4]
        assert by_rep[0]["arm"] == "A1" and by_rep[0]["l_sel"] == 1.55
        assert by_rep[0]["config"] == {"lr": 1e-3, "b_sim": 256, "id": i["f"]}
        assert finalist_check(tr, by_rep) == "rank 1 by l_rep is the search's finalist %s" % i["f"]
        by_sel = H1.top_k(tr, 5, "l_sel")
        assert [e["trial_id"] for e in by_sel] == [i["f"], i["b"], i["a"]], by_sel
        # a SEARCH_COMPLETE.json naming another trial: the mismatch is reported
        search_complete(sd, i["b"], 1.8)
        tr = H1.read_search(sd, "A1", status, walls)
        msg = finalist_check(tr, H1.top_k(tr, 5, "l_rep"))
        assert msg.startswith("MISMATCH") and i["b"] in msg and i["f"] in msg, msg
        rows = H1.rows_g0_g1({"A1": tr}, {"by_rep": H1.top_k(tr, 5, "l_rep"),
                                          "by_sel": by_sel, "finalist": i["b"],
                                          "finalist_check": msg}, None, None, {}, {})
        fc = [r for r in rows if r["item"] == "G1" and "finalist" in r["quantity"]]
        assert len(fc) == 1 and fc[0]["value"] == msg, fc


def test_top_k_ties():
    tr = lindup_trace([1.0] * 8, [1.0] * 8, [8])
    ids = ["ff00000000aa", "0000000000bb", "aa00000000cc", "5500000000dd",
           "1100000000ee", "9900000000ff", "3300000000ab", "7700000000ac"]
    reps = [1.25, 1.25, 1.0, None, 1.25, 0.5, 1.0, 2.0]
    stats = ["ok", "ok", "ok", "ok", "ok", "failed", "ok", "ok"]
    sels = [2.0, 1.0, 1.0, 0.75, 1.0, 0.1, 1.5, None]
    for x, tid, rp, st, sl in zip(tr["trials"], ids, reps, stats, sels):
        x.update(trial_id=tid, l_rep=rp, status=st, l_sel=sl)
    got = H1.top_k(tr, 5, "l_rep")
    # 0.5 is failed (excluded); 1.0 tie -> id order; 1.25 tie -> id order; None excluded
    assert [e["trial_id"] for e in got] == ["3300000000ab", "aa00000000cc", "0000000000bb",
                                            "1100000000ee", "ff00000000aa"], got
    assert [e["l_rep"] for e in got] == [1.0, 1.0, 1.25, 1.25, 1.25]
    assert [e["rank"] for e in got] == [1, 2, 3, 4, 5]
    assert [e["trial_id"] for e in H1.top_k(tr, 3, "l_sel")] == [
        "5500000000dd", "0000000000bb", "1100000000ee"]
    assert len(H1.top_k(tr, 50, "l_rep")) == 6 and H1.top_k(tr, 0) == []
    assert all(e["arm"] is None for e in got)               # no ledger record to read


def test_members_sigma():
    with tempfile.TemporaryDirectory() as tmp:
        root = os.path.join(tmp, "runs", "linddup", "A1", "linddup_best")
        # member folders `member_seed<k>` (best_fit.py 112-113), the record
        # `*_seed<k>.json` (best_fit.py 115-120), split seed 1 for every member
        # (D-089): seed 1's stem is A1_seed1, the others' A1_split1_seed<k>
        recs = {}
        for k, L, v in ((1, 1.0, [2.0, 1.2, 1.3]), (2, 1.5, [2.0, 1.1]),
                        (3, 2.0, [NAN, 1.4, 1.0, 1.0])):
            recs[k] = runner_record(os.path.join(root, "member_seed%d" % k), "A1", k, 1, L, v,
                                    n_train=4000 + k)
        probe_record(os.path.join(root, "member_seed2"), "A1", 2)     # ignored
        os.makedirs(os.path.join(root, "member_seed4"))               # stopped: no record
        runner_record(os.path.join(root, "member_seed5"), "A1", 5, 1, NAN, [1.0])   # L NaN
        os.makedirs(os.path.join(root, "member_seedX"))               # not a member folder
        write_json(os.path.join(root, "member_seed9"), {"not": "a folder"})
        before = tree_state(tmp)
        m = H1.members_sigma(root)
        assert tree_state(tmp) == before
        assert m["seeds"] == [1, 2, 3, 4, 5], m["seeds"]
        assert m["L"] == [1.0, 1.5, 2.0, None, None], m["L"]
        assert m["n"] == 3
        # known answer: L = 1, 1.5, 2: mean 1.5, SD (ddof 1) sqrt(0.5 / 2) = 0.5,
        # exact in binary; and the stdlib's statistics.stdev as a reference
        assert m["sd"] == 0.5 and m["mean"] == 1.5 and m["min"] == 1.0 and m["max"] == 2.0, m
        check_close("members.sd_vs_stdev", m["sd"], statistics.stdev([1.0, 1.5, 2.0]),
                    rtol=1e-15)      # two float64 computations of the same SD
        assert m["split_seeds"] == [1, 1, 1, None, 1]
        assert m["epochs_run"] == [3, 2, 4, None, 1]
        assert m["best_epoch"] == [1, 1, 2, None, 0]
        assert m["n_train"] == [4001, 4002, 4003, None, 1000]
        assert m["records"][:3] == [recs[1], recs[2], recs[3]]
        assert os.path.basename(recs[1]) == "A1_seed1.json"
        assert os.path.basename(recs[2]) == "A1_split1_seed2.json"
        assert "member seed 4" in m["why"] and "member seed 5" in m["why"], m["why"]
        # fewer than two finite L: no sd
        m1 = H1.members_sigma(os.path.join(root, "nope"))
        assert m1["sd"] is None and m1["n"] == 0 and "absent" in m1["why"]
        # one member with a finite L: no SD (n >= 2 else None)
        shutil.rmtree(os.path.join(root, "member_seed2"))
        shutil.rmtree(os.path.join(root, "member_seed3"))
        m2 = H1.members_sigma(root)
        assert m2["n"] == 1 and m2["sd"] is None and m2["mean"] == 1.0, m2
        assert "at least 2 members" in m2["why"]


def test_sigma_trial():
    with tempfile.TemporaryDirectory() as tmp:
        runs = os.path.join(tmp, "gcredits", "runs")
        # K's runs sigma_seed<k>: seed k, split seed 0 (the search's), the record
        # A1_split0_seed<k>.json in the run folder (stem_name, run_joint_arms.py
        # 881-882). l_sel = min of the finite val_npe: 1.0, 1.25, 1.5, 1.75, 2.0
        hists = {1: [1.2, 1.0, 1.1], 2: [NAN, 1.25], 3: [1.5], 4: [2.0, 1.75, 1.75],
                 5: [3.0, 2.0]}
        Ls = {1: 2.0, 2: 2.0, 3: 2.5, 4: 3.0, 5: 3.0}
        dirs = []
        for k in range(1, 6):
            d = os.path.join(runs, "sigma_seed%d" % k)
            runner_record(d, "A1", k, 0, Ls[k], hists[k])
            write_json(os.path.join(d, "run.json"), {"schema": "gc_run/1", "seed": k})
            dirs.append(d)
        probe_record(dirs[0], "A1", 1)                              # ignored
        empty = os.path.join(runs, "sigma_seed6")                   # not run yet
        os.makedirs(empty)
        two = os.path.join(runs, "sigma_seed7")                     # two records: ambiguous
        runner_record(two, "A1", 7, 0, 9.0, [9.0])
        runner_record(two, "B2", 7, 0, 9.0, [9.0])
        before = tree_state(tmp)
        s = H1.sigma_trial(dirs + [empty, two, os.path.join(runs, "absent")])
        assert tree_state(tmp) == before
        assert s["n"] == 5 and s["seeds"] == [1, 2, 3, 4, 5], s
        assert s["l_sel"] == [1.0, 1.25, 1.5, 1.75, 2.0], s["l_sel"]
        assert s["l_rep"] == [2.0, 2.0, 2.5, 3.0, 3.0], s["l_rep"]
        # known answers: SD (ddof 1) of 1, 1.25, ..., 2 = sqrt(0.625 / 4); of
        # 2, 2, 2.5, 3, 3 = sqrt(1 / 4) = 0.5; float64 roundoff only
        check_close("sigma_trial.sd_sel", s["sd_sel"], math.sqrt(0.625 / 4.0), rtol=1e-14)
        check_close("sigma_trial.sd_sel_stdev", s["sd_sel"], statistics.stdev(s["l_sel"]),
                    rtol=1e-14)
        check_close("sigma_trial.sd_rep", s["sd_rep"], 0.5, rtol=1e-14)
        assert s["records"][0] == os.path.join(dirs[0], "A1_split0_seed1.json")
        assert "sigma_seed6 skipped" in s["why"] and "ambiguous" in s["why"], s["why"]
        assert "absent skipped" in s["why"], s["why"]
        one = H1.sigma_trial(dirs[:1])
        assert one["n"] == 1 and one["sd_sel"] is None and one["sd_rep"] is None


def test_rule_report_fields():
    # a trace with an incomplete round: L* flat from t = 60 on, so every candidate
    # holds for any sigma > 0; candidates skip 80 (incomplete) and 100
    sizes = [50] + [10] * 7                       # T = 120
    t = np.arange(1, 121, dtype=np.float64)
    l = np.where(t <= 60, 100.0 / t, 100.0 / 60.0)
    comp = [True] * 8
    comp[3] = False
    tr = lindup_trace(list(l), [None] * 120, sizes, comp)
    rr = H1.rule_report(tr, {"s": 1e-9})
    sel, rep = rr["s"]["sel"], rr["s"]["rep"]
    assert sel["candidates"] == [70, 90, 110, 120], sel
    # at 70: L*(50) - L*(70) = 2 - 5/3 = 1/3 > 1e-9; at 90: L*(70) = L*(90) -> holds
    assert sel["first_t_round_end"] == 90 and sel["holds_at_100"] is None
    assert sel["first_t_from_100"] == 110 and sel["first_t_any"] == 80   # L*(60) = L*(80)
    check_close("rule.max_drop", sel["max_drop_round_end"], 2.0 - 100.0 / 60.0, rtol=1e-12)
    # no finite l_rep at all: computed, nothing holds, no finite drop
    assert rep["first_t_round_end"] is None and rep["first_t_any"] is None
    assert rep["max_drop_round_end"] is None and rep["holds_at_100"] is None
    assert rep["candidates"] == [70, 90, 110, 120]


def test_write_trace_csv():
    with tempfile.TemporaryDirectory() as tmp:
        sd, status, walls = build_search(tmp)
        tr = H1.read_search(sd, "A1", status, walls)
        out = os.path.join(tmp, "harvest", "traces_A1.csv")
        os.makedirs(os.path.dirname(out))
        before = tree_state(tmp)
        H1.write_trace_csv(tr, out)
        after = tree_state(tmp)
        new = set(after) - set(before)
        assert new == {os.path.relpath(out, tmp)}, new           # only the given path
        with open(out, "rb") as fh:
            raw = fh.read()
        assert b"\r" not in raw and max(raw) < 128               # LF only, ASCII
        with open(out, newline="") as fh:
            rows = list(csv.reader(fh))
        assert tuple(rows[0]) == H1.TRACE_COLUMNS == (
            "t", "round", "trial_id", "status", "l_sel", "l_rep", "Lstar_sel", "Lstar_rep",
            "best_epoch", "epochs_run", "wall_h", "n_jobs")
        body = [dict(zip(rows[0], r)) for r in rows[1:]]
        assert len(body) == 8
        assert [r["Lstar_sel"] for r in body] == ["2.5", "2.1", "2.1", "2.1", "2.1", "1.55",
                                                  "1.55", "1.55"]
        assert [r["Lstar_rep"] for r in body] == ["2.0", "1.8", "1.8", "1.8", "1.8", "1.5",
                                                  "1.5", "1.5"]
        assert [r["l_sel"] for r in body] == ["2.5", "2.1", "", "", "", "1.55", "", ""]
        assert [r["wall_h"] for r in body] == ["2.0", "1.0", "", "", "", "", "", ""]
        assert [r["n_jobs"] for r in body] == ["1", "2", "1", "", "", "", "", ""]
        assert [r["best_epoch"] for r in body] == ["1", "2", "", "", "", "1", "", ""]
        assert body[0]["t"] == "1" and body[7]["round"] == "2" and body[4]["status"] == "cancelled"
        # repr precision: the value read back is the value written, bit for bit
        assert float(body[3]["l_rep"]) == D_NLL and body[3]["l_rep"] == repr(D_NLL)
        # an empty trace: the header alone
        H1.write_trace_csv({"trials": []}, out)
        with open(out) as fh:
            assert fh.read() == ",".join(H1.TRACE_COLUMNS) + "\n"


def test_rows_g0_g1():
    with tempfile.TemporaryDirectory() as tmp:
        sd, status, walls = build_search(tmp)
        tr = H1.read_search(sd, "A1", status, walls)
        sizes = [50] + [10] * 6
        t = np.arange(1, 111, dtype=np.float64)
        tr5 = lindup_trace(list(1.0 / t), list(2.0 / t), sizes)
        traces = {"A5": tr5, "A1": tr}
        sigmas = {"sigma_trial_sel": 0.004, "sigma_seed": None}
        rules = dict((n, H1.rule_report(x, sigmas)) for n, x in traces.items())
        by_rep, by_sel = H1.top_k(tr, 5, "l_rep"), H1.top_k(tr, 5, "l_sel")
        top5 = {"by_rep": by_rep, "by_sel": by_sel, "finalist": IDS["f"],
                "finalist_check": finalist_check(tr, by_rep)}
        members = {"n": 3, "seeds": [1, 2, 3], "L": [1.0, 1.5, 2.0], "sd": 0.5, "mean": 1.5,
                   "min": 1.0, "max": 2.0, "split_seeds": [1, 1, 1], "epochs_run": [3, 2, 4],
                   "best_epoch": [1, 1, 2], "n_train": [1, 1, 1], "records": [], "why": None}
        repeats = {"n": 2, "seeds": [1, 2], "l_sel": [1.0, 1.5], "l_rep": [2.0, 2.5],
                   "sd_sel": 0.35, "sd_rep": 0.35, "records": [], "why": None}
        files = {"A1": os.path.join(tmp, "traces_A1.csv"), "top5": os.path.join(tmp, "t5.json")}
        before = tree_state(tmp)
        rows = H1.rows_g0_g1(traces, top5, members, repeats, rules, files)
        assert tree_state(tmp) == before
        keys = ["item", "quantity", "value", "unit", "source", "commit", "date", "note"]
        assert all(list(r) == keys for r in rows)
        items = [r["item"] for r in rows]
        n_g0 = items.count("G0")
        assert set(items) == {"G0", "G1"} and items == ["G0"] * n_g0 + ["G1"] * (len(rows) - n_g0)
        q = [r["quantity"] for r in rows]
        # order: per search (A1, A5) 6 rows each; sigma_seed; sigma_trial x 2; the rule
        assert q[0].startswith("A1: trials") and q[6].startswith("A5: trials"), q[:7]
        assert rows[0]["value"] == 8 and rows[0]["unit"] == "trials"
        assert "by status: cancelled 1, failed 1, killed 1, no_record 1, ok 4" in rows[0]["note"]
        assert rows[0]["date"] == "2026-12-02"                     # finished_utc
        assert rows[0]["source"] == files["A1"]
        assert rows[1]["value"] == 1.55 and rows[2]["value"] == 1.5      # best l_sel, l_rep
        assert rows[3]["value"] == 1.5 and rows[4]["value"] == 1.0 and rows[5]["value"] == 2.0
        assert rows[3]["unit"] == "h" and "2 of 8 trials" in rows[3]["note"]
        assert rows[9]["value"] is None                            # A5: no wall time
        assert q[12].startswith("sigma_seed") and rows[12]["value"] == 0.5
        assert q[13].startswith("sigma_trial (selection") and rows[13]["value"] == 0.35
        assert q[14].startswith("sigma_trial (report") and rows[14]["value"] == 0.35
        rule = rows[15:]
        rule = [r for r in rule if r["item"] == "G0"]
        # per search 2 splits x (5 rows for the valid sigma + 1 for the None one)
        assert len(rule) == 2 * 2 * 6, len(rule)
        a5 = [r for r in rule if r["quantity"].startswith("A5 rule, sel split, sigma_trial_sel")]
        assert [r["value"] for r in a5[:4]] == [90, True, 100, 82], [r["value"] for r in a5]
        a5r = [r for r in rule if r["quantity"].startswith("A5 rule, rep split, sigma_trial_sel")]
        assert [r["value"] for r in a5r[:4]] == ["not reached", False, "not reached",
                                                 "not reached"]
        none_rows = [r for r in rule if "sigma_seed" in r["quantity"]]
        assert len(none_rows) == 4 and all(r["value"] is None for r in none_rows)
        # A1 here has T = 8: no candidate at all, which is not "not recorded"
        a1 = [r for r in rule if r["quantity"].startswith("A1 rule, sel split, sigma_trial_sel")]
        assert [r["value"] for r in a1] == ["no candidate", "not a candidate", "no candidate",
                                            "not reached", "no candidate"], [r["value"] for r in a1]
        g1 = [r for r in rows if r["item"] == "G1"]
        assert len(g1) == len(by_rep) + 1 + len(by_sel)
        assert g1[0]["value"] == 1.5 and IDS["f"] in g1[0]["quantity"]
        assert g1[0]["source"] == files["top5"] and g1[0]["unit"] == "nats per window"
        assert "finalist" in g1[len(by_rep)]["quantity"]
        assert g1[len(by_rep)]["value"].startswith("rank 1 by l_rep is the search's finalist")
        # everything absent: still rows, no exception
        rows0 = H1.rows_g0_g1({"A1": tr}, {}, None, None, {"A1": None}, {})
        assert [r["value"] for r in rows0 if r["quantity"].startswith("sigma")] == [None] * 3
        assert any(r["item"] == "G1" and r["value"] is None for r in rows0)
        json.dumps(rows, allow_nan=False)


def test_keep_root_fallback():
    # gc_common.resolve: a path under `home` that does not exist is read from
    # the same relative path under keep_root (sec. 2, "Path fallback")
    with tempfile.TemporaryDirectory() as tmp:
        home, keep = os.path.join(tmp, "home"), os.path.join(tmp, "home", "gcredits", "keep")
        sd_keep, status, walls = build_search(os.path.join(keep, "x"))
        rel = os.path.relpath(sd_keep, keep)
        sd_home = os.path.join(home, rel)                 # absent: the line was deleted
        # the ledger names its runner records by their davinci paths under home
        for name in os.listdir(os.path.join(sd_keep, "trials")):
            p = os.path.join(sd_keep, "trials", name)
            if not name.endswith(".json"):
                continue
            with open(p) as fh:
                rec = json.load(fh)
            if rec.get("runner_record"):
                rec["runner_record"] = rec["runner_record"].replace(keep, home)
                write_json(p, rec, indent=2)
        cfg = {"home": home, "keep_root": keep}
        tr = H1.read_search(sd_home, "A1", status, walls, cfg)
        assert tr["search_dir"] == sd_keep and "keep_root fallback" in tr["why"], tr["why"]
        T = tr["trials"]
        assert [x["l_sel"] for x in T] == [2.5, 2.1, None, None, None, 1.55, None, None]
        assert T[0]["runner_record"].startswith(keep)
        # a's record is the ledger's named path, resolved -- not the fallback glob,
        # which would find the same file and say so in the why
        assert T[0]["why"] is None, T[0]["why"]
        without = H1.read_search(sd_home, "A1", status, walls)        # no cfg: absent
        assert without["trials"] == []


def test_read_only():
    # nothing is written outside the path a function is given: the whole temp
    # tree and the working directory are unchanged by every reader
    cwd_before = sorted(os.listdir(os.getcwd()))
    with tempfile.TemporaryDirectory() as tmp:
        sd, status, walls = build_search(tmp)
        before = tree_state(tmp)
        tr = H1.read_search(sd, "A1", status, walls)
        H1.top_k(tr, 5, "l_rep")
        H1.rule_report(tr, {"s": 0.1})
        H1.members_sigma(os.path.join(tmp, "absent"))
        H1.sigma_trial([sd])
        H1.rows_g0_g1({"A1": tr}, {}, None, None, {}, {})
        assert tree_state(tmp) == before
    assert sorted(os.listdir(os.getcwd())) == cwd_before


# ---------------------------------------------------------------- runner ---

def _environment():
    parts = [f"python {platform.python_version()}"]
    for package in REPORT_PACKAGES:
        try:
            parts.append(f"{package} {importlib.metadata.version(package)}")
        except importlib.metadata.PackageNotFoundError:
            parts.append(f"{package} (not installed)")
    parts.append(platform.platform())
    parts.append(f"seed {SEED}")
    return " | ".join(parts)


def main():
    checks = [(name, obj) for name, obj in globals().items()
              if name.startswith("test_") and callable(obj)]
    print(f"== {Path(__file__).name}")
    print(_environment())

    results = []
    for name, func in checks:
        start = time.perf_counter()
        try:
            func()
            status, detail = "PASS", ""
        except unittest.SkipTest as exc:
            status, detail = "SKIP", str(exc)
        except NotImplementedError as exc:
            status, detail = "TODO", str(exc)
        except AssertionError as exc:
            status, detail = "FAIL", str(exc) or traceback.format_exc()
        except Exception:  # unexpected errors are reported, never hidden
            status, detail = "ERROR", traceback.format_exc()
        results.append((name, status, time.perf_counter() - start, detail))

    width = max([len(name) for name, _, _, _ in results] + [4])
    for name, status, seconds, detail in results:
        lines = detail.strip().splitlines()
        headline = lines[0] if lines else ""
        print(f"{status:<5}  {name:<{width}}  {seconds:8.3f}s  {headline}".rstrip())

    for name, status, _seconds, detail in results:
        if status in ("FAIL", "ERROR"):
            print(f"\n---- {status}: {name}\n{detail.strip()}")

    counts = {s: sum(1 for r in results if r[1] == s)
              for s in ("PASS", "FAIL", "ERROR", "TODO", "SKIP")}
    print("\n-- " + ", ".join(f"{n} {s.lower()}" for s, n in counts.items()))
    for path in _SAVED_ARTIFACTS:
        print(f"-- arrays from a failed comparison: {path}")
    failed = counts["FAIL"] + counts["ERROR"] + counts["TODO"]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
