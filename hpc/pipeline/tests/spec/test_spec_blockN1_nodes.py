"""Spec tests of block N1 (pc_nodes.py), specs/POSTERIOR_CHECKS.md sec. 2.3
and "Block N1". Integration tester, 2026-12-14. Expected values are
computed here from the spec with numpy / scipy, never with the code under
test (pc_nodes' pure functions are called as the thing under test only).

Run: REC_FIXTURE=<dir> PC_FIXTURE=<dir> python3 -m pytest -q tests/spec/test_spec_blockN1_nodes.py
"""

import math
import os
import sys

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal
from scipy.special import logsumexp
from scipy.stats import norm

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spec_pc_world as SW  # noqa: E402
import pc_nodes  # noqa: E402


# ------------------------------------------------------------------ pure

def test_pool_index_cap_and_order():
    dm = np.array([0, 1, 0, 1, 0, 1, 0, 1])          # n_post 8, M 2, 4 per member
    # no cap: r = n_post / M, every draw, window-major
    pw, pd, pmem, r = pc_nodes.pool_index(np.arange(3), dm, 2, 10 ** 6)
    assert r == 4 and pw.size == 3 * 8
    assert_array_equal(pw, np.repeat(np.arange(3), 8))
    assert_array_equal(pd, np.tile(np.arange(8), 3))
    assert_array_equal(pmem, dm[pd])
    # cap: n_used n_post = 24 > 13 -> r = floor(13 / (3 * 2)) = 2: first 2 draws of each member
    pw, pd, pmem, r = pc_nodes.pool_index(np.arange(3), dm, 2, 13)
    assert r == 2
    assert_array_equal(pd[:4], [0, 1, 2, 3])          # draw ascending within a window
    for w in range(3):
        for m in range(2):
            assert np.sum((pw == w) & (pmem == m)) == 2
    # boundary: n_used n_post == max_pool is NOT capped ("<=")
    assert pc_nodes.pool_index(np.arange(3), dm, 2, 24)[3] == 4
    # r < 1 refused
    try:
        pc_nodes.pool_index(np.arange(3), dm, 2, 5)
    except ValueError:
        pass
    else:
        raise AssertionError("r < 1 not refused")


def test_weights_match_formula_random_L():
    rng = np.random.default_rng(0)
    M, N, n_w = 3, 50, 4
    L = rng.normal(-3, 2, size=(M, N, n_w))
    L[1, 7, 2] = -np.inf                               # one member's density 0 at one point
    L[:, 9, 1] = -np.inf                               # all members 0: joint -inf
    pm = rng.integers(0, M, N)
    out = pc_nodes.weights(L, pm)
    T = logsumexp(L, axis=0) - math.log(M)
    J = T.sum(1)
    lg = logsumexp(T, axis=1) - math.log(n_w)
    lw = np.where(np.isfinite(J), J - lg, -np.inf)
    Lm = L[pm, np.arange(N), :]
    Jm = Lm.sum(1)
    lwm = np.where(np.isfinite(Jm), Jm - (logsumexp(Lm, axis=1) - math.log(n_w)), -np.inf)
    # 1e-12: same float64 formula, different summation order only
    assert_allclose(out["joint"][np.isfinite(J)], J[np.isfinite(J)], rtol=0, atol=1e-12)
    assert_allclose(out["log_g"], lg, rtol=0, atol=1e-12)
    assert_array_equal(np.isfinite(out["logw"]), np.isfinite(lw))
    assert_allclose(out["logw"][np.isfinite(lw)], lw[np.isfinite(lw)], rtol=0, atol=1e-12)
    assert_array_equal(np.isfinite(out["logw_member"]), np.isfinite(lwm))
    assert_allclose(out["logw_member"][np.isfinite(lwm)], lwm[np.isfinite(lwm)], atol=1e-12)
    assert out["logw"][9] == -np.inf


def test_weights_product_of_normals_known_answer():
    # NN2: 3 windows N(mu_i, s^2), M = 1; product = N(mean mu, s^2 / 3)
    rng = np.random.default_rng(1)
    mu, s, n = np.array([0.40, 0.50, 0.55]), 0.08, 4000
    u = np.concatenate([rng.normal(m, s, n) for m in mu])
    L = norm.logpdf(u[None, :, None], mu[None, None, :], s)
    out = pc_nodes.weights(L, np.zeros(u.size, dtype=np.int64))
    w = SW.wbar(out["logw"])
    m_hat = np.sum(w * u)
    v_hat = np.sum(w * (u - m_hat) ** 2)
    ess = 1 / np.sum(w ** 2)
    # MC error of a weighted mean ~ sd / sqrt(ESS); 5 sigma
    assert abs(m_hat - mu.mean()) < 5 * s / math.sqrt(3) / math.sqrt(ess)
    # variance: relative MC error ~ sqrt(2 / ESS); 5 sigma
    assert abs(v_hat / (s * s / 3) - 1) < 5 * math.sqrt(2 / ess)
    # a one-window node: equal weights, ESS = N
    out1 = pc_nodes.weights(L[:, :, :1], np.zeros(u.size, dtype=np.int64))
    w1 = SW.wbar(out1["logw"])
    assert_allclose(1 / np.sum(w1 ** 2), u.size, rtol=1e-9)


# ------------------------------------------------------------------ real files (boundary L1 -> N1)

def _expected_used(label, by_row, js_look_flags=None):
    lev, rest = label.split(":")
    k, v = rest.split("=")
    v = int(v)
    if lev == "window":
        return [v]
    key = {"well": "well", "group": "cls"}[lev]
    return sorted(r for r, d in by_row.items() if d[key] == v)


def test_node_files_contract_and_pool_from_look():
    W = SW.world()
    by_row, dm = SW.read_shards()
    M = int(dm.max()) + 1
    for label in SW.NODES:
        a, js = SW.node_files(label)
        # dtypes / shapes of the spec
        for k in ("rows", "pool_win", "pool_draw", "pool_member"):
            assert a[k].dtype == np.int64, (label, k)
        for k in ("joint", "log_g", "logw", "joint_member", "logw_member"):
            assert a[k].dtype == np.float32 and a[k].shape == (js["N"],), (label, k)
        assert a["pool_u"].dtype == np.float32 and a["pool_u"].shape == (js["N"], js["p"])
        assert a["ess_member"].shape == (M,)
        # rows: a subset of the node's windows in the look (window, well or class)
        cand = _expected_used(label, by_row)
        assert set(a["rows"].tolist()) <= set(cand)
        assert js["n_windows"] == len(cand)
        assert js["n_used"] == a["rows"].size == js["n_windows"] - js["n_contaminated"] - js["n_flagged"]
        assert np.all(np.diff(a["rows"]) > 0)
        # the pool is the look's draws: pool_u == draws[rows[pool_win], pool_draw]
        for c in range(js["N"]):
            r = int(a["rows"][a["pool_win"][c]])
            assert_array_equal(a["pool_u"][c], by_row[r]["draws"][a["pool_draw"][c]])
        assert_array_equal(a["pool_member"], dm[a["pool_draw"]])
        # r and N
        r = js["draws_per_window_member"]
        assert js["N"] == a["rows"].size * r * M
        # ESS (P4) from the stored logw
        w = SW.wbar(a["logw"])
        # 1e-4 relative: logw stored float32
        assert_allclose(js["ess"], 1 / np.sum(w ** 2), rtol=1e-4)
        assert 1 - 1e-6 <= js["ess"] <= js["N"] + 1e-6
        assert js["reliable"] == (js["ess"] >= js["ess_min"])
        # logw = joint - log_g where finite (float32 storage: 1e-4 nats relative)
        f = np.isfinite(a["joint"])
        assert_allclose(a["logw"][f], (a["joint"] - a["log_g"])[f].astype(np.float64),
                        rtol=1e-5, atol=1e-4)


def test_window_node_joint_equals_look_logq():
    # NN4 / NC5: for a window node, joint = log q_E(u_c | x_i) = the look's logq_draws
    W = SW.world()
    by_row, dm = SW.read_shards()
    look_tol = 2e-3   # the look configuration's oracle_tol (pc_fixture)
    for label in (SW.NODES[0], SW.NODES[1]):
        a, js = SW.node_files(label)
        r = int(a["rows"][0])
        exp = by_row[r]["logq"][a["pool_draw"]].astype(np.float64)
        assert np.max(np.abs(a["joint"] - exp)) <= look_tol
        # one window: equal weights, ESS = N
        assert_allclose(a["logw"], 0.0, atol=1e-4)
        assert_allclose(js["ess"], js["N"], rtol=1e-6)


def test_flagged_windows_left_out_and_counts():
    # NN6: with the gate and exclude_flagged the group's used windows are fewer than its windows
    a, js = SW.node_files(SW.GROUP_LABEL if hasattr(SW, "GROUP_LABEL") else SW.NODES[3])
    assert js["exclude_flagged"] is True
    assert js["n_flagged"] > 0 and js["n_used"] < js["n_windows"]
