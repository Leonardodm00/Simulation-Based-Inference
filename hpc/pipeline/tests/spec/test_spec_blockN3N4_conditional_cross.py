"""Spec tests of blocks N3 (pc_conditional.py) and N4 (pc_cross.py),
specs/POSTERIOR_CHECKS.md sec. 2.5, 2.6, "Block N3", "Block N4" and
amendment 1. Integration tester, 2026-12-14. The boundary N1 -> N3 and
N1 -> N4 on the REAL node files of spec_pc_world. The per-window member
densities come from pc_model.log_q_members (checked against sbi's
estimator.log_prob by test_smoke_pc_common); every aggregation ((D1),
(D2)), every normalisation and every statistic is recomputed here with
numpy / scipy from the spec.

Run: REC_FIXTURE=<dir> PC_FIXTURE=<dir> python3 -m pytest -q tests/spec/test_spec_blockN3N4_conditional_cross.py
"""

import json
import math
import os
import sys

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal
from scipy.special import logsumexp
from scipy.stats import wasserstein_distance, chisquare

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spec_pc_world as SW  # noqa: E402
import pc_common as PC  # noqa: E402
import pc_conditional as PCC  # noqa: E402
import pc_cross as PX  # noqa: E402

_CTX = {}


def ctx():
    if not _CTX:
        import pc_model as PM
        W = SW.world()
        cfg = PC.load(W["checks"])
        Wn = PC.windows(cfg, W["F"]["ecfg_rec"])
        c = PM.context(cfg, W["F"]["cfg_rec"], W["F"]["ecfg_rec"], Wn, 1)
        _CTX.update(c=c, PM=PM)
    return _CTX


def logpi(rows, U):
    """(D2) from the member densities: sum_i logsumexp_m log q_m - log M."""
    C = ctx()
    c = C["c"]
    L = C["PM"].log_q_members(c["models"], c["x"][np.asarray(rows)], U, c["batch"], 4096)
    return (logsumexp(L, axis=0) - math.log(L.shape[0])).sum(axis=1)


def masses(lf):
    lf = np.asarray(lf, dtype=np.float64)
    ok = np.isfinite(lf)
    f = np.zeros_like(lf)
    f[ok] = np.exp(lf[ok] - lf[ok].max())
    return f / f.sum()


def grid(G):
    return (np.arange(G) + 0.5) / G


# ------------------------------------------------------------------ pure (N3)

def test_slice_correlation_bivariate_normal():
    # NC2: narrow bivariate normal centred in the box, G = 200: rho within 1e-3
    g = grid(200)
    A, B = np.meshgrid(g, g, indexing="ij")
    for rho in (-0.7, 0.0, 0.5):
        s = 0.08
        za, zb = (A - 0.5) / s, (B - 0.5) / s
        lf = -(za ** 2 - 2 * rho * za * zb + zb ** 2) / (2 * (1 - rho ** 2))
        assert abs(PCC.slice_correlation(lf, g) - rho) < 1e-3
    lf = np.full((5, 5), -np.inf)
    lf[2, :] = 0.0                                       # all the mass in one row
    assert np.isnan(PCC.slice_correlation(lf, grid(5)))
    assert np.isnan(PCC.slice_correlation(np.full((4, 4), -np.inf), grid(4)))


def test_pair_points_layout_and_weighted_corr():
    th = np.linspace(0.1, 0.9, 4)
    g = grid(3)
    U = PCC.pair_points(th, 1, 3, g)
    for a in range(3):
        for b in range(3):
            row = U[a * 3 + b]
            assert row[1] == g[a] and row[3] == g[b] and row[0] == th[0] and row[2] == th[2]
    rng = np.random.default_rng(4)
    u = rng.normal(size=(500, 3)) @ np.array([[1, .5, 0], [0, 1, .3], [0, 0, 1]])
    w = rng.uniform(0, 1, 500)
    C = np.cov(u.T, aweights=w)
    R = C / np.sqrt(np.outer(np.diag(C), np.diag(C)))
    assert_allclose(PCC.weighted_corr(u, w), R, atol=1e-12)


# ------------------------------------------------------------------ pure (N4)

def test_support_hand_case_and_tie_band():
    j = np.array([-3.0, -2.0, -1.0, 0.0])
    w = np.array([0.1, 0.2, 0.3, 0.4])
    assert abs(PX.support(-2.0, j, w) - 0.3) < 1e-15
    assert abs(PX.support(-10.0, j, w)) < 1e-15
    assert abs(PX.support(5.0, j, w) - 1.0) < 1e-15
    # amendment 1: a point 1e-6 nats (relative ~ 1e-6) below its own value still counts itself
    assert abs(PX.support(-2.0 - 1e-6 * 3, j, w) - 0.3) < 1e-15
    # but not one 1e-3 below
    assert abs(PX.support(-2.0 - 1e-3, j, w) - 0.1) < 1e-15


def test_reference_points_follow_wbar():
    # (C1)/(X1): reference points are drawn with probability wbar ((P3)).
    a, _js = SW.node_files(SW.NODES[3])
    w = SW.wbar(a["logw"])
    S = 20000
    idx, u = PC.reference_points(a, S, 0)
    assert_array_equal(u, a["pool_u"][idx].astype(np.float64))
    cnt = np.bincount(idx, minlength=w.size)
    big = w * S >= 5                                        # chi-square validity
    obs = np.append(cnt[big], cnt[~big].sum())
    exp = np.append(w[big] * S, w[~big].sum() * S)
    # p > 1e-3 at a fixed seed: a clear verdict either way at S = 2e4
    assert chisquare(obs, exp).pvalue > 1e-3
    assert np.all(cnt[w == 0] == 0)


# ------------------------------------------------------------------ real files N1 -> N3

def test_conditional_files_against_node_files_and_densities():
    W = SW.world()
    cc = W["cfg"]["conditional"]
    G, G1, S = cc["grid"], cc["grid_1d"], cc["n_points"]
    for label in (SW.NODES[1], SW.NODES[3]):
        a, njs = SW.node_files(label)
        z = dict(np.load(os.path.join(W["out"], "conditional", "cond_%s.npz" % PC.slug(label))))
        js = json.load(open(os.path.join(W["out"], "conditional", "cond_%s.json" % PC.slug(label))))
        p = njs["p"]
        # (C1) fixed points
        idx, ref = PC.reference_points(a, S, cc["seed"])
        assert_array_equal(z["ref_idx"], idx)
        assert_array_equal(z["ref_u"], a["pool_u"][z["ref_idx"]].astype(np.float64))
        # invariants
        rho = z["rho"].astype(np.float64)
        assert rho.shape == (S, p, p) and z["rho"].dtype == np.float32
        assert_allclose(rho, np.transpose(rho, (0, 2, 1)), equal_nan=True)
        assert_allclose(rho[:, range(p), range(p)], 1.0)
        assert np.all(np.abs(rho[np.isfinite(rho)]) <= 1.0)
        with np.errstate(all="ignore"):
            n = np.isfinite(rho).sum(0)
            assert_array_equal(z["rho_n"], n)
            assert_allclose(z["rho_mean"], np.nanmean(rho, 0), atol=1e-6, equal_nan=True)
            sd = np.where(n > 1, np.nanstd(rho, 0, ddof=1), np.nan)
        off = ~np.eye(p, dtype=bool)
        assert_allclose(z["rho_sd"][off], sd[off], atol=1e-6, equal_nan=True)
        # (C5), (M2): from the node's pool under wbar
        w = SW.wbar(a["logw"])
        u = a["pool_u"].astype(np.float64)
        Cw = np.cov(u.T, aweights=w, bias=True)
        R = Cw / np.sqrt(np.outer(np.diag(Cw), np.diag(Cw)))
        assert_allclose(z["r_marginal"], np.clip(R, -1, 1), atol=1e-6)   # float32 storage
        assert_allclose(z["marg_sd"], np.sqrt(np.diag(Cw)), rtol=1e-5)
        # brute force (NC3): s = 0, pairs (0, 1) and (3, 7), and axis 2's 1-D conditional
        g, g1 = grid(G), grid(G1)
        for (j, k) in ((0, 1), (3, 7)):
            U = np.repeat(ref[0][None], G * G, 0)
            U[:, j] = np.repeat(g, G)
            U[:, k] = np.tile(g, G)
            f = masses(logpi(a["rows"], U)).reshape(G, G)
            pa, pb = f.sum(1), f.sum(0)
            ma, mb = pa @ g, pb @ g
            cov = np.sum(f * np.outer(g, g)) - ma * mb
            r = cov / math.sqrt((pa @ g ** 2 - ma ** 2) * (pb @ g ** 2 - mb ** 2))
            # 1e-5 as NC3; float32 storage of rho is ~6e-8
            assert abs(z["rho"][0, j, k] - r) < 1e-5, (label, j, k, z["rho"][0, j, k], r)
        U = np.repeat(ref[0][None], G1, 0)
        U[:, 2] = g1
        c = masses(logpi(a["rows"], U))
        mu = c @ g1
        assert abs(z["cond_mean"][0, 2] - mu) < 1e-5
        assert abs(z["cond_sd"][0, 2] - math.sqrt(c @ (g1 - mu) ** 2)) < 1e-5
        # json
        assert js["schema"] == "posterior_checks_conditional/1" and js["S"] == S
        npair = p * (p - 1) // 2
        assert js["evaluations"] == S * (npair * G * G + p * G1) * njs["n_used"] * njs["M"]


# ------------------------------------------------------------------ real files N1 -> N4

def test_cross_files_against_node_files_and_densities():
    W = SW.world()
    xc = W["cfg"]["cross"]
    S, G1 = xc["n_ref"], xc["grid_1d"]
    g1 = grid(G1)
    for A, B in SW.PAIRS:
        na, ja = SW.node_files(A)
        nb, jb = SW.node_files(B)
        stem = "cross_%s__vs__%s" % (PC.slug(A), PC.slug(B))
        z = dict(np.load(os.path.join(W["out"], "cross", stem + ".npz")))
        js = json.load(open(os.path.join(W["out"], "cross", stem + ".json")))
        csv = SW.read_csv(os.path.join(W["out"], "cross", stem + ".csv"))
        p = ja["p"]
        # (X1) from B
        idx, ref = PC.reference_points(nb, S, xc["seed"])
        assert_array_equal(z["ref_idx"], idx)
        assert_allclose(z["ref_u"], ref)
        # invariants NX4
        assert_allclose(z["delta"], z["mean_a"] - z["mean_b"], atol=1e-6)
        assert_allclose(z["curve_a"].sum(1), 1.0, atol=1e-5)
        assert_allclose(z["curve_b"].sum(1), 1.0, atol=1e-5)
        assert np.all((z["support"] >= 0) & (z["support"] <= 1))
        for k, r in enumerate(csv):
            assert_allclose(float(r["delta_mean_u"]), np.nanmean(z["delta"][:, k]), atol=1e-6)
            assert_allclose(float(r["mean_a_u"]), np.nanmean(z["mean_a"][:, k]), atol=1e-6)
            assert_allclose(float(r["delta_sd_u"]), np.nanstd(z["delta"][:, k], ddof=1), atol=1e-6)
            assert_allclose(float(r["share_positive"]), np.mean(z["delta"][:, k] > 0))
        # brute force NX3 at s = 0, axis 5
        k = 5
        U = np.repeat(ref[0][None], G1, 0)
        U[:, k] = g1
        ca = masses(logpi(na["rows"], U))
        cb = masses(logpi(nb["rows"], U))
        assert abs(z["mean_a"][0, k] - ca @ g1) < 1e-5
        assert abs(z["mean_b"][0, k] - cb @ g1) < 1e-5
        assert abs(z["w1"][0, k] - wasserstein_distance(g1, g1, ca, cb)) < 1e-5
        # (X5): a_s = log pi_A(theta) / |I_A|; e_s from A's stored joint and wbar
        n_a = na["rows"].size
        lp = logpi(na["rows"], ref)                       # log pi_A at the reference points
        a_s = lp / n_a
        jA = na["joint"].astype(np.float64) / n_a
        wA = SW.wbar(na["logw"])
        e = [np.sum(wA[jA <= x + 1e-5 * (1 + abs(x))]) for x in a_s]
        assert_allclose(z["support"], e, atol=1e-6)
        assert_allclose(js["support_min"], min(e), atol=1e-6)
        # the stored `logdens_a`: the spec labels it a_s (= log pi_A / |I_A|)
        LOGDENS.append((A, B, n_a, z["logdens_a"].astype(np.float64), lp, a_s))
        assert js["evaluations"] == (S * p * G1 + S) * n_a * ja["M"] + S * p * G1 * jb["n_used"] * jb["M"]


LOGDENS = []


def test_cross_logdens_a_is_a_s():
    """Spec "Block N4": `logdens_a` (S,) float32 (a_s); (X5): a_s = log
    pi_A(theta^(s)) / |I_A|. Fails while the file stores log pi_A itself."""
    if not LOGDENS:
        test_cross_files_against_node_files_and_densities()
    for A, B, n_a, got, lp, a_s in LOGDENS:
        assert_allclose(got, a_s, rtol=1e-5, atol=1e-4,
                        err_msg="%s | %s (|I_A| = %d): stored %s, log pi_A %s, a_s %s"
                        % (A, B, n_a, got, lp, a_s))
