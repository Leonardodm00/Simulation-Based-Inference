"""Smoke test of posterior_checks/pc_common.py and pc_model.py
(specs/POSTERIOR_CHECKS.md sec. 3, 4; the orchestrator's helpers).

Run:  REC_FIXTURE=<dir> [PC_FIXTURE=<dir>] python3 hpc/pipeline/tests/test_smoke_pc_common.py
Prints one PASS / FAIL line per check and a summary; exit 1 on a failure.
"""

import json
import os
import sys
import tempfile
import traceback

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc_fixture as PF  # noqa: E402

import pc_common as PC  # noqa: E402


def _cfg(nodes, pairs=(), **over):
    return PF.checks_config(tempfile.mkdtemp(prefix="pc_common_"), nodes, pairs, **over)


def test_config_and_labels():
    F = PF.fixture()
    c = PC.load(_cfg([PF.WELL(0), PF.GROUP(1), PF.WINDOW(3)], [[PF.WELL(0), PF.GROUP(1)]]))
    assert c["conditional"]["grid"] == 6 and c["_look"]["n_post"] == PF.N_POST
    assert PC.parse_label("well:well=3", ["well", "window"]) == ("well", (("well", 3),))
    assert PC.slug("region:well=3;subregion=1") == "region__well-3_subregion-1"
    for bad in (dict(nodes=["well:3"]), dict(nodes=["nolevel:well=1"]),
                dict(pairs=[[PF.WELL(0), PF.WELL(5)]]), dict(exclude_flagged=True),
                dict(ess_min=0), dict(marginals={"bins": 1}), dict(surprise=1),
                dict(physical={"log_axes": "x"}), dict(nodes=["window:well=1"])):
        kw = dict(nodes=[PF.WELL(0)], pairs=[])
        kw.update(bad)
        nodes, pairs = kw.pop("nodes"), kw.pop("pairs")
        try:
            PC.load(_cfg(nodes, pairs, **kw))
        except PC.PCRefuse:
            continue
        raise AssertionError("not refused: %r" % (bad,))
    assert F["look"] == c["look_config"]


def test_windows_and_nodes():
    F = PF.fixture()
    c = PC.load(_cfg([PF.WELL(0)]))
    W = PC.windows(c, F["ecfg_rec"])
    n = W["rows"].size
    assert n == 24 and W["draws"].shape == (n, PF.N_POST, 10), W["draws"].shape
    assert not W["flag"].any() and np.array_equal(W["used"], ~W["contaminated"])
    assert W["draw_member"].shape == (PF.N_POST,) and set(W["draw_member"]) == {0, 1}
    assert [lv["name"] for lv in W["levels"]] == ["well", "group"]
    w0 = int(W["well"][0])
    a, u = PC.node_windows(W, PF.WELL(w0))
    assert np.array_equal(a, np.flatnonzero(W["well"] == w0)) and a.size == 2
    g = int(W["cls"][0])
    a, u = PC.node_windows(W, PF.GROUP(g))
    assert np.array_equal(a, np.flatnonzero(W["cls"] == g))
    a, u = PC.node_windows(W, PF.WINDOW(int(W["rows"][5])))
    assert a.tolist() == [5]
    for bad in ("well:well=9999", "window:row=9999", "group:well=1"):
        try:
            PC.node_windows(W, bad)
        except PC.PCRefuse:
            continue
        raise AssertionError("not refused: %s" % bad)
    # the gate: some windows flagged, and they leave `used`
    c2 = PC.load(_cfg([PF.WELL(0)], exclude_flagged=True, eval_sim_npz=F["gate_npz"]))
    W2 = PC.windows(c2, F["ecfg_rec"])
    k = int(W2["flag"].sum())
    assert 0 < k < n, "the fixture's gate flags %d of %d windows" % (k, n)
    assert np.array_equal(W2["used"], ~W2["contaminated"] & ~W2["flag"])
    c3 = PC.load(_cfg([PF.WELL(0)], exclude_flagged=False, eval_sim_npz=F["gate_npz"]))
    W3 = PC.windows(c3, F["ecfg_rec"])
    assert np.array_equal(W3["flag"], W2["flag"]) and np.array_equal(W3["used"], ~W3["contaminated"])
    print("    gate flags %d of %d windows" % (k, n))


def test_axes_and_maps():
    F = PF.fixture()
    c = PC.load(_cfg([PF.WELL(0)]))
    W = PC.windows(c, F["ecfg_rec"])
    A = PC.axes(c, W["js"])
    assert len(A["names"]) == 10 and A["log_mask"] is None
    if A["bounds"] is not None:
        nm = A["names"]
        c2 = PC.load(_cfg([PF.WELL(0)], physical={"log_axes": [nm[1]], "units": {nm[0]: "Hz"}}))
        A2 = PC.axes(c2, W["js"])
        assert A2["log_mask"].tolist() == [False, True] + [False] * 8 and A2["units"][0] == "Hz"
        u = np.full((3, 10), 0.25)
        t = PC.to_bank(u, A2["bounds"])
        assert np.allclose(t[0], A2["bounds"][:, 0] + 0.25 * (A2["bounds"][:, 1] - A2["bounds"][:, 0]))
        v = PC.to_physical(t, A2["log_mask"])
        assert np.allclose(v[:, 1], np.exp(t[:, 1])) and np.allclose(v[:, 0], t[:, 0])
        assert np.isclose(PC.to_bank(0.5, A2["bounds"][2]), A2["bounds"][2].mean())
        try:
            PC.axes(PC.load(_cfg([PF.WELL(0)], physical={"log_axes": ["nope"]})), W["js"])
            raise AssertionError("unknown axis not refused")
        except PC.PCRefuse:
            pass
    g = PC.grid(4)
    assert np.allclose(g, [0.125, 0.375, 0.625, 0.875])
    w = PC.normalised(np.array([0.0, 0.0, -np.inf, np.nan]))
    assert np.allclose(w, [0.5, 0.5, 0, 0]) and np.isclose(PC.ess(w), 2.0)
    node = {"logw": np.log(np.array([0.7, 0.3, 1e-300])), "pool_u": np.arange(30.0).reshape(3, 10),
            "pool_member": np.array([0, 1, 1]), "logw_member": np.array([0.0, 0.0, -np.inf])}
    i1, u1 = PC.reference_points(node, 200, 3)
    i2, _ = PC.reference_points(node, 200, 3)
    assert np.array_equal(i1, i2) and set(i1) <= {0, 1} and 100 < (i1 == 0).sum() < 180
    i3, _ = PC.reference_points(node, 50, 3, member=1)
    assert set(i3) == {1}


def test_model_densities():
    import math
    from scipy.special import logsumexp
    import torch
    import pc_model as PM
    import look_hier_terms as L4
    F = PF.fixture()
    c = PC.load(_cfg([PF.WELL(0)]))
    W = PC.windows(c, F["ecfg_rec"])
    ctx = PM.context(c, F["cfg_rec"], F["ecfg_rec"], W, ncpus=2)
    assert ctx["M"] == 2
    pos = np.array([0, 1, 7, 12, 23])
    x = ctx["x"][W["rows"][pos]]
    U = np.asarray(W["draws"][pos[0], :6], dtype=np.float32)
    L = PM.log_q_members(ctx["models"], x, U, batch=2, max_points=4)
    assert L.shape == (2, 6, 5) and L.dtype == np.float64
    # brute force: estimator.log_prob one (point, window) pair at a time
    worst = 0.0
    with torch.no_grad():
        for m, model in enumerate(ctx["models"]):
            for ci in range(6):
                for wi in range(5):
                    ref = float(model.estimator.log_prob(
                        torch.as_tensor(U[ci][None, None, :]),
                        condition=torch.as_tensor(x[wi][None])).reshape(-1)[0])
                    worst = max(worst, abs(ref - L[m, ci, wi]))
    assert worst < 1e-4, worst
    # the terms block's mixture, and the node density's sums
    T = L4.terms(ctx["models"], x, U, 2)
    mix = logsumexp(L, axis=0) - math.log(2)
    assert np.allclose(mix, T, atol=1e-4), np.abs(mix - T).max()
    d = PM.node_logdensity(ctx["models"], x, U, batch=2, max_points=4)
    assert np.allclose(d, mix.sum(axis=1), atol=1e-9)
    d1 = PM.node_logdensity(ctx["models"], x, U, batch=3, max_points=100, member=1)
    assert np.allclose(d1, L[1].sum(axis=1), atol=1e-9)
    # a draw's own window: the first look's stored density
    with np.load(W["shards"][0]["npz"]) as f:
        r0, lq0 = int(f["rows"][0]), f["logq_draws"][0, :6]
        u0 = f["draws"][0, :6]
    own = PM.node_logdensity(ctx["models"], ctx["x"][[r0]], u0, 2, 100)
    assert np.allclose(own, lq0, atol=2e-3), np.abs(own - lq0).max()
    print("    brute-force max |diff| %.2e nats" % worst)


TESTS = [test_config_and_labels, test_windows_and_nodes, test_axes_and_maps,
         test_model_densities]

if __name__ == "__main__":
    bad = 0
    for t in TESTS:
        try:
            t()
            print("PASS   %s" % t.__name__)
        except Exception:
            bad += 1
            print("FAIL   %s" % t.__name__)
            traceback.print_exc()
    print("-- %d pass, %d fail" % (len(TESTS) - bad, bad))
    sys.exit(1 if bad else 0)
