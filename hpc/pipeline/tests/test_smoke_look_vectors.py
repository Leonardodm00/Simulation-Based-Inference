"""Smoke test for look_vectors -- Block L2 in specs/LINDDUP_FIRST_LOOK.md
(D-252): the parameter sets J and S per well, their maps to the ANN's
coordinates, units and 37-D vectors, the ANN checks, the per-well summaries.

Inputs are built by this file from the contract alone, in temporary folders:
synthetic shard files per block L1's table (look_sample is not imported) and
a synthetic ANN campaign tree (2 sweeps, 2 topologies each, 3 iteration files
each, 37 columns; the 13 free columns, units and boxes of table 4.1 of the
ANN's reply HANDOFF_2026-11-17_reply_to_SBI_LindDUP.md, conn_prob as in its
sec. 4.2).

Checks (the entry's oracles V1-V6, then the template's)
    test_known_answer   V1  (E5)-(E6) on the table's boxes
    test_round_trip     V2  each iteration file: theta -> u -> theta, params37
    test_reference      V3  J and S against plain Python loops; ties
    test_refusals       V4  the ANN checks refuse (exit 3, nothing written)
    test_csv            V5  header, read-back, control flag
    test_quantiles      V6  (E8): mapped quantiles vs quantiles of mapped draws,
                            method "inverted_cdf" (amendment 1, D-254)
    test_nonfinite          amendment 2 (D-254): NaN / -inf logq_draws and
                            cand_joint left out of (E3)-(E4); a well without
                            J and S; a NaN draw still refused; amendment 3
                            (F3): the json is strict JSON, a non-finite
                            number null there and repr'd in the CSV
    test_convergence    skipped (no discretisation)
    test_invariants     J_w(u_J) >= J_w(u_S), S's density is its well's max, ...
    test_contract       exit 0, pass line, files, keys, shapes
    test_determinism    two runs give identical files
    test_edge_cases     a well without clean windows, a missing shard,
                        shards that disagree, bad arguments, a control class
                        of no window (refused) or of contaminated windows
                        only (warned), the per-topology cap of 4 files

Run
    python3 hpc/pipeline/tests/test_smoke_look_vectors.py
        Prints the environment and a PASS / FAIL / ERROR / TODO / SKIP table,
        then the full message of every failure. Exit code 1 if any check
        failed, errored or is still TODO.
    python3 -m pytest hpc/pipeline/tests/test_smoke_look_vectors.py -q
        The same checks through pytest.

Debug
    A failed check_close() saves both arrays to
        hpc/pipeline/tests/artifacts/<check name>.npz

Keep this file pure ASCII so it survives transfer to the cluster.
"""
from __future__ import annotations

import atexit
import copy
import csv
import importlib.metadata
import json
import math
import os
import platform
import re
import shutil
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
if LOOK_DIR not in sys.path:
    sys.path.insert(0, LOOK_DIR)

import look_common as LC  # noqa: E402
import look_vectors as LV  # noqa: E402

SCRIPT = os.path.join(LOOK_DIR, "look_vectors.py")
SEED = 12345
REPORT_PACKAGES = ("numpy",)
ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"
_SAVED_ARTIFACTS = []

# ------------------------------------------------------------ the synthetic ANN

# The 37 columns of the registry the n01 campaign ran with (name, unit, natural
# box). The 13 free ones carry table 4.1's units and boxes; the others are
# constant in every iteration file. I_inj is held at 4.0 pA, outside its box,
# as the reply's sec. 4.1 says the campaign did.
REG = [("Sigma", "mV", 3.0, 15.0), ("gbarA", "nS", 0.01, 10.0),
       ("EC50_ampa", "mmole", 2.0, 150.0), ("EC50_nmda", "mmole", 0.5, 50.0),
       ("tauA", "ms", 10.0, 2000.0), ("U_0_ar", "1", 1e-4, 0.05), ("U_max", "1/ms", 0.1, 1.0),
       ("U_0_sr", "1", 0.1, 1.0), ("Omega_f_sr", "1/s", 0.1, 4.5),
       ("Omega_f_ar", "1/s", 0.1, 4.5), ("Omega_d", "1/s", 0.1, 4.5),
       ("alpha_syn", "1", 0.1, 1.0), ("DeltaT", "mV", 2.0, 2.0), ("VT", "mV", -51.0, -51.0),
       ("g_ampa", "nS", 0.01, 10.0), ("g_nmda", "nS", 0.01, 10.0),
       ("delta_gA", "nS", 0.005, 10.0), ("x0", "1", 0.05, 0.5),
       ("O_G", "1/(uM*s)", 0.1, 10.0), ("Omega_G", "1/s", 1e-3, 1e-1),
       ("O_beta", "uM/s", 0.1, 5.0), ("O_3K", "uM/s", 1.0, 15.0),
       ("Omega_5P", "1/s", 0.01, 1.0), ("I_bias", "uM", 0.3, 1.0), ("F", "uM/s", 0.1, 10.0),
       ("I_Theta", "uM", 0.1, 1.0), ("omega_I", "uM", 0.01, 0.5), ("C_Theta", "uM", 0.1, 2.0),
       ("U_A", "1", 0.1, 0.9), ("G_T", "mM", 50.0, 1000.0), ("gL", "nS", 1.15, 1.15),
       ("VA", "mV", -73.0, -38.0), ("DeltaA", "mV", 0.1, 15.0), ("VR", "mV", -68.2, -48.2),
       ("I_inj", "pA", 4.5, 7.5), ("Cm", "pF", 9.2, 34.5), ("O_N", "1/(uM*s)", 1e-4, 1.0)]
N_DIMS = len(REG)
NOMINAL = {12: 2.0, 13: -51.0, 30: 1.15, 34: 4.0}
ACTIVE = [0, 1, 4, 5, 6, 7, 8, 9, 10, 14, 15, 16, 17]          # table 4.1's columns
PNAMES = [r[0] for r in REG]
PUNITS = [r[1] for r in REG]
LOGCOLS = [k for k, r in enumerate(REG)                          # the ANN's LOG_PARAMS rule
           if r[2] > 0 and r[3] > 0 and math.log10(r[3] / r[2]) >= 1.0]
PBT = [[math.log(r[2]), math.log(r[3])] if k in LOGCOLS else [r[2], r[3]]
       for k, r in enumerate(REG)]
# params = s_k * f_k(theta): s != 1 on two free columns (as if stored in SI),
# so code that ignores s fails V2; the campaign itself has s = 1.
S_SCALE = {1: 1e-9, 4: 1e-3}
CONN_BOX = [0.01, 0.4]                                            # reply sec. 4.2
# the bank's axis order: conn_prob not last, so nothing may assume it
AXES = ["Sigma", "gbarA", "tauA", "conn_prob", "U_0_ar", "U_max", "U_0_sr", "Omega_f_sr",
        "Omega_f_ar", "Omega_d", "g_ampa", "g_nmda", "delta_gA", "x0"]
P = len(AXES)
BOUNDS = np.asarray([CONN_BOX if a == "conn_prob" else PBT[PNAMES.index(a)] for a in AXES])
LOG_AXES = np.asarray([a != "conn_prob" and PNAMES.index(a) in LOGCOLS for a in AXES])

# ------------------------------------------------------------ the synthetic shards

M, N_POST, K, N_SHARDS, D_Z = 2, 20, 3, 2, 4
CONTROL = 0
WELLS = [(3, 0, 1), (5, 1, 1), (8, 0, 2), (11, 2, 1), (12, 1, 2), (20, 2, 2), (21, 1, 1)]
WIN_PER_WELL = 3
FLAG = "unreliable: control wells bad (D-171)"
SHARD_TABLE = {   # block L1's npz table: key -> (ndim, dtype)
    "rows": (1, np.int64), "cls": (1, np.int64), "donor": (1, np.int64),
    "well": (1, np.int64), "batch": (1, np.int64), "subregion": (1, np.int64),
    "window_idx": (1, np.int64), "rep_group": (1, np.int64), "contaminated": (1, np.bool_),
    "draws": (3, np.float32), "draw_member": (1, np.int64), "logq_draws": (2, np.float32),
    "z": (3, np.float32), "cand_well": (1, np.int64), "cand_win": (1, np.int64),
    "cand_draw": (1, np.int64), "cand_rank": (1, np.int64), "cand_u": (2, np.float32),
    "cand_joint": (1, np.float64), "cand_nwin": (1, np.int64), "sim_rows": (1, np.int64),
    "sim_donor": (1, np.int64), "sim_u": (2, np.float64), "z_sim": (3, np.float32)}

_TMP = []


def _tmpdir():
    d = tempfile.mkdtemp(prefix="smoke_look_vectors_")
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


def _bank(rng, mutate):
    """The real bank (bank order): wells interleaved; well 5's window 1 and
    every window of well 21 contaminated; ties planted for (E4)."""
    cls_of = dict((w, c) for (w, c, _b) in WELLS)
    if "cls_of_21" in mutate:
        cls_of[21] = mutate["cls_of_21"]
    entries = [(w, cls_of[w], b, j) for (w, _c, b) in WELLS for j in range(WIN_PER_WELL)]
    order = rng.permutation(len(entries))
    bank = [entries[i] for i in order]
    n = len(bank)
    d = {"well": np.array([e[0] for e in bank], dtype=np.int64),
         "cls": np.array([e[1] for e in bank], dtype=np.int64),
         "batch": np.array([e[2] for e in bank], dtype=np.int64),
         "window_idx": np.array([e[3] for e in bank], dtype=np.int64)}
    d["subregion"] = rng.integers(0, 4, n).astype(np.int64)
    d["donor"] = (d["well"] * 10).astype(np.int64)
    d["rep_group"] = d["well"].copy()
    d["contaminated"] = (d["well"] == 21) | ((d["well"] == 5) & (d["window_idx"] == 1))
    d["draws"] = rng.uniform(0.02, 0.98, (n, N_POST, P)).astype(np.float32)
    lq = rng.normal(-5.0, 2.0, (n, N_POST)).astype(np.float32)
    top = np.float32(lq.max() + 1.0)
    # (E4) tie across windows of well 3: the lower window in bank order wins,
    # although its draw index is the higher one
    r3 = np.flatnonzero(d["well"] == 3)
    lq[r3[1], 1] = top
    lq[r3[0], 7] = top
    # (E4) tie inside one window of well 8: the lower draw index wins
    r8 = np.flatnonzero(d["well"] == 8)[0]
    lq[r8, 9] = top
    lq[r8, 4] = top
    if mutate.get("nonfinite"):
        # amendment 2: one clean window of well 11 with NaN and -inf values (the
        # NaN first, where numpy's argmax would stop); every clean value of
        # well 20 non-finite (no S)
        r11 = np.flatnonzero((d["well"] == 11) & ~d["contaminated"])[0]
        lq[r11, 0] = np.nan
        lq[r11, 1] = lq[r11, 2] = -np.inf
        r20 = np.flatnonzero(d["well"] == 20)
        lq[r20] = -np.inf
        lq[r20[0], ::3] = np.nan
    d["logq_draws"] = lq
    return d, n


def _shard_arrays(bank, rows, rng, k, mutate):
    """One shard's npz per block L1's table, candidates by L1's rule."""
    z = dict((key, bank[key][rows]) for key in ("well", "cls", "batch", "subregion",
                                                "window_idx", "donor", "rep_group",
                                                "contaminated", "draws", "logq_draws"))
    z["rows"] = rows.astype(np.int64)
    n = rows.size
    z["draw_member"] = np.repeat(np.arange(M), N_POST // M).astype(np.int64)
    z["z"] = rng.normal(size=(M, n, D_Z)).astype(np.float32)
    cw, cwin, cdraw, crank, cnwin = [], [], [], [], []
    for w in sorted(set(z["well"].tolist())):
        clean = [i for i in range(n) if z["well"][i] == w and not z["contaminated"][i]]
        for i in clean:
            order = np.argsort(-z["logq_draws"][i], kind="stable")[:K]
            for r, dd in enumerate(order):
                cw.append(w)
                cwin.append(i)
                cdraw.append(int(dd))
                crank.append(r)
                cnwin.append(len(clean))
    z["cand_well"] = np.array(cw, dtype=np.int64)
    z["cand_win"] = np.array(cwin, dtype=np.int64)
    z["cand_draw"] = np.array(cdraw, dtype=np.int64)
    z["cand_rank"] = np.array(crank, dtype=np.int64)
    z["cand_nwin"] = np.array(cnwin, dtype=np.int64)
    z["cand_u"] = z["draws"][z["cand_win"], z["cand_draw"]]
    joint = rng.normal(-50.0, 10.0, z["cand_well"].size)
    # (E3) tie: two candidates of well 12 share the maximum; the lower index wins
    c12 = np.flatnonzero(z["cand_well"] == 12)
    if c12.size:
        joint[c12[1]] = joint[c12[4]] = joint.max() + 1.0
    if mutate.get("nonfinite"):
        # amendment 2: well 5's S candidate -inf (its S row keeps it); well 3's
        # first candidate NaN (where numpy's argmax would stop); every
        # candidate of well 20 non-finite (no J)
        if np.any(z["cand_well"] == 5):
            i, d = brute_S(z["well"], z["contaminated"], z["logq_draws"])[5]
            joint[np.flatnonzero((z["cand_win"] == i) & (z["cand_draw"] == d))[0]] = -np.inf
        c3 = np.flatnonzero(z["cand_well"] == 3)
        if c3.size:
            joint[c3[0]] = np.nan
        c20 = np.flatnonzero(z["cand_well"] == 20)
        if c20.size:
            joint[c20] = -np.inf
            joint[c20[0]] = np.nan
    z["cand_joint"] = joint.astype(np.float64)
    n_ref = 3 if k == 0 else 0
    z["sim_rows"] = np.arange(n_ref, dtype=np.int64)
    z["sim_donor"] = np.arange(n_ref, dtype=np.int64)
    z["sim_u"] = rng.uniform(0.0, 1.0, (n_ref, P))
    z["z_sim"] = rng.normal(size=(M, n_ref, D_Z)).astype(np.float32)
    return z


def _manifest():
    return {"manifest_version": 5, "n_dims": N_DIMS, "param_names": list(PNAMES),
            "param_units": list(PUNITS), "param_bounds": [[r[2], r[3]] for r in REG],
            "sweep_group": "neuron_synapse", "active_indices": list(ACTIVE),
            "active_param_names": [PNAMES[i] for i in ACTIVE],
            "param_bounds_theta": copy.deepcopy(PBT), "log_transform": "natural",
            "log_params": sorted(PNAMES[k] for k in LOGCOLS),
            "log_param_indices": list(LOGCOLS),
            "theta_storage_keys": {"npz": "theta", "json": "theta"}, "topologies": []}


def _f(col, th):
    return math.exp(th) if col in LOGCOLS else th


def _iter_file(rng, topo, it, conn):
    theta = []
    for k, r in enumerate(REG):
        if k in ACTIVE:
            theta.append(float(rng.uniform(PBT[k][0], PBT[k][1])))
        else:
            nat = NOMINAL.get(k, math.sqrt(r[2] * r[3]) if k in LOGCOLS else 0.5 * (r[2] + r[3]))
            theta.append(math.log(nat) if k in LOGCOLS else float(nat))
    params = [S_SCALE.get(k, 1.0) * _f(k, theta[k]) for k in range(N_DIMS)]
    return {"topo_idx": topo, "iter_idx": it, "conn_rule": "flat", "conn_prob": conn,
            "params": params, "theta": theta, "param_names": list(PNAMES), "seed_run": 50 + it}


def build_world(root=None, n_iter_files=24, mutate=None):
    """A look config, its two shards and an ANN campaign under root.
    mutate: dict of the changes V4 and the edge cases make."""
    mutate = mutate or {}
    root = root or _tmpdir()
    rng = np.random.default_rng(SEED)
    camp = os.path.join(root, "campaign")
    files = []
    for s in range(2):
        sdir = os.path.join(camp, "sweep_%04d" % s)
        man = _manifest()
        if "drop_active" in mutate:
            man["active_indices"] = [i for i in ACTIVE if i != mutate["drop_active"]]
        if s in mutate.get("bound_in_sweeps", ()):
            man["param_bounds_theta"][1][0] += 1e-6          # gbarA's lower bound
        _write_json(os.path.join(sdir, "manifest.json"), man)
        _write_json(os.path.join(sdir, "job_args.json"), {"_active_indices": ACTIVE})
        for t in range(2):
            tdir = os.path.join(sdir, "topo_%05d" % t)
            conn = float(rng.uniform(*CONN_BOX))
            for it in range(3):
                d = _iter_file(rng, t, it, conn)
                path = os.path.join(tdir, "iter_%05d.json" % it)
                _write_json(path, d)
                files.append(path)
            # leftovers a kill can leave: none of them may be read
            with open(os.path.join(tdir, "iter_00003.json.tmp"), "w") as fh:
                fh.write("{trunc")
            with open(os.path.join(tdir, "iter_00000.npz"), "wb") as fh:
                fh.write(b"PK")
    if "iter_const" in mutate:
        idx, key, col, delta = mutate["iter_const"]
        with open(files[idx]) as fh:
            d = json.load(fh)
        d[key][col] += delta
        _write_json(files[idx], d)

    out_root = os.path.join(root, "out")
    look = {"ensemble": "A1:A1", "bank": None, "out_root": out_root, "seed": 5252,
            "n_post": N_POST, "batch_rows": 8, "candidates_per_window": K, "oracle_rows": 8,
            "oracle_tol": 0.01, "sim_ref_max_rows": 12, "sim_ref_rows_per_network": 3,
            "n_shards": N_SHARDS,
            "ann": {"campaign_root": camp, "n_iter_files": n_iter_files},
            "jobs": {"queue": "intel", "sample": {"ncpus": 2, "mem": "1gb", "walltime": "00:10:00"},
                     "finish": {"ncpus": 1, "mem": "1gb", "walltime": "00:10:00"}}}
    look_path = os.path.join(root, "look_config.json")
    _write_json(look_path, look)
    cfg = LC.load(look_path)

    bank, n = _bank(rng, mutate)
    shard_of = LC.shard_of_wells(bank["well"], N_SHARDS)
    shards = []
    for k in range(N_SHARDS):
        rows = np.flatnonzero([shard_of[int(w)] == k for w in bank["well"]])
        z = _shard_arrays(bank, rows, rng, k, mutate)
        if "nan_draw_well" in mutate:
            i = np.flatnonzero((z["well"] == mutate["nan_draw_well"]) & ~z["contaminated"])
            if i.size:
                z["draws"][i[0], 3, 2] = np.nan
        axes_names = list(AXES)
        if "rename_axis" in mutate:
            old, new = mutate["rename_axis"]
            axes_names[axes_names.index(old)] = new
        wells = sorted(set(z["well"].tolist()))
        js = {"schema": "linddup_look_sample/1", "ensemble": "A1:A1", "bank": "real",
              "shard": k, "n_shards": N_SHARDS, "wells": wells, "M": M, "n_post": N_POST,
              "p": P, "K": mutate.get("K_of", {}).get(k, K),
              "axes": {"names": axes_names, "bounds": BOUNDS.tolist()},
              "members": [{"record": "m%d" % m} for m in range(M)],
              "oracle": {"max_abs_nats": [1e-6] * M, "mean_abs_nats": [1e-7] * M, "rows": 8,
                         "tol": 0.01},
              "seed": 5252, "seeds": [5252 + k], "n": int(rows.size),
              "n_c": int(z["cand_well"].size), "n_ref": int(z["sim_rows"].size),
              "wells_without_windows": [w for w in wells
                                        if not np.any((z["well"] == w) & ~z["contaminated"])],
              "config": "linddup.json", "config_sha256": "0" * 64,
              "eval_config": "linddup_rec_eval.json", "look_config": look_path,
              "seconds": 1.0, "ncpus": 2}
        npz_path, js_path = LC.sample_paths(cfg, k)
        os.makedirs(os.path.dirname(npz_path), exist_ok=True)
        if mutate.get("missing_shard") != k:
            with open(npz_path, "wb") as fh:
                np.savez(fh, **z)
        _write_json(js_path, js)
        shards.append((z, js))
    return {"root": root, "look": look_path, "cfg": cfg, "camp": camp, "files": files,
            "shards": shards, "out": os.path.join(out_root, "ann")}


_WORLD = {}


def world():
    """The unmodified world, run once (in-process) and cached."""
    if not _WORLD:
        w = build_world()
        logs = []
        doc = LV.run(w["look"], CONTROL, log=logs.append)
        w["doc"], w["logs"] = doc, logs
        _WORLD.update(w)
    return _WORLD


def cli(*args):
    r = subprocess.run([sys.executable, SCRIPT] + [str(a) for a in args],
                       capture_output=True, text=True, timeout=120)
    return r.returncode, r.stdout, r.stderr


def _no_constant(name):
    raise ValueError("not strict JSON: %s" % name)


def strict_load(path):
    """json.loads with parse_constant raising: NaN, Infinity and -Infinity
    are refused, as a strict parser would (amendment 3, F3)."""
    with open(path) as fh:
        return json.loads(fh.read(), parse_constant=_no_constant)


def read_csv(path):
    with open(path, newline="") as fh:
        rd = csv.reader(fh)
        header = next(rd)
        return header, [r for r in rd]


# ------------------------------------------------------------ brute force

def brute_J(cand_well, cand_joint):
    """(E3) by a loop; non-finite values skipped (amendment 2); strict > keeps
    the lowest index of a tie."""
    out = {}
    for c in range(len(cand_well)):
        if not math.isfinite(float(cand_joint[c])):
            continue
        w = int(cand_well[c])
        if w not in out or cand_joint[c] > cand_joint[out[w]]:
            out[w] = c
    return out


def brute_S(well, contaminated, lq):
    """(E4) by a loop over windows in bank order, then draws; non-finite
    values skipped (amendment 2)."""
    out = {}
    for i in range(len(well)):
        if contaminated[i]:
            continue
        w = int(well[i])
        for d in range(lq.shape[1]):
            if not math.isfinite(float(lq[i, d])):
                continue
            if w not in out or lq[i, d] > lq[out[w][0], out[w][1]]:
                out[w] = (i, d)
    return out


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


def observed_order(h, err):
    h = np.asarray(h, dtype=float)
    err = np.asarray(err, dtype=float)
    if np.any(err <= 0.0):
        raise ValueError("observed_order needs strictly positive errors")
    slope, _intercept = np.polyfit(np.log(h), np.log(err), 1)
    return float(slope)


def _ann():
    w = world()
    man, iters = LV.ann_files(w["camp"], 24)
    return LV.ann_columns(man, iters, AXES, BOUNDS), man, iters


# ---------------------------------------------------------------- checks ---

def test_known_answer():
    """V1: u = 0 -> the box's low value, u = 1 -> the high one, u = 0.5 -> the
    geometric mean on a log axis, the midpoint on a linear one (Sigma 9 mV,
    gbarA 0.3162 nS), in the units of table 4.1."""
    ann, _, _ = _ann()
    assert_array_equal(ann["log_mask"], LOG_AXES)
    assert [a for a, m in zip(AXES, ann["log_mask"]) if not m] == ["Sigma", "conn_prob"]
    assert ann["units"][AXES.index("gbarA")] == "nS" and ann["units"][AXES.index("Sigma")] == "mV"
    assert ann["units"][AXES.index("conn_prob")] == "1"
    lo = np.asarray([CONN_BOX[0] if a == "conn_prob" else REG[PNAMES.index(a)][2] for a in AXES])
    hi = np.asarray([CONN_BOX[1] if a == "conn_prob" else REG[PNAMES.index(a)][3] for a in AXES])
    v = LV.to_physical(LV.to_coord(np.array([[0.0] * P, [1.0] * P, [0.5] * P]), BOUNDS),
                       ann["log_mask"])
    assert v.shape == (3, P) and v.dtype == np.float64
    # rtol 1e-12: exp(log(x)) and an affine map in float64 are exact to a few ulp
    check_close("V1_low", v[0], lo, rtol=1e-12)
    check_close("V1_high", v[1], hi, rtol=1e-12)
    mid = np.where(LOG_AXES, np.sqrt(lo * hi), 0.5 * (lo + hi))
    check_close("V1_half", v[2], mid, rtol=1e-12)
    check_close("V1_gbarA", v[2, AXES.index("gbarA")], 0.31622776601683794, rtol=1e-12)
    assert abs(v[2, AXES.index("gbarA")] - 0.3162) < 1e-4
    check_close("V1_Sigma", v[2, AXES.index("Sigma")], 9.0, rtol=1e-15)
    check_close("V1_conn", v[2, AXES.index("conn_prob")], 0.205, rtol=1e-15)


def test_round_trip():
    """V2: each iteration file's free theta -> u (to_unit_box's formula) ->
    theta by (E5) within 1e-12; params37 built from that u equals the file's
    params within 1e-9 relative (all 37 columns, the constants included)."""
    ann, _, iters = _ann()
    assert len(iters) == 12, len(iters)
    for path in iters:
        with open(path) as fh:
            d = json.load(fh)
        th = np.asarray(d["theta"])
        u = np.empty(P)
        for k, a in enumerate(AXES):
            if a == "conn_prob":
                u[k] = (d["conn_prob"] - CONN_BOX[0]) / (CONN_BOX[1] - CONN_BOX[0])
            else:
                c = PNAMES.index(a)
                u[k] = (th[c] - BOUNDS[k, 0]) / (BOUNDS[k, 1] - BOUNDS[k, 0])
        assert np.all((u > 0) & (u < 1))
        t = LV.to_coord(u, BOUNDS)
        tf = np.asarray([d["conn_prob"] if a == "conn_prob" else th[PNAMES.index(a)]
                         for a in AXES])
        # 1e-12 absolute: |theta| <= 10, so the affine round trip loses a few ulp (1e-15)
        check_close("V2_theta_" + os.path.basename(path), t, tf, rtol=0.0, atol=1e-12)
        th37, pa37 = LV.vectors37(t, AXES, ann)
        check_close("V2_theta37", th37, th, rtol=0.0, atol=1e-12)
        check_close("V2_params37", pa37, np.asarray(d["params"]), rtol=1e-9)
    for k, a in enumerate(AXES):
        want = float("nan") if a == "conn_prob" else S_SCALE.get(PNAMES.index(a), 1.0)
        if a == "conn_prob":
            assert math.isnan(ann["s"][k])
        else:
            check_close("V2_s_" + a, ann["s"][k], want, rtol=1e-12)
    assert ann["cols"] == dict((PNAMES[i], i) for i in ACTIVE)


def test_reference():
    """V3: select_J and select_S equal plain loops over the arrays; the
    planted ties go to the lower index; the CSV's J and S rows agree."""
    # a hand-made case
    assert LV.select_J([1, 1, 2, 2, 1], [0.5, 0.7, 0.1, 0.1, 0.7]) == {1: 1, 2: 2}
    lq = np.array([[0.0, 3.0], [1.0, 1.0], [3.0, 0.0]])
    assert LV.select_S([1, 2, 1], [False, False, False], lq) == {1: (0, 1), 2: (1, 0)}
    assert LV.select_S([1, 2, 1], [True, False, False], lq) == {1: (2, 0), 2: (1, 0)}
    w = world()
    rows = dict((r["set_id"], r) for r in w["doc"]["rows"])
    ties_seen = {"J": False, "S_win": False, "S_draw": False}
    for z, _js in w["shards"]:
        J, bJ = LV.select_J(z["cand_well"], z["cand_joint"]), brute_J(z["cand_well"],
                                                                     z["cand_joint"])
        S, bS = (LV.select_S(z["well"], z["contaminated"], z["logq_draws"]),
                 brute_S(z["well"], z["contaminated"], z["logq_draws"]))
        assert J == bJ, (J, bJ)
        assert S == bS, (S, bS)
        if 12 in J:
            c12 = np.flatnonzero(z["cand_well"] == 12)
            assert J[12] == c12[1], "the (E3) tie did not go to the lower index"
            ties_seen["J"] = True
        if 3 in S:
            r3 = np.flatnonzero(z["well"] == 3)
            assert S[3] == (int(r3[0]), 7), S[3]
            ties_seen["S_win"] = True
        if 8 in S:
            assert S[8] == (int(np.flatnonzero(z["well"] == 8)[0]), 4), S[8]
            ties_seen["S_draw"] = True
        for wl, c in J.items():
            r = rows["w%d_J" % wl]
            assert r["source_row"] == int(z["rows"][z["cand_win"][c]])
            assert r["cand_rank"] == int(z["cand_rank"][c])
            assert r["joint_nats"] == float(z["cand_joint"][c])
        for wl, (i, d) in S.items():
            r = rows["w%d_S" % wl]
            assert r["source_row"] == int(z["rows"][i])
            assert r["logq_own_nats"] == float(z["logq_draws"][i, d])
            assert r["u_" + AXES[0]] == float(z["draws"][i, d, 0])
    assert all(ties_seen.values()), ties_seen


def _refuses(mutate, what, n_iter_files=24, control_cls=CONTROL):
    w = build_world(mutate=mutate, n_iter_files=n_iter_files)
    code, out, err = cli("--look-config", w["look"], "--control-cls", control_cls)
    assert code == 3, "%s: exit %d, stdout %r, stderr %r" % (what, code, out, err[-500:])
    assert out.startswith("REFUSE: "), "%s: %r" % (what, out)
    assert not os.path.exists(w["out"]) or not os.listdir(w["out"]), \
        "%s: something was written: %s" % (what, os.listdir(w["out"]))
    return out.strip()


def test_refusals():
    """V4: each check refuses, exit 3, REFUSE, nothing written."""
    msgs = []
    # check 1: one manifest with one bound changed by 1e-6
    msgs.append(_refuses({"bound_in_sweeps": (1,)}, "manifest bound +1e-6 (one sweep)"))
    assert "param_bounds_theta" in msgs[-1] and "sweep_0001" in msgs[-1], msgs[-1]
    # check 2: the same change in every manifest (they agree, the shards do not)
    msgs.append(_refuses({"bound_in_sweeps": (0, 1)}, "manifest bound +1e-6 (all sweeps)"))
    assert "gbarA" in msgs[-1], msgs[-1]
    # check 3: a file with a different constant column (theta, then params)
    msgs.append(_refuses({"iter_const": (5, "theta", 2, 1e-12)}, "constant theta column"))
    assert "constant column 2 (EC50_ampa)" in msgs[-1] and "iter_00002" in msgs[-1], msgs[-1]
    msgs.append(_refuses({"iter_const": (7, "params", 30, 1e-9)}, "constant params column"))
    assert "constant column 30 (gL)" in msgs[-1], msgs[-1]
    # check 3: s_k not constant (a free column's params off by 1e-6 relative)
    w0 = build_world()
    with open(w0["files"][3]) as fh:
        d = json.load(fh)
    d["params"][4] *= 1.0 + 1e-6
    with open(w0["files"][3], "w") as fh:
        json.dump(d, fh)
    code, out, _ = cli("--look-config", w0["look"], "--control-cls", CONTROL)
    assert code == 3 and "column 4 (tauA)" in out, out
    # check 2: an axis name missing (renamed in the shards), and a free column
    # missing from the manifests
    msgs.append(_refuses({"rename_axis": ("gbarA", "gbarX")}, "axis name missing"))
    assert "gbarA" in msgs[-1] and "gbarX" in msgs[-1], msgs[-1]
    msgs.append(_refuses({"drop_active": 15}, "free axis missing from the manifest"))
    assert "g_nmda" in msgs[-1], msgs[-1]


def test_csv():
    """V5: the header is the column list in order; reading the CSV back gives
    the arrays exactly; the control rows carry the flag."""
    w = world()
    doc = w["doc"]
    ann, _, _ = _ann()
    tag = dict((a, re.sub(r"[^A-Za-z0-9]", "_", u)) for a, u in zip(AXES, ann["units"]))
    want = (["set_id", "kind", "well", "cls", "condition", "reliability", "batch", "n_windows",
             "source_row", "source_subregion", "source_window_idx", "cand_rank",
             "logq_own_nats", "joint_nats", "joint_per_window_nats"]
            + ["u_" + a for a in AXES] + ["%s_%s" % (a, tag[a]) for a in AXES]
            + ["theta37_%d" % i for i in range(N_DIMS)]
            + ["params37_%d" % i for i in range(N_DIMS)])
    assert "U_max_1_ms" in want and "conn_prob_1" in want and "Sigma_mV" in want
    header, rows = read_csv(os.path.join(w["out"], "ann_parameter_sets.csv"))
    assert header == want, [(a, b) for a, b in zip(header, want) if a != b][:3]
    assert doc["columns"] == want
    assert len(rows) == len(doc["rows"]) == 12
    ints = set(["well", "cls", "batch", "n_windows", "source_row", "source_subregion",
                "source_window_idx", "cand_rank"])
    strs = set(["set_id", "kind", "condition", "reliability"])
    by_id = {}
    for r, jr in zip(rows, doc["rows"]):
        rec = {}
        for col, cell in zip(header, r):
            rec[col] = cell if col in strs else (int(cell) if col in ints else float(cell))
            assert rec[col] == jr[col], (col, rec[col], jr[col])          # CSV == JSON, exactly
        by_id[rec["set_id"]] = rec
    # order: wells ascending, J before S
    assert [r[0] for r in rows] == ["w%d_%s" % (wl, k) for wl in (3, 5, 8, 11, 12, 20)
                                    for k in ("J", "S")]
    # read back against the shards' arrays
    for z, _js in w["shards"]:
        J, S = brute_J(z["cand_well"], z["cand_joint"]), brute_S(z["well"], z["contaminated"],
                                                                z["logq_draws"])
        for wl in J:
            picks = {"J": (int(z["cand_win"][J[wl]]), int(z["cand_draw"][J[wl]]), J[wl]),
                     "S": (S[wl][0], S[wl][1],
                           int(np.flatnonzero((z["cand_win"] == S[wl][0])
                                              & (z["cand_draw"] == S[wl][1]))[0]))}
            for kind, (i, d, c) in picks.items():
                rec = by_id["w%d_%s" % (wl, kind)]
                u = z["draws"][i, d].astype(np.float64)
                got_u = np.array([rec["u_" + a] for a in AXES])
                assert_array_equal(got_u, u)                                 # exact
                assert rec["logq_own_nats"] == float(z["logq_draws"][i, d])
                assert rec["joint_nats"] == float(z["cand_joint"][c])
                assert rec["joint_per_window_nats"] == rec["joint_nats"] / rec["n_windows"]
                assert rec["source_window_idx"] == int(z["window_idx"][i])
                assert rec["source_subregion"] == int(z["subregion"][i])
                # the same calls as the module: exact
                t = LV.to_coord(u, BOUNDS)
                v = LV.to_physical(t, ann["log_mask"])
                th37, pa37 = LV.vectors37(t, AXES, ann)
                assert_array_equal(np.array([rec["%s_%s" % (a, tag[a])] for a in AXES]), v)
                assert_array_equal(np.array([rec["theta37_%d" % i] for i in range(N_DIMS)]), th37)
                assert_array_equal(np.array([rec["params37_%d" % i] for i in range(N_DIMS)]), pa37)
                # an independent formula: within float64 roundoff (1e-13 relative)
                tt = BOUNDS[:, 0] + u * (BOUNDS[:, 1] - BOUNDS[:, 0])
                check_close("V5_phys", v, np.where(LOG_AXES, np.exp(tt), tt), rtol=1e-13)
                cls = rec["cls"]
                assert rec["condition"] == ("control" if cls == CONTROL else "DUP")
                assert rec["reliability"] == (FLAG if cls == CONTROL else "ok")
    assert sum(1 for r in by_id.values() if r["reliability"] == FLAG) == 4


def test_quantiles():
    """V6 (E8, amendment 1 / D-254): the q-quantiles of the mapped pooled
    draws (numpy quantile, method "inverted_cdf") equal the CSV's physical
    quantiles, the mapped quantiles, within 1e-12 relative, on every axis.
    Also: the CSV's u quantiles are numpy's on the pooled u draws, and each
    is one of the pooled draws (an order statistic)."""
    w = world()
    header, rows = read_csv(os.path.join(w["out"], "posterior_wells.csv"))
    assert header == ["well", "cls", "condition", "batch", "axis", "unit", "n_windows",
                      "n_draws", "q05", "q50", "q95", "u_q05", "u_q50", "u_q95", "J", "S"]
    tab = dict(((int(r[0]), r[4]), r) for r in rows)
    qs = [0.05, 0.5, 0.95]
    worst = {"log": 0.0, "lin": 0.0}
    n_checked = 0
    for z, _js in w["shards"]:
        for wl in sorted(set(z["well"].tolist())):
            sel = (z["well"] == wl) & ~z["contaminated"]
            if not sel.any():
                assert not any(k[0] == wl for k in tab)
                continue
            pooled = z["draws"][sel].reshape(-1, P).astype(np.float64)
            for k, a in enumerate(AXES):
                r = tab[(wl, a)]
                assert int(r[7]) == pooled.shape[0] == int(sel.sum()) * N_POST
                assert r[5] == ("1" if a == "conn_prob" else PUNITS[PNAMES.index(a)])
                uq = np.quantile(pooled[:, k], qs, method="inverted_cdf")
                got_u = np.array([float(x) for x in r[11:14]])
                assert_array_equal(got_u, uq)
                assert all(np.any(pooled[:, k] == x) for x in got_u), "not an order statistic"
                got_v = np.array([float(x) for x in r[8:11]])
                lo, hi = BOUNDS[k]
                g = (lambda x: np.exp(lo + x * (hi - lo))) if LOG_AXES[k] else \
                    (lambda x: lo + x * (hi - lo))
                # the entry's oracle: 1e-12 relative (float64 roundoff of the
                # affine map and exp, a few ulp, is ~1e-15)
                qm = np.quantile(g(pooled[:, k]), qs, method="inverted_cdf")
                check_close("V6_%d_%s" % (wl, a), got_v, qm, rtol=1e-12)
                key = "log" if LOG_AXES[k] else "lin"
                worst[key] = max(worst[key], float(np.max(np.abs(qm - got_v) / np.abs(qm))))
                n_checked += 1
    assert n_checked == 6 * P, n_checked
    assert worst["log"] <= 1e-12 and worst["lin"] <= 1e-12, worst


def test_nonfinite():
    """Amendment 2 (D-254): non-finite logq_draws and cand_joint are left out
    of (E3)-(E4), counted, warned about; a well left with none has no J / S
    row, is listed in the json, and has empty J / S cells in
    posterior_wells.csv; not a refusal. A non-finite draw still refuses."""
    w = build_world(mutate={"nonfinite": True})
    code, out, err = cli("--look-config", w["look"], "--control-cls", CONTROL)
    assert code == 0, (code, out, err[-1000:])
    lines = out.strip().splitlines()
    assert lines[-1] == ("LOOK VECTORS OK: 10 set(s) of 5 well(s) (2 control, flagged), 37-D "
                         "vectors from 12 iteration file(s)"), lines[-1]
    exp_lq = sum(int(np.count_nonzero(~np.isfinite(z["logq_draws"][~z["contaminated"]])))
                 for z, _js in w["shards"])
    exp_j = sum(int(np.count_nonzero(~np.isfinite(z["cand_joint"]))) for z, _js in w["shards"])
    assert (exp_lq, exp_j) == (3 + 3 * N_POST, 2 + WIN_PER_WELL * K), (exp_lq, exp_j)
    warn = [t for t in lines if "WARNING" in t and "non-finite" in t]
    assert len(warn) == 1 and ("%d non-finite logq_draws" % exp_lq) in warn[0] \
        and ("%d non-finite cand_joint" % exp_j) in warn[0], warn
    # amendment 3 (F3): strict JSON, a non-finite number as null
    doc = strict_load(os.path.join(w["out"], "ann_parameter_sets.json"))
    assert doc["wells_without_J"] == [20] and doc["wells_without_S"] == [20], doc
    assert doc["nonfinite_logq"] == exp_lq and doc["nonfinite_joint"] == exp_j
    rows = dict((r["set_id"], r) for r in doc["rows"])
    assert sorted(rows) == sorted("w%d_%s" % (wl, k) for wl in (3, 5, 8, 11, 12)
                                  for k in ("J", "S"))
    # selection against the loops that skip non-finite values
    for z, _js in w["shards"]:
        J, S = (LV.select_J(z["cand_well"], z["cand_joint"]),
                LV.select_S(z["well"], z["contaminated"], z["logq_draws"]))
        assert J == brute_J(z["cand_well"], z["cand_joint"]), J
        assert S == brute_S(z["well"], z["contaminated"], z["logq_draws"]), S
        assert 20 not in J and 20 not in S
        for wl in J:
            assert np.isfinite(z["cand_joint"][J[wl]])
            assert rows["w%d_J" % wl]["source_row"] == int(z["rows"][z["cand_win"][J[wl]]])
        for wl, (i, d) in S.items():
            assert np.isfinite(z["logq_draws"][i, d])
            assert rows["w%d_S" % wl]["logq_own_nats"] == float(z["logq_draws"][i, d])
        if 3 in J:
            assert J[3] != int(np.flatnonzero(z["cand_well"] == 3)[0]), "the NaN was picked"
        if 11 in S:
            r11 = int(np.flatnonzero((z["well"] == 11) & ~z["contaminated"])[0])
            assert S[11] not in [(r11, 0), (r11, 1), (r11, 2)], S[11]
    # well 5's S candidate carries the -inf joint: the row exists; its joint is
    # null in the json (amendment 3, F3) and '-inf' in the CSV
    assert rows["w5_S"]["joint_nats"] is None
    assert rows["w5_S"]["joint_per_window_nats"] is None
    assert math.isfinite(rows["w5_J"]["joint_nats"])
    header, srows = read_csv(os.path.join(w["out"], "ann_parameter_sets.csv"))
    s5 = [r for r in srows if r[0] == "w5_S"][0]
    assert s5[header.index("joint_nats")] == "-inf", s5[header.index("joint_nats")]
    assert s5[header.index("joint_per_window_nats")] == "-inf"
    assert float(s5[header.index("joint_nats")]) == -math.inf
    # every other number of the row is the CSV's, exactly
    for col, cell in zip(header, s5):
        if col in ("joint_nats", "joint_per_window_nats", "set_id", "kind", "condition",
                   "reliability"):
            continue
        assert float(cell) == rows["w5_S"][col], (col, cell, rows["w5_S"][col])
    with open(os.path.join(w["out"], "ann_parameter_sets.json")) as fh:
        raw = fh.read()
    assert "NaN" not in raw and "Infinity" not in raw
    # a non-finite number that escaped the mapping fails loudly
    try:
        LV._strict_json_text({"x": float("nan")})
    except ValueError:
        pass
    else:
        raise AssertionError("allow_nan=False did not refuse a NaN")
    assert LV._strict({"a": [1.0, float("-inf"), np.float32("nan")], "b": "nan"}) == \
        {"a": [1.0, None, None], "b": "nan"}
    # posterior_wells.csv: well 20 summarised, its J and S cells empty
    _, wr = read_csv(os.path.join(w["out"], "posterior_wells.csv"))
    w20 = [r for r in wr if r[0] == "20"]
    assert len(w20) == P and all(r[14] == "" and r[15] == "" for r in w20)
    assert all(np.isfinite(float(x)) for r in w20 for x in r[8:14])
    assert all(r[14] != "" and r[15] != "" for r in wr if r[0] != "20")
    assert len(wr) == 6 * P
    # a non-finite draw of a clean window is still a refusal
    msg = _refuses({"nan_draw_well": 8}, "a NaN draw")
    assert "draw of a clean window is not finite" in msg, msg


def test_convergence():
    raise unittest.SkipTest("no discretisation: selection, affine and exp maps, quantiles")


def test_invariants():
    """J_w(u_J) >= J_w(u_S) (u_S is a candidate); S's density is the maximum
    over its well's clean draws and its candidate rank is 0; q05 <= q50 <= q95;
    the physical values of J and S lie in their boxes."""
    w = world()
    rows = dict((r["set_id"], r) for r in w["doc"]["rows"])
    for z, _js in w["shards"]:
        for wl in sorted(set(z["well"].tolist())):
            sel = (z["well"] == wl) & ~z["contaminated"]
            if not sel.any():
                continue
            j, s = rows["w%d_J" % wl], rows["w%d_S" % wl]
            assert j["joint_nats"] >= s["joint_nats"]
            assert s["logq_own_nats"] == float(z["logq_draws"][sel].max())
            assert s["cand_rank"] == 0
            assert j["n_windows"] == s["n_windows"] == int(sel.sum())
    _, wr = read_csv(os.path.join(w["out"], "posterior_wells.csv"))
    for r in wr:
        q = [float(x) for x in r[8:11]]
        assert q[0] <= q[1] <= q[2], r
        k = AXES.index(r[4])
        lo, hi = BOUNDS[k]
        box = (np.exp([lo, hi]) if LOG_AXES[k] else np.array([lo, hi]))
        for x in [float(r[14]), float(r[15])] + q:
            assert box[0] <= x <= box[1], (r[4], x, box)


def test_contract():
    """Exit 0 with the pass line through the command line (the ignored
    arguments accepted); the three files; the json keys; the table sizes."""
    w = build_world()
    code, out, err = cli("--config", "x.json", "--eval-config", "y.json",
                         "--look-config", w["look"], "--control-cls", CONTROL)
    assert code == 0, (code, out, err[-1000:])
    line = out.strip().splitlines()[-1]
    assert line == ("LOOK VECTORS OK: 12 set(s) of 6 well(s) (2 control, flagged), 37-D "
                    "vectors from 12 iteration file(s)"), line
    for f in ("ann_parameter_sets.csv", "ann_parameter_sets.json", "posterior_wells.csv"):
        assert os.path.getsize(os.path.join(w["out"], f)) > 0, f
    assert not [f for f in os.listdir(w["out"]) if f.endswith(".tmp")]
    doc = strict_load(os.path.join(w["out"], "ann_parameter_sets.json"))   # strict JSON (F3)
    for key in ("schema", "rows", "columns", "units", "log_axes", "cols", "s", "campaign_root",
                "manifests", "iter_files", "control_cls", "coordinate_note", "shards"):
        assert key in doc, key
    assert doc["schema"] == "linddup_ann_sets/1"
    assert doc["coordinate_note"] == ("J is the MAP among candidates in the unit box, uniform "
                                      "in the ANN coordinate t")
    assert doc["control_cls"] == CONTROL and doc["campaign_root"] == w["camp"]
    assert len(doc["manifests"]) == 2 and len(doc["iter_files"]) == 12
    # amendment 1: axes = the shards'; log_axes a sublist of axes.names in its order
    assert doc["axes"] == {"names": AXES, "bounds": BOUNDS.tolist()}, doc["axes"]
    assert doc["log_axes"] == [a for a, m in zip(AXES, LOG_AXES) if m]
    assert "Sigma" not in doc["log_axes"] and "conn_prob" not in doc["log_axes"]
    assert doc["s"]["conn_prob"] is None
    assert [s["shard"] for s in doc["shards"]] == [0, 1]
    assert all(len(s["npz_sha256"]) == 64 and len(s["json_sha256"]) == 64 for s in doc["shards"])
    _, wr = read_csv(os.path.join(w["out"], "posterior_wells.csv"))
    assert len(wr) == 6 * P
    for r in wr:
        assert all(np.isfinite(float(x)) for x in r[8:16])
    with open(os.path.join(w["out"], "ann_parameter_sets.csv"), "rb") as fh:
        raw = fh.read()
    assert b"\r" not in raw and max(raw) < 128


def test_determinism():
    """The same inputs twice: byte-identical CSVs; the json equal."""
    w = build_world()
    outs = []
    for _ in range(2):
        code, out, _ = cli("--look-config", w["look"], "--control-cls", CONTROL)
        assert code == 0, out
        blobs = {}
        for f in ("ann_parameter_sets.csv", "posterior_wells.csv", "ann_parameter_sets.json"):
            with open(os.path.join(w["out"], f), "rb") as fh:
                blobs[f] = fh.read()
        outs.append(blobs)
    assert outs[0] == outs[1]


def test_edge_cases():
    """A well without a clean window; a missing shard; shards that disagree;
    bad arguments (exit 2); a control class with no well; the order of the
    iteration files and the cap of 4 per topology folder."""
    w = world()
    assert w["doc"]["wells_without_windows"] == [21]
    assert any("[21]" in t for t in w["logs"]), w["logs"]
    assert not [r for r in w["doc"]["rows"] if r["well"] == 21]
    assert [r for r in w["doc"]["rows"] if r["well"] == 5][0]["n_windows"] == 2
    _refuses({"missing_shard": 1}, "missing shard")
    msg = _refuses({"K_of": {1: K + 1}}, "shards disagree on K")
    assert "disagree on K" in msg, msg
    code, out, err = cli("--look-config", w["look"])
    assert code == 2, (code, out, err)
    code, out, err = cli("--look-config", w["look"], "--control-cls", "control")
    assert code == 2, (code, out, err)
    # a control class of no window: a refusal (amendment 1, D-254)
    msg = _refuses(None, "control class of no window", control_cls=7)
    assert "--control-cls 7" in msg and "[0, 1, 2]" in msg, msg
    # a control class whose windows are all contaminated: no control set, a warning
    w2 = build_world(mutate={"cls_of_21": 9})
    code, out, _ = cli("--look-config", w2["look"], "--control-cls", 9)
    assert code == 0 and "WARNING: no set of class 9 (--control-cls)" in out, out
    assert "(0 control, flagged)" in out.strip().splitlines()[-1]
    # iteration files: sorted sweeps, topologies and files; at most 4 per topology
    _, it5 = LV.ann_files(w["camp"], 5)
    rel = [os.path.relpath(p, w["camp"]) for p in it5]
    assert rel == ["sweep_0000/topo_00000/iter_00000.json", "sweep_0000/topo_00000/iter_00001.json",
                   "sweep_0000/topo_00000/iter_00002.json", "sweep_0000/topo_00001/iter_00000.json",
                   "sweep_0000/topo_00001/iter_00001.json"], rel
    root = _tmpdir()
    for t in range(2):
        for i in range(6):
            _write_json(os.path.join(root, "sweep_0", "topo_%d" % t, "iter_%05d.json" % i), {})
    _write_json(os.path.join(root, "sweep_0", "manifest.json"), {})
    _, its = LV.ann_files(root, 24)
    assert [os.path.relpath(p, root) for p in its] == (
        ["sweep_0/topo_0/iter_%05d.json" % i for i in range(4)]
        + ["sweep_0/topo_1/iter_%05d.json" % i for i in range(4)])
    # no manifest at all
    root2 = _tmpdir()
    os.makedirs(os.path.join(root2, "sweep_0"))
    try:
        LV.ann_files(root2, 24)
    except LC.LookRefuse as exc:
        assert "manifest" in str(exc)
    else:
        raise AssertionError("no manifest: no refusal")
    # a contract-breaking shard: cand_u that is not draws[cand_win, cand_draw]
    w3 = build_world()
    npz_path, _ = LC.sample_paths(w3["cfg"], 0)
    d = dict(np.load(npz_path))
    d["cand_u"] = d["cand_u"].copy()
    d["cand_u"][0, 0] += np.float32(0.01)
    with open(npz_path, "wb") as fh:
        np.savez(fh, **d)
    code, out, _ = cli("--look-config", w3["look"], "--control-cls", CONTROL)
    assert code == 3 and "cand_u" in out, out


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
