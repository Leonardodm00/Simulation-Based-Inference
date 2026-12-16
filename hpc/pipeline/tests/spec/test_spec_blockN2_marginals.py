"""Spec tests of block N2 (pc_marginals.py), specs/POSTERIOR_CHECKS.md sec.
2.4 and "Block N2". Integration tester, 2026-12-14. Expected values from
the spec with numpy / scipy; the boundary N1 -> N2 on the REAL node files of
spec_pc_world.

Run: REC_FIXTURE=<dir> PC_FIXTURE=<dir> python3 -m pytest -q tests/spec/test_spec_blockN2_marginals.py
"""

import json
import os
import sys

import numpy as np
from numpy.testing import assert_allclose
from scipy.stats import wasserstein_distance, beta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spec_pc_world as SW  # noqa: E402
import pc_marginals as PMG  # noqa: E402


def q_exact(u, w, q):
    """(M1) with exact arithmetic on the running sum: the first sorted u
    whose running weight is >= q, the comparison made with a 1e-9 band so
    that float rounding of the cumulative sum does not decide ties (the
    spec's W >= q is a statement about the exact sum)."""
    o = np.argsort(u, kind="mergesort")
    W = np.cumsum(np.asarray(w, dtype=np.float64)[o]) / np.sum(w)
    i = int(np.flatnonzero(W >= q - 1e-9)[0])
    return float(u[o][i])


# ------------------------------------------------------------------ pure

def test_wquantile_equal_weights_exact_order_statistic():
    # (M1) with N equal weights: Q(q) is the ceil(q N)-th smallest point.
    # N = 20000 is the default max_pool, i.e. the size of a window node's pool.
    for N in (40, 200, 20000):
        u = np.arange(N, dtype=np.float64)
        w = np.ones(N)
        for q in (0.05, 0.5, 0.95):
            k = int(np.ceil(q * N - 1e-9))         # 1-based rank
            assert PMG.wquantile(u, w, q) == u[k - 1], (N, q, PMG.wquantile(u, w, q), u[k - 1])


def test_known_answers_and_reference_loops():
    rng = np.random.default_rng(2)
    ua = rng.uniform(0, 0.9, 300)
    wa = rng.uniform(0.1, 1, 300)
    ub = ua + 0.1
    # NM2: shift by 0.1 with the same weights: dmed 0.1, W1 0.1 (1e-12: rounding of u + 0.1)
    assert abs(PMG.wquantile(ub, wa, 0.5) - PMG.wquantile(ua, wa, 0.5) - 0.1) < 1e-12
    assert abs(PMG.w1(ua, wa, ub, wa) - 0.1) < 1e-12
    # P(A > B) on disjoint supports; a sample against itself (ties count 1/2)
    assert PMG.p_superior(ub + 2, wa, ua, wa) == 1.0
    assert PMG.p_superior(ua, wa, ub + 2, wa) == 0.0
    assert abs(PMG.p_superior(ua, wa, ua, wa) - 0.5) < 1e-12
    # NM3: (M6) double sum with ties (values rounded to make ties)
    xa, xb = np.round(rng.uniform(0, 1, 200), 1), np.round(rng.uniform(0, 1, 150), 1)
    va, vb = rng.uniform(0.1, 1, 200), rng.uniform(0.1, 1, 150)
    na, nb = va / va.sum(), vb / vb.sum()
    ref = np.sum(na[:, None] * nb[None, :] * ((xa[:, None] > xb[None, :])
                                               + 0.5 * (xa[:, None] == xb[None, :])))
    assert abs(PMG.p_superior(xa, va, xb, vb) - ref) < 1e-12
    assert abs(PMG.p_superior(xa, va, xb, vb) + PMG.p_superior(xb, vb, xa, va) - 1) < 1e-12
    # (M1) on ties against the band-tolerant reference
    for q in (0.05, 0.5, 0.95):
        assert PMG.wquantile(xa, va, q) == q_exact(xa, va, q)
    # (M4) scipy
    assert abs(PMG.w1(xa, va, xb, vb) - wasserstein_distance(xa, xb, va, vb)) < 1e-12
    # (M5) loop
    ha = np.array([np.sum(na[(xa >= e0) & ((xa < e1) | (e1 == 1.0))]) for e0, e1 in
                   zip(np.linspace(0, 1, 11)[:-1], np.linspace(0, 1, 11)[1:])])
    assert_allclose(PMG.hist(xa, va, 10), ha, atol=1e-12)


def test_contraction_beta_importance_weights():
    # NM2: uniform pool reweighted to Beta(2, 5): contraction = 1 - 12 Var
    rng = np.random.default_rng(3)
    u = rng.uniform(0, 1, 200000)
    w = beta.pdf(u, 2, 5)
    v = beta.var(2, 5)
    # MC error of the weighted variance at N 2e5: ~1e-4 relative; 1e-2 absolute on kappa is loose
    assert abs(PMG.contraction(u, w) - (1 - 12 * v)) < 1e-2
    assert abs(PMG.contraction(u, np.ones_like(u))) < 1e-2
    for q in (0.05, 0.5, 0.95):
        assert abs(PMG.wquantile(u, w, q) - beta.ppf(q, 2, 5)) < 5e-3


# ------------------------------------------------------------------ real files (boundary N1 -> N2)

def _sets(a, M):
    u = a["pool_u"].astype(np.float64)
    out = {-1: (u, SW.wbar(a["logw"]))}
    for m in range(M):
        s = a["pool_member"] == m
        out[m] = (u[s], SW.wbar(a["logw_member"][s]))
    return out


QMISS = []


def test_marginals_files_against_node_files():
    W = SW.world()
    mdir = os.path.join(W["out"], "marginals")
    js = json.load(open(os.path.join(mdir, "marginals.json")))
    rows = SW.read_csv(os.path.join(mdir, "marginals_nodes.csv"))
    prs = SW.read_csv(os.path.join(mdir, "marginals_pairs.csv"))
    H = np.load(os.path.join(mdir, "marginals_hist.npz"))
    M = js["M"]
    bins = W["cfg"]["marginals"]["bins"]
    assert H["hist"].shape == (len(SW.NODES), M + 1, 10, bins)
    assert H["edges"].shape == (bins + 1,)
    sets = {}
    for n, label in enumerate(js["nodes"]):
        a, njs = SW.node_files(label)
        names = njs["axes"]["names"]
        sets[label] = _sets(a, M)
        for si, m in enumerate([-1] + list(range(M))):
            u, w = sets[label][m]
            for k, ax in enumerate(names):
                r = [x for x in rows if x["node"] == label and int(x["member"]) == m
                     and x["axis"] == ax]
                assert len(r) == 1, (label, m, ax)
                r = r[0]
                mean = np.sum(w * u[:, k])
                var = np.sum(w * (u[:, k] - mean) ** 2)
                # 1e-9: float64 recomputation from the same float32 inputs
                assert_allclose(float(r["mean_u"]), mean, atol=1e-9)
                assert_allclose(float(r["contraction"]), 1 - 12 * var, atol=1e-9)
                for q, col in ((0.05, "q5_u"), (0.5, "q50_u"), (0.95, "q95_u")):
                    e = q_exact(u[:, k], w, q)
                    if float(r[col]) != e:
                        # finding: must at least be the NEXT order statistic (rounding of W)
                        us = np.sort(u[:, k])
                        assert float(r[col]) == us[np.searchsorted(us, e) + 1], (label, m, ax, col)
                        QMISS.append((label, m, ax, col, float(r[col]), e))
                h = np.histogram(u[:, k], bins=bins, range=(0, 1), weights=w)[0]
                assert_allclose(H["hist"][n, si, k], h, atol=1e-6)   # float32 storage
                if H["median_u"][n, si, k] != q_exact(u[:, k], w, 0.5):
                    QMISS.append((label, m, ax, "median_u", H["median_u"][n, si, k], None))
                # reliable: node ESS >= ess_min, member rows also the member's ESS
                rel = njs["ess"] >= W["cfg"]["ess_min"]
                if m >= 0:
                    rel = rel and (a["ess_member"][m] >= W["cfg"]["ess_min"])
                assert (r["reliable"] == "True") == bool(rel), (label, m, ax)
    for A, B in SW.PAIRS:
        names = SW.node_files(A)[1]["axes"]["names"]
        for m in [-1] + list(range(M)):
            ua, wa = sets[A][m]
            ub, wb = sets[B][m]
            for k, ax in enumerate(names):
                r = [x for x in prs if x["a"] == A and x["b"] == B and int(x["member"]) == m
                     and x["axis"] == ax]
                assert len(r) == 1
                r = r[0]
                dmed = q_exact(ua[:, k], wa, 0.5) - q_exact(ub[:, k], wb, 0.5)
                if abs(float(r["dmed_u"]) - dmed) > 1e-12:
                    QMISS.append((A, B, m, ax, "dmed_u", float(r["dmed_u"]), dmed))
                assert_allclose(float(r["w1_u"]),
                                wasserstein_distance(ua[:, k], ub[:, k], wa, wb), atol=1e-9)
                ha = np.histogram(ua[:, k], bins=bins, range=(0, 1), weights=wa)[0]
                hb = np.histogram(ub[:, k], bins=bins, range=(0, 1), weights=wb)[0]
                assert_allclose(float(r["overlap"]), np.minimum(ha, hb).sum(), atol=1e-9)
                p = np.sum(wa[:, None] * wb[None, :] * ((ua[:, k, None] > ub[None, :, k])
                                                        + 0.5 * (ua[:, k, None] == ub[None, :, k])))
                assert_allclose(float(r["p_a_gt_b"]), p, atol=1e-9)
                # bounds [0, 1] in the fixture: _t equals _u
                assert_allclose(float(r["w1_t"]), float(r["w1_u"]), atol=1e-12)
        # (M8) sign_agree and W1 range on the mixture rows
        for k, ax in enumerate(names):
            mix = [x for x in prs if x["a"] == A and x["b"] == B and x["member"] == "-1"
                   and x["axis"] == ax][0]
            mem = [x for x in prs if x["a"] == A and x["b"] == B and x["member"] != "-1"
                   and x["axis"] == ax]
            dm = float(mix["dmed_u"])
            assert int(mix["sign_agree"]) == sum(float(x["dmed_u"]) * dm >= 0 for x in mem)
            assert_allclose(float(mix["w1_u_member_min"]), min(float(x["w1_u"]) for x in mem))
            assert_allclose(float(mix["w1_u_member_max"]), max(float(x["w1_u"]) for x in mem))


def test_marginals_quantiles_exactly_M1():
    """(M1) exactly, on the real files: fails while wquantile lets float
    rounding of the running sum decide W >= q (finding of 2026-12-14)."""
    if not QMISS:
        test_marginals_files_against_node_files()
    assert not QMISS, "%d quantile cell(s) off by one order statistic, e.g. %s" % (
        len(QMISS), QMISS[:3])
