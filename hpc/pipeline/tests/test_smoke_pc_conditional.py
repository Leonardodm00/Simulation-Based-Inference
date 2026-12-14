"""Smoke test of posterior_checks/pc_conditional.py -- Block N3 of
specs/POSTERIOR_CHECKS.md (sec. 2.5, (C1)-(C7); D-285), on the shared
fixture pc_fixture (rec_fixture's ensemble S-A1:A1, M = 2, bank `real`: 24
windows, 12 wells of 2 windows, 3 classes, p = 10; the first look sampled
with n_post 40).

Block N1 (pc_nodes.py) is not used: this test writes the node files itself
in N1's format (pc_common.NODE_KEYS, the json with its schema), with the
pool = every draw of the node's used windows (window ascending, then draw
index), L = pc_model.log_q_members(...) and the weights by (P2) and (P5)
written out here.

Checks (the oracles NC1-NC6 of the Block N3 entry)
    test_nc2_known_answers     NC2 pure: slice_correlation on a narrow
                               bivariate normal (G 200) within 1e-3,
                               independent axes 0, one-row mass NaN;
                               conditional_1d on a normal within 1e-3;
                               weighted_corr against numpy.cov(aweights=);
                               the whole (C2)-(C4), (C6) chain on a 3-D
                               normal: rho_mean the partial correlations,
                               the 1-D conditionals' closed form; the point
                               layout and the chunking (max_points)
    test_nc3_brute_force       NC3 one node (a well), s = 0, two pairs and
                               one axis recomputed point by point with
                               pc_model.node_logdensity and loop formulas
                               (1e-5); the fixed points equal
                               pc_common.reference_points
    test_nc4_invariants        NC4 rho symmetric, unit diagonal, |rho| <= 1,
                               rho_mean / rho_sd / rho_n from the finite
                               rho[s]; the CSV against the npz; cond_sd_mean,
                               marg_sd, r_marginal from the node file
    test_nc5_well_vs_windows   NC5 a window node's density is q_E of its
                               window (the first look's stored density at
                               pool points, oracle_tol); a well's density is
                               the sum of its windows' densities
    test_nc6_member_repeat     NC6 (C7): rho_mean_member[m], rho_n_member[m]
                               against the pure functions on pi_{n,m} at
                               member m's fixed points (1e-5)
    test_nc6_determinism       NC6 the same node twice: identical files
    test_nc6_refusals          NC6 a label not in nodes, a missing node file,
                               a stale node file: exit 3, REFUSE, nothing
                               written
    test_nc1_contract          NC1 keys, shapes, dtypes, CSV, json keys
                               (strict JSON), pass line, exit 0, --all, exit 2
                               on bad arguments
    test_zz_fixture_untouched  the fixture folders are not written

Run
    REC_FIXTURE=<dir> PC_FIXTURE=<dir> python3 hpc/pipeline/tests/test_smoke_pc_conditional.py
        One PASS / FAIL / ERROR / SKIP line per check, the failures in full,
        a summary; exit 1 on a failure or an error.

Pure ASCII, LF only.
"""

import contextlib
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
sys.path.insert(0, _HERE)
import pc_fixture as PF  # noqa: E402

import pc_common as PC  # noqa: E402

P_FIX = 10
# Block N3's npz table, copied from the spec: key -> (shape(S, p, M), dtype)
TABLE = {
    "ref_idx": (lambda S, p, M: (S,), np.int64),
    "ref_u": (lambda S, p, M: (S, p), np.float64),
    "rho": (lambda S, p, M: (S, p, p), np.float32),
    "rho_mean": (lambda S, p, M: (p, p), np.float32),
    "rho_sd": (lambda S, p, M: (p, p), np.float32),
    "rho_n": (lambda S, p, M: (p, p), np.int64),
    "r_marginal": (lambda S, p, M: (p, p), np.float32),
    "cond_mean": (lambda S, p, M: (S, p), np.float32),
    "cond_sd": (lambda S, p, M: (S, p), np.float32),
    "cond_sd_mean": (lambda S, p, M: (p,), np.float32),
    "marg_sd": (lambda S, p, M: (p,), np.float32),
}
TABLE_MEMBER = {
    "rho_mean_member": (lambda S, p, M: (M, p, p), np.float32),
    "rho_n_member": (lambda S, p, M: (M, p, p), np.int64),
}
JSON_KEYS = ("schema", "label", "S", "grid", "grid_1d", "seed", "member_repeat", "p", "n_used",
             "M", "evaluations", "nan_slices", "ess", "reliable", "axes", "node_file", "checks",
             "seconds", "ncpus")
CSV_COLUMNS = ["axis_j", "axis_k", "r_marginal", "rho_mean", "rho_sd", "rho_n"]
PASS_RE = re.compile(r"^PC CONDITIONAL OK: (\S+): S (\d+), (\d+) pair\(s\), grid (\d+), "
                     r"(\d+) density evaluation\(s\), (\d+) undefined slice\(s\), (\S+) s$")
_ST = {}
_TMP = []


def _mod():
    import pc_conditional as N3
    return N3


def _tmp(tag):
    d = tempfile.mkdtemp(prefix="pc_n3_%s_" % tag)
    _TMP.append(d)
    return d


def _snapshot(root):
    out = {}
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f)
            # content, not mtime: pc_fixture.fixture() rewrites look_config.json
            # (the same bytes) in every process that calls it
            out[p] = PC.sha256(p)
    return out


# ---------------------------------------------------------------- node files (N1's format)

def _node_arrays(c, W, ctx, label):
    """A node file's arrays and json, by (P1), (P2), (P5) written out here."""
    pos, used = PC.node_windows(W, label)
    n_w, n_post, M = int(used.size), int(W["draws"].shape[1]), int(ctx["M"])
    rows = W["rows"][used].astype(np.int64)
    pool_win = np.repeat(np.arange(n_w, dtype=np.int64), n_post)       # window ascending
    pool_draw = np.tile(np.arange(n_post, dtype=np.int64), n_w)        # then draw index
    pool_member = W["draw_member"][pool_draw].astype(np.int64)
    pool_u = np.asarray(W["draws"][used][pool_win, pool_draw], dtype=np.float32)
    N = pool_u.shape[0]
    x = ctx["x"][rows]
    import pc_model as PM
    L = PM.log_q_members(ctx["models"], x, pool_u, ctx["batch"], c["max_points"])  # (M, N, n_w)
    with np.errstate(invalid="ignore"):
        T = logsumexp(L, axis=0) - math.log(M)               # T[c, i] = log q_E(u_c | x_i)
        joint = T.sum(axis=1)                                # (P2) J_n(c)
        log_g = logsumexp(T, axis=1) - math.log(n_w)         # (P2) log g_n(c)
        logw = np.where(np.isfinite(joint), joint - log_g, -np.inf)
        Lm = L[pool_member, np.arange(N)]                    # (N, n_w) L[m(c), c, i]
        joint_m = Lm.sum(axis=1)                             # (P5)
        log_gm = logsumexp(Lm, axis=1) - math.log(n_w)
        logw_m = np.where(np.isfinite(joint_m), joint_m - log_gm, -np.inf)
    ess = PC.ess(PC.normalised(logw))
    ess_m = np.array([PC.ess(PC.normalised(np.where(pool_member == m, logw_m, -np.inf)))
                      for m in range(M)], dtype=np.float32)
    arrays = {"rows": rows, "pool_win": pool_win, "pool_draw": pool_draw,
              "pool_member": pool_member, "pool_u": pool_u,
              "joint": joint.astype(np.float32), "log_g": log_g.astype(np.float32),
              "logw": logw.astype(np.float32), "joint_member": joint_m.astype(np.float32),
              "logw_member": logw_m.astype(np.float32), "ess_member": ess_m}
    A = PC.axes(c, W["js"])
    js = {"schema": PC.NODE_SCHEMA, "label": label, "level": label.split(":")[0],
          "ensemble": W["js"].get("ensemble"), "bank": W["js"].get("bank"), "M": M,
          "n_post": n_post, "p": int(pool_u.shape[1]), "n_windows": int(pos.size),
          "n_contaminated": int(W["contaminated"][pos].sum()), "n_flagged": 0,
          "n_used": n_w, "exclude_flagged": bool(c["exclude_flagged"]), "N": int(N),
          "draws_per_window_member": n_post // M, "ess": ess, "ess_min": c["ess_min"],
          "reliable": bool(ess >= c["ess_min"]), "ess_member": ess_m.tolist(),
          "own_max_abs_nats": None, "nonfinite_joint": int(np.sum(~np.isfinite(joint))),
          "axes": {"names": A["names"],
                   "bounds": None if A["bounds"] is None else A["bounds"].tolist(),
                   "log_axes": None, "units": None},
          "shards": [], "checks": c["_path"], "config": None, "eval_config": None,
          "seconds": 0.0, "ncpus": 1}
    return arrays, js


def _write_node(c, arrays, js):
    npz, jp = PC.node_paths(c, js["label"])
    PC.write_npz_atomic(npz, arrays)
    PC.write_json_atomic(jp, js)


def _setup():
    """The fixture, a base checks configuration whose node files exist,
    the windows and the members (loaded once)."""
    if _ST:
        return _ST
    import pc_model as PM
    F = PF.fixture()
    _ST["snap"] = (_snapshot(F["dir"]), _snapshot(F["rec"]["root"])
                   if isinstance(F.get("rec"), dict) and "root" in F["rec"] else {})
    base = _tmp("base")
    probe = PC.load(PF.checks_config(base, [PF.WELL(0)]))
    W = PC.windows(probe, F["ecfg_rec"])
    w0 = int(W["well"][0])
    win = W["rows"][W["well"] == w0].tolist()
    g0 = int(W["cls"][0])
    labels = {"well": PF.WELL(w0), "win0": PF.WINDOW(win[0]), "win1": PF.WINDOW(win[1]),
              "group": PF.GROUP(g0)}
    nodes = [labels[k] for k in ("well", "win0", "win1", "group")]
    path = PF.checks_config(base, nodes)
    c = PC.load(path)
    ctx = PM.context(c, F["cfg_rec"], F["ecfg_rec"], W, ncpus=2)
    for lab in nodes:
        a, js = _node_arrays(c, W, ctx, lab)
        _write_node(c, a, js)
    _ST.update(F=F, base=base, path=path, cfg=c, W=W, ctx=ctx, labels=labels, nodes=nodes)
    return _ST


def _config(tag, nodes=None, **over):
    """A fresh checks configuration whose out_root holds a copy of the base
    node files."""
    st = _setup()
    d = _tmp(tag)
    path = PF.checks_config(d, nodes if nodes is not None else st["nodes"], **over)
    c = PC.load(path)
    shutil.copytree(PC.paths(st["cfg"])["nodes"], PC.paths(c)["nodes"])
    return path, c


def _run(path, label, log=None):
    st = _setup()
    lines = []
    prov = _mod().run(st["F"]["cfg_rec"], st["F"]["ecfg_rec"], path, label, log=lines.append,
                      ctx=st["ctx"], W=st["W"])
    c = PC.load(path)
    npz, csvp, jp = _mod().conditional_paths(c, label)
    with np.load(npz) as f:
        z = dict((k, f[k]) for k in f.files)
    return z, prov, lines, (npz, csvp, jp)


def _main(argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = _mod().main(argv)
    return code, buf.getvalue().splitlines()


def _ref_corr(logf, g):
    """(C2)-(C3) by explicit loops (the reference formula)."""
    G = len(g)
    mx = max(v for v in logf.ravel() if math.isfinite(v))
    f = [[math.exp(logf[a][b] - mx) if math.isfinite(logf[a][b]) else 0.0 for b in range(G)]
         for a in range(G)]
    Z = sum(sum(r) for r in f)
    Ea = sum(f[a][b] * g[a] for a in range(G) for b in range(G)) / Z
    Eb = sum(f[a][b] * g[b] for a in range(G) for b in range(G)) / Z
    Eab = sum(f[a][b] * g[a] * g[b] for a in range(G) for b in range(G)) / Z
    Eaa = sum(f[a][b] * g[a] * g[a] for a in range(G) for b in range(G)) / Z
    Ebb = sum(f[a][b] * g[b] * g[b] for a in range(G) for b in range(G)) / Z
    return (Eab - Ea * Eb) / math.sqrt((Eaa - Ea * Ea) * (Ebb - Eb * Eb))


# ---------------------------------------------------------------- tests

def test_nc2_known_answers():
    N3 = _mod()
    # a narrow bivariate normal centred in the box; G = 200: the cell 0.005 is
    # 1/16 sd, the box edges 6 sd away: discretisation and truncation << 1e-3
    G, sd = 200, 0.08
    g = PC.grid(G)
    A, B = np.meshgrid(g, g, indexing="ij")
    for rho in (0.6, -0.35, 0.0):
        za, zb = (A - 0.5) / sd, (B - 0.5) / sd
        logf = -0.5 * (za * za - 2 * rho * za * zb + zb * zb) / (1 - rho * rho)
        r = N3.slice_correlation(logf, g)
        assert abs(r - rho) < 1e-3, (rho, r)
    # independent axes: f an outer product, the covariance 0 up to rounding
    logf = -0.5 * ((A - 0.3) / 0.1) ** 2 - np.abs(B - 0.7) / 0.05
    assert abs(N3.slice_correlation(logf, g)) < 1e-10
    # all the mass in one row: Var(g_a) = 0 -> NaN; no finite entry -> NaN
    one = np.full((6, 6), -np.inf)
    one[2, :] = np.linspace(0, 1, 6)
    assert math.isnan(N3.slice_correlation(one, PC.grid(6)))
    assert math.isnan(N3.slice_correlation(np.full((6, 6), np.nan), PC.grid(6)))
    # a non-finite entry counts as mass 0
    lf = np.random.default_rng(1).normal(size=(6, 6))
    lf2 = lf.copy()
    lf2[0, 0] = np.nan
    lf3 = lf.copy()
    lf3[0, 0] = -1e6
    assert abs(N3.slice_correlation(lf2, PC.grid(6)) - N3.slice_correlation(lf3, PC.grid(6))) < 1e-12
    assert abs(N3.slice_correlation(lf, PC.grid(6)) - _ref_corr(lf, PC.grid(6))) < 1e-12
    # conditional_1d on a normal (G1 200): mean and sd within 1e-3
    g1 = PC.grid(200)
    mu, s, c = N3.conditional_1d(-0.5 * ((g1 - 0.42) / 0.07) ** 2, g1)
    assert abs(mu - 0.42) < 1e-3 and abs(s - 0.07) < 1e-3, (mu, s)
    assert abs(c.sum() - 1) < 1e-12 and c.shape == (200,)
    m2, s2, c2 = N3.conditional_1d(np.full(5, -np.inf), PC.grid(5))
    assert math.isnan(m2) and math.isnan(s2) and np.all(np.isnan(c2))
    # weighted_corr against numpy.cov(aweights=): the normalisation of the
    # covariance cancels in the correlation; 1e-12 is rounding
    rng = np.random.default_rng(3)
    u = rng.random((500, 4))
    u[:, 1] += 0.5 * u[:, 0]
    w = rng.random(500)
    ref = np.cov(u.T, aweights=w)
    ref = ref / np.sqrt(np.outer(np.diag(ref), np.diag(ref)))
    got = N3.weighted_corr(u, w)
    assert np.allclose(got, ref, atol=1e-12, rtol=0), np.abs(got - ref).max()
    u[:, 3] = 0.25                                                    # an axis of variance 0
    r3 = N3.weighted_corr(u, w)
    assert np.all(np.isnan(r3[3, :])) and np.all(np.isnan(r3[:, 3])) and r3[0, 0] == 1.0
    # the point layout: row a*G + b has u_j = g_a, u_k = g_b
    th = np.linspace(0.1, 0.9, 5)
    P = N3.pair_points(th, 1, 3, PC.grid(4))
    for a in range(4):
        for b in range(4):
            want = th.copy()
            want[1], want[3] = PC.grid(4)[a], PC.grid(4)[b]
            assert np.array_equal(P[a * 4 + b], want)
    # the whole chain on a 3-D normal (sd about 0.04): the conditional
    # correlation of a Gaussian at any fixed point is the partial correlation
    # -Lam_jk / sqrt(Lam_jj Lam_kk); the 1-D conditional has mean
    # mu_k - sum_{l != k} Lam_kl (theta_l - mu_l) / Lam_kk and sd Lam_kk^-1/2.
    # G 80, G1 160 (cells <= 1/3 conditional sd): within 2e-3
    mu3 = np.array([0.5, 0.45, 0.55])
    corr = np.array([[1, 0.6, -0.3], [0.6, 1, 0.2], [-0.3, 0.2, 1.0]])
    Sig = corr * 0.04 ** 2
    Lam = np.linalg.inv(Sig)
    calls = []

    def logdens(U):
        calls.append(U.shape[0])
        d = np.asarray(U, dtype=np.float64) - mu3
        return -0.5 * np.einsum("ni,ij,nj->n", d, Lam, d)
    theta = rng.multivariate_normal(mu3, Sig, size=4)
    st = N3.conditional_stats(logdens, theta, 80, 160, True, 10 ** 7)
    pc = -Lam / np.sqrt(np.outer(np.diag(Lam), np.diag(Lam)))
    np.fill_diagonal(pc, 1.0)
    assert np.allclose(st["rho_mean"], pc, atol=2e-3), (st["rho_mean"], pc)
    assert np.all(st["rho_n"] == 4) and np.nanmax(st["rho_sd"]) < 2e-3
    for s in range(4):
        for k in range(3):
            d = theta[s] - mu3
            cm = mu3[k] - (Lam[k] @ d - Lam[k, k] * d[k]) / Lam[k, k]
            assert abs(st["cond_mean"][s, k] - cm) < 2e-3, (s, k)
            assert abs(st["cond_sd"][s, k] - Lam[k, k] ** -0.5) < 2e-3
    # chunking: max_points 7 gives the same numbers, every call <= 7 points
    calls[:] = []
    st7 = N3.conditional_stats(logdens, theta, 80, 160, True, 7)
    assert max(calls) <= 7 and sum(calls) == st7["n_points"] == 4 * (3 * 6400 + 3 * 160)
    for k in ("rho", "cond_mean", "cond_sd"):
        assert np.array_equal(st[k], st7[k], equal_nan=True), k
    print("    3-D normal: max |rho_mean - partial corr| %.1e"
          % np.abs(st["rho_mean"] - pc).max())


def test_nc3_brute_force():
    import pc_model as PM
    st = _setup()
    lab = st["labels"]["well"]
    path, c = _config("nc3")
    z, prov, lines, _f = _run(path, lab)
    node, _js = PC.read_node(c, lab)
    S, seed = c["conditional"]["n_points"], c["conditional"]["seed"]
    idx, ref = PC.reference_points(node, S, seed)
    assert np.array_equal(z["ref_idx"], idx) and np.array_equal(z["ref_u"], ref)
    G, G1 = c["conditional"]["grid"], c["conditional"]["grid_1d"]
    g, g1 = list(PC.grid(G)), list(PC.grid(G1))
    x = st["ctx"]["x"][node["rows"]]
    th = z["ref_u"][0]
    worst = 0.0
    for (j, k) in ((0, 1), (3, 7)):
        pts = []
        for a in range(G):
            for b in range(G):
                u = th.copy()
                u[j], u[k] = g[a], g[b]
                pts.append(u)
        ld = PM.node_logdensity(st["ctx"]["models"], x, np.array(pts), st["ctx"]["batch"], 10 ** 6)
        logf = [[ld[a * G + b] for b in range(G)] for a in range(G)]
        r = _ref_corr(np.array(logf), g)
        worst = max(worst, abs(r - float(z["rho"][0, j, k])), abs(r - float(z["rho"][0, k, j])))
    # one axis's 1-D conditional at s = 0
    k = 2
    pts = []
    for a in range(G1):
        u = th.copy()
        u[k] = g1[a]
        pts.append(u)
    ld = PM.node_logdensity(st["ctx"]["models"], x, np.array(pts), st["ctx"]["batch"], 10 ** 6)
    mx = max(ld)
    wts = [math.exp(v - mx) for v in ld]
    Z = sum(wts)
    m = sum(w * gg for w, gg in zip(wts, g1)) / Z
    sd = math.sqrt(sum(w * (gg - m) ** 2 for w, gg in zip(wts, g1)) / Z)
    worst1 = max(abs(m - float(z["cond_mean"][0, k])), abs(sd - float(z["cond_sd"][0, k])))
    # 1e-5: float32 storage (relative 6e-8) and the flows' float32 evaluation
    # in other batches; far below any correlation that matters
    assert worst < 1e-5 and worst1 < 1e-5, (worst, worst1)
    print("    %s s=0: pairs (0,1), (3,7) max |diff| %.1e; axis 2 %.1e"
          % (lab, worst, worst1))


def test_nc4_invariants():
    st = _setup()
    lab = st["labels"]["group"]
    path, c = _config("nc4")
    z, prov, lines, files = _run(path, lab)
    rho = z["rho"].astype(np.float64)
    p = rho.shape[1]
    assert np.array_equal(rho, np.transpose(rho, (0, 2, 1)), equal_nan=True)
    assert np.all(rho[:, np.arange(p), np.arange(p)] == 1.0)
    fin = np.isfinite(rho)
    assert np.all(np.abs(rho[fin]) <= 1.0)
    n = fin.sum(axis=0)
    assert np.array_equal(z["rho_n"], n)
    with np.errstate(invalid="ignore"):
        mean = np.nanmean(np.where(fin, rho, np.nan), axis=0)
        sd = np.nanstd(np.where(fin, rho, np.nan), axis=0, ddof=1)
    sd[n < 2] = np.nan
    # float32 storage of the float64 statistics: 1e-6
    assert np.allclose(z["rho_mean"], mean, atol=1e-6, equal_nan=True)
    assert np.allclose(z["rho_sd"], sd, atol=1e-6, equal_nan=True)
    assert np.allclose(np.diag(z["rho_mean"]), 1.0)
    iu = np.triu_indices(p, 1)
    assert prov["nan_slices"] == int(np.sum(~fin[:, iu[0], iu[1]]))
    # the CSV is the npz
    with open(files[1]) as fh:
        rows = [r.split(",") for r in fh.read().splitlines()]
    assert rows[0] == CSV_COLUMNS and len(rows) == 1 + p * (p - 1) // 2
    names = prov["axes"]["names"]
    for r, (j, k) in zip(rows[1:], zip(*iu)):
        assert r[0] == names[j] and r[1] == names[k]
        for col, key in ((2, "r_marginal"), (3, "rho_mean"), (4, "rho_sd")):
            v = float(r[col])
            assert (math.isnan(v) and math.isnan(z[key][j, k])) or v == float(z[key][j, k])
        assert int(r[5]) == int(z["rho_n"][j, k])
    # cond_sd_mean, marg_sd, r_marginal from the node file (P3)
    node, _js = PC.read_node(c, lab)
    assert np.allclose(z["cond_sd_mean"], np.nanmean(z["cond_sd"].astype(np.float64), axis=0),
                       atol=1e-6)
    w = PC.normalised(node["logw"])
    u = node["pool_u"].astype(np.float64)
    m = w @ u
    var = w @ ((u - m) ** 2)
    assert np.allclose(z["marg_sd"], np.sqrt(var), atol=1e-6)
    cv = (u - m).T @ ((u - m) * w[:, None])
    assert np.allclose(z["r_marginal"], cv / np.sqrt(np.outer(var, var)), atol=1e-6)
    assert np.all(z["cond_sd"] > 0) and np.all((z["cond_mean"] > 0) & (z["cond_mean"] < 1))
    print("    %s: %d window(s), %d undefined slice(s), median cond_sd/marg_sd %.2f"
          % (lab, prov["n_used"], prov["nan_slices"],
             float(np.median(z["cond_sd_mean"] / z["marg_sd"]))))


def test_nc5_well_vs_windows():
    st = _setup()
    N3, c, ctx = _mod(), st["cfg"], dict(st["ctx"])
    ctx["max_points"] = c["max_points"]
    L = st["labels"]
    tol = float(c["_look"]["oracle_tol"])
    worst = 0.0
    dens_w = []
    U = None
    for key in ("win0", "win1"):
        node, _js = PC.read_node(c, L[key])
        assert node["rows"].size == 1
        f = N3.density_fn(ctx, node["rows"])
        u = node["pool_u"]
        d = f(u)
        row = int(node["rows"][0])
        stored = None
        for sh in st["W"]["shards"]:
            with np.load(sh["npz"]) as z:
                hit = np.flatnonzero(z["rows"] == row)
                if hit.size:
                    stored = z["logq_draws"][int(hit[0])][node["pool_draw"]].astype(np.float64)
        assert stored is not None
        worst = max(worst, float(np.max(np.abs(d - stored))))
        if U is None:
            wnode, _ = PC.read_node(c, L["well"])
            U = np.concatenate([wnode["pool_u"][:20], np.random.default_rng(0).random((30, P_FIX))
                                * 0.8 + 0.1]).astype(np.float32)
        dens_w.append(f(U))
    assert worst <= tol, (worst, tol)
    wnode, _ = PC.read_node(c, L["well"])
    dw = N3.density_fn(ctx, wnode["rows"])(U)
    fin = np.isfinite(dw)
    assert np.array_equal(fin, np.isfinite(dens_w[0] + dens_w[1]))
    # 1e-4 nats: the flows run in float32 and their output depends on the
    # batch's composition (two windows together vs one at a time; 9e-6 seen
    # here); the shared modules' own brute-force check uses 1e-4 too
    gap = float(np.max(np.abs(dw[fin] - (dens_w[0] + dens_w[1])[fin])))
    assert gap < 1e-4, gap
    print("    window vs first look: max %.1e nats (tol %.0e); well - sum of windows: max %.1e nats"
          % (worst, tol, gap))


def test_nc6_member_repeat():
    import pc_model as PM
    st = _setup()
    N3 = _mod()
    lab = st["labels"]["well"]
    cc = dict(PC.load(st["path"])["conditional"])
    cc["member_repeat"] = True
    path, c = _config("nc6m", conditional=cc)
    z, prov, lines, _f = _run(path, lab)
    M = st["ctx"]["M"]
    S, G = c["conditional"]["n_points"], c["conditional"]["grid"]
    assert prov["member_repeat"] is True
    for key, (shape, dt) in TABLE_MEMBER.items():
        assert z[key].shape == shape(S, P_FIX, M) and z[key].dtype == dt, key
    node, _js = PC.read_node(c, lab)
    x = st["ctx"]["x"][node["rows"]]
    g = PC.grid(G)
    worst = 0.0
    for m in range(M):
        _i, ref = PC.reference_points(node, S, c["conditional"]["seed"], member=m)
        rho = np.full((S, P_FIX, P_FIX), np.nan)
        for s in range(S):
            for j, k in N3.pairs_of(P_FIX):
                ld = PM.node_logdensity(st["ctx"]["models"], x, N3.pair_points(ref[s], j, k, g),
                                        st["ctx"]["batch"], 10 ** 6, member=m)
                rho[s, j, k] = rho[s, k, j] = N3.slice_correlation(ld.reshape(G, G), g)
            rho[s, np.arange(P_FIX), np.arange(P_FIX)] = 1.0
        mean, _sd, n = N3.summarise_rho(rho)
        assert np.array_equal(z["rho_n_member"][m], n)
        worst = max(worst, float(np.nanmax(np.abs(z["rho_mean_member"][m] - mean))))
    assert worst < 1e-5, worst
    want = (S * (45 * G * G + P_FIX * c["conditional"]["grid_1d"]) * M + M * S * 45 * G * G) \
        * int(node["rows"].size)
    assert prov["evaluations"] == want, (prov["evaluations"], want)
    print("    %s: member repeat max |diff| %.1e" % (lab, worst))


def test_nc6_determinism():
    st = _setup()
    lab = st["labels"]["well"]
    p1, _c1 = _config("det1")
    p2, _c2 = _config("det2")
    z1, _a, _l, f1 = _run(p1, lab)
    z2, _b, _l, f2 = _run(p2, lab)
    assert sorted(z1) == sorted(z2)
    for k in z1:
        assert np.array_equal(z1[k], z2[k], equal_nan=True), k
    assert open(f1[1]).read() == open(f2[1]).read()


def _refuses(argv, want):
    code, out = _main(argv)
    assert code == 3, (code, out[-3:])
    assert out and out[-1].startswith("REFUSE: ") and want in out[-1], out[-3:]
    return out[-1]


def test_nc6_refusals():
    st = _setup()
    F, L = st["F"], st["labels"]
    got = []
    # a label not in nodes (a valid node of the bank)
    path, c = _config("ref1", nodes=[L["well"]])
    base = ["--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"], "--checks", path]
    got.append(_refuses(base + ["--node", L["group"]], "not one of the configuration's nodes"))
    # a missing node file
    os.remove(PC.node_paths(c, L["well"])[0])
    got.append(_refuses(base + ["--node", L["well"]], "is missing"))
    assert not os.path.isdir(PC.paths(c)["conditional"])
    # a stale node file (rows that are not the node's used windows)
    path2, c2 = _config("ref2")
    a, js = _node_arrays(c2, st["W"], st["ctx"], L["well"])
    a["rows"] = a["rows"] + 1
    _write_node(c2, a, js)
    try:
        _mod().run(F["cfg_rec"], F["ecfg_rec"], path2, L["well"], log=lambda t: None,
                   ctx=st["ctx"], W=st["W"])
        raise AssertionError("a stale node file was not refused")
    except PC.PCRefuse as exc:
        got.append("REFUSE: %s" % exc)
    assert not os.path.isdir(PC.paths(c2)["conditional"])
    print("    %d refusal(s):\n      %s" % (len(got), "\n      ".join(g[:110] for g in got)))


def test_nc1_contract():
    st = _setup()
    F, L = st["F"], st["labels"]
    path, c = _config("nc1", nodes=[L["well"], L["win0"]])
    base = ["--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"], "--checks", path]
    code, out = _main(base + ["--node", L["well"], "--ncpus", "2"])
    assert code == 0, out[-3:]
    m = PASS_RE.match(out[-1])
    assert m and m.group(1) == L["well"], out[-1]
    S, G, G1 = (c["conditional"][k] for k in ("n_points", "grid", "grid_1d"))
    assert (int(m.group(2)), int(m.group(3)), int(m.group(4))) == (S, 45, G)
    npz, csvp, jp = _mod().conditional_paths(c, L["well"])
    with np.load(npz) as f:
        z = dict((k, f[k]) for k in f.files)
    assert set(z) == set(TABLE), sorted(z)
    for key, (shape, dt) in TABLE.items():
        assert z[key].shape == shape(S, P_FIX, 2) and z[key].dtype == dt, (key, z[key].shape,
                                                                           z[key].dtype)
    with open(jp) as fh:
        txt = fh.read()

    def _no_nan(x):
        raise AssertionError("non-strict JSON constant %s" % x)
    js = json.loads(txt, parse_constant=_no_nan)
    assert set(js) == set(JSON_KEYS), sorted(set(js) ^ set(JSON_KEYS))
    assert js["schema"] == "posterior_checks_conditional/1" and js["label"] == L["well"]
    assert (js["S"], js["grid"], js["grid_1d"], js["p"], js["M"], js["n_used"]) == \
        (S, G, G1, P_FIX, 2, 2)
    assert js["evaluations"] == int(m.group(5)) == S * (45 * G * G + P_FIX * G1) * 2 * 2
    assert js["nan_slices"] == int(m.group(6)) and js["member_repeat"] is False
    nj = PC.node_paths(c, L["well"])
    assert js["node_file"]["npz_sha256"] == PC.sha256(nj[0])
    assert js["node_file"]["json_sha256"] == PC.sha256(nj[1])
    assert js["checks"] == c["_path"] and js["axes"]["names"] == ["phi%d" % i for i in range(10)]
    assert any(re.search(r"\d+ density evaluation", t) for t in out[:-1]), "no evaluation log"
    with open(csvp) as fh:
        assert fh.readline().strip().split(",") == CSV_COLUMNS
    # --all: every node, one pass line each
    path2, c2 = _config("nc1all", nodes=[L["well"], L["win0"]])
    code, out = _main(["--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"], "--checks", path2,
                       "--all"])
    assert code == 0, out[-3:]
    ok = [PASS_RE.match(t) for t in out if t.startswith("PC CONDITIONAL OK")]
    assert [x.group(1) for x in ok] == [L["well"], L["win0"]], out
    for lab in (L["well"], L["win0"]):
        assert all(os.path.isfile(p) for p in _mod().conditional_paths(c2, lab))
    # exit 2 on bad arguments
    for bad in (base, base + ["--node", L["well"], "--all"], ["--node", L["well"]],
                base + ["--node", L["well"], "--ncpus", "0"]):
        with contextlib.redirect_stderr(io.StringIO()):
            code, _o = _main(bad)
        assert code == 2, (bad, code)
    print("    " + out[-1])


def test_zz_fixture_untouched():
    st = _setup()
    before_pc, before_rec = st["snap"]
    assert _snapshot(st["F"]["dir"]) == before_pc
    if before_rec:
        assert _snapshot(st["F"]["rec"]["root"]) == before_rec


TESTS = [test_nc2_known_answers, test_nc3_brute_force, test_nc4_invariants,
         test_nc5_well_vs_windows, test_nc6_member_repeat, test_nc6_determinism,
         test_nc6_refusals, test_nc1_contract, test_zz_fixture_untouched]


def main():
    need = [t for t in TESTS if t is not test_nc2_known_answers]
    fixture_ok = bool(os.environ.get("REC_FIXTURE")) or bool(os.environ.get("PC_FIXTURE"))
    try:
        import torch  # noqa: F401
        import sbi  # noqa: F401
    except ImportError as exc:
        fixture_ok, why = False, "no torch / sbi: %s" % exc
    else:
        why = "REC_FIXTURE / PC_FIXTURE not set"
    results = []
    for t in TESTS:
        t0 = time.time()
        if t in need and not fixture_ok:
            results.append((t.__name__, "SKIP", 0.0, why))
            continue
        try:
            t()
            status, detail = "PASS", ""
        except unittest.SkipTest as exc:
            status, detail = "SKIP", str(exc)
        except AssertionError:
            status, detail = "FAIL", traceback.format_exc()
        except Exception:
            status, detail = "ERROR", traceback.format_exc()
        results.append((t.__name__, status, time.time() - t0, detail))
        print("%-5s  %-28s %7.1fs" % (status, t.__name__, time.time() - t0), flush=True)
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)
    for name, status, _s, detail in results:
        if status in ("FAIL", "ERROR", "SKIP"):
            print("\n---- %s: %s\n%s" % (status, name, detail.strip()))
    counts = dict((s, sum(1 for r in results if r[1] == s))
                  for s in ("PASS", "FAIL", "ERROR", "SKIP"))
    print("\n-- " + ", ".join("%d %s" % (n, s.lower()) for s, n in counts.items()))
    return 1 if counts["FAIL"] + counts["ERROR"] else 0


if __name__ == "__main__":
    sys.exit(main())
