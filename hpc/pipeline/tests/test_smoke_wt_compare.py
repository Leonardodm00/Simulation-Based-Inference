"""Smoke test for the window test's comparison -- Block W4 in specs/LINDDUP_WINDOW_TEST.md.

Adapt this file for one algorithm: replace every EDIT marker and every
NotImplementedError. A check that does not apply is not deleted; make it
raise unittest.SkipTest("<reason>") so the summary shows why it was skipped.
Until a check is adapted it is reported as TODO and the run fails, so an
unadapted copy can never pass.

Checks, from the strongest oracle to the weakest
    test_known_answer   analytic or tabulated solution
    test_reference      independent implementation (library function, or
                        brute force on a tiny input)
    test_convergence    discretisations only: observed order p in
                        e(h) ~ C * h**p, where e(h) is the error at step h
    test_invariants     conservation laws, symmetries, bounds, normalisation
    test_contract       output shapes, dtypes and finiteness
    test_determinism    identical output for an identical seed
    test_edge_cases     degenerate or boundary inputs named in the spec

Run
    python hpc/pipeline/tests/test_smoke_wt_compare.py
        Prints the environment and a PASS / FAIL / ERROR / TODO / SKIP table,
        then the full message of every failure. Exit code 1 if any check
        failed, errored or is still TODO.
    python -m pytest hpc/pipeline/tests/test_smoke_wt_compare.py -q
        The same checks through pytest (TODO checks show up as failures).

Debug
    A failed check_close() saves both arrays to
        tests/smoke/artifacts/<check name>.npz
    Inspect it with
        d = np.load("tests/smoke/artifacts/<check name>.npz")
        diff = d["actual"] - d["expected"]
        np.unravel_index(np.argmax(np.abs(diff)), diff.shape)

Add a check
    Define a function test_<something>() with no arguments that raises
    AssertionError on failure; the runner below and pytest both pick it up.

Keep this file pure ASCII (no Greek letters, dashes or arrows outside ASCII)
so it survives transfer to the cluster.
"""
from __future__ import annotations

import importlib.metadata
import platform
import re
import sys
import time
import traceback
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal  # noqa: F401

import contextlib
import io
import json
import os
import shutil
import tempfile

import pandas as pd

HERE_T = Path(__file__).resolve().parent
WT_DIR = HERE_T.parent / "projects" / "linddup" / "window_test"
sys.path.insert(0, str(WT_DIR))
import wt_common as WC  # noqa: E402
import wt_compare as WCMP  # noqa: E402

WC.use_sbi()
import ev_gate  # noqa: E402

REAL_EVAL = HERE_T.parent / "projects" / "linddup" / "linddup_rec_eval.json"

SEED = 12345
REPORT_PACKAGES = ("numpy", "scipy", "pandas")
ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"
_SAVED_ARTIFACTS = []  # files written by check_close during this run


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
    """Least-squares slope p of log e(h) = log C + p * log h.

    h: step sizes (any order); err: positive errors e(h) at those steps.
    """
    h = np.asarray(h, dtype=float)
    err = np.asarray(err, dtype=float)
    if np.any(err <= 0.0):
        raise ValueError("observed_order needs strictly positive errors")
    slope, _intercept = np.polyfit(np.log(h), np.log(err), 1)
    return float(slope)


# ---------------------------------------------------------------- checks ---

M, DZ, NAX = 3, 4, 8
AXES = ["Sigma", "tauA", "Omega_d", "g_ampa", "g_nmda", "delta_gA"]
NAMES = AXES + ["extra1", "extra2"]
FACTORS = [0.25, 0.5, 1, 2, 4]
ALPHA = 0.05
_SIM = {}


def sim_sets(rng=None):
    """A synthetic evaluation sample: gate_role (n_sim,), z_idx, z (M, n_z, DZ)."""
    if "v" in _SIM:
        return _SIM["v"]
    rng = make_rng(7)
    n_sim = 500
    role = np.zeros(n_sim, dtype=np.int8)
    role[:80] = ev_gate.ROLE_REF
    role[80:200] = ev_gate.ROLE_RANK
    role[200:340] = ev_gate.ROLE_NULL
    role[340:380] = ev_gate.ROLE_CHECK
    z_idx = np.sort(rng.choice(n_sim, size=450, replace=False)).astype(np.int64)
    z = rng.normal(size=(M, z_idx.size, DZ)).astype(np.float32)
    _SIM["v"] = (role, z_idx, z)
    return _SIM["v"]


def direct_gate(test):
    role, z_idx, z = sim_sets()
    rz = role[z_idx]
    return ev_gate.gate(z[:, rz == ev_gate.ROLE_REF], z[:, rz == ev_gate.ROLE_RANK],
                        z[:, rz == ev_gate.ROLE_NULL], test, FACTORS)


def make_ids(n_wells=4, n_sub=3, n_win=6):
    w, c, s, k = [], [], [], []
    for wi in range(n_wells):
        for si in range(n_sub):
            for ki in range(n_win):
                w.append(10 + wi), c.append(0 if wi % 2 == 0 else 1)
                s.append(si), k.append(ki)
    return {"well": np.array(w), "cls": np.array(c), "subregion": np.array(s),
            "window_idx": np.array(k)}


def test_known_answer():
    sets = WCMP.gate_sets(*sim_sets())
    # (b) test windows equal to rows of the null set: the null's own p-values
    #     p_i = (1 + #{T_null >= T_i}) / (1 + N_null), from ev_gate's T_null
    z_null = sets[2]
    out = ev_gate.gate(*sets, z_null[:, :15], FACTORS)
    g = WCMP.gate_windows(sets, z_null[:, :15], FACTORS, ALPHA)
    Tn = out["T_null"]
    expected = (1.0 + (Tn[None, :] >= g["T"][:, None]).sum(axis=1)) / (1.0 + Tn.size)
    check_close("null_p", g["p"], expected, rtol=1e-12)
    check_close("null_T", g["T"], Tn[:15], rtol=1e-9)  # float64 recomputation of the same rows
    # windows far from the reference are flagged: p = 1 / (1 + N_null) < alpha
    far = np.full((M, 6, DZ), 50.0)
    gf = WCMP.gate_windows(sets, far, FACTORS, ALPHA)
    assert gf["flag"].all(), gf
    check_close("far_p", gf["p"], np.full(6, 1.0 / (1 + sets[2].shape[1])), rtol=1e-12)
    # (c) scale test: z^v = z^R -> d = delta = 0; a shift of norm D_m -> d = 1
    ids = make_ids()
    n = len(ids["well"])
    rng = make_rng(3)
    zr = rng.normal(size=(M, n, DZ))
    med = rng.uniform(size=(n, len(AXES)))
    ref = {"ids": ids, "z": zr, "medians": med}
    t0 = WCMP.scale_table(ref, {"ids": ids, "z": zr.copy(), "medians": med.copy()}, AXES, 0)
    assert np.all(t0[[c for c in t0.columns if c.startswith("d")]].to_numpy() == 0.0), t0
    D = WCMP.embedding_scale(zr)
    u = np.zeros(DZ)
    u[1] = 1.0
    zv = zr + D[:, None, None] * u[None, None, :]
    t1 = WCMP.scale_table(ref, {"ids": ids, "z": zv, "medians": med + 0.1}, AXES, 0)
    check_close("d_one", t1["d_q50"], np.ones(3), rtol=1e-12)   # norm of D_m * u is D_m: float64 roundoff
    check_close("delta_tenth", t1["delta_q50"], np.full(3, 0.1), rtol=1e-9)
    # (d) agreement: windows with identical draws give s = 0
    flat = np.tile(rng.uniform(size=(1, len(AXES))), (n, 1))
    wtab = WCMP.well_table(ids, {"T": np.zeros(n), "flag": np.zeros(n, bool)}, flat, AXES)
    # float64 roundoff of the mean of 18 equal values: s ~ 1e-17, so atol 1e-15
    assert (wtab["s_mean"].abs() < 1e-15).all() and wtab["n"].min() == 18, wtab


def test_reference():
    # (a) gate_windows equals a direct ev_gate.gate call with the role-selected sets
    role, z_idx, z = sim_sets()
    rng = make_rng(5)
    test = rng.normal(size=(M, 40, DZ)) * 1.3 + 0.2
    sets = WCMP.gate_sets(role, z_idx, z)
    g = WCMP.gate_windows(sets, test, FACTORS, ALPHA)
    d = direct_gate(test)
    check_close("gate_T", g["T"], d["T"], rtol=1e-12)
    check_close("gate_p", g["p"], d["p"], rtol=1e-12)
    assert_array_equal(g["flag"], d["p"] < ALPHA)
    rz = role[z_idx]
    for name, r, got in zip(("ref", "rank", "null"), (1, 2, 3), sets):
        assert_array_equal(got, z[:, rz == r])
    # brute force: well_table and scale_table by loops
    ids = make_ids()
    n = len(ids["well"])
    T = rng.uniform(size=n)
    flag = T > 0.6
    med = rng.uniform(size=(n, len(AXES)))
    wt_ = WCMP.well_table(ids, {"T": T, "flag": flag}, med, AXES)
    for _, row in wt_.iterrows():
        sel = ids["well"] == row["well"]
        assert row["n"] == sel.sum() and row["n_flagged"] == flag[sel].sum()
        check_close("mean_T", row["mean_T"], T[sel].mean(), rtol=1e-12)
        s = np.array([np.std(med[sel, j], ddof=1) for j in range(len(AXES))])
        check_close("s_axes", [row["s_" + a] for a in AXES], s, rtol=1e-10)
        check_close("s_mean", row["s_mean"], s.mean(), rtol=1e-12)
    ct = WCMP.condition_table(wt_.assign(variant="V"), 0)
    for cond, cl in (("control", 0), ("DUP", 1)):
        sub = wt_[wt_["cls"] == cl]
        r = ct[ct["condition"] == cond].iloc[0]
        assert r["n_wells"] == len(sub) and r["n_windows"] == sub["n"].sum()
        check_close("cond_share", r["share_flagged"], sub["n_flagged"].sum() / sub["n"].sum(), rtol=1e-12)
        check_close("cond_agree", r["agree_mean"], np.median(sub["s_mean"]), rtol=1e-12)
        check_close("cond_T", r["median_mean_T"], np.median(sub["mean_T"]), rtol=1e-12)
        check_close("cond_agree_Sigma", r["agree_Sigma"], np.median(sub["s_Sigma"]), rtol=1e-12)
    # (C5) brute force on a random scaled variant, with D_m by an explicit double loop
    zr = rng.normal(size=(M, n, DZ))
    zv = zr + 0.3 * rng.normal(size=(M, n, DZ))
    mv = med + 0.05 * rng.normal(size=med.shape)
    D = np.array([np.median([np.linalg.norm(zr[m, i] - zr[m, j])
                             for i in range(n) for j in range(i + 1, n)]) for m in range(M)])
    d = np.array([np.mean([np.linalg.norm(zv[m, i] - zr[m, i]) / D[m] for m in range(M)])
                  for i in range(n)])
    delta = np.abs(mv - med).mean(axis=1)
    rows = WCMP.scale_rows({"ids": ids, "z": zr, "medians": med},
                           {"ids": ids, "z": zv, "medians": mv}, AXES)
    check_close("ref_d", rows["d"], d, rtol=1e-10)
    check_close("ref_delta", rows["delta"], delta, rtol=1e-12)
    t = WCMP.scale_table({"ids": ids, "z": zr, "medians": med, "flag": flag},
                         {"ids": ids, "z": zv, "medians": mv, "flag": ~flag}, AXES, 0)
    a = t[t["condition"] == "all"].iloc[0]
    check_close("q50_d", a["d_q50"], np.percentile(d, 50), rtol=1e-12)
    check_close("q95_delta", a["delta_q95"], np.percentile(delta, 95), rtol=1e-12)
    check_close("flag_change", a["share_flagged_change"], (~flag).mean() - flag.mean(), rtol=1e-12)


def test_convergence():
    raise unittest.SkipTest("not a discretisation")


def test_invariants():
    # (e) rows matched on (well, subregion, window_idx) whatever their order
    rng = make_rng(11)
    ids = make_ids()
    n = len(ids["well"])
    zr = rng.normal(size=(M, n, DZ))
    zv = zr + 0.2 * rng.normal(size=zr.shape)
    med = rng.uniform(size=(n, len(AXES)))
    mv = med + 0.1 * rng.uniform(size=med.shape)
    ref = {"ids": ids, "z": zr, "medians": med}
    base = WCMP.scale_rows(ref, {"ids": ids, "z": zv, "medians": mv}, AXES)
    perm = rng.permutation(n)
    shuf = {"ids": {k: v[perm] for k, v in ids.items()}, "z": zv[:, perm], "medians": mv[perm]}
    got = WCMP.scale_rows(ref, shuf, AXES)
    a = base.sort_values(list(WCMP.KEYS)).reset_index(drop=True)
    b = got.sort_values(list(WCMP.KEYS)).reset_index(drop=True)
    check_close("perm_d", b["d"], a["d"], rtol=1e-12)
    check_close("perm_delta", b["delta"], a["delta"], rtol=1e-12)
    # an unmatched row is dropped, not mis-paired
    drop = {"ids": {k: v[5:] for k, v in ids.items()}, "z": zv[:, 5:], "medians": mv[5:]}
    assert len(WCMP.scale_rows(ref, drop, AXES)) == n - 5
    # the gate is invariant to the order of the test windows
    sets = WCMP.gate_sets(*sim_sets())
    test = rng.normal(size=(M, 30, DZ))
    p1 = WCMP.gate_windows(sets, test, FACTORS, ALPHA)["p"]
    pp = rng.permutation(30)
    p2 = WCMP.gate_windows(sets, test[:, pp], FACTORS, ALPHA)["p"]
    check_close("gate_perm", p2, p1[pp], rtol=1e-12)


def _write_look(root, k, ids, z, draws, names=NAMES):
    d = Path(root) / "samples"
    d.mkdir(parents=True, exist_ok=True)
    np.savez(d / ("look_sample_s%d.npz" % k), draws=draws.astype(np.float32),
             z=z.astype(np.float32), **ids)
    with open(d / ("look_sample_s%d.json" % k), "w") as fh:
        json.dump({"axes": {"names": names, "bounds": None}}, fh)


def _write_variant(root, ids, z, draws, n_shards=2):
    wells = np.unique(ids["well"])
    for k in range(n_shards):
        sel = np.isin(ids["well"], wells[k::n_shards])
        _write_look(root, k, {a: v[sel] for a, v in ids.items()}, z[:, sel], draws[sel])


def make_cohort(tmp, skip=(), nan_in=None, n_shards=2):
    """eval config, sim npz, base look config, looks for baseline, R, E,
    R_x0p5, R_x2 and a wt_config pointing at them; returns (wt path, truth)."""
    tmp = Path(tmp)
    rng = make_rng(21)
    role, z_idx, z = sim_sets()
    np.savez(tmp / "sim.npz", gate_role=role, z_idx=z_idx, z=z)
    shutil.copy(REAL_EVAL, tmp / "eval.json")
    with open(tmp / "look_base.json", "w") as fh:
        json.dump({"n_shards": 3}, fh)
    ids = make_ids()
    n = len(ids["well"])
    zR = rng.normal(size=(M, n, DZ)) * 1.2
    drawsR = rng.uniform(size=(n, 20, NAX))
    truth = {"ids": ids, "zR": zR, "drawsR": drawsR}
    cfg = json.load(open(WT_DIR / "wt_config.json"))
    cfg["look_n_shards"] = n_shards
    cfg.update(eval_config=str(tmp / "eval.json"), eval_sim_npz=str(tmp / "sim.npz"),
               base_look_config=str(tmp / "look_base.json"),
               baseline_look_root=str(tmp / "baseline"), out_root=str(tmp / "out"),
               raw_root=str(tmp), recordings_map=str(tmp / "map.csv"))
    wtp = tmp / "wt.json"
    with open(wtp, "w") as fh:
        json.dump(cfg, fh)
    wt = WC.load(str(wtp))
    bids = make_ids(n_wells=5, n_sub=9, n_win=6)
    nb = len(bids["well"])
    _write_variant(tmp / "baseline", bids, rng.normal(size=(M, nb, DZ)),
                   rng.uniform(size=(nb, 20, NAX)), n_shards=3)
    for v in ("R", "E", "R_x0p5", "R_x2"):
        if v in skip:
            continue
        zv = zR if v == "R" else zR + 0.1 * rng.normal(size=zR.shape)
        dv = drawsR if v == "R" else np.clip(drawsR + 0.02 * rng.normal(size=drawsR.shape), 0, 1)
        if v == nan_in:
            dv = dv.copy()
            dv[3, 5, 1] = np.nan                     # one non-finite draw on a readable axis
        # rows in a variant's own order (reversed): the matching must not rely on it
        _write_variant(WC.variant_paths(wt, v)["look_root"], {a: x[::-1] for a, x in ids.items()},
                       zv[:, ::-1], dv[::-1], n_shards=wt["look_n_shards"])
    return str(wtp), truth, len(bids["well"])


def run_main(args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = WCMP.main(args)
    return rc, buf.getvalue()


def test_contract():
    # end to end on a synthetic cohort: files, last line, columns, shapes
    tmp = tempfile.mkdtemp(prefix="wtcmp_")
    try:
        wtp, truth, nb = make_cohort(tmp)
        rc, out = run_main(["--wt-config", wtp])
        assert rc == 0, out
        assert out.strip().splitlines()[-1] == "WT COMPARE OK", out
        assert "expected 760 of 1620" in out, out
        cdir = Path(tmp) / "out" / "compare"
        for f in ("windows_baseline.csv", "windows_R.csv", "windows_E.csv", "windows_R_x0p5.csv",
                  "windows_R_x2.csv", "wells.csv", "conditions.csv", "scale.csv", "SUMMARY.md"):
            assert (cdir / f).is_file(), f
        win = pd.read_csv(cdir / "windows_R.csv")
        n = len(truth["ids"]["well"])
        assert len(win) == n and np.isfinite(win[["T", "p"]].to_numpy()).all()
        assert win["flag"].dtype == bool and set(win.columns) >= {"well", "cls", "subregion", "window_idx", "T", "p", "flag", "mu_Sigma"}
        # the gate's p of R equals a direct call on its own embeddings, matched by key
        # (the file's order is the shards' order, not the truth's)
        pd_ = direct_gate(truth["zR"].astype(np.float32))["p"]
        tk = pd.DataFrame(dict(truth["ids"]))
        tk["p_direct"] = pd_
        tk["mu_direct"] = np.median(truth["drawsR"][:, :, 1].astype(np.float32), axis=1)
        mm = win.merge(tk, on=["well", "subregion", "window_idx"])
        assert len(mm) == n
        check_close("file_p", mm["p"], mm["p_direct"], rtol=1e-9)
        # mu on the file is the median of the draws on the axis
        check_close("file_mu", mm["mu_tauA"], mm["mu_direct"], rtol=1e-6)
        wells = pd.read_csv(cdir / "wells.csv")
        assert set(wells["variant"]) == {"baseline", "R", "E", "R_x0p5", "R_x2"}
        cond = pd.read_csv(cdir / "conditions.csv")
        assert set(cond["condition"]) == {"control", "DUP"} and len(cond) == 10
        sc = pd.read_csv(cdir / "scale.csv")
        assert set(sc["variant"]) == {"R_x0p5", "R_x2"} and len(sc) == 6
        assert (sc.loc[sc["condition"] == "all", "n_matched"] == n).all()
        md = (cdir / "SUMMARY.md").read_text()
        assert "Baseline flagged" in md and "760" in md and "## Scale test (C5)" in md
        assert all(ord(ch) < 128 for ch in md)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_determinism():
    tmp = tempfile.mkdtemp(prefix="wtcmp_")
    try:
        wtp, _, _ = make_cohort(tmp)
        run_main(["--wt-config", wtp])
        a = (Path(tmp) / "out" / "compare" / "scale.csv").read_text()
        run_main(["--wt-config", wtp])
        b = (Path(tmp) / "out" / "compare" / "scale.csv").read_text()
        assert a == b
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_edge_cases():
    # (f) a missing variant is named and skipped; the baseline's count is printed
    tmp = tempfile.mkdtemp(prefix="wtcmp_")
    try:
        wtp, _, nb = make_cohort(tmp, skip=("E", "R_x2"))
        rc, out = run_main(["--wt-config", wtp])
        assert rc == 0, out
        assert "SKIPPED variant E" in out and "SKIPPED variant R_x2" in out, out
        assert "baseline flagged: %d" % 0 in out or "baseline flagged:" in out
        assert "of %d windows (expected 760 of 1620)" % nb in out, out
        assert out.strip().splitlines()[-1] == "WT COMPARE OK"
        assert not (Path(tmp) / "out" / "compare" / "windows_E.csv").exists()
        md = (Path(tmp) / "out" / "compare" / "SUMMARY.md").read_text()
        assert "Skipped" in md and "E (" in md
        sc = pd.read_csv(Path(tmp) / "out" / "compare" / "scale.csv")
        assert set(sc["variant"]) == {"R_x0p5"}
        # --variants naming only a missing one: refused, exit 3
        rc, out = run_main(["--wt-config", wtp, "--variants", "E"])
        assert rc == 3 and out.strip().splitlines()[-1].startswith("REFUSED"), out
        # an unknown variant: refused
        rc, out = run_main(["--wt-config", wtp, "--variants", "Z"])
        assert rc == 3, out
        # bad arguments: exit 2
        with contextlib.redirect_stderr(io.StringIO()):
            assert WCMP.main([]) == 2
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # amendment 2: a non-finite draw is a refusal naming the variant, exit 3, nothing written
    tmp = tempfile.mkdtemp(prefix="wtcmp_")
    try:
        wtp, _, _ = make_cohort(tmp, nan_in="E")
        rc, out = run_main(["--wt-config", wtp])
        assert rc == 3, out
        assert out.strip().splitlines()[-1] == "REFUSED: E: 1 window(s) with a non-finite posterior median", out
        assert "WT COMPARE OK" not in out
        assert not (Path(tmp) / "out" / "compare" / "conditions.csv").exists()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # amendment 2: a one-window well is left out of the medians and counted
    ids1 = make_ids(n_wells=4, n_sub=1, n_win=6)
    keep = ~((ids1["well"] == 11) & (ids1["window_idx"] > 0))     # well 11 (cls 1): one window
    ids1 = {k: v[keep] for k, v in ids1.items()}
    n1 = len(ids1["well"])
    med1 = np.random.default_rng(4).uniform(size=(n1, len(AXES)))
    w1 = WCMP.well_table(ids1, {"T": np.ones(n1), "flag": np.zeros(n1, bool)}, med1, AXES)
    assert np.isnan(w1.loc[w1["well"] == 11, "s_mean"]).all()
    c1 = WCMP.condition_table(w1.assign(variant="V"), 0)
    dup = c1[c1["condition"] == "DUP"].iloc[0]
    sub = w1[w1["well"] == 13]
    assert dup["n_wells"] == 2 and dup["n_wells_used"] == 1 and dup["n_windows"] == 7, dup
    check_close("dup_agree", dup["agree_mean"], sub["s_mean"].iloc[0], rtol=1e-12)
    assert c1[c1["condition"] == "control"].iloc[0]["n_wells_used"] == 2
    # a NaN median handed to well_table propagates (never skipped)
    med_nan = med1.copy()
    med_nan[0, 2] = np.nan
    w2 = WCMP.well_table(ids1, {"T": np.ones(n1), "flag": np.zeros(n1, bool)}, med_nan, AXES)
    assert np.isnan(w2.loc[w2["well"] == 10, "s_Omega_d"]).all() and np.isnan(w2.loc[w2["well"] == 10, "s_mean"]).all()
    # a well of one window: s is NaN, not an error
    ids = {"well": np.array([1, 2, 2]), "cls": np.array([0, 1, 1]),
           "subregion": np.zeros(3, int), "window_idx": np.array([0, 0, 1])}
    w = WCMP.well_table(ids, {"T": np.ones(3), "flag": np.array([True, False, False])},
                        np.random.default_rng(0).uniform(size=(3, 6)), AXES)
    assert np.isnan(w.loc[w["well"] == 1, "s_mean"]).all() and np.isfinite(w.loc[w["well"] == 2, "s_mean"]).all()
    # no matching window: ValueError
    ids2 = dict(ids, well=ids["well"] + 100)
    z = np.zeros((M, 3, DZ))
    try:
        WCMP.scale_rows({"ids": ids, "z": z, "medians": np.zeros((3, 6))},
                        {"ids": ids2, "z": z, "medians": np.zeros((3, 6))}, AXES)
    except ValueError:
        pass
    else:
        raise AssertionError("no match must raise")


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
