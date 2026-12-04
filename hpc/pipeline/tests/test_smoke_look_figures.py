"""Smoke test for look_figures -- Block L3 in specs/LINDDUP_FIRST_LOOK.md
(D-252): the three figures of LindDUP's first look and FIGURES.md.

Inputs are synthetic and built from the contract alone: block L1's shards
(npz and json, every key of the L1 table) and block L2's posterior_wells.csv,
ann_parameter_sets.csv (the L2 entry's columns, in order) and
ann_parameter_sets.json (its `axes` and `log_axes`, amendment 1, D-254),
written in a temporary out_root with a look_config.json that
look_common.load accepts.
The case: p = 4 axes (two log, two linear), M = 3 members, d_z = 5, 6 wells
of 3 windows (classes 0, 1, 2; class 0 the control), 2 shards, 7 reference
rows on shard 0; one window of well 13 and every window of well 15
contaminated (well 15 has no posterior and no vectors).

Test doubles (printed in the environment line when used):
    look_vectors.to_coord, look_vectors.to_physical: block L2's (E5) and
        (E6). While look_vectors.py is a stub (NotImplementedError) the names
        imported by look_figures are replaced by _to_coord / _to_physical
        below, which implement (E5)-(E6) exactly as the spec states; once
        block L2 is merged its functions are used.

Checks (the entry's oracles)
    test_known_answer   G3: a log axis panel's y limits are exp(lo), exp(hi)
                        within 1e-9 relative, scale "log" (figures 2 and 3);
                        a linear one's lo, hi, scale "linear"
    test_reference      G2: the coordinates drawn for every member equal
                        scikit-learn's PCA on the pooled array built here,
                        up to sign per component; the explained variance in
                        the axis labels
    test_convergence    skipped: not a discretisation
    test_invariants     G4: one legend per figure, naming "control
                        (unreliable, D-171)"; the values drawn are the CSVs'
    test_missing_vectors  amendment 2 (D-254): a well without S, one
                        without J (empty CSV cells, missing rows) and one
                        with neither: exit 0, the vectors that exist drawn,
                        no NaN marker, every well's bar kept
    test_contract       G1: both formats of every figure, non-empty, at 200
                        dpi; FIGURES.md lists 3 figures; the pass line; exit 0
    test_determinism    two runs give byte-identical PNGs (seeded jitter)
    test_edge_cases     G5: exit 3 with REFUSE and nothing written when
                        posterior_wells.csv is missing; likewise for a
                        missing shard or L2 file, a control class matching
                        no window, a CSV contradicting the control class,
                        and (amendment 1) a name in log_axes that is not an
                        axis or json axes that differ from the shards';
                        exit 2 on bad arguments

Run
    python3 hpc/pipeline/tests/test_smoke_look_figures.py
        Prints the environment and a PASS / FAIL / ERROR / TODO / SKIP table,
        then the full message of every failure. Exit code 1 if any check
        failed, errored or is still TODO. LOOK_FIG_KEEP=<new dir> builds
        test_contract's case there and keeps it, figures included.
    python3 -m pytest hpc/pipeline/tests/test_smoke_look_figures.py -q
        The same checks through pytest.

Debug
    A failed check_close() saves both arrays to
        hpc/pipeline/tests/artifacts/<check name>.npz

Keep this file pure ASCII so it survives transfer to the cluster.
"""
from __future__ import annotations

import atexit
import contextlib
import csv
import importlib.metadata
import io
import json
import math
import os
import platform
import re
import shutil
import sys
import tempfile
import time
import traceback
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal  # noqa: F401

_HERE = Path(__file__).resolve().parent
_LOOK = _HERE.parent / "projects" / "linddup" / "first_look"
if str(_LOOK) not in sys.path:
    sys.path.insert(0, str(_LOOK))

import look_common as LC  # noqa: E402
import look_figures as LF  # noqa: E402

SEED = 5252  # the look's seed (look_config.json); the PCA's random_state and the jitter's
REPORT_PACKAGES = ("numpy", "scipy", "matplotlib", "scikit-learn")
ARTIFACT_DIR = _HERE / "artifacts"
_SAVED_ARTIFACTS = []  # files written by check_close during this run

# ---------------------------------------------------------------- the case
NAMES = ["gbarA", "Sigma", "tau_d", "conn_prob"]
UNITS = ["nS", "mV", "ms", "1"]
LOG_MASK = np.array([True, False, True, False])
BOUNDS = np.array([[math.log(0.01), math.log(10.0)], [6.0, 12.0],
                   [math.log(1.0), math.log(100.0)], [0.05, 0.3]])
M, D_Z, N_POST, K, N_SHARDS, N_DIMS = 3, 5, 6, 2, 2, 5
WELLS = [10, 11, 12, 13, 14, 15]
WELL_CLS = {10: 0, 11: 0, 12: 1, 13: 1, 14: 2, 15: 2}
WELL_BATCH = {10: 0, 11: 1, 12: 0, 13: 1, 14: 0, 15: 1}
N_WIN = 3
N_REF = 7
CONTROL = 0


# ---------------------------------------------------------------- doubles

def _to_coord(u, bounds):
    """(E5): t_k = lo_k + u_k (hi_k - lo_k)."""
    u = np.asarray(u, dtype=np.float64)
    b = np.asarray(bounds, dtype=np.float64)
    return b[:, 0] + u * (b[:, 1] - b[:, 0])


def _to_physical(t, log_mask):
    """(E6): v_k = exp(t_k) on a log axis, t_k on a linear one."""
    t = np.asarray(t, dtype=np.float64)
    return np.where(np.asarray(log_mask, dtype=bool), np.exp(t), t)


DOUBLES = []


def _install_doubles():
    try:
        LF.to_coord(np.zeros((1, 1)), np.array([[0.0, 1.0]]))
    except NotImplementedError:
        LF.to_coord = _to_coord
        DOUBLES.append("to_coord")
    try:
        LF.to_physical(np.zeros((1, 1)), np.array([False]))
    except NotImplementedError:
        LF.to_physical = _to_physical
        DOUBLES.append("to_physical")


_install_doubles()


# --------------------------------------------------------------- helpers ---

def make_rng(seed: int = SEED) -> np.random.Generator:
    """Fresh generator, to be passed explicitly to the code under test."""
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
    """Least-squares slope p of log e(h) = log C + p * log h."""
    h = np.asarray(h, dtype=float)
    err = np.asarray(err, dtype=float)
    if np.any(err <= 0.0):
        raise ValueError("observed_order needs strictly positive errors")
    slope, _intercept = np.polyfit(np.log(h), np.log(err), 1)
    return float(slope)


_TMP = []


def _tmpdir():
    d = tempfile.mkdtemp(prefix="look_l3_")
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)


atexit.register(_cleanup)


def _phys(u):
    return _to_physical(_to_coord(u, BOUNDS), LOG_MASK)


def _san(unit):
    return re.sub(r"[^A-Za-z0-9]", "_", unit)


def build_case(root, written_control=CONTROL, missing=None):
    """Writes look_config.json, the shards and block L2's CSVs under root;
    returns the case (paths and the arrays the oracles need, in bank
    order). `written_control` is the control class L2's CSVs were written
    with; `missing` {well: "J" | "S" | "JS"} the vectors a well lacks
    (amendment 2, D-254): an empty J or S cell in posterior_wells.csv and no
    row of that kind in ann_parameter_sets.csv; NaN in the case's `vals`."""
    missing = missing or {}
    rng = make_rng(SEED)
    out_root = os.path.join(root, "out")
    cfg_path = os.path.join(root, "look_config.json")
    cfg = {"ensemble": "A1:A1", "bank": None, "out_root": out_root, "seed": SEED,
           "n_post": N_POST, "batch_rows": 4, "candidates_per_window": K, "oracle_rows": 8,
           "oracle_tol": 0.01, "sim_ref_max_rows": 12, "sim_ref_rows_per_network": 3,
           "n_shards": N_SHARDS,
           "ann": {"campaign_root": os.path.join(root, "campaign"), "n_iter_files": 4},
           "jobs": {"queue": "q", "sample": {"ncpus": 2, "mem": "1gb", "walltime": "00:10:00"},
                    "finish": {"ncpus": 1, "mem": "1gb", "walltime": "00:10:00"}}}
    with open(cfg_path, "w") as fh:
        json.dump(cfg, fh)
    # the real bank, in bank order: window i of every well, then window i + 1
    well = np.array([w for i in range(N_WIN) for w in WELLS], dtype=np.int64)
    widx = np.array([i for i in range(N_WIN) for _w in WELLS], dtype=np.int64)
    n = well.size
    rows = np.arange(n, dtype=np.int64)
    cls = np.array([WELL_CLS[w] for w in well], dtype=np.int64)
    batch = np.array([WELL_BATCH[w] for w in well], dtype=np.int64)
    cont = np.zeros(n, dtype=bool)
    cont[(well == 13) & (widx == 1)] = True
    cont[well == 15] = True
    z = (rng.normal(size=(M, n, D_Z)) + 1.5 * cls[None, :, None]
         * rng.normal(size=(M, 1, D_Z))).astype(np.float32)
    z_sim_all = rng.normal(size=(M, N_REF, D_Z)).astype(np.float32)
    draws = rng.uniform(0.02, 0.98, size=(n, N_POST, len(NAMES))).astype(np.float32)
    logq = rng.normal(size=(n, N_POST)).astype(np.float32)
    shard_of = LC.shard_of_wells(well, N_SHARDS)
    sdir = os.path.join(out_root, "samples")
    os.makedirs(sdir)
    for k in range(N_SHARDS):
        sel = np.array([shard_of[int(w)] == k for w in well])
        idx = np.flatnonzero(sel)
        cw, cwin, cdraw, crank = [], [], [], []
        for w in sorted(set(well[idx].tolist())):
            for j, i in enumerate(idx):
                if well[i] != w or cont[i]:
                    continue
                o = np.argsort(-logq[i], kind="stable")[:K]
                for r, d in enumerate(o):
                    cw.append(w)
                    cwin.append(j)
                    cdraw.append(int(d))
                    crank.append(r)
        cw, cwin = np.array(cw, dtype=np.int64), np.array(cwin, dtype=np.int64)
        cdraw, crank = np.array(cdraw, dtype=np.int64), np.array(crank, dtype=np.int64)
        nref = N_REF if k == 0 else 0
        arr = {"rows": rows[idx], "cls": cls[idx], "donor": well[idx] + 100, "well": well[idx],
               "batch": batch[idx], "subregion": np.zeros(idx.size, dtype=np.int64),
               "window_idx": widx[idx], "rep_group": np.zeros(idx.size, dtype=np.int64),
               "contaminated": cont[idx], "draws": draws[idx],
               "draw_member": np.repeat(np.arange(M), N_POST // M).astype(np.int64),
               "logq_draws": logq[idx], "z": z[:, idx],
               "cand_well": cw, "cand_win": cwin, "cand_draw": cdraw, "cand_rank": crank,
               "cand_u": draws[idx][cwin, cdraw].reshape(-1, len(NAMES)),
               "cand_joint": rng.normal(size=cw.size).astype(np.float64),
               "cand_nwin": np.array([np.sum((well[idx] == w) & ~cont[idx]) for w in cw],
                                     dtype=np.int64),
               "sim_rows": np.arange(nref, dtype=np.int64),
               "sim_donor": np.arange(nref, dtype=np.int64) // 3,
               "sim_u": rng.uniform(size=(nref, len(NAMES))),
               "z_sim": z_sim_all[:, :nref] if k == 0 else np.zeros((M, 0, D_Z), np.float32)}
        npz, jsn = LC.sample_paths(cfg, k)
        LC.write_npz_atomic(npz, arr)
        wells_k = sorted(set(well[idx].tolist()))
        js = {"schema": "linddup_look_sample/1", "ensemble": "A1:A1", "bank": "real",
              "shard": k, "n_shards": N_SHARDS, "wells": wells_k, "M": M, "n_post": N_POST,
              "p": len(NAMES), "K": K, "axes": {"names": NAMES, "bounds": BOUNDS.tolist()},
              "members": [{"m": m} for m in range(M)],
              "oracle": {"max_abs_nats": [0.0] * M, "mean_abs_nats": [0.0] * M, "rows": 8,
                         "tol": 0.01},
              "seed": SEED, "seeds": [SEED + k], "n": int(idx.size), "n_c": int(cw.size),
              "n_ref": nref,
              "wells_without_windows": [w for w in wells_k if not np.any((well == w) & ~cont)],
              "config": "cfg.json", "config_sha256": "0" * 64, "eval_config": "ecfg.json",
              "look_config": cfg_path, "seconds": 1.0, "ncpus": 2}
        LC.write_json_atomic(jsn, js)
    # block L2's CSVs (values: the pooled draws' quantiles over I_w, J the
    # highest-logq draw of the first window, S the highest over I_w -- any
    # consistent values do for the figures)
    adir = os.path.join(out_root, "ann")
    os.makedirs(adir)
    good = [w for w in WELLS if np.any((well == w) & ~cont)]
    pw_rows, set_rows, vals = [], [], {}
    for w in good:
        I = np.flatnonzero((well == w) & ~cont)
        pooled = draws[I].reshape(-1, len(NAMES)).astype(np.float64)
        uq = np.quantile(pooled, [0.05, 0.5, 0.95], axis=0)
        i0, d0 = I[0], int(np.argmax(logq[I[0]]))
        uJ = draws[i0, d0].astype(np.float64)
        flat = int(np.argmax(logq[I].ravel()))
        uS = draws[I[flat // N_POST], flat % N_POST].astype(np.float64)
        q, vJ, vS = _phys(uq), _phys(uJ), _phys(uS)
        lack = missing.get(w, "")
        if "J" in lack:
            vJ = np.full(len(NAMES), np.nan)
        if "S" in lack:
            vS = np.full(len(NAMES), np.nan)
        cond = "control" if WELL_CLS[w] == written_control else "DUP"
        vals[w] = {"q05": q[0], "q50": q[1], "q95": q[2], "J": vJ, "S": vS, "cls": WELL_CLS[w]}

        def cell(x):
            return "" if not np.isfinite(x) else repr(float(x))
        for k_ in range(len(NAMES)):
            pw_rows.append([w, WELL_CLS[w], cond, WELL_BATCH[w], NAMES[k_], UNITS[k_], I.size,
                            pooled.shape[0]]
                           + [cell(x) for x in (q[0, k_], q[1, k_], q[2, k_], uq[0, k_],
                                                uq[1, k_], uq[2, k_], vJ[k_], vS[k_])])
        for kind, u, v in (("J", uJ, vJ), ("S", uS, vS)):
            if kind in lack:
                continue
            rel = "unreliable: control wells bad (D-171)" if cond == "control" else "ok"
            set_rows.append(["w%d_%s" % (w, kind), kind, w, WELL_CLS[w], cond, rel,
                             WELL_BATCH[w], I.size, int(rows[I[0]]), 0, 0, 0, repr(0.5),
                             repr(-3.0), repr(-1.0)]
                            + [repr(float(x)) for x in u] + [repr(float(x)) for x in v]
                            + [repr(0.0)] * N_DIMS + [repr(1.0)] * N_DIMS)
    with open(os.path.join(adir, "posterior_wells.csv"), "w", newline="") as fh:
        wr = csv.writer(fh, lineterminator="\n")
        wr.writerow(LF.PW_COLUMNS)
        wr.writerows(pw_rows)
    head = (list(LF.SET_FIXED) + ["u_" + s for s in NAMES]
            + ["%s_%s" % (s, _san(u)) for s, u in zip(NAMES, UNITS)]
            + ["theta37_%d" % i for i in range(N_DIMS)] + ["params37_%d" % i for i in range(N_DIMS)])
    with open(os.path.join(adir, "ann_parameter_sets.csv"), "w", newline="") as fh:
        wr = csv.writer(fh, lineterminator="\n")
        wr.writerow(head)
        wr.writerows(set_rows)
    js = {"schema": "linddup_ann_sets/1", "rows": [dict(zip(head, r)) for r in set_rows],
          "columns": head, "units": UNITS,
          "log_axes": [n for n, lg in zip(NAMES, LOG_MASK) if lg],
          "axes": {"names": NAMES, "bounds": BOUNDS.tolist()},
          "cols": dict((n, k) for k, n in enumerate(NAMES[:-1])),
          "s": [1.0] * (len(NAMES) - 1) + [None], "campaign_root": cfg["ann"]["campaign_root"],
          "manifests": [], "iter_files": [], "control_cls": written_control,
          "mode_note": "J is the MAP among candidates in the unit box, uniform in the ANN "
                       "coordinate t", "shards": []}
    LC.write_json_atomic(os.path.join(adir, "ann_parameter_sets.json"), js)
    return {"root": root, "cfg_path": cfg_path, "cfg": LC.load(cfg_path), "out_root": out_root,
            "fdir": os.path.join(out_root, "figures"), "rows": rows, "cls": cls, "well": well,
            "cont": cont, "z": z, "z_sim": z_sim_all, "good": good, "vals": vals}


_CASE = {}


def case():
    """One case shared by the checks that only read it."""
    if not _CASE:
        _CASE.update(build_case(_tmpdir()))
    return _CASE


def run_main(argv):
    """look_figures.main in this process (so the doubles apply); returns
    (exit code, stdout)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = LF.main(argv)
    return code, buf.getvalue()


def drawn(c):
    """The three figures as drawn for case c: ({name: figure}, the inputs)."""
    inp = LF.load_inputs(c["cfg"], CONTROL)
    return dict((name, fig) for name, fig, _cap in LF.draw_all(inp, c["cfg"], CONTROL)), inp


def _close(figs):
    import matplotlib.pyplot as plt
    for f in figs.values():
        plt.close(f)


def _coll(ax, label):
    hits = [cl for cl in ax.collections if cl.get_label() == label]
    assert len(hits) == 1, "%d collections labelled %r" % (len(hits), label)
    return np.asarray(hits[0].get_offsets(), dtype=np.float64)


def _files(d):
    return sorted(os.listdir(d)) if os.path.isdir(d) else []


# ---------------------------------------------------------------- checks ---

def test_known_answer():
    # G3: the box's physical ends are exp(lo), exp(hi) on a log axis and lo,
    # hi on a linear one, computed here with math.exp from the bounds the
    # shards carry. 1e-9 relative: the entry's tolerance (lo + 1 * (hi - lo)
    # can differ from hi by one ulp).
    c = case()
    figs, _inp = drawn(c)
    try:
        for name in ("look_posteriors_wells", "look_vectors_by_condition"):
            axs = [ax for ax in figs[name].axes if ax.get_visible()]
            assert len(axs) == len(NAMES), (name, len(axs))
            for k, ax in enumerate(axs):
                assert ax.get_title() == NAMES[k], (name, k, ax.get_title())
                lo, hi = BOUNDS[k]
                if LOG_MASK[k]:
                    assert ax.get_yscale() == "log", (name, k, ax.get_yscale())
                    want = (math.exp(lo), math.exp(hi))
                else:
                    assert ax.get_yscale() == "linear", (name, k, ax.get_yscale())
                    want = (lo, hi)
                check_close("G3 %s axis %s ylim" % (name, NAMES[k]), ax.get_ylim(), want,
                            rtol=1e-9)
            # the table's gbarA box: 0.01 to 10 nS
            check_close("G3 %s gbarA box" % name, axs[0].get_ylim(), (0.01, 10.0), rtol=1e-9)
    finally:
        _close(figs)


def test_reference():
    # G2: scikit-learn's PCA (2 components, random_state the look's seed) on
    # the pooled array built here -- the 7 reference rows, then the 18
    # windows in bank order -- equals the coordinates drawn, per member, up
    # to the sign of each component. Same float64 input to the same LAPACK
    # call, so agreement is to roundoff: 1e-9 of the coordinates' scale.
    from sklearn.decomposition import PCA
    c = case()
    figs, _inp = drawn(c)
    try:
        axs = [ax for ax in figs["look_emb_pca"].axes if ax.get_visible()]
        assert len(axs) == M, len(axs)
        cond = np.where(c["cls"] == CONTROL, 0, 1)
        for m, ax in enumerate(axs):
            pooled = np.concatenate([c["z_sim"][m], c["z"][m]]).astype(np.float64)
            pca = PCA(n_components=2, random_state=SEED).fit(pooled)
            want = pca.transform(pooled)
            ref, win = want[:N_REF], want[N_REF:]
            got = np.concatenate([_coll(ax, "D_sim, held-out reference rows"),
                                  _coll(ax, LF.CONTROL_LABEL), _coll(ax, "DUP")])
            exp = np.concatenate([ref, win[cond == 0], win[cond == 1]])
            sign = np.sign(np.sum(got * exp, axis=0))
            assert np.all(sign != 0), sign
            scale = float(np.max(np.abs(exp)))
            check_close("G2 member %d" % m, got * sign, exp, rtol=0, atol=1e-9 * scale)
            ring = _coll(ax, "contaminated window")
            check_close("G2 member %d ring" % m, ring * sign, win[c["cont"]], rtol=0,
                        atol=1e-9 * scale)
            evr = pca.explained_variance_ratio_
            assert ax.get_xlabel() == "PC 1 (%.0f %%)" % (100 * evr[0]), ax.get_xlabel()
            assert ax.get_ylabel() == "PC 2 (%.0f %%)" % (100 * evr[1]), ax.get_ylabel()
    finally:
        _close(figs)


def test_convergence():
    raise unittest.SkipTest("not a discretisation: figures of block L1's and L2's outputs")


def test_invariants():
    # G4: one legend per figure (a figure legend, no axes legend) naming the
    # control "control (unreliable, D-171)". Then the values drawn are the
    # CSVs' exactly (offsets stored as float64): figure 2's medians and J,
    # figure 3's J and S, with x within the jitter of their column.
    c = case()
    figs, _inp = drawn(c)
    try:
        for name, fig in figs.items():
            assert len(fig.legends) == 1, (name, len(fig.legends))
            assert all(ax.get_legend() is None for ax in fig.axes), name
            texts = [t.get_text() for t in fig.legends[0].get_texts()]
            assert LF.CONTROL_LABEL in texts, (name, texts)
            assert "DUP" in texts, (name, texts)
        good = c["good"]
        v = c["vals"]
        # figure 2: per axis, the medians (q50 collections are unlabelled:
        # the n-th and (n+1)-th of the panel, control then DUP) and J
        axs = [ax for ax in figs["look_posteriors_wells"].axes if ax.get_visible()]
        ctrl = [w for w in good if WELL_CLS[w] == CONTROL]
        dup = [w for w in good if WELL_CLS[w] != CONTROL]
        order = (sorted(ctrl, key=lambda w: (WELL_BATCH[w], w))
                 + sorted(dup, key=lambda w: (WELL_BATCH[w], w)))
        for k, ax in enumerate(axs):
            pcs = [cl for cl in ax.collections if type(cl).__name__ == "PathCollection"
                   and cl.get_label().startswith("_")]
            q50 = np.concatenate([np.asarray(pcs[0].get_offsets())[:, 1],
                                  np.asarray(pcs[1].get_offsets())[:, 1]])
            assert_array_equal(q50, [v[w]["q50"][k] for w in order])
            assert_array_equal(np.asarray(pcs[2].get_offsets())[:, 1], [v[w]["J"][k] for w in order])
            assert_array_equal(np.asarray(pcs[3].get_offsets())[:, 1], [v[w]["S"][k] for w in order])
        # figure 3: J filled and S open, by condition, wells ascending
        axs = [ax for ax in figs["look_vectors_by_condition"].axes if ax.get_visible()]
        for k, ax in enumerate(axs):
            pcs = [cl for cl in ax.collections if type(cl).__name__ == "PathCollection"
                   and cl.get_label().startswith("_")]
            assert len(pcs) == 4, len(pcs)
            for j, (ws, kind, x0) in enumerate(((ctrl, "J", 0.0), (ctrl, "S", 1.0),
                                                (dup, "J", 3.0), (dup, "S", 4.0))):
                off = np.asarray(pcs[j].get_offsets())
                assert_array_equal(off[:, 1], [v[w][kind][k] for w in ws])
                assert np.all(np.abs(off[:, 0] - x0) <= LF.JITTER), (kind, off[:, 0])
    finally:
        _close(figs)


def test_missing_vectors():
    # Amendment 2 (D-254): a well may lack J or S. Control well 11 has no S,
    # DUP well 12 no J, DUP well 14 neither: empty cells in
    # posterior_wells.csv, no row of that kind in ann_parameter_sets.csv
    # (well 14 none at all). The run succeeds; figure 2 keeps every well's
    # bar and median and draws J and S where they exist; figure 3 draws the
    # vectors that exist (well 14 not at all); no marker is NaN.
    lack = {11: "S", 12: "J", 14: "JS"}
    c = build_case(_tmpdir(), missing=lack)
    code, out = run_main(["--look-config", c["cfg_path"], "--control-cls", str(CONTROL)])
    assert code == 0, (code, out)
    assert out.strip().splitlines()[-1] == "LOOK FIGURES OK: 3 figure(s)", out
    assert "5 well(s) with posteriors, 3 with J, 3 with S" in out, out
    inp = LF.load_inputs(c["cfg"], CONTROL)
    assert_array_equal(inp["sets"]["wells"], [10, 11, 12, 13])
    figs = dict((n, f) for n, f, _c in LF.draw_all(inp, c["cfg"], CONTROL))
    try:
        v, good = c["vals"], c["good"]
        ctrl = [w for w in good if WELL_CLS[w] == CONTROL]
        dup = [w for w in good if WELL_CLS[w] != CONTROL]
        order = (sorted(ctrl, key=lambda w: (WELL_BATCH[w], w))
                 + sorted(dup, key=lambda w: (WELL_BATCH[w], w)))
        axs = [ax for ax in figs["look_posteriors_wells"].axes if ax.get_visible()]
        for k, ax in enumerate(axs):
            pcs = [cl for cl in ax.collections if type(cl).__name__ == "PathCollection"
                   and cl.get_label().startswith("_")]
            q50 = np.concatenate([np.asarray(pcs[0].get_offsets())[:, 1],
                                  np.asarray(pcs[1].get_offsets())[:, 1]])
            assert_array_equal(q50, [v[w]["q50"][k] for w in order])
            for j, kind in ((2, "J"), (3, "S")):
                off = np.asarray(pcs[j].get_offsets())[:, 1]
                want = [v[w][kind][k] for w in order if kind not in lack.get(w, "")]
                assert np.all(np.isfinite(off)), (kind, off)
                assert_array_equal(off, want)
        axs = [ax for ax in figs["look_vectors_by_condition"].axes if ax.get_visible()]
        for k, ax in enumerate(axs):
            pcs = [cl for cl in ax.collections if type(cl).__name__ == "PathCollection"
                   and cl.get_label().startswith("_")]
            assert len(pcs) == 4, len(pcs)
            for j, (ws, kind) in enumerate(((ctrl, "J"), (ctrl, "S"), (dup, "J"), (dup, "S"))):
                off = np.asarray(pcs[j].get_offsets())
                want = [v[w][kind][k] for w in ws if kind not in lack.get(w, "")]
                assert np.all(np.isfinite(off)), (kind, off)
                assert_array_equal(off[:, 1], want)
        for name, fig in figs.items():
            texts = [t.get_text() for t in fig.legends[0].get_texts()]
            assert LF.CONTROL_LABEL in texts, (name, texts)
    finally:
        _close(figs)


def test_contract():
    # G1: every figure in both formats, non-empty, the PNG at 200 dpi;
    # FIGURES.md lists 3 figures (one line each: file, caption); the pass
    # line, exit 0; no .tmp left; run's return value.
    from PIL import Image
    keep = os.environ.get("LOOK_FIG_KEEP")
    if keep:
        os.makedirs(keep)               # a new folder: an existing one is an error
    c = build_case(keep or _tmpdir())
    code, out = run_main(["--look-config", c["cfg_path"], "--control-cls", str(CONTROL),
                          "--config", "ignored.json", "--eval-config", "ignored.json"])
    assert code == 0, (code, out)
    last = out.strip().splitlines()[-1]
    assert last == "LOOK FIGURES OK: 3 figure(s)", last
    for name in LF.FIGURES:
        for fmt in ("png", "pdf"):
            p = os.path.join(c["fdir"], "%s.%s" % (name, fmt))
            assert os.path.isfile(p) and os.path.getsize(p) > 0, p
        with Image.open(os.path.join(c["fdir"], name + ".png")) as im:
            dpi = im.info.get("dpi")
        assert dpi is not None and abs(dpi[0] - 200) < 0.5, dpi
    assert not [f for f in _files(c["fdir"]) if f.endswith(".tmp")], _files(c["fdir"])
    md = open(os.path.join(c["fdir"], "FIGURES.md")).read()
    items = [ln for ln in md.splitlines() if ln.startswith("- `")]
    assert len(items) == 3, items
    for ln, name in zip(items, LF.FIGURES):
        assert ln.startswith("- `%s.{png,pdf}`: " % name) and ln.endswith("."), ln
    assert all(ord(ch) < 128 for ch in md), "FIGURES.md is not ASCII"
    idx = LF.run(c["cfg_path"], CONTROL, log=lambda t: None)
    assert [n for n, _c in idx] == list(LF.FIGURES), idx
    assert all(isinstance(cap, str) and cap for _n, cap in idx), idx


def test_determinism():
    # Two runs on one input: byte-identical PNGs (the jitter is seeded with
    # the look's seed; the PCA has no randomness at this size).
    c = build_case(_tmpdir())
    shots = []
    for _ in range(2):
        code, out = run_main(["--look-config", c["cfg_path"], "--control-cls", str(CONTROL)])
        assert code == 0, (code, out)
        shots.append(dict((n, open(os.path.join(c["fdir"], n + ".png"), "rb").read())
                          for n in LF.FIGURES))
    for n in LF.FIGURES:
        assert shots[0][n] == shots[1][n], "%s.png differs between two runs" % n


def test_edge_cases():
    base = ["--control-cls", str(CONTROL)]

    def refused(c, argv, what):
        code, out = run_main(["--look-config", c["cfg_path"]] + argv)
        assert code == LC.EXIT_REFUSE, (what, code, out)
        assert out.strip().splitlines()[-1].startswith("REFUSE: "), (what, out)
        assert _files(c["fdir"]) == [], (what, _files(c["fdir"]))
        return out

    # G5: posterior_wells.csv missing
    c = build_case(_tmpdir())
    os.remove(os.path.join(c["out_root"], "ann", "posterior_wells.csv"))
    out = refused(c, base, "G5")
    assert "posterior_wells.csv" in out, out
    # a missing shard, ann_parameter_sets.csv missing
    c = build_case(_tmpdir())
    os.remove(LC.sample_paths(c["cfg"], 1)[0])
    refused(c, base, "shard 1 absent")
    for f in ("ann_parameter_sets.csv", "ann_parameter_sets.json"):
        c = build_case(_tmpdir())
        os.remove(os.path.join(c["out_root"], "ann", f))
        out = refused(c, base, f + " absent")
        assert f in out, out
    # amendment 1 (D-254): a name in log_axes that is not an axis; the json's
    # axes differing from the shards' (one bound moved by 1e-6, a name
    # changed)
    def edit_json(c, fn):
        p = os.path.join(c["out_root"], "ann", "ann_parameter_sets.json")
        j = json.load(open(p))
        fn(j)
        LC.write_json_atomic(p, j)

    c = build_case(_tmpdir())
    edit_json(c, lambda j: j["log_axes"].append("tau_x"))
    out = refused(c, base, "log_axes names a non-axis")
    assert "tau_x" in out, out

    def move_bound(j):
        j["axes"]["bounds"][1][1] += 1e-6

    def rename(j):
        j["axes"]["names"][2] = "tau_x"
    for what, fn in (("a bound moved by 1e-6", move_bound), ("an axis renamed", rename)):
        c = build_case(_tmpdir())
        edit_json(c, fn)
        out = refused(c, base, "json axes: " + what)
        assert "differ from the shards'" in out, (what, out)
    # the log mask is read from the json: with log_axes empty every panel is
    # linear (the y scale follows log_axes, not anything else)
    c = build_case(_tmpdir())
    edit_json(c, lambda j: j.__setitem__("log_axes", []))
    inp = LF.load_inputs(c["cfg"], CONTROL)
    assert not inp["log_mask"].any(), inp["log_mask"]
    check_close("linear box with log_axes empty", inp["box"], BOUNDS, rtol=1e-12)
    # a control class that matches no window; the CSVs written with another
    # control class than the one given
    c = case()
    refused(c, ["--control-cls", "7"], "control class 7")
    c = build_case(_tmpdir(), written_control=1)
    refused(c, base, "CSV written with control class 1")
    # bad arguments: exit 2
    for argv in (["--look-config", case()["cfg_path"]],
                 ["--look-config", case()["cfg_path"], "--control-cls", "x"],
                 ["--control-cls", "0"]):
        with contextlib.redirect_stderr(io.StringIO()):
            code, _out = run_main(argv)
        assert code == LC.EXIT_ARGS, (argv, code)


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
    print("-- test doubles used: %s" % (", ".join(DOUBLES) or "none"))
    for path in _SAVED_ARTIFACTS:
        print(f"-- arrays from a failed comparison: {path}")
    _cleanup()
    failed = counts["FAIL"] + counts["ERROR"] + counts["TODO"]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
