"""Smoke test for look_hier -- Block L5 in specs/LINDDUP_FIRST_LOOK.md sec. 7
(D-266): the nodes' parameter sets of the hierarchy window -> region -> well
-> group, from block L4's terms and block L1's windows.

Inputs are built by this file from the contract alone, in temporary folders:
synthetic L1 shards per block L1's table, synthetic terms files per block
L4's table (look_hier_terms is not imported; no torch), a synthetic
evaluation sample with the gate's rows (gate_role, z_idx, z) and windows
whose embeddings are chosen so that the flag pattern is known (a window
equal to the null row of lowest T_null has p = 1; a window at 50 in every
coordinate has p = 1 / (1 + N_null) < alpha), the LindDUP evaluation config
for the gate's factors and alpha, and the ANN campaign fixture of
test_smoke_look_vectors (imported from it). 3 levels region / well / group,
2 groups of 2 wells of 2 regions of 2 windows, K_h 2, p 14 as L2's fixture.

Checks (the entry's oracles HH1-HH10)
    test_contract        HH1  the three CSVs' columns and rows, the json keys,
                              the pass line, exit 0
    test_known_answer    HH2  terms built so that one candidate maximises each
                              node's sum; u_n is that candidate at every level
    test_additivity      HH3  (H5): J of a well = sum of J of its regions at
                              every candidate; group = sum of its wells
    test_reference       HH4  an independent loop rewrite of (H1)-(H4), (H6),
                              (H7) agrees with the CSV at every node
    test_flags           HH5  flagged windows: excluded / kept; a node whose
                              windows are all flagged has no set, no replay row
    test_well_vs_L2      HH6  (H8): K_h = K, no flag: each well's u_n is the
                              candidate look_vectors.select_J picks
    test_nonfinite       HH7  non-finite J left out of (H3); a node with none
                              finite has no set; the count in the json
    test_vectors         HH8  (H9): v_<axis> and the 37-D columns are L2's
                              functions applied to u_<axis>
    test_determinism     HH9  two runs identical; the terms files read in
                              another order give the same files
    test_refusals        HH10 a missing terms file, a terms file of another
                              K_h, no hier block, an unreadable eval_sim_npz

Run
    python3 hpc/pipeline/tests/test_smoke_look_hier.py
        Prints the environment and a PASS / FAIL / ERROR / TODO / SKIP table,
        then the full message of every failure. Exit code 1 if any check
        failed, errored or is still TODO.
    python3 -m pytest hpc/pipeline/tests/test_smoke_look_hier.py -q
        The same checks through pytest.

Debug
    A failed check_close() saves both arrays to
        hpc/pipeline/tests/artifacts/<check name>.npz

Keep this file pure ASCII so it survives transfer to the cluster.
"""
from __future__ import annotations

import atexit
import csv
import importlib.metadata
import json
import math
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import traceback
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal  # noqa: F401

_HERE = os.path.dirname(os.path.abspath(__file__))
LOOK_DIR = os.path.abspath(os.path.join(_HERE, "..", "projects", "linddup", "first_look"))
for _p in (LOOK_DIR, _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import look_common as LC  # noqa: E402
import look_vectors as LV  # noqa: E402
import look_hier as LH  # noqa: E402
import test_smoke_look_vectors as TV  # noqa: E402  (the ANN campaign fixture)

LC.eval_imports()
import ev_gate  # noqa: E402

SCRIPT = os.path.join(LOOK_DIR, "look_hier.py")
REAL_EVAL = os.path.abspath(os.path.join(_HERE, "..", "projects", "linddup",
                                         "linddup_rec_eval.json"))
SEED = 2266
REPORT_PACKAGES = ("numpy", "pandas")
ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"
_SAVED_ARTIFACTS = []

AXES, BOUNDS, P = TV.AXES, TV.BOUNDS, TV.P
M, N_POST, K_L1, K_H, D_Z, N_SHARDS = 2, 10, 3, 2, 4, 2
CONTROL = 0
FACTORS = [0.25, 0.5, 1, 2, 4]          # linddup_rec_eval.json's gate
ALPHA = 0.05
# rep_group -> (cls, wells); each well 2 regions (subregion 0, 1) of 2 windows
GROUPS = {0: (0, (3, 8)), 1: (1, (5, 12))}
LEVELS = [{"name": "region", "by": ["well", "subregion"]}, {"name": "well", "by": ["well"]},
          {"name": "group", "by": ["rep_group"]}]
DEFAULT_CONTAM = ((12, 1, 0),)          # (well, subregion, window_idx)
DEFAULT_FLAG = ((3, 0, 1),)
MED_INDEX = int(math.ceil(0.5 * N_POST)) - 1     # inverted_cdf: the ceil(q n)-th order statistic

_TMP = []


def _tmpdir():
    d = tempfile.mkdtemp(prefix="smoke_look_hier_")
    _TMP.append(d)
    return d


@atexit.register
def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)


def _write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(obj, fh, indent=1)


# ------------------------------------------------------------ the gate's sets

_SIM = {}


def sim_sets():
    """A synthetic evaluation sample (gate_role, z_idx, z (M, n_z, D_Z)) and
    the embedding of a window that is not flagged (the null row of lowest
    T_null: p = 1) and of one that is (50 everywhere: p = 1 / (1 + N_null))."""
    if "v" in _SIM:
        return _SIM["v"]
    rng = np.random.default_rng(7)
    n_sim = 500
    role = np.zeros(n_sim, dtype=np.int8)
    role[:80] = ev_gate.ROLE_REF
    role[80:200] = ev_gate.ROLE_RANK
    role[200:340] = ev_gate.ROLE_NULL
    role[340:380] = ev_gate.ROLE_CHECK
    z_idx = np.sort(rng.choice(n_sim, size=450, replace=False)).astype(np.int64)
    z = rng.normal(size=(M, z_idx.size, D_Z)).astype(np.float32)
    rz = role[z_idx]
    zn = z[:, rz == ev_gate.ROLE_NULL]
    out = ev_gate.gate(z[:, rz == ev_gate.ROLE_REF], z[:, rz == ev_gate.ROLE_RANK], zn, zn,
                       FACTORS)
    ok = zn[:, int(np.argmin(out["T_null"]))].copy()             # (M, D_Z)
    bad = np.full((M, D_Z), 50.0, dtype=np.float32)
    _SIM["v"] = (role, z_idx, z, ok, bad)
    return _SIM["v"]


def direct_gate(z_test):
    role, z_idx, z, _ok, _bad = sim_sets()
    rz = role[z_idx]
    return ev_gate.gate(z[:, rz == ev_gate.ROLE_REF], z[:, rz == ev_gate.ROLE_RANK],
                        z[:, rz == ev_gate.ROLE_NULL], z_test, FACTORS)


# ------------------------------------------------------------ the world

def _bank(rng, contam):
    entries = []
    for rg, (cls, wells) in sorted(GROUPS.items()):
        for w in wells:
            for s in (0, 1):
                for k in (0, 1):
                    entries.append((w, cls, rg, s, k))
    order = rng.permutation(len(entries))
    e = [entries[i] for i in order]
    n = len(e)
    b = {"rows": np.arange(n, dtype=np.int64),
         "well": np.array([x[0] for x in e], dtype=np.int64),
         "cls": np.array([x[1] for x in e], dtype=np.int64),
         "rep_group": np.array([x[2] for x in e], dtype=np.int64),
         "subregion": np.array([x[3] for x in e], dtype=np.int64),
         "window_idx": np.array([x[4] for x in e], dtype=np.int64)}
    b["batch"] = np.ones(n, dtype=np.int64)
    b["donor"] = b["well"] * 10
    b["contaminated"] = np.array([(x[0], x[3], x[4]) in contam for x in e], dtype=bool)
    b["draws"] = rng.uniform(0.02, 0.98, (n, N_POST, P)).astype(np.float32)
    b["logq_draws"] = rng.normal(-5.0, 2.0, (n, N_POST)).astype(np.float32)
    return b, n


def _ranked(lq, k):
    """L1's order: descending, ties by the lower draw index, non-finite last."""
    key = np.where(np.isfinite(lq), lq, -np.inf)
    return np.argsort(-key, kind="stable")[:k]


def _terms_of_group(b, g, k_h, rng):
    a = np.flatnonzero((b["rep_group"] == g) & ~b["contaminated"])
    cw, cd, cr = [], [], []
    for i in range(a.size):
        for r, d in enumerate(_ranked(b["logq_draws"][a[i]], k_h)):
            cw.append(i)
            cd.append(int(d))
            cr.append(r)
    t = {"rows": b["rows"][a].astype(np.int64)}
    for key in ("cls", "donor", "well", "batch", "subregion", "window_idx", "rep_group"):
        t[key] = b[key][a].astype(np.int64)
    t["cand_win"] = np.array(cw, dtype=np.int64)
    t["cand_draw"] = np.array(cd, dtype=np.int64)
    t["cand_rank"] = np.array(cr, dtype=np.int64)
    t["cand_u"] = b["draws"][a[t["cand_win"]], t["cand_draw"]] if cw else np.zeros((0, P),
                                                                                  np.float32)
    t["terms"] = rng.normal(-20.0, 5.0, (len(cw), a.size)).astype(np.float32)
    return t


def _shard(b, rows, k, zwin, terms, rng):
    z = dict((key, b[key][rows]) for key in ("well", "cls", "batch", "subregion", "window_idx",
                                             "donor", "rep_group", "contaminated", "draws",
                                             "logq_draws"))
    z["rows"] = b["rows"][rows]
    n = rows.size
    z["draw_member"] = np.repeat(np.arange(M), N_POST // M).astype(np.int64)
    z["z"] = zwin[:, rows].astype(np.float32)
    cw, cwin, cdraw, crank, cnwin, joint = [], [], [], [], [], []
    for w in sorted(set(z["well"].tolist())):
        clean = [i for i in range(n) if z["well"][i] == w and not z["contaminated"][i]]
        for i in clean:
            for r, d in enumerate(_ranked(z["logq_draws"][i], K_L1)):
                cw.append(w)
                cwin.append(i)
                cdraw.append(int(d))
                crank.append(r)
                cnwin.append(len(clean))
                joint.append(_l1_joint(b, terms, int(z["rows"][i]), int(d),
                                       [int(z["rows"][c]) for c in clean], rng))
    z["cand_well"] = np.array(cw, dtype=np.int64)
    z["cand_win"] = np.array(cwin, dtype=np.int64)
    z["cand_draw"] = np.array(cdraw, dtype=np.int64)
    z["cand_rank"] = np.array(crank, dtype=np.int64)
    z["cand_nwin"] = np.array(cnwin, dtype=np.int64)
    z["cand_u"] = z["draws"][z["cand_win"], z["cand_draw"]]
    z["cand_joint"] = np.array(joint, dtype=np.float64)
    n_ref = 3 if k == 0 else 0
    z["sim_rows"] = np.arange(n_ref, dtype=np.int64)
    z["sim_donor"] = np.arange(n_ref, dtype=np.int64)
    z["sim_u"] = rng.uniform(0.0, 1.0, (n_ref, P))
    z["z_sim"] = rng.normal(size=(M, n_ref, D_Z)).astype(np.float32)
    return z


def _l1_joint(b, terms, row, draw, clean_rows, rng):
    """L1's cand_joint: with K_h = K, J_w of (E2) from the same terms (sum over
    the well's clean windows in bank order, float64); otherwise random."""
    if K_L1 != K_H:
        return float(rng.normal(-50.0, 10.0))
    g = int(b["rep_group"][row])
    t = terms[g]
    rows = t["rows"].tolist()
    c = int(np.flatnonzero((t["rows"][t["cand_win"]] == row) & (t["cand_draw"] == draw))[0])
    s = 0.0
    for r in sorted(clean_rows):
        s += float(t["terms"][c, rows.index(r)])
    return s


def build_world(root=None, mutate=None):
    """A look config with a hier block, L1's shards, L4's terms, the gate's
    sample, an evaluation config and the ANN campaign under root.
    mutate: contam, flag (tuples of (well, subregion, window_idx)), exclude,
    k_h_terms {g: K_h}, terms_hook(g, t, b), no_hier, bad_sim, k_l1."""
    global K_L1
    mutate = mutate or {}
    root = root or _tmpdir()
    k_l1_saved = K_L1
    K_L1 = mutate.get("k_l1", 3)
    try:
        return _build(root, mutate)
    finally:
        K_L1 = k_l1_saved


def _build(root, mutate):
    rng = np.random.default_rng(SEED)
    camp = os.path.join(root, "campaign")
    rng_ann = np.random.default_rng(SEED + 1)
    for s in range(2):
        sdir = os.path.join(camp, "sweep_%04d" % s)
        _write_json(os.path.join(sdir, "manifest.json"), TV._manifest())
        for t in range(2):
            conn = float(rng_ann.uniform(*TV.CONN_BOX))
            for it in range(3):
                _write_json(os.path.join(sdir, "topo_%05d" % t, "iter_%05d.json" % it),
                            TV._iter_file(rng_ann, t, it, conn))
    role, z_idx, zsim, ok, bad = sim_sets()
    sim_path = os.path.join(root, "sim.npz")
    if mutate.get("bad_sim"):
        with open(sim_path, "wb") as fh:
            fh.write(b"PK\x03\x04 not a zip")
    else:
        np.savez(sim_path, gate_role=role, z_idx=z_idx, z=zsim)
    eval_path = os.path.join(root, "eval.json")
    shutil.copy(REAL_EVAL, eval_path)

    out_root = os.path.join(root, "out")
    look = {"ensemble": "A1:A1", "bank": None, "out_root": out_root, "seed": 5252,
            "n_post": N_POST, "batch_rows": 8, "candidates_per_window": K_L1, "oracle_rows": 8,
            "oracle_tol": 0.1, "sim_ref_max_rows": 12, "sim_ref_rows_per_network": 3,
            "n_shards": N_SHARDS, "ann": {"campaign_root": camp, "n_iter_files": 24},
            "jobs": {"queue": "intel", "sample": {"ncpus": 2, "mem": "1gb", "walltime": "00:10:00"},
                     "finish": {"ncpus": 1, "mem": "1gb", "walltime": "00:10:00"}},
            "hier": {"levels": LEVELS, "candidates_per_window": K_H,
                     "exclude_flagged": mutate.get("exclude", True), "eval_sim_npz": sim_path,
                     "replay_levels": ["region", "well", "group"], "replay_seeds": 1,
                     "jobs": {"terms": {"ncpus": 2, "mem": "1gb", "walltime": "00:10:00"},
                              "finish": {"ncpus": 1, "mem": "1gb", "walltime": "00:10:00"}}}}
    look_path = os.path.join(root, "look_config.json")
    _write_json(look_path, look)
    cfg = LC.load(look_path)
    if mutate.get("no_hier"):
        del look["hier"]
        _write_json(look_path, look)

    b, n = _bank(rng, mutate.get("contam", DEFAULT_CONTAM))
    flagset = mutate.get("flag", DEFAULT_FLAG)
    flag = np.array([(int(b["well"][i]), int(b["subregion"][i]), int(b["window_idx"][i]))
                     in flagset for i in range(n)], dtype=bool)
    zwin = np.empty((M, n, D_Z), dtype=np.float32)
    zwin[:, ~flag] = ok[:, None, :]
    zwin[:, flag] = bad[:, None, :]

    # L4's terms, one file per rep_group (the enumeration's sorted order)
    terms = {}
    rng_t = np.random.default_rng(SEED + 2)
    n_groups = len(GROUPS)
    for g in sorted(GROUPS):
        k_h = mutate.get("k_h_terms", {}).get(g, K_H)
        t = _terms_of_group(b, g, k_h, rng_t)
        if "terms_hook" in mutate:
            mutate["terms_hook"](g, t, b)
        terms[g] = t
        npz_path, js_path = LC.hier_terms_paths(cfg, g)
        os.makedirs(os.path.dirname(npz_path), exist_ok=True)
        if g not in mutate.get("missing_terms", ()):
            with open(npz_path, "wb") as fh:
                np.savez(fh, **t)
        _write_json(js_path, {
            "schema": "linddup_look_hier_terms/1", "ensemble": "A1:A1", "bank": "real",
            "group": g, "n_groups": n_groups, "label": "rep_group=%d" % g, "level": "group",
            "cls": GROUPS[g][0], "K_h": k_h, "M": M, "n_post": N_POST, "p": P,
            "n_w": int(t["rows"].size), "n_c": int(t["cand_win"].size),
            "n_contaminated": int(np.count_nonzero((b["rep_group"] == g) & b["contaminated"])),
            "own_max_abs_nats": 0.0, "nonfinite_terms": 0,
            "axes": {"names": AXES, "bounds": BOUNDS.tolist()}, "shards": [],
            "config": "linddup.json", "eval_config": eval_path, "look_config": look_path,
            "seconds": 1.0, "ncpus": 2})

    shard_of = LC.shard_of_wells(b["well"], N_SHARDS)
    shards = []
    for k in range(N_SHARDS):
        rows = np.flatnonzero([shard_of[int(w)] == k for w in b["well"]])
        z = _shard(b, rows, k, zwin, terms, rng)
        wells = sorted(set(z["well"].tolist()))
        js = {"schema": "linddup_look_sample/1", "ensemble": "A1:A1", "bank": "real",
              "shard": k, "n_shards": N_SHARDS, "wells": wells, "M": M, "n_post": N_POST,
              "p": P, "K": K_L1, "axes": {"names": AXES, "bounds": BOUNDS.tolist()},
              "members": [{"record": "m%d" % m} for m in range(M)],
              "oracle": {"max_abs_nats": [1e-6] * M, "mean_abs_nats": [1e-7] * M, "rows": 8,
                         "tol": 0.1},
              "seed": 5252, "seeds": [5252 + k], "n": int(rows.size),
              "n_c": int(z["cand_well"].size), "n_ref": int(z["sim_rows"].size),
              "wells_without_windows": [], "config": "linddup.json", "config_sha256": "0" * 64,
              "eval_config": eval_path, "look_config": look_path, "seconds": 1.0, "ncpus": 2}
        npz_path, js_path = LC.sample_paths(cfg, k)
        os.makedirs(os.path.dirname(npz_path), exist_ok=True)
        with open(npz_path, "wb") as fh:
            np.savez(fh, **z)
        _write_json(js_path, js)
        shards.append((z, js))
    hp = LC.hier_paths(cfg)
    return {"root": root, "look": look_path, "eval": eval_path, "cfg": cfg, "camp": camp,
            "bank": b, "n": n, "flag": flag, "zwin": zwin, "terms": terms, "shards": shards,
            "exclude": look.get("hier", {}).get("exclude_flagged", True), "paths": hp,
            "sim": sim_path}


def run_world(w):
    """look_hier.run in-process; returns (doc, logs, tables)."""
    logs = []
    doc = LH.run(w["look"], w["eval"], CONTROL, log=logs.append)
    return doc, logs, tables(w)


def tables(w):
    out = {}
    for key in ("windows", "nodes", "sets"):
        with open(w["paths"][key], newline="") as fh:
            rd = csv.reader(fh)
            header = next(rd)
            out[key] = (header, [dict(zip(header, r)) for r in rd])
    return out


def cli(*args):
    r = subprocess.run([sys.executable, SCRIPT] + [str(a) for a in args],
                       capture_output=True, text=True, timeout=300)
    return r.returncode, r.stdout, r.stderr


def fnum(x):
    return float("nan") if x == "" else float(x)


def same(a, b, atol=1e-9):
    """Equal within atol, NaN equal to NaN, inf to inf."""
    a, b = float(a), float(b)
    if math.isnan(a) or math.isnan(b):
        return math.isnan(a) and math.isnan(b)
    if math.isinf(a) or math.isinf(b):
        return a == b
    return abs(a - b) <= atol


# ------------------------------------------------------------ the reference (HH4)

def ref_hier(w):
    """An independent loop rewrite of sec. 7.1 (H1)-(H4), (H6), (H7):
    {(level, label): dict}. Its own enumeration, sums, argmax and spreads."""
    b, n, flag, e = w["bank"], w["n"], w["flag"], w["exclude"]
    used = [not b["contaminated"][i] and not (e and flag[i]) for i in range(n)]
    med = [[sorted(float(x) for x in b["draws"][i, :, k])[MED_INDEX] for k in range(P)]
           for i in range(n)]
    names = [lv["name"] for lv in LEVELS]
    keyof = []
    for lv in LEVELS:
        keyof.append([tuple(int(b[c][i]) for c in lv["by"]) for i in range(n)])

    def label(l, key):
        return ";".join("%s=%d" % (c, v) for c, v in zip(LEVELS[l]["by"], key))
    tops = sorted(set(keyof[-1]))
    group_of = dict((t, g) for g, t in enumerate(tops))
    terms = w["terms"]

    def col(g, row):
        return terms[g]["rows"].tolist().index(row)

    def jsum(g, c, I):
        s = 0.0
        for i in I:
            s += float(terms[g]["terms"][c, col(g, i)])
        return s

    out = {}
    pick = {}
    for l in range(len(LEVELS)):
        for key in sorted(set(keyof[l])):
            members = [i for i in range(n) if keyof[l][i] == key]
            g = group_of[keyof[-1][members[0]]]
            I = [i for i in members if used[i]]
            t = terms[g]
            cands = [c for c in range(t["cand_win"].size)
                     if int(t["rows"][t["cand_win"][c]]) in I]
            cands.sort(key=lambda c: (int(t["rows"][t["cand_win"][c]]), int(t["cand_rank"][c])))
            best, bj, nonfin = -1, None, 0
            for c in cands:
                j = jsum(g, c, I)
                if not math.isfinite(j):
                    nonfin += 1
                    continue
                if best < 0 or j > bj:
                    best, bj = c, j
            parent = label(l + 1, keyof[l + 1][members[0]]) if l + 1 < len(LEVELS) else ""
            d = {"g": g, "I": I, "n_cand": len(cands), "best": best, "joint": bj,
                 "parent": parent, "nonfin": nonfin, "members": members,
                 "u": [float(x) for x in t["cand_u"][best]] if best >= 0 else None}
            if len(I) >= 2 and best >= 0:
                d["s"] = [statistics.stdev([med[i][k] for i in I]) for k in range(P)]
            else:
                d["s"] = [float("nan")] * P
            out[(names[l], label(l, key))] = d
            pick[(names[l], label(l, key))] = best
    # (H6)
    for l in range(len(LEVELS) - 1):
        for (lvl, lab), d in out.items():
            if lvl != names[l]:
                continue
            pd_ = out[(names[l + 1], d["parent"])]
            if d["best"] >= 0 and pd_["best"] >= 0 and d["I"]:
                v = (d["joint"] - jsum(d["g"], pd_["best"], d["I"])) / len(d["I"])
                d["loss"] = v if math.isfinite(v) else float("nan")
            else:
                d["loss"] = float("nan")
    for (lvl, lab), d in out.items():
        if lvl == names[-1]:
            d["loss"] = float("nan")
    # (H7) d: the children's u, for levels >= 2
    for l in range(len(LEVELS)):
        for (lvl, lab), d in out.items():
            if lvl != names[l]:
                continue
            if l == 0 or d["best"] < 0:
                d["d"] = [float("nan")] * P
                continue
            kids = [c for (cl, clab), c in out.items() if cl == names[l - 1] and c["parent"] == lab
                    and c["best"] >= 0]
            d["d"] = ([statistics.stdev([c["u"][k] for c in kids]) for k in range(P)]
                      if len(kids) >= 2 else [float("nan")] * P)
    # (H4) the windows
    for i in range(n):
        lab = "row=%d" % int(b["rows"][i])
        reg = out[(names[0], label(0, keyof[0][i]))]
        d = {"g": reg["g"], "parent": label(0, keyof[0][i]), "best": -1, "joint": float("nan"),
             "loss": float("nan"), "u": None, "used": used[i], "med": med[i]}
        if not b["contaminated"][i]:
            t = terms[reg["g"]]
            ci = col(reg["g"], int(b["rows"][i]))
            c = [c for c in range(t["cand_win"].size)
                 if t["cand_win"][c] == ci and t["cand_rank"][c] == 0][0]
            d["best"], d["joint"] = c, float(t["terms"][c, ci])
            d["u"] = [float(x) for x in t["cand_u"][c]]
            if used[i] and reg["best"] >= 0:
                v = float(t["terms"][c, ci]) - float(t["terms"][reg["best"], ci])
                d["loss"] = v if math.isfinite(v) else float("nan")
        out[("window", lab)] = d
    return out


def compare_reference(w, tabs):
    """Every node row of hier_nodes.csv against ref_hier: exact indices,
    1e-9 nats / unit box on the numbers."""
    ref = ref_hier(w)
    _h, rows = tabs["nodes"]
    assert len(rows) == len(ref), (len(rows), len(ref))
    for r in rows:
        d = ref[(r["level"], r["node"])]
        key = (r["level"], r["node"])
        has = d["best"] >= 0
        assert r["has_set"] == str(has), key
        assert r["parent"] == d["parent"], key
        assert int(r["group"]) == d["g"], key
        t = w["terms"][d["g"]]
        if has:
            assert int(r["cand_row"]) == int(t["rows"][t["cand_win"][d["best"]]]), key
            assert int(r["cand_draw"]) == int(t["cand_draw"][d["best"]]), key
            assert int(r["cand_rank"]) == int(t["cand_rank"][d["best"]]), key
            assert same(r["joint"], d["joint"]), (key, r["joint"], d["joint"])
            assert [float(r["u_" + a]) for a in AXES] == d["u"], key       # exact
        else:
            assert r["cand_row"] == r["cand_draw"] == r["cand_rank"] == "", key
            assert math.isnan(float(r["joint"])), key
            assert all(math.isnan(float(r["u_" + a])) for a in AXES), key
        assert same(r["loss_under_parent"], d["loss"]), (key, r["loss_under_parent"], d["loss"])
        if r["level"] != "window":
            assert int(r["n_used"]) == len(d["I"]), key
            assert int(r["n_candidates"]) == d["n_cand"], key
            if has:
                assert same(r["joint_per_window"], d["joint"] / len(d["I"])), key
            for k, a in enumerate(AXES):
                assert same(r["s_" + a], d["s"][k]), (key, a, r["s_" + a], d["s"][k])
                assert same(r["d_" + a], d["d"][k]), (key, a, r["d_" + a], d["d"][k])
        else:
            assert int(r["n_used"]) == int(d["used"]), key
            assert all(math.isnan(float(r["s_" + a])) and math.isnan(float(r["d_" + a]))
                       for a in AXES), key
    return ref


# --------------------------------------------------------------- helpers ---

def make_rng(seed: int = SEED) -> np.random.Generator:
    return np.random.default_rng(seed)


def check_close(name, actual, expected, rtol=1e-12, atol=0.0):
    """numpy.testing.assert_allclose that keeps the evidence on failure."""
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


_WORLD = {}


def world():
    """The default world (one contaminated, one flagged window), run once."""
    if not _WORLD:
        w = build_world()
        w["doc"], w["logs"], w["tabs"] = run_world(w)
        _WORLD.update(w)
    return _WORLD


def _ann():
    man, iters = LV.ann_files(world()["camp"], 24)
    return LV.ann_columns(man, iters, AXES, BOUNDS)


# ---------------------------------------------------------------- checks ---

def test_contract():
    """HH1: exit 0 through the command line (--config accepted, ignored); the
    pass line; the three CSVs' columns in order and row counts; the json's
    keys; the flag pattern the fixture was built for."""
    w = build_world()
    code, out, err = cli("--config", "x.json", "--look-config", w["look"], "--eval-config",
                         w["eval"], "--control-cls", CONTROL)
    assert code == 0, (code, out, err[-2000:])
    line = out.strip().splitlines()[-1]
    assert line == ("LOOK HIER OK: 14 node(s) over 3 level(s), 14 replay set(s), 1 of 15 "
                    "window(s) flagged (excluded), 0 node(s) without a set"), line
    tabs = tables(w)
    ann = _ann()
    hw, rw = tabs["windows"]
    assert hw == (["row", "cls", "well", "subregion", "rep_group", "window_idx", "contaminated",
                   "gate_T", "gate_p", "flag", "used"] + ["m_" + a for a in AXES]), hw
    assert len(rw) == 16 and [int(r["row"]) for r in rw] == list(range(16))
    hn, rn = tabs["nodes"]
    assert hn == (["level", "node", "parent", "group", "cls", "control", "n_windows",
                   "n_contaminated", "n_flagged", "n_used", "n_candidates", "has_set",
                   "cand_row", "cand_draw", "cand_rank", "joint", "joint_per_window",
                   "loss_under_parent"] + ["u_" + a for a in AXES] + ["v_" + a for a in AXES]
                  + ["s_" + a for a in AXES] + ["d_" + a for a in AXES]), hn
    assert len(rn) == 16 + 8 + 4 + 2
    assert [r["level"] for r in rn] == ["window"] * 16 + ["region"] * 8 + ["well"] * 4 + ["group"] * 2
    assert [r["node"] for r in rn[:16]] == ["row=%d" % i for i in range(16)]
    assert [r["node"] for r in rn[16:24]] == ["well=%d;subregion=%d" % (wl, s)
                                             for wl in (3, 5, 8, 12) for s in (0, 1)]
    assert [r["node"] for r in rn[24:]] == ["well=3", "well=5", "well=8", "well=12",
                                            "rep_group=0", "rep_group=1"]
    hs, rs = tabs["sets"]
    tag = dict((a, re.sub(r"[^A-Za-z0-9]", "_", u)) for a, u in zip(AXES, ann["units"]))
    l2cols = (["u_" + a for a in AXES] + ["%s_%s" % (a, tag[a]) for a in AXES]
              + ["theta37_%d" % i for i in range(TV.N_DIMS)]
              + ["params37_%d" % i for i in range(TV.N_DIMS)])
    assert hs == ["set_id", "level", "node", "group", "cls", "control", "n_used", "n_seeds",
                  "joint", "joint_per_window"] + l2cols, hs
    # the vector columns are exactly L2's (ann_parameter_sets.csv's tail)
    assert "conn_prob_1" in hs and "U_max_1_ms" in hs
    assert len(rs) == 14
    assert [r["set_id"] for r in rs] == ["%s:%s" % (r["level"], r["node"]) for r in rn[16:]]
    assert all(r["n_seeds"] == "1" for r in rs)
    doc = TV.strict_load(w["paths"]["json"])
    for key in ("schema", "ensemble", "bank", "levels", "K_h", "exclude_flagged", "alpha",
                "factors", "n_windows", "n_contaminated", "n_flagged", "n_used",
                "nodes_per_level", "nodes_without_set", "nonfinite_joint", "replay_sets",
                "replay_simulations", "control_cls", "axes", "log_axes", "units", "terms",
                "eval_sim_npz", "look_config", "seconds"):
        assert key in doc, key
    assert doc["schema"] == "linddup_look_hier/1" and doc["K_h"] == K_H
    assert doc["alpha"] == ALPHA and doc["factors"] == FACTORS
    assert (doc["n_windows"], doc["n_contaminated"], doc["n_flagged"], doc["n_used"]) == \
        (16, 1, 1, 14)
    assert doc["nodes_per_level"] == {"window": 16, "region": 8, "well": 4, "group": 2}
    assert doc["replay_sets"] == 14 and doc["replay_simulations"] == 14
    assert [t["group"] for t in doc["terms"]] == [0, 1]
    assert all(len(t["npz_sha256"]) == 64 for t in doc["terms"])
    assert len(doc["eval_sim_npz"]["sha256"]) == 64
    assert doc["nodes_without_set"]["window"] == ["row=%d" % int(np.flatnonzero(
        w["bank"]["contaminated"])[0])]
    # the flags: the fixture's pattern, and ev_gate's own answer
    direct = direct_gate(w["zwin"])
    assert_array_equal(direct["p"] < ALPHA, w["flag"])
    assert [r["flag"] for r in rw] == [str(bool(f)) for f in w["flag"]]
    check_close("HH1_gate_p", [float(r["gate_p"]) for r in rw], direct["p"], rtol=0.0)
    check_close("HH1_gate_T", [float(r["gate_T"]) for r in rw], direct["T"], rtol=0.0)
    assert [r["used"] for r in rw] == [str(bool(not c and not f)) for c, f in
                                       zip(w["bank"]["contaminated"], w["flag"])]
    for f in ("windows", "nodes", "sets", "json"):
        with open(w["paths"][f], "rb") as fh:
            raw = fh.read()
        assert b"\r" not in raw and max(raw) < 128, f
    assert not [f for f in os.listdir(w["paths"]["dir"]) if f.endswith(".tmp")]


def _known_hook(g, t, b):
    """Designate one candidate per node, nested: c of a child is its parent's
    when the parent's lies in it, else the child's first candidate; the
    designated candidate scores 0 on every column of its node, every other
    entry is in [-10, -1]."""
    rng = np.random.default_rng(100 + g)
    T = rng.uniform(-10.0, -1.0, t["terms"].shape)
    rows = t["rows"]
    win_of = rows[t["cand_win"]]
    region = [(int(t["well"][i]), int(t["subregion"][i])) for i in range(rows.size)]
    c_g = int(rng.integers(t["cand_win"].size))
    des = {("group", g): c_g}
    for wl in sorted(set(t["well"].tolist())):
        cols_w = np.flatnonzero(t["well"] == wl)
        c_w = c_g if win_of[c_g] in rows[cols_w] else int(
            np.flatnonzero(np.isin(win_of, rows[cols_w]))[0])
        des[("well", wl)] = c_w
        for s in sorted(set(t["subregion"][cols_w].tolist())):
            cols_r = np.flatnonzero((t["well"] == wl) & (t["subregion"] == s))
            c_r = c_w if win_of[c_w] in rows[cols_r] else int(
                np.flatnonzero(np.isin(win_of, rows[cols_r]))[-1])
            des[("region", (wl, s))] = c_r
    for (lvl, key), c in des.items():
        if lvl == "group":
            cols = np.arange(rows.size)
        elif lvl == "well":
            cols = np.flatnonzero(t["well"] == key)
        else:
            cols = np.flatnonzero([rg == key for rg in region])
        T[c, cols] = 0.0
    t["terms"] = T.astype(np.float32)
    t["_designated"] = des


def test_known_answer():
    """HH2: with the designated candidates of _known_hook (no flag), u_n,
    cand_row and cand_rank are the designated candidate's at every level, and
    J_n(u_n) = 0 exactly."""
    hooks = {}

    def hook(g, t, b):
        _known_hook(g, t, b)
        hooks[g] = t.pop("_designated")
    w = build_world(mutate={"terms_hook": hook, "flag": ()})
    _doc, _logs, tabs = run_world(w)
    rows = dict(((r["level"], r["node"]), r) for r in tabs["nodes"][1])
    n_checked = 0
    for g, des in hooks.items():
        t = w["terms"][g]
        for (lvl, key), c in des.items():
            if lvl == "group":
                lab = "rep_group=%d" % key
            elif lvl == "well":
                lab = "well=%d" % key
            else:
                lab = "well=%d;subregion=%d" % key
            r = rows[(lvl, lab)]
            assert r["has_set"] == "True", (lvl, lab)
            assert int(r["cand_row"]) == int(t["rows"][t["cand_win"][c]]), (lvl, lab)
            assert int(r["cand_draw"]) == int(t["cand_draw"][c]), (lvl, lab)
            assert int(r["cand_rank"]) == int(t["cand_rank"][c]), (lvl, lab)
            assert float(r["joint"]) == 0.0, (lvl, lab, r["joint"])
            assert [float(r["u_" + a]) for a in AXES] == t["cand_u"][c].astype(np.float64).tolist()
            n_checked += 1
    assert n_checked == 2 + 4 + 8, n_checked


def test_additivity():
    """HH3 (H5): on the default world's random terms, at every candidate of a
    group, J of a well (node_sums, all candidates) equals the sum of J of its
    regions, and J of the group the sum of J of its wells (float64 roundoff
    of sums of <= 8 terms of size ~30: 1e-12 relative)."""
    w = world()
    b = w["bank"]
    ids = dict((k, b[k]) for k in ("cls", "well", "subregion", "rep_group", "batch", "donor"))
    lv = LC.hier_nodes(ids, LEVELS)
    used = LH.used_mask(b["contaminated"], w["flag"], True)
    n_pairs = 0
    for g, t in w["terms"].items():
        pos = np.searchsorted(b["rows"], t["rows"])
        T = t["terms"]
        for l in (1, 2):
            child, par = lv[l - 1], lv[l]
            for j in np.unique(par["node"][pos]):
                S, nI = LH.node_sums(T, used[pos], par["node"][pos], int(j))
                parts = [LH.node_sums(T, used[pos], child["node"][pos], int(c))
                         for c in np.flatnonzero(child["parent"] == j)]
                assert nI == sum(q[1] for q in parts)
                check_close("HH3_%d_%d_%d" % (g, l, j), S, np.sum([q[0] for q in parts], axis=0),
                            rtol=1e-12)
                n_pairs += S.size
        # node_scores: NaN outside C_n, node_sums inside
        J, _ = LH.node_scores(T, t["cand_win"], used[pos], lv[0]["node"][pos],
                              int(lv[0]["node"][pos][0]))
        S, _ = LH.node_sums(T, used[pos], lv[0]["node"][pos], int(lv[0]["node"][pos][0]))
        inside = used[pos][t["cand_win"]] & (lv[0]["node"][pos][t["cand_win"]]
                                             == lv[0]["node"][pos][0])
        assert np.all(np.isnan(J[~inside])) and np.array_equal(J[inside], S[inside])
    assert n_pairs > 0


def test_reference():
    """HH4: an independent loop rewrite of (H1)-(H4), (H6), (H7) on the
    default world's random terms (one contaminated and one flagged window)
    agrees with hier_nodes.csv at every node: indices exact, numbers within
    1e-9."""
    w = world()
    ref = compare_reference(w, w["tabs"])
    # the windows' medians against hier_windows.csv, exactly
    for r in w["tabs"]["windows"][1]:
        d = ref[("window", "row=%d" % int(r["row"]))]
        assert [float(r["m_" + a]) for a in AXES] == d["med"]
    # select's tie rule: the lower cand_win, then the lower rank
    assert LH.select(np.array([1.0, 2.0, 2.0, 2.0]), np.array([3, 2, 1, 1]),
                     np.array([0, 0, 1, 0])) == 3
    assert LH.select(np.array([np.nan, -np.inf, np.inf]), np.zeros(3, np.int64),
                     np.arange(3)) == -1
    # (H7) helpers on a hand case
    s = LH.spread(np.array([[0.0, 1.0], [2.0, 1.0], [5.0, 5.0]]), np.array([True, True, False]),
                  np.array([0, 0, 1]), 2)
    assert s[0].tolist() == [math.sqrt(2.0), 0.0] and np.all(np.isnan(s[1]))
    d = LH.child_spread(np.array([[0.0, 0.0], [1.0, 2.0], [np.nan, np.nan], [4.0, 4.0]]),
                        np.array([0, 0, 0, 1]), 2)
    assert d[0].tolist() == [math.sqrt(0.5), math.sqrt(2.0)] and np.all(np.isnan(d[1]))


def test_flags():
    """HH5: three windows flagged (the default one and both windows of
    region well=8;subregion=0). With e true: no flagged window gives a
    candidate or a term to a node above it, n_used drops, the region has no
    set and no replay row, the windows stay in hier_windows.csv with used
    False (and are reported at level 0). With e false: hier_nodes.csv equals
    the one of the same world with no flag (but n_flagged)."""
    flags = DEFAULT_FLAG + ((8, 0, 0), (8, 0, 1))
    w = build_world(mutate={"flag": flags})
    doc, _logs, tabs = run_world(w)
    compare_reference(w, tabs)
    rows = dict(((r["level"], r["node"]), r) for r in tabs["nodes"][1])
    reg = rows[("region", "well=8;subregion=0")]
    assert reg["has_set"] == "False" and reg["n_used"] == "0" and reg["n_candidates"] == "0"
    assert reg["n_flagged"] == "2"
    assert "region:well=8;subregion=0" not in [r["set_id"] for r in tabs["sets"][1]]
    assert len(tabs["sets"][1]) == 13
    assert doc["nodes_without_set"]["region"] == ["well=8;subregion=0"]
    assert rows[("well", "well=8")]["n_used"] == "2" and rows[("well", "well=3")]["n_used"] == "3"
    assert rows[("group", "rep_group=0")]["n_used"] == "5"
    b = w["bank"]
    flagged_rows = set(int(r) for r in b["rows"][w["flag"]])
    assert len(flagged_rows) == 3
    for (lvl, lab), r in rows.items():
        if lvl != "window" and r["has_set"] == "True":
            assert int(r["cand_row"]) not in flagged_rows, (lvl, lab)
    # the well's joint is the sum over its used windows only (no flagged term)
    t = w["terms"][0]
    r8 = rows[("well", "well=8")]
    c = int(np.flatnonzero((t["rows"][t["cand_win"]] == int(r8["cand_row"]))
                           & (t["cand_rank"] == int(r8["cand_rank"])))[0])
    cols = [list(t["rows"]).index(i) for i in sorted(set(np.flatnonzero(b["well"] == 8).tolist())
                                                      - flagged_rows)]
    assert same(r8["joint"], sum(float(t["terms"][c, k]) for k in cols))
    wins = dict((int(r["row"]), r) for r in tabs["windows"][1])
    for i in flagged_rows:
        assert wins[i]["used"] == "False" and wins[i]["flag"] == "True"
        assert rows[("window", "row=%d" % i)]["has_set"] == "True"     # (H4): reported
        assert math.isnan(float(rows[("window", "row=%d" % i)]["loss_under_parent"]))
    # e false == no flag
    wk = build_world(mutate={"flag": flags, "exclude": False})
    _d1, _l1, tk = run_world(wk)
    w0 = build_world(mutate={"flag": ()})
    _d0, _l0, t0 = run_world(w0)
    hk, rk = tk["nodes"]
    _h0, r0 = t0["nodes"]
    assert len(rk) == len(r0)
    for a, z in zip(rk, r0):
        for col in hk:
            if col == "n_flagged":
                continue
            assert a[col] == z[col], (a["level"], a["node"], col, a[col], z[col])
    assert tk["sets"][1] == t0["sets"][1]
    assert sum(int(r["n_flagged"]) for r in rk if r["level"] == "window") == 3


def test_well_vs_L2():
    """HH6 (H8): K_h = K = 2 and no window flagged: each well's u_n is the
    candidate look_vectors.select_J picks, from L1's cand_joint (built from
    the same terms) and from the sums the test forms over the terms file."""
    w = build_world(mutate={"k_l1": K_H, "flag": ()})
    _doc, _logs, tabs = run_world(w)
    rows = dict(((r["level"], r["node"]), r) for r in tabs["nodes"][1])
    n_checked = 0
    for z, _js in w["shards"]:
        sel = LV.select_J(z["cand_well"], z["cand_joint"])
        for wl, c in sel.items():
            r = rows[("well", "well=%d" % wl)]
            assert int(r["cand_row"]) == int(z["rows"][z["cand_win"][c]]), wl
            assert int(r["cand_draw"]) == int(z["cand_draw"][c]), wl
            assert int(r["cand_rank"]) == int(z["cand_rank"][c]), wl
            assert same(r["joint"], z["cand_joint"][c]), (wl, r["joint"], z["cand_joint"][c])
            n_checked += 1
    for g, t in w["terms"].items():
        cw = t["well"][t["cand_win"]]
        sums = np.array([sum(float(t["terms"][c, k]) for k in np.flatnonzero(t["well"] == cw[c]))
                         for c in range(cw.size)])
        for wl, c in LV.select_J(cw, sums).items():
            r = rows[("well", "well=%d" % wl)]
            assert int(r["cand_row"]) == int(t["rows"][t["cand_win"][c]])
            assert int(r["cand_rank"]) == int(t["cand_rank"][c])
    assert n_checked == 4, n_checked


def test_nonfinite():
    """HH7: the candidates of region well=3;subregion=1 are -inf on its
    columns (no finite J there: no set; the well and the group keep a set
    from another region); a NaN term of one candidate of well=8;subregion=1
    at its own window leaves it out of (H3) everywhere; the json's count is
    the reference's."""
    def hook(g, t, b):
        if g != 0:
            return
        win_of = t["rows"][t["cand_win"]]
        cols = np.flatnonzero((t["well"] == 3) & (t["subregion"] == 1))
        cands = np.flatnonzero(np.isin(win_of, t["rows"][cols]))
        T = t["terms"].copy()
        for c in cands:
            T[c, cols] = -np.inf
        cols8 = np.flatnonzero((t["well"] == 8) & (t["subregion"] == 1))
        c8 = int(np.flatnonzero(np.isin(win_of, t["rows"][cols8]))[0])
        T[c8, t["cand_win"][c8]] = np.nan
        # make c8 the best everywhere but for the NaN: 0 on every other column
        others = [k for k in range(T.shape[1]) if k != t["cand_win"][c8]]
        T[c8, others] = 0.0
        t["terms"] = T
        t["_c8"] = c8
    holder = {}

    def hk(g, t, b):
        hook(g, t, b)
        if "_c8" in t:
            holder["c8"] = t.pop("_c8")
    w = build_world(mutate={"terms_hook": hk, "flag": ()})
    doc, logs, tabs = run_world(w)
    ref = compare_reference(w, tabs)
    rows = dict(((r["level"], r["node"]), r) for r in tabs["nodes"][1])
    assert rows[("region", "well=3;subregion=1")]["has_set"] == "False"
    assert rows[("region", "well=3;subregion=1")]["n_candidates"] == str(2 * K_H)
    assert rows[("well", "well=3")]["has_set"] == "True"
    assert rows[("group", "rep_group=0")]["has_set"] == "True"
    t = w["terms"][0]
    c8 = holder["c8"]
    for lvl, lab in (("region", "well=8;subregion=1"), ("well", "well=8"),
                     ("group", "rep_group=0")):
        r = rows[(lvl, lab)]
        assert not (int(r["cand_row"]) == int(t["rows"][t["cand_win"][c8]])
                    and int(r["cand_rank"]) == int(t["cand_rank"][c8])), (lvl, lab)
    want = sum(d["nonfin"] for (lvl, _lab), d in ref.items() if lvl != "window")
    assert doc["nonfinite_joint"] == want and want > 0, (doc["nonfinite_joint"], want)
    assert doc["nodes_without_set"]["region"] == ["well=3;subregion=1"]
    assert any("WARNING" in s and ("%d non-finite" % want) in s for s in logs), logs
    assert "region:well=3;subregion=1" not in [r["set_id"] for r in tabs["sets"][1]]
    # the json stays strict
    TV.strict_load(w["paths"]["json"])


def test_vectors():
    """HH8 (H9): in hier_parameter_sets.csv and hier_nodes.csv, the physical
    columns and the 37-D vectors are L2's to_coord / to_physical / vectors37
    applied to u_<axis>, exactly; and within 1e-13 of an independent formula."""
    w = world()
    ann = _ann()
    tag = dict((a, re.sub(r"[^A-Za-z0-9]", "_", u)) for a, u in zip(AXES, ann["units"]))
    hs, rs = w["tabs"]["sets"]
    for r in rs:
        u = np.array([float(r["u_" + a]) for a in AXES])
        t = LV.to_coord(u, BOUNDS)
        v = LV.to_physical(t, ann["log_mask"])
        th, pa = LV.vectors37(t, AXES, ann)
        assert_array_equal(np.array([float(r["%s_%s" % (a, tag[a])]) for a in AXES]), v)
        assert_array_equal(np.array([float(r["theta37_%d" % i]) for i in range(TV.N_DIMS)]), th)
        assert_array_equal(np.array([float(r["params37_%d" % i]) for i in range(TV.N_DIMS)]), pa)
        tt = BOUNDS[:, 0] + u * (BOUNDS[:, 1] - BOUNDS[:, 0])
        check_close("HH8_phys", v, np.where(TV.LOG_AXES, np.exp(tt), tt), rtol=1e-13)
    nodes = dict(((r["level"], r["node"]), r) for r in w["tabs"]["nodes"][1])
    for r in rs:
        n = nodes[(r["level"], r["node"])]
        assert [n["u_" + a] for a in AXES] == [r["u_" + a] for a in AXES]
        assert [n["v_" + a] for a in AXES] == [r["%s_%s" % (a, tag[a])] for a in AXES]
        assert n["joint"] == r["joint"] and n["n_used"] == r["n_used"]
    assert len(rs) == 14


def _files(w):
    out = {}
    for key in ("windows", "nodes", "sets"):
        with open(w["paths"][key], "rb") as fh:
            out[key] = fh.read()
    doc = TV.strict_load(w["paths"]["json"])
    doc.pop("seconds")
    out["json"] = doc
    return out


def test_determinism():
    """HH9: the same inputs twice give byte-identical CSVs and equal json
    (but seconds); reading the terms files in the reverse order gives the
    same files."""
    w = build_world()
    run_world(w)
    a = _files(w)
    run_world(w)
    b = _files(w)
    assert a == b
    saved = LH._terms_order
    seen = []

    def rev(n):
        o = list(reversed(range(n)))
        seen.append(o)
        return o
    LH._terms_order = rev
    try:
        run_world(w)
    finally:
        LH._terms_order = saved
    assert seen == [[1, 0]], seen
    assert _files(w) == a


def _refuses(w, what):
    code, out, err = cli("--look-config", w["look"], "--eval-config", w["eval"],
                         "--control-cls", CONTROL)
    assert code == 3, "%s: exit %d, stdout %r, stderr %r" % (what, code, out, err[-1500:])
    assert out.strip().splitlines()[-1].startswith("REFUSE: "), "%s: %r" % (what, out)
    for key in ("windows", "nodes", "sets", "json"):
        assert not os.path.exists(w["paths"][key]), "%s: %s was written" % (what, key)
    return out.strip().splitlines()[-1]


def test_refusals():
    """HH10: exit 3, REFUSE, nothing written, for a missing terms file, a
    terms file of another K_h, a configuration without hier, an unreadable
    eval_sim_npz; exit 2 on a missing argument."""
    msg = _refuses(build_world(mutate={"missing_terms": (1,)}), "missing terms file")
    assert "terms_g0001.npz" in msg and "missing" in msg, msg
    msg = _refuses(build_world(mutate={"k_h_terms": {0: 3}}), "terms of another K_h")
    assert "K_h 3" in msg and "terms_g0000.json" in msg, msg
    msg = _refuses(build_world(mutate={"no_hier": True}), "no hier block")
    assert "no hier block" in msg, msg
    msg = _refuses(build_world(mutate={"bad_sim": True}), "unreadable eval_sim_npz")
    assert "eval_sim_npz" in msg, msg
    w = world()
    code, out, err = cli("--look-config", w["look"], "--control-cls", CONTROL)
    assert code == 2, (code, out, err)
    # sec. 7 amendment 1: a control class that no window has is refused
    w = build_world()
    code, out, err = cli("--look-config", w["look"], "--eval-config", w["eval"],
                         "--control-cls", 99)
    assert code == 3 and "REFUSE: " in out and "control-cls 99" in out, (code, out, err[-800:])
    for key in ("windows", "nodes", "sets", "json"):
        assert not os.path.exists(w["paths"][key]), key


# ---------------------------------------------------------------- runner ---

def _campaign(camp, edit_manifest=None, edit_iter=None):
    """An ANN campaign folder like the fixture's, its manifest and iteration
    files passed through the two edit functions (dict -> dict)."""
    rng_ann = np.random.default_rng(SEED + 7)
    for s in range(2):
        sdir = os.path.join(camp, "sweep_%04d" % s)
        m = TV._manifest()
        _write_json(os.path.join(sdir, "manifest.json"), edit_manifest(m) if edit_manifest else m)
        for t in range(2):
            conn = float(rng_ann.uniform(*TV.CONN_BOX))
            for it in range(3):
                d = TV._iter_file(rng_ann, t, it, conn)
                _write_json(os.path.join(sdir, "topo_%05d" % t, "iter_%05d.json" % it),
                            edit_iter(d) if edit_iter else d)
    return camp


def _look_with(w, name, **ann):
    """A copy of the world's look config with ann keys replaced; its path."""
    with open(w["look"]) as fh:
        look = json.load(fh)
    look["ann"] = dict(look["ann"], **ann)
    path = os.path.join(os.path.dirname(w["look"]), name)
    _write_json(path, look)
    return path


def test_pooled_box_and_no_control():
    """[D-316] (a) a bank of pooled campaigns: the shards' box is the widest
    range per axis over the reference and the pooled campaigns; the vectors
    are the reference's layout and equal the single-campaign ones; a set
    outside the reference's own range is named in the added column; the
    campaigns must be one model. (b) no control class: the same sets, the
    control column False."""
    w = build_world()
    doc0, _logs0, tab0 = run_world(w)
    h0, sets0 = tab0["sets"]
    assert doc0["ann_pooled"] is None and LH.OUTSIDE_REF_COLUMN not in h0
    assert len(sets0) > 3
    last = TV.N_DIMS - 1
    assert last not in TV.ACTIVE                       # the fixture's last column is fixed
    root = os.path.dirname(w["look"])
    ax = TV.ACTIVE[2]                                  # one free axis, a log column
    name_ax = TV.PNAMES[ax]
    assert ax in TV.LOGCOLS
    mid = 0.5 * (TV.PBT[ax][0] + TV.PBT[ax][1])

    # (a1) pooled with an older, narrower campaign that lacks the last parameter:
    #      the union is the reference's box; nothing changes but the added column
    def man_old(m):
        m = dict(m)
        m["n_dims"] = last
        for k in ("param_names", "param_units", "param_bounds", "param_bounds_theta"):
            m[k] = m[k][:last]
        m["log_param_indices"] = [i for i in m["log_param_indices"] if i < last]
        m["param_bounds_theta"] = [list(r) for r in m["param_bounds_theta"]]
        m["param_bounds_theta"][ax][0] = mid           # narrower below on one axis
        return m

    def it_old(d):
        d = dict(d)
        for k in ("params", "theta", "param_names"):
            d[k] = d[k][:last]
        return d

    old = _campaign(os.path.join(root, "campaign_old"), man_old, it_old)
    lk = _look_with(w, "look_pooled_old.json", pooled_roots=[old])
    logs = []
    doc1 = LH.run(lk, w["eval"], CONTROL, log=logs.append)
    h1, sets1 = tables(w)["sets"]
    assert h1 == h0 + [LH.OUTSIDE_REF_COLUMN], h1[-3:]
    assert doc1["ann_pooled"]["roots"] == [old]
    assert doc1["ann_pooled"]["reference_only"] == [TV.PNAMES[last]]
    assert doc1["ann_pooled"]["outside_reference_box"] == []
    assert len(sets1) == len(sets0)
    for r0, r1 in zip(sets0, sets1):
        assert r1[LH.OUTSIDE_REF_COLUMN] == ""
        for k in h0:
            assert r1[k] == r0[k], (k, r0[k], r1[k])
    assert any("pooled box" in t for t in logs)

    # (a2) the reference narrower than the shards' box, pooled with the wide campaign:
    #      the same vectors; the sets above the reference's bound are named
    def man_narrow(m):
        m = dict(m)
        m["param_bounds_theta"] = [list(r) for r in m["param_bounds_theta"]]
        m["param_bounds_theta"][ax][1] = mid           # narrower above
        return m

    with open(w["look"]) as fh:
        wide = json.load(fh)["ann"]["campaign_root"]
    narrow = _campaign(os.path.join(root, "campaign_narrow"), man_narrow)
    lk = _look_with(w, "look_pooled_narrow.json", campaign_root=narrow, pooled_roots=[wide])
    doc2 = LH.run(lk, w["eval"], CONTROL, log=lambda _t: None)
    h2, sets2 = tables(w)["sets"]
    names = doc2["axes"]["names"]
    bounds = np.asarray(doc2["axes"]["bounds"], dtype=np.float64)
    k_ax = names.index(name_ax)
    assert abs(bounds[k_ax, 1] - TV.PBT[ax][1]) < 1e-12        # the shards' box is the wide one
    want = []
    for r0, r2 in zip(sets0, sets2):
        for k in h0:                                   # same layout, constants and ratios
            if k.startswith("u_") or k.startswith("theta37_"):
                assert r2[k] == r0[k], (k, r0[k], r2[k])
            elif k.startswith("params37_"):
                # s_k is read from the reference's own first iteration file: equal to
                # the other campaign's within float64 roundoff of one division
                assert_allclose(float(r2[k]), float(r0[k]), rtol=1e-12, atol=0.0, err_msg=k)
        u = float(r2["u_" + name_ax])
        t = bounds[k_ax, 0] + u * (bounds[k_ax, 1] - bounds[k_ax, 0])   # (E6), the oracle
        out = t > mid + LV.BOUND_ATOL
        assert r2[LH.OUTSIDE_REF_COLUMN] == (name_ax if out else ""), (r2["set_id"], t, mid)
        if out:
            want.append(r2["set_id"])
    assert doc2["ann_pooled"]["outside_reference_box"] == want
    assert doc2["ann_pooled"]["reference"] == narrow and doc2["ann_pooled"]["reference_only"] == []
    assert 0 < len(want) < len(sets2), (len(want), len(sets2))   # the case is not degenerate

    # (a3) refusals: the narrow reference alone; a pooled campaign wider than the shards;
    #      a fixed parameter that differs; a pooled campaign with a parameter the
    #      reference lacks; a different log status; bad pooled_roots
    def refuse(path, *words):
        try:
            LH.run(path, w["eval"], CONTROL, log=lambda _t: None)
        except LC.LookRefuse as exc:
            assert all(x in str(exc) for x in words), str(exc)
            return
        raise AssertionError("no refusal for %s" % (words,))

    refuse(_look_with(w, "look_r1.json", campaign_root=narrow), "differ from", name_ax)

    def man_wider(m):
        m = dict(m)
        m["param_bounds_theta"] = [list(r) for r in m["param_bounds_theta"]]
        m["param_bounds_theta"][ax][1] = TV.PBT[ax][1] + 1.0
        return m

    wider = _campaign(os.path.join(root, "campaign_wider"), man_wider)
    refuse(_look_with(w, "look_r2.json", pooled_roots=[wider]), "widest range", name_ax)

    fixed = [k for k in range(TV.N_DIMS) if k not in TV.ACTIVE][0]

    def it_fixed(d):
        d = dict(d, params=list(d["params"]), theta=list(d["theta"]))
        d["params"][fixed] = d["params"][fixed] * 1.5
        return d

    other = _campaign(os.path.join(root, "campaign_other"), None, it_fixed)
    refuse(_look_with(w, "look_r3.json", pooled_roots=[other]), "fixed parameter",
           TV.PNAMES[fixed], "not one model")
    refuse(_look_with(w, "look_r4.json", campaign_root=old, pooled_roots=[wide]),
           "make it the reference", TV.PNAMES[last])

    def man_log(m):
        m = dict(m)
        m["log_param_indices"] = [i for i in m["log_param_indices"] if i != ax]
        return m

    def it_log(d):                                     # keep params / f(theta) well formed
        d = dict(d, params=list(d["params"]), theta=list(d["theta"]))
        d["theta"][ax] = math.exp(d["theta"][ax])
        return d

    nolog = _campaign(os.path.join(root, "campaign_nolog"), man_log, it_log)
    refuse(_look_with(w, "look_r5.json", pooled_roots=[nolog]), "log status", name_ax)
    for bad in ("x", [""], [wide], [old, old], [3]):
        refuse(_look_with(w, "look_r6.json", pooled_roots=bad), "pooled_roots")

    # (b) no control class: the same nodes and sets, the control column False
    doc3 = LH.run(w["look"], w["eval"], None, log=lambda _t: None)
    tab3 = tables(w)
    assert doc3["control_cls"] is None
    for key in ("nodes", "sets", "windows"):
        hh, rows = tab3[key]
        assert hh == tab0[key][0]
        assert len(rows) == len(tab0[key][1])
        for r0, r3 in zip(tab0[key][1], rows):
            for k in hh:
                if k == "control":
                    assert r3[k] == "False", r3[k]
                else:
                    assert r3[k] == r0[k], (key, k)
    assert any(r["control"] == "True" for r in tab0["nodes"][1])   # the comparison has teeth
    rc, out, err = cli("--look-config", w["look"], "--eval-config", w["eval"])
    assert rc == 0 and "LOOK HIER OK" in out, (rc, out, err)
    rc, out, err = cli("--look-config", w["look"], "--eval-config", w["eval"],
                       "--control-cls", "99")
    assert rc == LC.EXIT_REFUSE and "class of no window" in out, (rc, out)


def test_window_sets():
    """[D-317] "window" in hier.replay_levels: one set per window that has a
    vector, (H4)'s, written by (E6)-(E7) like any node's; the other levels'
    rows unchanged; without it the file is as before."""
    w = build_world()
    _doc0, _l0, tab0 = run_world(w)
    h0, sets0 = tab0["sets"]
    assert not any(r["level"] == "window" for r in sets0)
    with open(w["look"]) as fh:
        look = json.load(fh)
    look["hier"]["replay_levels"] = ["window", "well"]
    path = os.path.join(os.path.dirname(w["look"]), "look_window_sets.json")
    _write_json(path, look)
    doc = LH.run(path, w["eval"], CONTROL, log=lambda _t: None)
    tabs = tables(w)
    h1, sets1 = tabs["sets"]
    assert h1 == h0
    nodes = tabs["nodes"][1]
    wn = [r for r in nodes if r["level"] == "window" and r["has_set"] == "True"]
    assert 0 < len(wn) < len([r for r in nodes if r["level"] == "window"])   # some have none
    ws = [r for r in sets1 if r["level"] == "window"]
    assert [r["node"] for r in ws] == [r["node"] for r in wn]               # in the bank's order
    assert [r["level"] for r in sets1] == ["window"] * len(ws) + ["well"] * (len(sets1) - len(ws))
    names = doc["axes"]["names"]
    bounds = np.asarray(doc["axes"]["bounds"], dtype=np.float64)
    a = _ann()
    for r, nd in zip(ws, wn):
        assert r["set_id"] == "window:" + nd["node"] and r["n_seeds"] == "1"
        assert r["group"] == nd["group"] and r["cls"] == nd["cls"]
        assert r["n_used"] == nd["n_used"] and r["joint"] == nd["joint"]
        for k, nm in enumerate(names):
            assert r["u_" + nm] == nd["u_" + nm], nm
            if nm == LV.CONN:
                continue
            u = float(nd["u_" + nm])
            t = bounds[k, 0] + u * (bounds[k, 1] - bounds[k, 0])            # (E6), the oracle
            col = a["cols"][nm]
            check_close("theta37 " + nm, float(r["theta37_%d" % col]), t, rtol=1e-12)
            f = math.exp(t) if a["log_mask"][k] else t
            check_close("params37 " + nm, float(r["params37_%d" % col]), a["s"][k] * f,
                        rtol=1e-12)                                         # (E7)
    for r1, r0 in zip([r for r in sets1 if r["level"] == "well"],
                      [r for r in sets0 if r["level"] == "well"]):
        assert r1 == r0
    assert doc["replay_sets"] == len(sets1)
    # refusals at load: a level of that name; a name that is neither a level nor "window"
    look["hier"]["replay_levels"] = ["windows"]
    _write_json(path, look)
    try:
        LC.load(path)
        raise AssertionError("no refusal")
    except LC.LookRefuse as exc:
        assert "replay_levels" in str(exc)
    look["hier"]["replay_levels"] = ["well"]
    look["hier"]["levels"] = [{"name": "window", "by": ["well", "subregion"]}] + LEVELS[1:]
    _write_json(path, look)
    try:
        LC.hier_of(LC.load(path))
        raise AssertionError("no refusal")
    except LC.LookRefuse as exc:
        assert "none may be 'window'" in str(exc)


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
            status, detail = "FAIL", str(exc)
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
