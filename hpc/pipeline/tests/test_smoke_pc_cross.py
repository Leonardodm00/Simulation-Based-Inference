"""Smoke test of posterior_checks/pc_cross.py -- Block N4 of
specs/POSTERIOR_CHECKS.md (D-285): the cross-conditionals (X1)-(X5) of a
target node A at reference points drawn from a reference node B.

Built on pc_fixture (rec_fixture's ensemble S-A1:A1, M = 2, bank `real`:
24 windows, 12 wells of 2 windows, 3 classes; p = 10; the first look's
draws, n_post 40). Block N1 is not imported: the node files are written by
this test in N1's format (pc_common.NODE_KEYS, the json's schema and
label) from the shared modules only -- the used windows from
pc_common.windows / node_windows, the pool = every draw of the used windows
(window ascending, then draw index), L = pc_model.log_q_members, the
weights by (P2) and (P5) written out here.

Checks (the oracles NX1-NX5 of the Block N4 entry)
    test_nx2_known_answers   NX2 (pure): conditional_1d on normals; support
                             on a hand case; identical A and B give delta 0
                             and W1 0; a shifted normal gives delta and W1
                             equal to the shift; summarise and the left-out
                             count on a hand case
    test_nx3_brute_force     NX3: for one pair, one s, one axis, the two
                             conditionals recomputed point by point with
                             pc_model.node_logdensity and reference formulas
                             (W1 as the integral of |F_A - F_B|); the fixed
                             points equal pc_common.reference_points(node B);
                             a_s and e_s recomputed by a loop
    test_nx4_invariants      NX4: delta = mean_a - mean_b; the curves sum to
                             1; the CSV's means are the arrays' nan-means;
                             support in [0, 1]; the bank columns
    test_nx5_self_support    NX5: B's support of itself at B's fixed points
                             is not systematically 0
    test_nx5_determinism     NX5: the same pair twice gives identical arrays
    test_nx5_refusals        NX5: a pair not in pairs, the reversed pair, a
                             missing node file, --all without pairs: exit 3,
                             REFUSE, nothing written; bad arguments exit 2
    test_nx1_contract        NX1: --all and --pair through main(): exit 0,
                             the pass lines, the npz table (keys, shapes,
                             dtypes), the CSV columns, the json keys (strict
                             JSON); with `physical` the _v columns
    test_zz_fixture_untouched  the fixture's folders are not written

Run
    REC_FIXTURE=<dir> PC_FIXTURE=<dir> python3 hpc/pipeline/tests/test_smoke_pc_cross.py
        One PASS / FAIL / ERROR / SKIP line per check and a summary; exit 1
        on a failure or an error. Without torch / sbi (or the fixture) the
        checks that need the networks are a SKIP with that reason. Every
        output goes under temporary folders of this test.

Pure ASCII, LF only.
"""

import contextlib
import csv
import io
import json
import math
import os
import re
import shutil
import sys
import tempfile
import time
import traceback
import unittest

import numpy as np
from scipy.special import logsumexp

_HERE = os.path.dirname(os.path.abspath(__file__))
_PIPE = os.path.dirname(_HERE)
for _p in (_HERE, os.path.join(_PIPE, "posterior_checks")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pc_common as PC  # noqa: E402

# the npz table of Block N4: key -> (shape as a function of (S, p, G1), dtype)
TABLE = {
    "ref_idx": (lambda S, p, G: (S,), np.int64),
    "ref_u": (lambda S, p, G: (S, p), np.float64),
    "mean_a": (lambda S, p, G: (S, p), np.float32),
    "mean_b": (lambda S, p, G: (S, p), np.float32),
    "sd_a": (lambda S, p, G: (S, p), np.float32),
    "sd_b": (lambda S, p, G: (S, p), np.float32),
    "delta": (lambda S, p, G: (S, p), np.float32),
    "w1": (lambda S, p, G: (S, p), np.float32),
    "curve_a": (lambda S, p, G: (p, G), np.float32),
    "curve_b": (lambda S, p, G: (p, G), np.float32),
    "grid": (lambda S, p, G: (G,), np.float64),
    "support": (lambda S, p, G: (S,), np.float32),
    "logdens_a": (lambda S, p, G: (S,), np.float32),
}
# the json keys, copied from the spec (not from the module)
JSON_KEYS = ("schema", "a", "b", "S", "grid_1d", "seed", "p", "n_used_a", "n_used_b", "M",
             "evaluations", "left_out", "support_mean", "support_min",
             "support_share_below_0.01", "ess_a", "ess_b", "reliable", "axes", "node_files",
             "checks", "seconds", "ncpus")
CSV_U = ["axis", "n_s", "delta_mean_u", "delta_sd_u", "share_positive", "w1_mean_u",
         "mean_a_u", "mean_b_u"]
CSV_T = ["delta_mean_t", "mean_a_t", "mean_b_t"]
CSV_V = ["mean_a_v", "mean_b_v", "unit"]
PASS_RE = re.compile(r"^PC CROSS OK: (\S+) \| (\S+): S (\d+), grid (\d+), support min (\S+), "
                     r"(\d+) slice\(s\) left out, (\S+) s$")

_TMP = []
_C = {}


def _tmp(tag):
    d = tempfile.mkdtemp(prefix="pc_cross_%s_" % tag)
    _TMP.append(d)
    return d


def _need_fixture():
    if not os.environ.get("REC_FIXTURE") or not os.environ.get("PC_FIXTURE"):
        raise unittest.SkipTest("REC_FIXTURE and PC_FIXTURE are not set (sec. 6)")
    try:
        import torch  # noqa: F401
        import sbi  # noqa: F401
    except ImportError as exc:
        raise unittest.SkipTest("no training environment: %s" % exc)


def _main(argv):
    """(exit code, stdout lines) of pc_cross.main(argv)."""
    import pc_cross as X
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = X.main(argv)
    return code, buf.getvalue().splitlines()


# ---------------------------------------------------------------- node files (N1's format)

def _node_arrays(cfg, W, ctx, label):
    """Block N1's arrays and json of node `label`, built from the shared
    modules: every draw of the used windows, (P2) and (P5) written out."""
    import pc_model as PM
    pos, used = PC.node_windows(W, label)
    rows = np.asarray(W["rows"][used], dtype=np.int64)
    n_w, n_post, M = int(rows.size), int(W["draws"].shape[1]), int(ctx["M"])
    pool_win = np.repeat(np.arange(n_w, dtype=np.int64), n_post)       # window, then draw
    pool_draw = np.tile(np.arange(n_post, dtype=np.int64), n_w)
    pool_member = np.asarray(W["draw_member"][pool_draw], dtype=np.int64)
    pool_u = np.asarray(W["draws"][used][pool_win, pool_draw], dtype=np.float32)
    x = ctx["x"][rows]
    L = PM.log_q_members(ctx["models"], x, pool_u, ctx["batch"], cfg["max_points"])  # (M, N, n_w)
    N = pool_u.shape[0]
    T = logsumexp(L, axis=0) - math.log(M)                              # log q_E (D1)
    joint = T.sum(axis=1)                                               # (P2) J_n
    log_g = logsumexp(T, axis=1) - math.log(n_w)                        # (P2) log g_n
    logw = np.where(np.isfinite(joint), joint - log_g, -np.inf)         # (P2)
    Lm = L[pool_member, np.arange(N), :]                                # (N, n_w)
    joint_m = Lm.sum(axis=1)                                            # (P5)
    logw_m = np.where(np.isfinite(joint_m),
                      joint_m - (logsumexp(Lm, axis=1) - math.log(n_w)), -np.inf)
    ess_m = np.array([PC.ess(PC.normalised(np.where(pool_member == m, logw_m, -np.inf)))
                      for m in range(M)], dtype=np.float32)
    ess = PC.ess(PC.normalised(logw))
    f = np.float32
    arr = {"rows": rows, "pool_win": pool_win, "pool_draw": pool_draw,
           "pool_member": pool_member, "pool_u": pool_u, "joint": joint.astype(f),
           "log_g": log_g.astype(f), "logw": logw.astype(f), "joint_member": joint_m.astype(f),
           "logw_member": logw_m.astype(f), "ess_member": ess_m}
    ax = PC.axes(cfg, W["js"])
    level = label.split(":")[0]
    js = {"schema": PC.NODE_SCHEMA, "label": label, "level": level,
          "ensemble": ctx["ensemble"], "bank": ctx["bank"], "M": M, "n_post": n_post,
          "p": int(pool_u.shape[1]), "n_windows": int(pos.size),
          "n_contaminated": int(W["contaminated"][pos].sum()),
          "n_flagged": int((W["flag"][pos] & ~W["contaminated"][pos]).sum()),
          "n_used": n_w, "exclude_flagged": cfg["exclude_flagged"], "N": int(N),
          "draws_per_window_member": n_post // M, "ess": ess, "ess_min": cfg["ess_min"],
          "reliable": bool(ess >= cfg["ess_min"]), "ess_member": ess_m.tolist(),
          "own_max_abs_nats": None, "nonfinite_joint": int(np.sum(~np.isfinite(joint))),
          "axes": {"names": ax["names"],
                   "bounds": None if ax["bounds"] is None else ax["bounds"].tolist(),
                   "log_axes": None, "units": None},
          "shards": [], "checks": cfg["_path"], "config": ctx["config"],
          "eval_config": ctx["eval_config"], "seconds": 0.0, "ncpus": ctx["ncpus"]}
    return arr, js


def _write_nodes(cfg_path, labels):
    """Writes the node files of `labels` under the configuration's out_root
    (cached arrays per label; the files are identical for every config of
    the same windows)."""
    cfg = PC.load(cfg_path)
    st = _state()
    for lab in labels:
        if lab not in st["nodes"]:
            st["nodes"][lab] = _node_arrays(cfg, st["W"], st["ctx"], lab)
        arr, js = st["nodes"][lab]
        js = dict(js, checks=cfg["_path"])
        npz, jsp = PC.node_paths(cfg, lab)
        PC.write_npz_atomic(npz, arr)
        PC.write_json_atomic(jsp, js)


# ---------------------------------------------------------------- the shared state

def _snapshot(root):
    """{path: sha256} of the files under root (contents, not times: other
    processes sharing PC_FIXTURE rewrite its look_config.json with the same
    content)."""
    out = {}
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f)
            out[p] = PC.sha256(p)
    return out


def _state():
    """The fixture, the windows, the context, the base configuration (three
    pairs, node files written, `--all` run once through main())."""
    if _C:
        return _C
    _need_fixture()
    import pc_fixture as PF
    import pc_model as PM
    F = PF.fixture()
    _C["snap"] = dict((r, _snapshot(r)) for r in (F["dir"], os.environ["REC_FIXTURE"]))
    W_ = None
    labels = None
    d = _tmp("base")
    # the labels: a group c0, a well of c0 and its first window, another group c1
    cfg0 = PC.load(PF.checks_config(_tmp("probe"), [PF.WELL(0)]))
    W_ = PC.windows(cfg0, F["ecfg_rec"])
    c0, w0 = int(W_["cls"][0]), int(W_["well"][0])
    c1 = int([c for c in np.unique(W_["cls"]) if c != c0][0])
    r0 = int(W_["rows"][0])
    labels = [PF.GROUP(c0), PF.WELL(w0), PF.WINDOW(r0), PF.GROUP(c1)]
    pairs = [[PF.GROUP(c1), PF.GROUP(c0)], [PF.WINDOW(r0), PF.WELL(w0)],
             [PF.WELL(w0), PF.GROUP(c0)]]
    path = PF.checks_config(d, labels, pairs)
    cfg = PC.load(path)
    W = PC.windows(cfg, F["ecfg_rec"])
    ctx = PM.context(cfg, F["cfg_rec"], F["ecfg_rec"], W, ncpus=2)
    _C.update(F=F, PF=PF, cfg_path=path, cfg=cfg, W=W, ctx=ctx, labels=labels, pairs=pairs,
              nodes={})
    _write_nodes(path, labels)
    t0 = time.time()
    code, lines = _main(["--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"],
                         "--checks", path, "--all", "--ncpus", "2"])
    _C.update(all_code=code, all_lines=lines, all_seconds=time.time() - t0)
    return _C


def _out(pair, cfg=None):
    """(arrays, csv rows (list of dicts), csv header, json) of a pair."""
    import pc_cross as X
    cfg = cfg or _state()["cfg"]
    npz, csv_path, jsp = X.cross_paths(cfg, pair[0], pair[1])
    with np.load(npz, allow_pickle=False) as z:
        arr = dict((k, z[k]) for k in z.files)
    with open(csv_path) as fh:
        rd = csv.reader(fh)
        header = next(rd)
        rows = [dict(zip(header, r)) for r in rd]
    with open(jsp) as fh:
        js = json.load(fh, parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
    return arr, rows, header, js


# ---------------------------------------------------------------- NX2 (pure)

def test_nx2_known_answers():
    import pc_cross as X
    # conditional_1d on a normal: G1 2000 midpoints, mu 0.4, sd 0.05 (8 sd
    # from either edge): the midpoint rule's error on a smooth density is
    # far below 1e-6, so 1e-4 is a loose tolerance for the mean and sd.
    g = PC.grid(2000)
    mu, sd = 0.4, 0.05
    lc = -0.5 * ((g - mu) / sd) ** 2 + 3.0
    m, s, c = X.conditional_1d(lc, g)
    assert abs(m - mu) < 1e-4 and abs(s - sd) < 1e-4, (m, s)
    assert abs(c.sum() - 1.0) < 1e-12 and c.dtype == np.float64
    # non-finite values count as mass 0
    lc2 = lc.copy()
    lc2[g > 0.5] = -np.inf
    lc2[0] = np.nan
    m2, s2, c2 = X.conditional_1d(lc2, g)
    assert np.all(c2[g > 0.5] == 0) and c2[0] == 0 and abs(c2.sum() - 1) < 1e-12
    assert m2 < mu
    # no finite value: (nan, nan, None)
    m3, s3, c3 = X.conditional_1d(np.full(g.size, -np.inf), g)
    assert math.isnan(m3) and math.isnan(s3) and c3 is None
    # a point mass: sd 0
    lc4 = np.full(g.size, -np.inf)
    lc4[700] = 0.0
    m4, s4, _c4 = X.conditional_1d(lc4, g)
    assert m4 == g[700] and s4 == 0.0

    # axis_points
    th = np.array([0.1, 0.2, 0.3])
    gg = PC.grid(4)
    U = X.axis_points(th, 1, gg)
    assert U.shape == (4, 3) and np.array_equal(U[:, 1], gg)
    assert np.all(U[:, 0] == 0.1) and np.all(U[:, 2] == 0.3)

    # support on a hand case
    j = np.array([-3.0, -2.0, -1.0, 0.0, -np.inf])
    w = np.array([0.1, 0.2, 0.3, 0.4, 0.0])
    assert abs(X.support(-1.5, j, w) - 0.3) < 1e-15       # -3, -2 (and -inf, weight 0)
    assert abs(X.support(-2.0, j, w) - 0.3) < 1e-15       # <= : the tie counts
    assert abs(X.support(5.0, j, w) - 1.0) < 1e-15
    assert X.support(-10.0, j, w) == 0.0
    assert X.support(-np.inf, j, w) == 0.0
    assert math.isnan(X.support(float("nan"), j, w))

    # identical log densities for A and B: delta 0 and W1 0 exactly
    rng = np.random.default_rng(0)
    G1 = 50
    g = PC.grid(G1)
    la = rng.normal(size=(3, 4, G1))
    out = X.cross_arrays(la, la.copy(), g)
    assert out["left_out"] == 0
    assert np.all(out["delta"] == 0.0) and np.all(out["w1"] == 0.0)
    assert np.array_equal(out["mean_a"], out["mean_b"])

    # a normal shifted by 0.1: delta 0.1 and W1 0.1 (W1 of a translate is the
    # shift); G1 4000, sd 0.04, means 0.45 / 0.55, far from the edges: the
    # discretisation error is below 1e-6; tolerance 1e-5.
    G1 = 4000
    g = PC.grid(G1)
    la = (-0.5 * ((g - 0.55) / 0.04) ** 2)[None, None, :]
    lb = (-0.5 * ((g - 0.45) / 0.04) ** 2)[None, None, :]
    out = X.cross_arrays(la, lb, g)
    assert abs(out["delta"][0, 0] - 0.1) < 1e-5, out["delta"]
    assert abs(out["w1"][0, 0] - 0.1) < 1e-5, out["w1"]
    assert abs(out["sd_a"][0, 0] - 0.04) < 1e-5

    # left out and summarise on a hand case: S 3, p 2, G1 3
    g = PC.grid(3)
    la = np.zeros((3, 2, 3))
    lb = np.zeros((3, 2, 3))
    la[0, 0, :] = [0.0, -np.inf, -np.inf]          # mean 1/6
    la[2, 0, :] = [-np.inf, -np.inf, 0.0]          # mean 5/6
    lb[1, 1, :] = -np.inf                          # (s 1, k 1) left out
    out = X.cross_arrays(la, lb, g)
    assert out["left_out"] == 1
    for k in ("mean_a", "mean_b", "sd_a", "sd_b", "delta", "w1"):
        assert math.isnan(out[k][1, 1]), k
    assert np.all(np.isnan(out["mass_a"][1, 1])) and np.all(np.isnan(out["mass_b"][1, 1]))
    sm = X.summarise(out["mean_a"], out["mean_b"], out["w1"], out["mass_a"], out["mass_b"])
    assert sm["n_s"].tolist() == [3, 2] and sm["n_s"].dtype == np.int64
    d0 = np.array([1 / 6 - 0.5, 0.0, 5 / 6 - 0.5])
    assert abs(sm["delta_mean"][0] - d0.mean()) < 1e-12
    assert abs(sm["delta_sd"][0] - np.std(d0, ddof=1)) < 1e-12
    assert abs(sm["share_positive"][0] - 1 / 3) < 1e-12
    assert sm["delta_mean"][1] == 0.0 and sm["share_positive"][1] == 0.0
    ca = np.mean([[1, 0, 0], [1 / 3, 1 / 3, 1 / 3], [0, 0, 1]], axis=0)
    assert np.allclose(sm["curve_a"][0], ca, atol=1e-12)
    assert np.allclose(sm["curve_b"][1], 1 / 3, atol=1e-12)
    # a single kept s: sd NaN; none kept: everything NaN
    ma = np.array([[0.2], [np.nan]])
    sm1 = X.summarise(ma, np.array([[0.1], [np.nan]]), np.array([[0.1], [np.nan]]),
                      np.full((2, 1, 3), 1 / 3), np.full((2, 1, 3), 1 / 3))
    assert sm1["n_s"][0] == 1 and math.isnan(sm1["delta_sd"][0])
    sm0 = X.summarise(np.full((2, 1), np.nan), np.full((2, 1), np.nan),
                      np.full((2, 1), np.nan), np.full((2, 1, 3), np.nan),
                      np.full((2, 1, 3), np.nan))
    assert sm0["n_s"][0] == 0 and math.isnan(sm0["delta_mean"][0])
    assert np.all(np.isnan(sm0["curve_a"]))
    print("    conditional_1d mean err %.1e, sd err %.1e; shift W1 %.6f"
          % (abs(m - mu), abs(s - sd), out_w1_shift()))


def out_w1_shift():
    import pc_cross as X
    g = PC.grid(4000)
    la = (-0.5 * ((g - 0.55) / 0.04) ** 2)[None, None, :]
    lb = (-0.5 * ((g - 0.45) / 0.04) ** 2)[None, None, :]
    return float(X.cross_arrays(la, lb, g)["w1"][0, 0])


# ---------------------------------------------------------------- NX3

def test_nx3_brute_force():
    import pc_model as PM
    st = _state()
    assert st["all_code"] == 0, st["all_lines"][-5:]
    cfg, ctx = st["cfg"], st["ctx"]
    worst = 0.0
    ties = 0
    for pair, s, k in ((st["pairs"][0], 1, 3), (st["pairs"][1], 2, 7)):
        arr, _rows, _h, js = _out(pair)
        nA, _jA = PC.read_node(cfg, pair[0])
        nB, _jB = PC.read_node(cfg, pair[1])
        # the fixed points: reference_points of node B
        idx, ref = PC.reference_points(nB, cfg["cross"]["n_ref"], cfg["cross"]["seed"])
        assert np.array_equal(arr["ref_idx"], idx) and np.array_equal(arr["ref_u"], ref)
        g = PC.grid(cfg["cross"]["grid_1d"])
        assert np.array_equal(arr["grid"], g)
        res = {}
        for role, node in (("a", nA), ("b", nB)):
            x = ctx["x"][node["rows"]]
            logc = np.empty(g.size)
            for a in range(g.size):                 # point by point
                u = ref[s].copy()
                u[k] = g[a]
                logc[a] = PM.node_logdensity(ctx["models"], x, u[None, :], ctx["batch"], 1)[0]
            mx = max(v for v in logc if np.isfinite(v))
            c = [math.exp(v - mx) if np.isfinite(v) else 0.0 for v in logc]
            tot = sum(c)
            c = [v / tot for v in c]
            mean = sum(ci * gi for ci, gi in zip(c, g))
            sd = math.sqrt(sum(ci * (gi - mean) ** 2 for ci, gi in zip(c, g)))
            res[role] = (mean, sd, c)
        # W1 between two distributions on the same grid: the integral of
        # |F_A - F_B| between consecutive grid points
        Fa = Fb = 0.0
        w1 = 0.0
        for a in range(g.size - 1):
            Fa += res["a"][2][a]
            Fb += res["b"][2][a]
            w1 += abs(Fa - Fb) * (g[a + 1] - g[a])
        ref_vals = {"mean_a": res["a"][0], "mean_b": res["b"][0], "sd_a": res["a"][1],
                    "sd_b": res["b"][1], "delta": res["a"][0] - res["b"][0], "w1": w1}
        # tolerance 1e-5: float32 storage (relative 6e-8 on values < 1) and
        # the batching of node_logdensity (the densities agree to ~1e-9 nats,
        # test_smoke_pc_common); the reference loop is float64
        for key, v in ref_vals.items():
            dlt = abs(float(arr[key][s, k]) - v)
            worst = max(worst, dlt)
            assert dlt < 1e-5, (pair, key, float(arr[key][s, k]), v)
        # (X5) at s by a loop over A's pool
        nA_used = int(nA["rows"].size)
        dref = PM.node_logdensity(ctx["models"], ctx["x"][nA["rows"]], ref[s][None, :],
                                  ctx["batch"], 1)[0]
        a_s = dref / nA_used
        # the stored `logdens_a` is a_s of (X5): log pi_A / |I_A| (amendment 2)
        assert abs(float(arr["logdens_a"][s]) - a_s) <= 1e-5 * max(1.0, abs(a_s)), \
            (float(arr["logdens_a"][s]), a_s)
        lw = nA["logw"].astype(np.float64)
        mxw = lw[np.isfinite(lw)].max()
        wts = [math.exp(v - mxw) if np.isfinite(v) else 0.0 for v in lw]
        tw = sum(wts)
        # A tie band: J_A is stored in float32 (N1's table; rounding ~1e-7
        # relative) and a_s comes from another batching of the same flows
        # (~1e-6 nats); when theta^(s) is itself a draw of A's pool (B's
        # windows hold A's) J_A(c) / |I_A| equals a_s up to that rounding and
        # the comparison <= can go either way. So the loop gives the bounds
        # without and with the points within 1e-5 (1 + |a_s|) of a_s.
        band = 1e-5 * (1.0 + abs(a_s))
        jn = nA["joint"].astype(np.float64) / nA_used
        e_lo = sum(wi / tw for wi, jc in zip(wts, jn) if jc <= a_s - band)
        e_hi = sum(wi / tw for wi, jc in zip(wts, jn) if jc <= a_s + band)
        n_band = sum(1 for jc in jn if abs(jc - a_s) <= band)
        e_mod = float(arr["support"][s])
        assert e_lo - 1e-6 <= e_mod <= e_hi + 1e-6, (e_mod, e_lo, e_hi, n_band)
        ties += n_band
    print("    max |module - point-by-point| %.2e over mean, sd, delta, W1 (2 pairs); support "
          "within the loop's bounds (%d pool point(s) in the tie band)" % (worst, ties))


# ---------------------------------------------------------------- NX4

def test_nx4_invariants():
    st = _state()
    assert st["all_code"] == 0, st["all_lines"][-5:]
    cfg = st["cfg"]
    W_ax = PC.axes(cfg, st["W"]["js"])
    for pair in st["pairs"]:
        arr, rows, header, js = _out(pair)
        ok = np.isfinite(arr["mean_a"])
        assert np.array_equal(ok, np.isfinite(arr["delta"]))
        # float32: delta computed in float64 then stored; mean_a - mean_b in
        # float32 differs by at most a few ulps of values < 1 (1e-6)
        assert np.allclose(arr["delta"][ok], (arr["mean_a"] - arr["mean_b"])[ok], atol=1e-6)
        assert np.all(arr["w1"][ok] >= 0) and np.all(arr["sd_a"][ok] >= 0)
        n_s = ok.sum(axis=0)
        for k, r in enumerate(rows):
            assert r["axis"] == W_ax["names"][k] and int(r["n_s"]) == int(n_s[k])
            if n_s[k]:
                for crv in ("curve_a", "curve_b"):
                    assert abs(float(arr[crv][k].astype(np.float64).sum()) - 1) < 1e-5
                # the CSV's float64 means against the float32 arrays' nan-means
                for col, key in (("mean_a_u", "mean_a"), ("mean_b_u", "mean_b"),
                                 ("delta_mean_u", "delta"), ("w1_mean_u", "w1")):
                    ref = float(np.nanmean(arr[key][:, k].astype(np.float64)))
                    assert abs(float(r[col]) - ref) < 1e-6, (col, r[col], ref)
                sp = float(np.mean(arr["delta"][ok[:, k], k] > 0))
                assert abs(float(r["share_positive"]) - sp) < 1e-12
                if n_s[k] >= 2:
                    sd = float(np.nanstd(arr["delta"][:, k].astype(np.float64), ddof=1))
                    assert abs(float(r["delta_sd_u"]) - sd) < 1e-6
            if W_ax["bounds"] is not None:
                lo, hi = W_ax["bounds"][k]
                assert abs(float(r["mean_a_t"]) - (lo + float(r["mean_a_u"]) * (hi - lo))) \
                    <= 1e-9 * max(1.0, abs(hi) + abs(lo))
                assert abs(float(r["delta_mean_t"]) - float(r["delta_mean_u"]) * (hi - lo)) \
                    <= 1e-9 * max(1.0, abs(hi - lo))
        sup = arr["support"]
        assert np.all((sup >= 0) & (sup <= 1 + 1e-6)), sup
        assert js["left_out"] == int((~ok).sum())
        fs = sup[np.isfinite(sup)].astype(np.float64)
        assert abs(js["support_min"] - fs.min()) < 1e-6 and abs(js["support_mean"] - fs.mean()) < 1e-6
    print("    3 pair(s): invariants hold")


# ---------------------------------------------------------------- NX5

def test_nx5_self_support():
    """B's support of itself at B's own fixed points: under B's product
    posterior e_s is the probability-integral transform of the density, near
    uniform on [0, 1]; S 40 points: the mean is far from 0 (asserted > 0.1)
    and at most a few e_s are below 0.01."""
    import pc_model as PM
    st = _state()
    cfg, ctx = st["cfg"], st["ctx"]
    import pc_cross as X
    lines = []
    for b in (st["pairs"][0][1], st["pairs"][1][1]):
        nB, _js = PC.read_node(cfg, b)
        n = int(nB["rows"].size)
        _idx, ref = PC.reference_points(nB, 40, 1)
        a_s = PM.node_logdensity(ctx["models"], ctx["x"][nB["rows"]], ref, ctx["batch"],
                                 cfg["max_points"]) / n
        w = PC.normalised(nB["logw"])
        e = np.array([X.support(v, nB["joint"].astype(np.float64) / n, w) for v in a_s])
        lines.append("%s: mean %.3f, min %.3f, below 0.01 %d/40" % (b, e.mean(), e.min(),
                                                                   int((e < 0.01).sum())))
        assert e.mean() > 0.1 and (e < 0.01).sum() <= 10, lines[-1]
    print("    self-support " + "; ".join(lines))


def test_nx5_determinism():
    import pc_cross as X
    st = _state()
    PF, F = st["PF"], st["F"]
    pair = st["pairs"][1]
    d = _tmp("det")
    path = PF.checks_config(d, st["labels"], st["pairs"])
    _write_nodes(path, list(pair))
    got = []
    for _ in range(2):
        X.run(F["cfg_rec"], F["ecfg_rec"], path, pair[0], pair[1], ncpus=2,
              log=lambda t: None, ctx=st["ctx"], W=st["W"])
        arr, rows, _h, js = _out(pair, PC.load(path))
        got.append((arr, rows, js))
    for k in TABLE:
        assert np.array_equal(got[0][0][k], got[1][0][k], equal_nan=(k not in ("ref_idx",))), k
    assert got[0][1] == got[1][1]
    j0 = dict(got[0][2], seconds=None)
    j1 = dict(got[1][2], seconds=None)
    assert j0 == j1
    # and equal to the --all run of the base configuration (other out_root)
    base, _r, _h, _j = _out(pair)
    for k in TABLE:
        assert np.array_equal(base[k], got[0][0][k], equal_nan=(k != "ref_idx")), k
    print("    identical arrays, CSV and json (but seconds) over two runs and the --all run")


def test_nx5_refusals():
    st = _state()
    PF, F = st["PF"], st["F"]
    base = ["--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"]]
    labels, pairs = st["labels"], st["pairs"]
    msgs = []

    def refused(path, extra, what):
        cfg = PC.load(path)
        cross = PC.paths(cfg)["cross"]
        before = _snapshot(cross) if os.path.isdir(cross) else {}
        code, lines = _main(base + ["--checks", path] + extra)
        assert code == 3, (what, code, lines[-3:])
        assert lines and lines[-1].startswith("REFUSE: "), (what, lines[-3:])
        after = _snapshot(cross) if os.path.isdir(cross) else {}
        assert before == after, (what, "written")
        msgs.append("%s: %s" % (what, lines[-1][:110]))

    d = _tmp("ref")
    path = PF.checks_config(d, labels, pairs)
    _write_nodes(path, labels)
    # a pair not in pairs (both labels are nodes)
    refused(path, ["--pair", labels[2], labels[3]], "not a pair")
    # the reversed pair
    refused(path, ["--pair", pairs[0][1], pairs[0][0]], "reversed")
    # a label that is not a node
    refused(path, ["--pair", "well:well=9999", labels[0]], "unknown label")
    # a missing node file (the reference's)
    d2 = _tmp("miss")
    path2 = PF.checks_config(d2, labels, pairs)
    _write_nodes(path2, [pairs[0][0]])
    refused(path2, ["--pair", pairs[0][0], pairs[0][1]], "missing node file")
    refused(path2, ["--all"], "missing node file (--all)")
    # --all without pairs
    d3 = _tmp("nopairs")
    path3 = PF.checks_config(d3, labels, [])
    refused(path3, ["--all"], "no pairs")
    # a stale node file: rows that are not the node's used windows
    d4 = _tmp("stale")
    path4 = PF.checks_config(d4, labels, pairs)
    _write_nodes(path4, labels)
    cfg4 = PC.load(path4)
    npz, _jsp = PC.node_paths(cfg4, pairs[0][1])
    with np.load(npz) as z:
        arr = dict((k, z[k]) for k in z.files)
    arr["rows"] = arr["rows"][::-1].copy()
    PC.write_npz_atomic(npz, arr)
    refused(path4, ["--pair", pairs[0][0], pairs[0][1]], "stale node file")
    # bad arguments: exit 2
    for bad in (["--checks", path], ["--checks", path, "--pair", labels[0]],
                ["--checks", path, "--all", "--pair", pairs[0][0], pairs[0][1]]):
        with contextlib.redirect_stderr(io.StringIO()):
            code, _l = _main(base + bad)
        assert code == 2, (bad, code)
    print("    " + "\n    ".join(msgs))


# ---------------------------------------------------------------- NX1

def _check_files(cfg, pair, js_expect_ph):
    arr, rows, header, js = _out(pair, cfg)
    S, G1 = cfg["cross"]["n_ref"], cfg["cross"]["grid_1d"]
    p = 10
    assert set(arr) == set(TABLE), sorted(arr)
    for k, (shape, dt) in TABLE.items():
        assert arr[k].shape == shape(S, p, G1) and arr[k].dtype == dt, (k, arr[k].shape,
                                                                        arr[k].dtype)
    assert set(js) == set(JSON_KEYS), sorted(set(js) ^ set(JSON_KEYS))
    assert js["schema"] == "posterior_checks_cross/1" and [js["a"], js["b"]] == list(pair)
    assert (js["S"], js["grid_1d"], js["seed"], js["p"], js["M"]) == (S, G1, 0, p, 2)
    assert set(js["node_files"]) == {"a", "b"}
    for role, lab in (("a", pair[0]), ("b", pair[1])):
        npz, jsp = PC.node_paths(cfg, lab)
        assert js["node_files"][role]["npz_sha256"] == PC.sha256(npz)
        assert js["node_files"][role]["json_sha256"] == PC.sha256(jsp)
    nA = js["n_used_a"]
    nB = js["n_used_b"]
    assert js["evaluations"] == (S * p * G1 + S) * nA * 2 + S * p * G1 * nB * 2
    assert isinstance(js["reliable"], bool)
    want = list(CSV_U) + list(CSV_T) + (list(CSV_V) if js_expect_ph else [])
    assert header == want, header
    assert len(rows) == p
    assert set(js["axes"]) == {"names", "bounds", "log_axes", "units"}
    return arr, rows, js


def test_nx1_contract():
    st = _state()
    PF, F = st["PF"], st["F"]
    code, lines = st["all_code"], st["all_lines"]
    assert code == 0, lines[-5:]
    passes = [ln for ln in lines if ln.startswith("PC CROSS OK")]
    assert len(passes) == len(st["pairs"]), lines
    for ln, pr in zip(passes, st["pairs"]):
        m = PASS_RE.match(ln)
        assert m and [m.group(1), m.group(2)] == pr, ln
        assert int(m.group(3)) == st["cfg"]["cross"]["n_ref"]
        assert int(m.group(4)) == st["cfg"]["cross"]["grid_1d"]
    for pr in st["pairs"]:
        _check_files(st["cfg"], pr, False)
    # --pair with `physical`: the _v columns
    names = PC.axes(st["cfg"], st["W"]["js"])["names"]
    d = _tmp("phys")
    path = PF.checks_config(d, st["labels"], st["pairs"],
                            physical={"log_axes": [names[1]], "units": {names[0]: "Hz"}})
    _write_nodes(path, list(st["pairs"][2]))
    pr = st["pairs"][2]
    code, lines = _main(["--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"],
                         "--checks", path, "--pair", pr[0], pr[1], "--ncpus", "2"])
    assert code == 0 and PASS_RE.match(lines[-1]), lines[-3:]
    cfg = PC.load(path)
    arr, rows, js = _check_files(cfg, pr, True)
    assert js["axes"]["log_axes"] == [names[1]] and js["axes"]["units"][0] == "Hz"
    for k, r in enumerate(rows):
        t = float(r["mean_a_t"])
        v = float(r["mean_a_v"])
        assert abs(v - (math.exp(t) if k == 1 else t)) <= 1e-12 * max(1.0, abs(v)), (k, t, v)
        assert r["unit"] == ("Hz" if k == 0 else "")
    # every line ASCII, the CSV cells parse as floats
    for r in rows:
        for col in CSV_U[2:] + CSV_T:
            float(r[col])
    print("    --all: %d pair(s) in %.1f s; last pass line: %s"
          % (len(passes), st["all_seconds"], passes[-1]))


def test_zz_fixture_untouched():
    st = _state()
    for root, before in st["snap"].items():
        after = _snapshot(root)
        changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
        assert not changed, changed[:10]
    print("    %s: unchanged" % ", ".join(sorted(st["snap"])))


# ---------------------------------------------------------------- runner

TESTS = [test_nx2_known_answers, test_nx3_brute_force, test_nx4_invariants,
         test_nx5_self_support, test_nx5_determinism, test_nx5_refusals, test_nx1_contract,
         test_zz_fixture_untouched]


def main():
    counts = {"PASS": 0, "FAIL": 0, "ERROR": 0, "SKIP": 0}
    for t in TESTS:
        t0 = time.time()
        try:
            t()
            status, detail = "PASS", ""
        except unittest.SkipTest as exc:
            status, detail = "SKIP", str(exc)
        except AssertionError:
            status, detail = "FAIL", traceback.format_exc()
        except Exception:
            status, detail = "ERROR", traceback.format_exc()
        counts[status] += 1
        print("%-5s  %-28s %7.1fs  %s" % (status, t.__name__, time.time() - t0,
                                          detail.strip().splitlines()[-1] if detail else ""))
        if status in ("FAIL", "ERROR"):
            print(detail)
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)
    print("-- %d pass, %d fail, %d error, %d skip"
          % (counts["PASS"], counts["FAIL"], counts["ERROR"], counts["SKIP"]))
    return 1 if counts["FAIL"] or counts["ERROR"] else 0


if __name__ == "__main__":
    sys.exit(main())
