"""Smoke test for pc_figures -- Block N5 in specs/POSTERIOR_CHECKS.md sec. 5
(D-285): the figures of the posterior checks, drawn from the files of blocks
N2 (marginals/), N3 (conditional/) and N4 (cross/).

Inputs are built by this file from the contract alone, in temporary folders:
a minimal valid look configuration (the shape of pc_fixture._look_config;
pc_fixture is not imported: it needs torch), a checks configuration, and
synthetic files in the formats of N2 (marginals.json, marginals_hist.npz,
marginals_nodes.csv, marginals_pairs.csv), N3 (cond_<slug>.npz, .csv, .json)
and N4 (cross_<A>__vs__<B>.npz, .csv, .json). No torch, no networks. 3 nodes
(a window, a well, a group), 2 pairs, p 4 axes, M 2 members, 10 bins; the
group is unreliable (ESS below ess_min).

Checks (the entry's oracles NF1-NF4, and the legibility rules)
    test_contract          NF1 the file names, non-empty PNGs that PIL opens,
                               figures.json (schema, names, sha256, strict
                               JSON), the pass line, exit 0; exit 2 on bad args
    test_drawn_marginals   NF2 the mixtures' step values, the members' steps,
                               the medians' x, the panel titles (W1, P(A>B))
    test_drawn_contraction NF2 the bars' heights, the members' dots, the y range;
                               13 nodes split into contraction.png and _2
    test_drawn_conditional NF2 the two heat maps' arrays (NaN masked), the
                               colour scale -1..1, the paired bars' heights
    test_drawn_cross       NF2 the curves' x and y, the titles' delta +- sd,
                               the figure title's support mean and minimum
    test_skipping          NF3 absent N3 / N4 files: those figures skipped and
                               named (log, json); no marginals: a refusal
    test_unreliable        NF4 the note appears exactly when a node is
                               unreliable; determinism of names and drawn data
    test_legibility        every visible panel has axis labels; a legend on
                               every panel with two series; text >= 7 pt; no
                               text outside the saved image
    test_refusals          malformed inputs (a wrong shape, a wrong schema, a
                               node not in the marginals): REFUSE, exit 3,
                               nothing written

Run
    python3 hpc/pipeline/tests/test_smoke_pc_figures.py
        Prints the environment and a PASS / FAIL / ERROR / TODO / SKIP table,
        then the full message of every failure. Exit code 1 if any check
        failed, errored or is still TODO.

Keep this file pure ASCII so it survives transfer to the cluster.
"""
from __future__ import annotations

import atexit
import csv
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

_HERE = os.path.dirname(os.path.abspath(__file__))
PC_DIR = os.path.abspath(os.path.join(_HERE, "..", "posterior_checks"))
if PC_DIR not in sys.path:
    sys.path.insert(0, PC_DIR)

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import pc_common as PC  # noqa: E402
import pc_figures as PF  # noqa: E402

SCRIPT = os.path.join(PC_DIR, "pc_figures.py")
SEED = 2855
REPORT_PACKAGES = ("numpy", "matplotlib", "Pillow")

AXES = ["g_na", "tau_m", "w_exc", "rate_in"]
BOUNDS = [[0.0, 2.0], [1.0, 3.0], [-1.0, 1.0], [0.0, 5.0]]
P, M, BINS = len(AXES), 2, 10
G1, S = 12, 5
WIN, WELL, GROUP = "window:row=5", "well:well=3", "group:cls=1"
NODES = [WIN, WELL, GROUP]
PAIRS = [[WIN, WELL], [WELL, GROUP]]
ESS = {WIN: 400.0, WELL: 120.0, GROUP: 3.5}      # GROUP below ess_min (5)
ESS_MIN = 5.0
LEVELS = [{"name": "well", "by": ["well"]}, {"name": "group", "by": ["cls"]}]
QUANT = [0.05, 0.5, 0.95]

_TMP = []


def _tmpdir():
    d = tempfile.mkdtemp(prefix="smoke_pc_figures_")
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


def _write_csv(path, cols, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow([_cell(r[c]) for c in cols])


def _cell(v):
    """The contract's CSV cells: repr floats, nan, True / False."""
    if isinstance(v, (bool, np.bool_)):
        return "True" if v else "False"
    if isinstance(v, (float, np.floating)):
        return repr(float(v))
    return "" if v is None else str(v)


def _look_config(d):
    """A minimal valid look configuration (the shape of pc_fixture's)."""
    cfg = {"ensemble": "S-A1:A1", "bank": None, "out_root": os.path.join(d, "look_out"),
           "seed": 11, "n_post": 40, "batch_rows": 5, "candidates_per_window": 3,
           "oracle_rows": 8, "oracle_tol": 2e-3, "sim_ref_max_rows": 12,
           "sim_ref_rows_per_network": 3, "n_shards": 2,
           "ann": {"campaign_root": os.path.join(d, "no_campaign"), "n_iter_files": 1},
           "jobs": {"queue": "test",
                    "sample": {"ncpus": 2, "mem": "2gb", "walltime": "00:10:00"},
                    "finish": {"ncpus": 1, "mem": "1gb", "walltime": "00:10:00"}}}
    path = os.path.join(d, "look_config.json")
    _write_json(path, cfg)
    return path


def _axes_js():
    return {"names": AXES, "bounds": BOUNDS, "log_axes": None, "units": None}


def build_world(nodes=None, pairs=None, ess=None, member_repeat=True, cond=True, cross=True,
                seed=SEED):
    """A checks configuration with N2's files (always) and N3's / N4's files
    (when asked); returns a dict with the paths and every array written."""
    nodes = list(NODES if nodes is None else nodes)
    pairs = [list(p) for p in (PAIRS if pairs is None else pairs)]
    ess = dict(ESS if ess is None else ess)
    rng = np.random.default_rng(seed)
    d = _tmpdir()
    checks = os.path.join(d, "checks.json")
    _write_json(checks, {"look_config": _look_config(d), "out_root": os.path.join(d, "out"),
                         "levels": LEVELS, "nodes": nodes, "pairs": pairs,
                         "exclude_flagged": False, "eval_sim_npz": None, "physical": None,
                         "ess_min": ESS_MIN, "max_pool": 20000, "max_points": 4096,
                         "marginals": {"bins": BINS, "quantiles": QUANT,
                                       "member_repeat": member_repeat},
                         "conditional": {"grid": 6, "n_points": S, "grid_1d": G1,
                                         "member_repeat": False, "seed": 0},
                         "cross": {"grid_1d": G1, "n_ref": S, "seed": 0}})
    cfg = PC.load(checks)
    pth = PC.paths(cfg)
    n = len(nodes)
    # ---- N2
    hist = rng.dirichlet(np.ones(BINS), size=(n, M + 1, P)).astype(np.float32)
    med = rng.uniform(0.1, 0.9, size=(n, M + 1, P))
    if not member_repeat:
        hist[:, 1:] = np.nan
        med[:, 1:] = np.nan
    edges = np.linspace(0.0, 1.0, BINS + 1)
    contr = rng.uniform(-0.2, 0.95, size=(n, M + 1, P))
    if not member_repeat:
        contr[:, 1:] = np.nan
    w1 = rng.uniform(0.0, 0.5, size=(len(pairs), P))
    pgt = rng.uniform(0.0, 1.0, size=(len(pairs), P))
    PC.write_npz_atomic(os.path.join(pth["marginals"], "marginals_hist.npz"),
                        {"hist": hist, "edges": edges, "median_u": med})
    ncols = ["node", "level", "member", "axis", "n_used", "N", "ess", "reliable", "mean_u",
             "var_u", "contraction", "q5_u", "q50_u", "q95_u", "q5_t", "q50_t", "q95_t"]
    rows = []
    for i, lab in enumerate(nodes):
        sets = [-1] + (list(range(M)) if member_repeat else [])
        for m in sets:
            for k, a in enumerate(AXES):
                rows.append({"node": lab, "level": lab.split(":")[0], "member": m, "axis": a,
                             "n_used": 2, "N": 160, "ess": ess[lab],
                             "reliable": ess[lab] >= ESS_MIN, "mean_u": 0.5, "var_u": 0.05,
                             "contraction": contr[i, m + 1, k], "q5_u": 0.1,
                             "q50_u": med[i, m + 1, k], "q95_u": 0.9, "q5_t": 0.1,
                             "q50_t": 0.5, "q95_t": 0.9})
    _write_csv(os.path.join(pth["marginals"], "marginals_nodes.csv"), ncols, rows)
    pcols = ["a", "b", "member", "axis", "ess_a", "ess_b", "reliable", "dmed_u", "w1_u",
             "overlap", "p_a_gt_b", "dmed_t", "w1_t", "dmed_v", "w1_v", "unit", "sign_agree",
             "w1_u_member_min", "w1_u_member_max"]
    rows = []
    for j, (a, b) in enumerate(pairs):
        sets = [-1] + (list(range(M)) if member_repeat else [])
        for m in sets:
            for k, ax in enumerate(AXES):
                mix = m == -1
                rows.append({"a": a, "b": b, "member": m, "axis": ax, "ess_a": ess[a],
                             "ess_b": ess[b], "reliable": min(ess[a], ess[b]) >= ESS_MIN,
                             "dmed_u": 0.01, "w1_u": w1[j, k] if mix else 0.77,
                             "overlap": 0.5, "p_a_gt_b": pgt[j, k] if mix else 0.123,
                             "dmed_t": 0.02, "w1_t": 0.1, "dmed_v": None, "w1_v": None,
                             "unit": None, "sign_agree": M if (mix and member_repeat) else None,
                             "w1_u_member_min": 0.1 if (mix and member_repeat) else None,
                             "w1_u_member_max": 0.2 if (mix and member_repeat) else None})
    _write_csv(os.path.join(pth["marginals"], "marginals_pairs.csv"), pcols, rows)
    _write_json(os.path.join(pth["marginals"], "marginals.json"), {
        "schema": "posterior_checks_marginals/1", "nodes": nodes, "pairs": pairs,
        "axes": _axes_js(), "M": M, "bins": BINS, "quantiles": QUANT,
        "member_repeat": member_repeat, "ess_min": ESS_MIN,
        "unreliable_nodes": [lab for lab in nodes if ess[lab] < ESS_MIN],
        "node_files": {}, "checks": checks, "seconds": 0.1})
    W = {"checks": checks, "cfg": cfg, "paths": pth, "nodes": nodes, "pairs": pairs, "ess": ess,
         "hist": hist, "median": med, "edges": edges, "contraction": contr, "w1": w1,
         "pgt": pgt, "member_repeat": member_repeat, "cond": {}, "cross": {}}
    # ---- N3
    for lab in (nodes if cond else []):
        a = rng.uniform(-1, 1, size=(P, P))
        rm = ((a + a.T) / 2).astype(np.float32)
        np.fill_diagonal(rm, 1.0)
        b = rng.uniform(-1, 1, size=(P, P))
        rho = ((b + b.T) / 2).astype(np.float32)
        np.fill_diagonal(rho, 1.0)
        rho[0, 2] = rho[2, 0] = np.nan                          # an undefined pair
        msd = rng.uniform(0.05, 0.25, size=P).astype(np.float32)
        csd = (msd * rng.uniform(0.2, 1.0, size=P)).astype(np.float32)
        base = os.path.join(pth["conditional"], "cond_" + PC.slug(lab))
        rr = np.repeat(rho[None], S, axis=0)
        PC.write_npz_atomic(base + ".npz", {
            "ref_idx": np.arange(S, dtype=np.int64), "ref_u": rng.uniform(size=(S, P)),
            "rho": rr, "rho_mean": rho, "rho_sd": np.zeros((P, P), np.float32),
            "rho_n": np.full((P, P), S, np.int64), "r_marginal": rm,
            "cond_mean": np.full((S, P), 0.5, np.float32),
            "cond_sd": np.repeat(csd[None], S, axis=0), "cond_sd_mean": csd, "marg_sd": msd})
        _write_csv(base + ".csv", ["axis_j", "axis_k", "r_marginal", "rho_mean", "rho_sd",
                                   "rho_n"],
                   [{"axis_j": AXES[j], "axis_k": AXES[k], "r_marginal": float(rm[j, k]),
                     "rho_mean": float(rho[j, k]), "rho_sd": 0.0, "rho_n": S}
                    for j in range(P) for k in range(j + 1, P)])
        _write_json(base + ".json", {
            "schema": "posterior_checks_conditional/1", "label": lab, "S": S, "grid": 6,
            "grid_1d": G1, "seed": 0, "member_repeat": False, "p": P, "n_used": 2, "M": M,
            "evaluations": 1000, "nan_slices": 0, "ess": ess[lab],
            "reliable": ess[lab] >= ESS_MIN, "axes": _axes_js(), "node_file": {},
            "checks": checks, "seconds": 0.1, "ncpus": 1})
        W["cond"][lab] = {"r_marginal": rm, "rho_mean": rho, "marg_sd": msd,
                          "cond_sd_mean": csd}
    # ---- N4
    for a, b in (pairs if cross else []):
        g = PC.grid(G1)
        ca = rng.dirichlet(np.ones(G1), size=P).astype(np.float32)
        cb = rng.dirichlet(np.ones(G1), size=P).astype(np.float32)
        dm = rng.normal(0, 0.1, size=P)
        ds = rng.uniform(0.01, 0.1, size=P)
        ds[1] = np.nan                                          # n_s < 2 on one axis
        sup = rng.uniform(0, 1, size=S).astype(np.float32)
        base = os.path.join(pth["cross"], "cross_%s__vs__%s" % (PC.slug(a), PC.slug(b)))
        PC.write_npz_atomic(base + ".npz", {
            "ref_idx": np.arange(S, dtype=np.int64), "ref_u": rng.uniform(size=(S, P)),
            "mean_a": np.zeros((S, P), np.float32), "mean_b": np.zeros((S, P), np.float32),
            "sd_a": np.zeros((S, P), np.float32), "sd_b": np.zeros((S, P), np.float32),
            "delta": np.zeros((S, P), np.float32), "w1": np.zeros((S, P), np.float32),
            "curve_a": ca, "curve_b": cb, "grid": g, "support": sup,
            "logdens_a": np.zeros(S, np.float32)})
        _write_csv(base + ".csv", ["axis", "n_s", "delta_mean_u", "delta_sd_u",
                                   "share_positive", "w1_mean_u", "mean_a_u", "mean_b_u",
                                   "delta_mean_t", "mean_a_t", "mean_b_t", "mean_a_v",
                                   "mean_b_v", "unit"],
                   [{"axis": AXES[k], "n_s": S, "delta_mean_u": float(dm[k]),
                     "delta_sd_u": float(ds[k]), "share_positive": 0.5, "w1_mean_u": 0.1,
                     "mean_a_u": 0.5, "mean_b_u": 0.5, "delta_mean_t": 0.1, "mean_a_t": 0.5,
                     "mean_b_t": 0.5, "mean_a_v": None, "mean_b_v": None, "unit": None}
                    for k in range(P)])
        smean, smin = float(np.mean(sup)), float(np.min(sup))
        _write_json(base + ".json", {
            "schema": "posterior_checks_cross/1", "a": a, "b": b, "S": S, "grid_1d": G1,
            "seed": 0, "p": P, "n_used_a": 2, "n_used_b": 2, "M": M, "evaluations": 100,
            "left_out": 0, "support_mean": smean, "support_min": smin,
            "support_share_below_0.01": 0.0, "ess_a": ess[a], "ess_b": ess[b],
            "reliable": min(ess[a], ess[b]) >= ESS_MIN, "axes": _axes_js(), "node_files": {},
            "checks": checks, "seconds": 0.1, "ncpus": 1})
        W["cross"][(a, b)] = {"grid": g, "curve_a": ca, "curve_b": cb, "delta_mean": dm,
                              "delta_sd": ds, "support_mean": smean, "support_min": smin}
    return W


def cli(*args):
    r = subprocess.run([sys.executable, SCRIPT] + [str(a) for a in args],
                       capture_output=True, text=True, timeout=600)
    return r.returncode, r.stdout, r.stderr


def drawn(W):
    """{file name: Figure} from the module's own loading and drawing."""
    cfg = PC.load(W["checks"])
    return dict(PF.draw_all(PF.load_inputs(cfg), cfg))


def _gid(fig, gid, kind="line"):
    out = []
    for ax in fig.axes:
        arts = {"line": ax.lines, "patch": ax.patches, "image": ax.images}[kind]
        out += [(ax, a) for a in arts if a.get_gid() == gid]
    return out


def _panels(fig):
    """The visible data panels (colour bars left out), in creation order."""
    return [ax for ax in fig.axes if ax.get_visible() and ax.get_label() != "<colorbar>"]


def _close(figs):
    for f in figs.values():
        plt.close(f)


def _mname(a, b):
    return "marginals_%s__vs__%s.png" % (PC.slug(a), PC.slug(b))


def _xname(a, b):
    return "cross_%s__vs__%s.png" % (PC.slug(a), PC.slug(b))


def _expected_names(W, cond=True, cross=True):
    names = [_mname(a, b) for a, b in W["pairs"]]
    n = len(W["nodes"])
    names += ["contraction.png"] + ["contraction_%d.png" % k
                                    for k in range(2, (n + PF.PER_FILE - 1) // PF.PER_FILE + 1)]
    if cond:
        names += ["conditional_%s.png" % PC.slug(lab) for lab in W["nodes"]]
    if cross:
        names += [_xname(a, b) for a, b in W["pairs"]]
    return names


# ---------------------------------------------------------------- checks ---

def test_contract():
    """NF1."""
    from PIL import Image
    W = build_world()
    code, out, err = cli("--checks", W["checks"])
    assert code == 0, (code, out, err[-2000:])
    last = out.strip().splitlines()[-1]
    want = _expected_names(W)
    assert last == "PC FIGURES OK: %d figure(s), 0 skipped" % len(want), last
    fdir = W["paths"]["figures"]
    got = sorted(f for f in os.listdir(fdir))
    assert got == sorted(want + ["figures.json"]), got
    for name in want:
        path = os.path.join(fdir, name)
        assert os.path.getsize(path) > 1000, name
        with Image.open(path) as im:
            im.verify()
        with Image.open(path) as im:
            assert im.format == "PNG" and im.size[0] > 100 and im.size[1] > 100, (name, im.size)
    with open(os.path.join(fdir, "figures.json")) as fh:
        txt = fh.read()

    def _no_const(c):
        raise AssertionError("non-strict JSON constant %s" % c)
    js = json.loads(txt, parse_constant=_no_const)
    assert set(js) == {"schema", "figures", "skipped", "checks"}, sorted(js)
    assert js["schema"] == "posterior_checks_figures/1"
    assert [f["name"] for f in js["figures"]] == want, js["figures"]
    for f in js["figures"]:
        assert f["sha256"] == PC.sha256(os.path.join(fdir, f["name"])), f["name"]
    assert js["skipped"] == []
    assert js["checks"]["path"] == os.path.abspath(W["checks"])
    assert js["checks"]["sha256"] == PC.sha256(W["checks"])
    code, out, err = cli()
    assert code == 2, (code, out, err)
    code, out, err = cli("--checks", W["checks"], "--bogus")
    assert code == 2, (code, out, err)


def test_drawn_marginals():
    """NF2: the step values are the masses written (float32 -> float64 exact),
    the medians the values written, the titles N2's W1 and P(A>B)."""
    W = build_world()
    figs = drawn(W)
    idx = dict((lab, i) for i, lab in enumerate(W["nodes"]))
    for j, (a, b) in enumerate(W["pairs"]):
        fig = figs[_mname(a, b)]
        panels = _panels(fig)
        assert len(panels) == P, len(panels)
        for k, ax in enumerate(panels):
            for tag, lab in (("a", a), ("b", b)):
                ln = [x for x in ax.lines if x.get_gid() == "hist_" + tag]
                assert len(ln) == 1, (tag, len(ln))
                assert_array_equal(ln[0].get_xdata(), W["edges"])
                assert_array_equal(np.asarray(ln[0].get_ydata())[:-1],
                                   W["hist"][idx[lab], 0, k].astype(np.float64))
                assert ln[0].get_label() == lab
                md = [x for x in ax.lines if x.get_gid() == "median_" + tag]
                assert len(md) == 1
                assert_allclose(md[0].get_xdata(), [W["median"][idx[lab], 0, k]] * 2, rtol=0,
                                atol=0)
                for m in range(M):
                    mm = [x for x in ax.lines if x.get_gid() == "member_%s_%d" % (tag, m)]
                    assert len(mm) == 1, (tag, m)
                    assert_array_equal(np.asarray(mm[0].get_ydata())[:-1],
                                       W["hist"][idx[lab], 1 + m, k].astype(np.float64))
            assert ax.get_xlim() == (0.0, 1.0)
            t = ax.get_title()
            assert t == "%s: W1 %s, P(A>B) %s" % (AXES[k], PF._fmt(W["w1"][j, k]),
                                                 PF._fmt(W["pgt"][j, k])), t
    _close(figs)
    # without the member repeat: no member lines
    W2 = build_world(member_repeat=False)
    figs = drawn(W2)
    fig = figs[_mname(*W2["pairs"][0])]
    assert not any((x.get_gid() or "").startswith("member_") for ax in fig.axes
                   for x in ax.lines)
    _close(figs)


def test_drawn_contraction():
    """NF2: bar heights = the mixture's contraction, dots = the members',
    y from min(0, least) to 1; 13 nodes -> two files of 12 and 1 panels."""
    W = build_world()
    figs = drawn(W)
    fig = figs["contraction.png"]
    panels = _panels(fig)
    assert len(panels) == len(W["nodes"])
    least = min(0.0, float(np.nanmin(W["contraction"])))
    for i, ax in enumerate(panels):
        bars = [r for r in ax.patches if r.get_gid() == "contr_bar_%d" % i]
        assert len(bars) == P
        assert_allclose([r.get_height() for r in bars], W["contraction"][i, 0], rtol=0,
                        atol=0)
        for m in range(M):
            ln = [x for x in ax.lines if x.get_gid() == "contr_member_%d_%d" % (i, m)]
            assert len(ln) == 1
            assert_allclose(ln[0].get_ydata(), W["contraction"][i, 1 + m], rtol=0, atol=0)
            assert_allclose(ln[0].get_xdata(), np.arange(P))
        assert_allclose(ax.get_ylim(), (least, 1.0), rtol=0, atol=0)
        assert [t.get_text() for t in ax.get_xticklabels()] == AXES
    _close(figs)
    nodes = ["window:row=%d" % r for r in range(13)]
    ess = dict((lab, 100.0) for lab in nodes)
    W = build_world(nodes=nodes, pairs=[], ess=ess, cond=False, cross=False)
    figs = drawn(W)
    assert sorted(figs) == ["contraction.png", "contraction_2.png"], sorted(figs)
    assert len(_panels(figs["contraction.png"])) == 12
    p2 = _panels(figs["contraction_2.png"])
    assert len(p2) == 1 and p2[0].get_title() == nodes[12], p2[0].get_title()
    assert_allclose([r.get_height() for r in p2[0].patches if r.get_gid() == "contr_bar_0"],
                    W["contraction"][12, 0], rtol=0, atol=0)
    _close(figs)


def test_drawn_conditional():
    """NF2: the heat maps' arrays are r_marginal and rho_mean (NaN masked),
    one scale -1..1 with a colour bar; the bars marg_sd and cond_sd_mean."""
    W = build_world()
    figs = drawn(W)
    for lab in W["nodes"]:
        fig = figs["conditional_%s.png" % PC.slug(lab)]
        c = W["cond"][lab]
        for gid, key in (("rho_marginal", "r_marginal"), ("rho_conditional", "rho_mean")):
            im = _gid(fig, gid, "image")
            assert len(im) == 1, gid
            arr = im[0][1].get_array()
            want = c[key].astype(np.float64)
            assert_array_equal(np.ma.getmaskarray(arr), ~np.isfinite(want))
            assert_array_equal(np.ma.filled(arr, 0.0), np.where(np.isfinite(want), want, 0.0))
            assert im[0][1].get_clim() == (-1.0, 1.0)
            ax = im[0][0]
            assert [t.get_text() for t in ax.get_xticklabels()] == AXES
            assert [t.get_text() for t in ax.get_yticklabels()] == AXES
        assert any(ax.get_label() == "<colorbar>" for ax in fig.axes), "no colour bar"
        for gid, key in (("bar_marg_sd", "marg_sd"), ("bar_cond_sd", "cond_sd_mean")):
            bars = _gid(fig, gid, "patch")
            assert len(bars) == P, (gid, len(bars))
            assert_allclose([r.get_height() for _a, r in bars], c[key].astype(np.float64),
                            rtol=0, atol=0)
    _close(figs)


def test_drawn_cross():
    """NF2: the curves are curve_a / curve_b against grid; the titles carry
    N4's delta_mean_u +- delta_sd_u and the support's mean and minimum."""
    W = build_world()
    figs = drawn(W)
    for a, b in W["pairs"]:
        fig = figs[_xname(a, b)]
        x = W["cross"][(a, b)]
        panels = _panels(fig)
        assert len(panels) == P
        for k, ax in enumerate(panels):
            for gid, key in (("curve_a", "curve_a"), ("curve_b", "curve_b")):
                ln = [z for z in ax.lines if z.get_gid() == gid]
                assert len(ln) == 1, gid
                assert_array_equal(ln[0].get_xdata(), x["grid"])
                assert_array_equal(ln[0].get_ydata(), x[key][k].astype(np.float64))
            assert ax.get_title() == "%s: delta %s +- %s" % (
                AXES[k], PF._fmt(x["delta_mean"][k]), PF._fmt(x["delta_sd"][k])), ax.get_title()
        assert "+- nan" in panels[1].get_title()
        st = " ".join(fig._suptitle.get_text().split())
        assert "mean %s, min %s" % (PF._fmt(x["support_mean"]), PF._fmt(x["support_min"])) in st, st
    _close(figs)


def test_skipping():
    """NF3."""
    W = build_world()
    os.remove(os.path.join(W["paths"]["conditional"], "cond_%s.npz" % PC.slug(WELL)))
    a, b = W["pairs"][1]
    os.remove(os.path.join(W["paths"]["cross"], "cross_%s__vs__%s.json"
                           % (PC.slug(a), PC.slug(b))))
    code, out, err = cli("--checks", W["checks"])
    assert code == 0, (code, out, err[-2000:])
    assert out.strip().splitlines()[-1].endswith(", 2 skipped"), out
    assert "skipped conditional_%s.png" % PC.slug(WELL) in out, out
    assert "skipped %s" % _xname(a, b) in out, out
    fdir = W["paths"]["figures"]
    assert not os.path.exists(os.path.join(fdir, "conditional_%s.png" % PC.slug(WELL)))
    assert not os.path.exists(os.path.join(fdir, _xname(a, b)))
    assert os.path.exists(os.path.join(fdir, _xname(*W["pairs"][0])))
    with open(os.path.join(fdir, "figures.json")) as fh:
        js = json.load(fh)
    whats = [s["what"] for s in js["skipped"]]
    assert whats == ["conditional_%s.png" % PC.slug(WELL), _xname(a, b)], whats
    assert all(s["why"].startswith("no file ") for s in js["skipped"])
    # no N3 / N4 files at all
    W = build_world(cond=False, cross=False)
    code, out, err = cli("--checks", W["checks"])
    assert code == 0, (code, out, err[-2000:])
    n_skip = len(W["nodes"]) + len(W["pairs"])
    assert out.strip().splitlines()[-1] == "PC FIGURES OK: %d figure(s), %d skipped" % (
        len(W["pairs"]) + 1, n_skip), out
    # no marginals: a refusal, nothing written
    W = build_world()
    os.remove(os.path.join(W["paths"]["marginals"], "marginals_hist.npz"))
    code, out, err = cli("--checks", W["checks"])
    assert code == 3 and "REFUSE: " in out and "marginals_hist.npz" in out, (code, out, err)
    assert not os.path.exists(W["paths"]["figures"])


def _sup(fig):
    """The figure title with its line wrapping undone."""
    return " ".join(fig._suptitle.get_text().split()) if fig._suptitle is not None else ""


def _drawn_data(figs):
    out = {}
    for name in sorted(figs):
        for ax in figs[name].axes:
            for a in list(ax.lines) + list(ax.patches) + list(ax.images):
                g = a.get_gid()
                if not g:
                    continue
                if hasattr(a, "get_ydata"):
                    v = np.concatenate([np.ravel(a.get_xdata()), np.ravel(a.get_ydata())])
                elif hasattr(a, "get_height"):
                    v = np.array([a.get_x(), a.get_height()])
                else:
                    v = np.ma.filled(a.get_array().astype(np.float64), -9.0).ravel()
                out.setdefault((name, g), []).append(np.asarray(v, dtype=np.float64))
    return out


def test_unreliable():
    """NF4: the note "<label>: unreliable (ESS <x>)" is in the marginals
    figure exactly when A or B is unreliable; determinism."""
    W = build_world()
    figs = drawn(W)
    for a, b in W["pairs"]:
        st = _sup(figs[_mname(a, b)])
        bad = [lab for lab in (a, b) if W["ess"][lab] < ESS_MIN]
        assert ("unreliable (ESS" in st) == bool(bad), (a, b, st)
        for lab in bad:
            assert PF.unreliable_note(lab, W["ess"][lab]) in st, st
    # exactly one pair has the unreliable GROUP
    assert sum("unreliable (ESS" in _sup(figs[_mname(a, b)]) for a, b in W["pairs"]) == 1
    _close(figs)
    # everyone reliable: no note anywhere
    W2 = build_world(ess=dict((lab, 500.0) for lab in NODES))
    figs = drawn(W2)
    for name, fig in figs.items():
        assert "unreliable" not in _sup(fig).lower(), name
        for ax in fig.axes:
            assert "UNRELIABLE" not in ax.get_title(), name
    _close(figs)
    # determinism: the same inputs give the same names and the same drawn data
    W3 = build_world()
    f1, f2 = drawn(W3), drawn(W3)
    assert sorted(f1) == sorted(f2)
    d1, d2 = _drawn_data(f1), _drawn_data(f2)
    assert sorted(d1) == sorted(d2)
    for key in d1:
        for x, y in zip(d1[key], d2[key]):
            assert_array_equal(x, y)
    _close(f1)
    _close(f2)
    code, out1, err = cli("--checks", W3["checks"])
    assert code == 0, err[-2000:]
    js1 = json.load(open(os.path.join(W3["paths"]["figures"], "figures.json")))
    code, out2, err = cli("--checks", W3["checks"])
    assert code == 0, err[-2000:]
    js2 = json.load(open(os.path.join(W3["paths"]["figures"], "figures.json")))
    assert [f["name"] for f in js1["figures"]] == [f["name"] for f in js2["figures"]]


def test_legibility():
    """Every visible data panel has an x and a y label; a panel with two or
    more labelled series has a legend; every text >= 7 pt; after the layout
    no text extends beyond the saved image (1 px slack: rounding)."""
    W = build_world()
    figs = drawn(W)
    for name, fig in figs.items():
        fig.canvas.draw()
        r = fig.canvas.get_renderer()
        fb = fig.bbox
        for ax in _panels(fig):
            assert ax.get_xlabel() and ax.get_ylabel(), (name, ax.get_title())
            labelled = [a for a in list(ax.lines) + list(ax.containers)
                        if not str(a.get_label()).startswith("_")]
            if len(labelled) >= 2 or (name.startswith(("marginals", "cross"))):
                assert ax.get_legend() is not None, (name, ax.get_title())
        for t in fig.findobj(matplotlib.text.Text):
            if t.get_visible() and t.get_text().strip():
                assert t.get_fontsize() >= 7.0, (name, t.get_text(), t.get_fontsize())
        # what is drawn: each panel's tight box (its titles, labels, drawn tick
        # labels, legend) and the figure title
        boxes = [(ax.get_title() or ax.get_label(), ax.get_tightbbox(r))
                 for ax in fig.axes if ax.get_visible()]
        if fig._suptitle is not None:
            boxes.append(("suptitle", fig._suptitle.get_window_extent(renderer=r)))
        for what, bb in boxes:
            assert (bb.x0 >= fb.x0 - 1 and bb.y0 >= fb.y0 - 1 and bb.x1 <= fb.x1 + 1
                    and bb.y1 <= fb.y1 + 1), (name, what[:60], bb.bounds, fb.bounds)
    _close(figs)


def _refuses(W, what):
    code, out, err = cli("--checks", W["checks"])
    assert code == 3, (what, code, out, err[-2000:])
    assert "REFUSE: " in out, (what, out)
    assert not os.path.exists(W["paths"]["figures"]), what
    return out


def test_refusals():
    # a wrong hist shape
    W = build_world()
    hp = os.path.join(W["paths"]["marginals"], "marginals_hist.npz")
    PC.write_npz_atomic(hp, {"hist": W["hist"][:, :, :, :-1], "edges": W["edges"],
                             "median_u": W["median"]})
    out = _refuses(W, "hist shape")
    assert "hist has shape" in out, out
    # a wrong schema in an N3 file (present but malformed: refused, not skipped)
    W = build_world()
    jp = os.path.join(W["paths"]["conditional"], "cond_%s.json" % PC.slug(WIN))
    js = json.load(open(jp))
    js["schema"] = "posterior_checks_conditional/0"
    _write_json(jp, js)
    out = _refuses(W, "conditional schema")
    assert "schema" in out, out
    # a node of the configuration the marginals do not have
    W = build_world()
    mp = os.path.join(W["paths"]["marginals"], "marginals.json")
    js = json.load(open(mp))
    js["nodes"] = js["nodes"][:2]
    _write_json(mp, js)
    out = _refuses(W, "node not in marginals")
    assert GROUP in out, out
    # a cross curve of the wrong length
    W = build_world()
    a, b = W["pairs"][0]
    xp = os.path.join(W["paths"]["cross"], "cross_%s__vs__%s.npz" % (PC.slug(a), PC.slug(b)))
    x = W["cross"][(a, b)]
    PC.write_npz_atomic(xp, {"grid": x["grid"], "curve_a": x["curve_a"][:, :-1],
                             "curve_b": x["curve_b"]})
    out = _refuses(W, "cross shape")
    assert "curve_a has shape" in out, out


# ---------------------------------------------------------------- runner ---

def _environment():
    parts = ["python %s" % platform.python_version()]
    for package in REPORT_PACKAGES:
        try:
            parts.append("%s %s" % (package, importlib.metadata.version(package)))
        except importlib.metadata.PackageNotFoundError:
            parts.append("%s (not installed)" % package)
    parts.append(platform.platform())
    parts.append("seed %d" % SEED)
    return " | ".join(parts)


def main():
    checks = [(name, obj) for name, obj in globals().items()
              if name.startswith("test_") and callable(obj)]
    print("== %s" % Path(__file__).name)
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
        print(("%-5s  %-*s  %8.3fs  %s" % (status, width, name, seconds, headline)).rstrip())
    for name, status, _seconds, detail in results:
        if status in ("FAIL", "ERROR"):
            print("\n---- %s: %s\n%s" % (status, name, detail.strip()))
    counts = dict((s, sum(1 for r in results if r[1] == s))
                  for s in ("PASS", "FAIL", "ERROR", "TODO", "SKIP"))
    print("\n-- " + ", ".join("%d %s" % (n, s.lower()) for s, n in counts.items()))
    failed = counts["FAIL"] + counts["ERROR"] + counts["TODO"]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
