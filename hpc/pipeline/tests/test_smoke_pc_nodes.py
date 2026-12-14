"""Smoke test of posterior_checks/pc_nodes.py -- Block N1 of
specs/POSTERIOR_CHECKS.md (a node's product posterior as weighted draws).

Fixture: pc_fixture (rec_fixture's ensemble S-A1:A1, M = 2; bank `real`, 24
windows, 12 wells of 2 windows, 3 classes, p = 10; the first look sampled
with n_post 40, 2 shards). Nodes: a window, a well, a group.

Checks (the oracles NN1-NN7 of the Block N1 entry)
    test_nn2_known_answer      pure: product of three normals, M = 1 and M = 2
                               identical members; a one-window node
    test_nn5_pool_index        pure: the cap, the order, equal counts, r < 1
    test_nn3_brute_force       a well: joint, log_g, logw, joint_member,
                               logw_member by loops from PM.log_q_members;
                               chunked = unchunked
    test_nn4_against_l1        a window: joint = the look's logq_draws
    test_nn1_contract          keys, shapes, dtypes, json keys, strict JSON,
                               pass line, exit 0 / 2, --all
    test_nn6_flags             a flagged window leaves rows; a node all
                               flagged, or all contaminated, refused
    test_nn7_determinism_refusals  identical arrays twice; refusals: a label
                               not in nodes, a missing shard, the own-term
                               check on a copied shard moved by 0.01 nats
    test_zz_fixture_untouched  the fixture's files are unchanged

Run
    REC_FIXTURE=<dir> PC_FIXTURE=<dir> python3 hpc/pipeline/tests/test_smoke_pc_nodes.py
Prints one PASS / FAIL / SKIP line per check and a summary; exit 1 on a
failure. Every output goes under fresh temporary folders.

Pure ASCII, LF only.
"""

import contextlib
import io
import json
import math
import os
import shutil
import sys
import tempfile
import traceback

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc_fixture as PF  # noqa: E402

import pc_common as PC  # noqa: E402

_TMP = []
_STATE = {}


def _tmp(prefix):
    d = tempfile.mkdtemp(prefix="pc_nodes_%s_" % prefix)
    _TMP.append(d)
    return d


class Skip(Exception):
    pass


def _cfg(nodes, pairs=(), d=None, **over):
    return PF.checks_config(d or _tmp("cfg"), nodes, pairs, **over)


def _load():
    """(PN, PM, F, W, ctx) of the default configuration, built once."""
    if "PN" not in _STATE:
        import pc_model as PM
        import pc_nodes as PN
        F = PF.fixture()
        c = PC.load(_cfg([PF.WELL(0)]))
        W = PC.windows(c, F["ecfg_rec"])
        ctx = PM.context(c, F["cfg_rec"], F["ecfg_rec"], W, ncpus=2)
        _STATE.update(PN=PN, PM=PM, F=F, W=W, ctx=ctx)
    s = _STATE
    return s["PN"], s["PM"], s["F"], s["W"], s["ctx"]


def _run(path, label, W=None, ctx=None):
    PN, _PM, F, W0, ctx0 = _load()
    lines = []
    js = PN.run(F["cfg_rec"], F["ecfg_rec"], path, label, ncpus=2, log=lines.append,
                ctx=ctx0 if ctx is None else ctx, W=W)
    c = PC.load(path)
    a, js2 = PC.read_node(c, label)
    return a, js2, lines, js


def _main(argv):
    PN = _load()[0]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = PN.main(argv)
    return code, buf.getvalue()


def _tree_files(d):
    out = []
    for root, _dirs, files in os.walk(d):
        out += [os.path.join(root, f) for f in files]
    return sorted(out)


# ---------------------------------------------------------------- NN2, NN5 (pure)

def test_nn2_known_answer():
    from scipy.stats import norm
    import pc_nodes as PN
    rng = np.random.default_rng(0)
    mu, sig, n_each = np.array([0.35, 0.5, 0.45]), 0.1, 20000
    u = np.concatenate([rng.normal(m, sig, n_each) for m in mu])             # pool from g_n
    win = np.repeat(np.arange(3), n_each)
    L1 = norm.logpdf(u[:, None], mu[None, :], sig)[None]                     # (1, N, 3)
    for M, L in ((1, L1), (2, np.concatenate([L1, L1], axis=0))):
        pm = np.arange(u.size) % M
        wt = PN.weights(L, pm)
        w = PC.normalised(wt["logw"])
        ess = PC.ess(w)
        mean = float(np.sum(w * u))
        var = float(np.sum(w * (u - mean) ** 2))
        m_true, v_true = float(mu.mean()), sig ** 2 / 3
        # tolerance: 5 Monte Carlo standard errors at the weights' ESS
        # (sd of a mean sqrt(v / ESS); of a normal variance v sqrt(2 / ESS))
        assert abs(mean - m_true) < 5 * math.sqrt(v_true / ess), (M, mean, m_true, ess)
        assert abs(var - v_true) < 5 * v_true * math.sqrt(2.0 / ess), (M, var, v_true, ess)
        # identical members: the member terms equal the mixture's (1e-12, rounding)
        assert np.allclose(wt["joint_member"], wt["joint"], atol=1e-12, rtol=0)
        assert np.allclose(wt["logw_member"], wt["logw"], atol=1e-12, rtol=0)
        # the closed forms of (P2) at one point
        c = 7
        assert math.isclose(wt["joint"][c], L1[0, c].sum(), abs_tol=1e-12)
        assert math.isclose(wt["log_g"][c], math.log(np.mean(np.exp(L1[0, c]))), abs_tol=1e-12)
    # the point blocks of `weights` do not change its result
    old = PN.WEIGHTS_BLOCK_ELEMS
    try:
        PN.WEIGHTS_BLOCK_ELEMS = 2 * 3 * 7            # 7 points per block (M = 2, n_w = 3)
        wb = PN.weights(L, pm)
    finally:
        PN.WEIGHTS_BLOCK_ELEMS = old
    for k in wt:
        assert np.array_equal(wb[k], wt[k]), k
    print("    product of normals: weighted mean %.4f (true %.4f), var %.3e (true %.3e), ESS %.0f"
          % (mean, m_true, var, v_true, ess))
    # one window: every weight equal, ESS = N
    L = norm.logpdf(u[:500, None], 0.4, sig)[None]
    wt = PN.weights(L, np.zeros(500, dtype=np.int64))
    assert np.allclose(wt["logw"], 0.0, atol=1e-12) and np.allclose(wt["logw_member"], 0, atol=1e-12)
    assert math.isclose(PC.ess(PC.normalised(wt["logw"])), 500.0, rel_tol=1e-12)
    # a non-finite joint gives log weight -inf
    L = L1[:, :4].copy()
    L[0, 1, 2] = -np.inf
    L[0, 2, 0] = np.nan
    wt = PN.weights(L, np.zeros(4, dtype=np.int64))
    assert np.isneginf(wt["logw"][1]) and np.isneginf(wt["logw"][2]) and np.isfinite(wt["logw"][0])


def test_nn5_pool_index():
    import pc_nodes as PN
    dm_block = np.repeat([0, 1], 20)                  # the fixture's layout
    dm_inter = np.tile([0, 1, 2], 10)                 # interleaved, M = 3
    used = np.array([4, 9, 11])
    # no cap: every draw
    pw, pd, pm, r = PN.pool_index(used, dm_block, 2, 10000)
    assert r == 20 and pw.size == 3 * 40
    assert np.array_equal(pw, np.repeat([0, 1, 2], 40)) and np.array_equal(pd, np.tile(np.arange(40), 3))
    assert np.array_equal(pm, dm_block[pd])
    for a in (pw, pd, pm):
        assert a.dtype == np.int64
    # exactly at the cap: still every draw
    assert PN.pool_index(used, dm_block, 2, 120)[3] == 20
    # the cap binds: r = floor(max_pool / (n_used M)), the first r of each member
    pw, pd, pm, r = PN.pool_index(used, dm_block, 2, 119)
    assert r == 19 and pw.size == 3 * 19 * 2
    sel = np.concatenate([np.arange(19), 20 + np.arange(19)])
    assert np.array_equal(pd, np.tile(sel, 3)) and np.array_equal(pw, np.repeat([0, 1, 2], 38))
    pw, pd, pm, r = PN.pool_index(used, dm_inter, 3, 20)
    assert r == 2 and np.array_equal(pd[:6], [0, 1, 2, 3, 4, 5])
    for w in range(3):
        cnt = np.bincount(pm[pw == w], minlength=3)
        assert np.all(cnt == r), cnt
    assert np.all(np.diff(pw) >= 0)
    for w in range(3):
        assert np.all(np.diff(pd[pw == w]) > 0)
    # r < 1, no used window, unequal member counts: ValueError
    for args in ((used, dm_block, 2, 5), (np.array([], dtype=np.int64), dm_block, 2, 100),
                 (used, np.array([0, 0, 0, 1]), 2, 100), (used, dm_block, 3, 100)):
        try:
            PN.pool_index(*args)
        except ValueError:
            continue
        raise AssertionError("pool_index did not refuse %r" % (args[2:],))


# ---------------------------------------------------------------- NN3, NN4

def test_nn3_brute_force():
    PN, PM, F, W, ctx = _load()
    well = int(W["well"][2])
    lab = PF.WELL(well)
    a, js, _lines, _ = _run(_cfg([lab]), lab, W=W)
    rows = a["rows"]
    assert np.array_equal(rows, W["rows"][W["well"] == well])
    x = ctx["x"][rows]
    L = PM.log_q_members(ctx["models"], x, a["pool_u"], ctx["batch"], 4096)
    M, N, n_w = L.shape
    worst = 0.0
    for c in range(N):
        T = [math.log(sum(math.exp(L[m, c, i]) for m in range(M)) / M) for i in range(n_w)]
        joint = sum(T)
        log_g = math.log(sum(math.exp(t) for t in T) / n_w)
        mc = int(a["pool_member"][c])
        jm = sum(L[mc, c, i] for i in range(n_w))
        lgm = math.log(sum(math.exp(L[mc, c, i]) for i in range(n_w)) / n_w)
        for k, ref in (("joint", joint), ("log_g", log_g), ("logw", joint - log_g),
                       ("joint_member", jm), ("logw_member", jm - lgm)):
            worst = max(worst, abs(float(a[k][c]) - ref))
    # 1e-4 nats (spec); the stored arrays are float32 (|joint| ~ 1e1, 1 ulp ~ 1e-6)
    assert worst < 1e-4, worst
    # the pool's draws are the look's draws of the windows of I_n
    pos = np.searchsorted(W["rows"], rows)
    assert np.array_equal(a["pool_u"], W["draws"][pos[a["pool_win"]], a["pool_draw"]])
    # chunked = unchunked (memory guard forced to a few points per chunk)
    old = PN.L_BYTES_MAX
    try:
        PN.L_BYTES_MAX = 8 * M * n_w * 7
        assert PN.chunk_points(M, n_w) == 7
        b, _js, lines, _ = _run(_cfg([lab]), lab, W=W)
    finally:
        PN.L_BYTES_MAX = old
    assert any("chunk(s) of <= 7" in t for t in lines), lines[:2]
    for k, _n, _kd in PC.NODE_KEYS:
        assert np.array_equal(a[k], b[k]), k
    print("    well %s: N %d, brute-force max |diff| %.2e nats" % (lab, N, worst))


def test_nn4_against_l1():
    PN, PM, F, W, ctx = _load()
    i = 5
    lab = PF.WINDOW(int(W["rows"][i]))
    a, js, _lines, _ = _run(_cfg([lab]), lab, W=W)
    with np.load(W["shards"][0]["npz"]) as f0, np.load(W["shards"][1]["npz"]) as f1:
        lq = None
        for f in (f0, f1):
            hit = np.flatnonzero(f["rows"] == W["rows"][i])
            if hit.size:
                lq = np.asarray(f["logq_draws"][hit[0]], dtype=np.float64)
    tol = PC.load(_cfg([lab]))["_look"]["oracle_tol"]
    d = np.abs(a["joint"].astype(np.float64) - lq[a["pool_draw"]])
    assert np.all(np.isfinite(d)) and d.max() <= tol, (d.max(), tol)
    assert js["own_max_abs_nats"] <= tol and js["n_used"] == 1
    # one window: equal weights, ESS = N
    assert np.allclose(a["logw"], 0.0, atol=1e-6) and math.isclose(js["ess"], js["N"], rel_tol=1e-5)
    print("    window %s: max |joint - logq_draws| %.2e nats (oracle_tol %g)" % (lab, d.max(), tol))


# ---------------------------------------------------------------- NN1

def test_nn1_contract():
    PN, PM, F, W, ctx = _load()
    well = int(W["well"][0])
    g = int(W["cls"][0])
    labs = [PF.WINDOW(int(W["rows"][3])), PF.WELL(well), PF.GROUP(g)]
    path = _cfg(labs)
    code, out = _main(["--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"], "--checks", path,
                       "--node", labs[1], "--ncpus", "2"])
    assert code == 0, out
    last = out.strip().splitlines()[-1]
    assert last.startswith("PC NODE OK: %s: 2 window(s), N 80, ESS " % labs[1]), last
    assert "own-term max " in last and " nats, " in last and last.endswith(" s"), last
    assert "(reliable)" in last or "(UNRELIABLE)" in last, last
    c = PC.load(path)
    npz, jsp = PC.node_paths(c, labs[1])
    with open(jsp) as fh:
        text = fh.read()

    def _bad(x):
        raise AssertionError("non-strict JSON constant %s" % x)
    js = json.loads(text, parse_constant=_bad)
    assert set(js) == set(PN.JSON_KEYS), set(js) ^ set(PN.JSON_KEYS)
    assert js["schema"] == "posterior_checks_node/1" and js["label"] == labs[1]
    assert js["level"] == "well" and js["M"] == 2 and js["n_post"] == PF.N_POST and js["p"] == 10
    assert js["n_windows"] == 2 and js["n_used"] == 2 and js["N"] == 80
    assert js["draws_per_window_member"] == PF.N_POST // 2 and js["exclude_flagged"] is False
    assert js["reliable"] == (js["ess"] >= js["ess_min"]) and len(js["ess_member"]) == 2
    assert set(js["axes"]) == {"names", "bounds", "log_axes", "units"}
    assert len(js["axes"]["names"]) == 10 and js["axes"]["log_axes"] is None
    assert len(js["shards"]) == 2 and all("npz_sha256" in s for s in js["shards"])
    assert js["checks"] == c["_path"] and js["ncpus"] == 2
    with np.load(npz) as f:
        a = dict((k, f[k]) for k in f.files)
    want = {"rows": np.int64, "pool_win": np.int64, "pool_draw": np.int64,
            "pool_member": np.int64, "pool_u": np.float32, "joint": np.float32,
            "log_g": np.float32, "logw": np.float32, "joint_member": np.float32,
            "logw_member": np.float32, "ess_member": np.float32}
    assert set(a) == set(want), set(a) ^ set(want)
    for k, dt in want.items():
        assert a[k].dtype == dt, (k, a[k].dtype)
    N = 80
    assert a["rows"].shape == (2,) and a["pool_u"].shape == (N, 10) and a["ess_member"].shape == (2,)
    for k in ("pool_win", "pool_draw", "pool_member", "joint", "log_g", "logw", "joint_member",
              "logw_member"):
        assert a[k].shape == (N,), (k, a[k].shape)
    assert a["pool_win"].max() < a["rows"].size
    assert math.isclose(js["ess"], PC.ess(PC.normalised(a["logw"])), rel_tol=1e-5)
    for m in range(2):
        lw = np.where(a["pool_member"] == m, a["logw_member"], -np.inf)
        assert math.isclose(js["ess_member"][m], PC.ess(PC.normalised(lw)), rel_tol=1e-5)
        assert math.isclose(float(a["ess_member"][m]), js["ess_member"][m], rel_tol=1e-6)
    assert not os.path.exists(npz[:-4] + ".tmp.npz") and not os.path.exists(jsp + ".tmp")
    # --all: every label of nodes
    code, out = _main(["--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"], "--checks", path,
                       "--all"])
    assert code == 0, out
    oks = [t for t in out.splitlines() if t.startswith("PC NODE OK: ")]
    assert [t.split(": ")[1] for t in oks] == labs, oks
    for lab in labs:
        PC.read_node(c, lab)
    _a, jg = PC.read_node(c, labs[2])
    assert jg["level"] == "group" and jg["n_used"] == int(np.sum(W["cls"] == g))
    _a, jw = PC.read_node(c, labs[0])
    assert jw["level"] == "window" and jw["n_used"] == 1
    # bad arguments: exit 2
    for argv in ([], ["--config", "x", "--eval-config", "y", "--checks", path],
                 ["--config", "x", "--eval-config", "y", "--checks", path, "--node", labs[0],
                  "--all"],
                 ["--config", "x", "--eval-config", "y", "--checks", path, "--all",
                  "--ncpus", "0"]):
        with contextlib.redirect_stderr(io.StringIO()):
            code, out = _main(argv)
        assert code == 2, (argv, code, out)
    print("    %s: ESS %.1f of N %d; group ESS %.1f of N %d"
          % (labs[1], js["ess"], js["N"], jg["ess"], jg["N"]))


# ---------------------------------------------------------------- NN6

def test_nn6_flags():
    PN, PM, F, W, ctx = _load()
    over = dict(exclude_flagged=True, eval_sim_npz=F["gate_npz"])
    c = PC.load(_cfg([PF.WELL(0)], **over))
    Wf = PC.windows(c, F["ecfg_rec"])
    wells = np.unique(Wf["well"])
    part = [w for w in wells if 0 < Wf["flag"][Wf["well"] == w].sum() < 2]
    full = [w for w in wells if Wf["flag"][Wf["well"] == w].all()]
    if not part or not full:
        raise Skip("the gate flags no well partly (%d) or fully (%d)" % (len(part), len(full)))
    lab = PF.WELL(int(part[0]))
    path = _cfg([lab, PF.WELL(int(full[0]))], **over)
    a, js, _l, _ = _run(path, lab, W=Wf)
    sel = Wf["well"] == part[0]
    flagged = Wf["rows"][sel & Wf["flag"]]
    assert not np.isin(flagged, a["rows"]).any() and a["rows"].size == 1
    assert np.array_equal(a["rows"], Wf["rows"][sel & ~Wf["flag"]])
    assert js["n_windows"] == 2 and js["n_flagged"] == 1 and js["n_used"] == 1
    assert js["exclude_flagged"] is True
    # all flagged: refused, nothing written
    full_lab = PF.WELL(int(full[0]))
    try:
        _run(path, full_lab, W=Wf)
        raise AssertionError("an all-flagged node was not refused")
    except PC.PCRefuse as exc:
        assert "no used window" in str(exc), exc
    assert not any(os.path.exists(p) for p in PC.node_paths(PC.load(path), full_lab))
    # all contaminated (the fixture has no contaminated window: a copy of W with
    # one well's windows marked contaminated, `used` recomputed as pc_common does)
    w2 = int(W["well"][4])
    Wc = dict(W)
    Wc["contaminated"] = W["contaminated"] | (W["well"] == w2)
    Wc["used"] = ~Wc["contaminated"]
    lab2 = PF.WELL(w2)
    path2 = _cfg([lab2])
    try:
        _run(path2, lab2, W=Wc)
        raise AssertionError("an all-contaminated node was not refused")
    except PC.PCRefuse as exc:
        assert "no used window" in str(exc) and "2 contaminated" in str(exc), exc
    assert not os.path.exists(PC.node_paths(PC.load(path2), lab2)[0])
    print("    %s: flagged row(s) %s left out; %s refused" % (lab, flagged.tolist(), full_lab))


# ---------------------------------------------------------------- NN7

def _copied_look(F):
    """A private copy of the fixture's look output and a look config on it."""
    d = _tmp("look")
    src = os.path.join(F["dir"], "look_out")
    dst = os.path.join(d, "look_out")
    shutil.copytree(src, dst)
    with open(F["look"]) as fh:
        lc = json.load(fh)
    lc["out_root"] = dst
    path = os.path.join(d, "look_config.json")
    with open(path, "w") as fh:
        json.dump(lc, fh, indent=1)
    return path, dst


def test_nn7_determinism_refusals():
    PN, PM, F, W, ctx = _load()
    g = int(W["cls"][0])
    lab = PF.GROUP(g)
    a, js, _l, _ = _run(_cfg([lab]), lab, W=W)
    b, js2, _l, _ = _run(_cfg([lab]), lab)              # W reloaded
    for k, _n, _kd in PC.NODE_KEYS:
        assert np.array_equal(a[k], b[k]), k
    for k in ("ess", "ess_member", "own_max_abs_nats", "N", "n_used"):
        assert js[k] == js2[k], k
    # a label not in nodes: exit 3 before anything is loaded
    path = _cfg([PF.WELL(0)])
    code, out = _main(["--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"], "--checks", path,
                       "--node", PF.WELL(1)])
    assert code == 3 and out.startswith("REFUSE: ") and "not one of" in out, (code, out)
    assert not os.path.exists(PC.paths(PC.load(path))["nodes"])
    # a missing shard
    look, dst = _copied_look(F)
    os.remove(os.path.join(dst, "samples", "look_sample_s1.npz"))
    path = _cfg([PF.WELL(0)], look_config=look)
    code, out = _main(["--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"], "--checks", path,
                       "--node", PF.WELL(0)])
    assert code == 3 and out.startswith("REFUSE: ") and "missing" in out, (code, out)
    assert not os.path.exists(PC.paths(PC.load(path))["nodes"])
    # the own-term check: one density of a pool point's own window moved by 0.01
    look, dst = _copied_look(F)
    i = 2
    row = int(W["rows"][i])
    lab = PF.WINDOW(row)
    hit = None
    for k in (0, 1):
        npz = os.path.join(dst, "samples", "look_sample_s%d.npz" % k)
        with np.load(npz) as f:
            arrs = dict((kk, f[kk]) for kk in f.files)
        h = np.flatnonzero(arrs["rows"] == row)
        if h.size:
            hit = npz
            lq = arrs["logq_draws"].copy()
            lq[h[0], 3] += np.float32(0.01)
            arrs["logq_draws"] = lq
            with open(npz, "wb") as fh:
                np.savez(fh, **arrs)
    assert hit is not None
    path = _cfg([lab], look_config=look)
    try:
        _run(path, lab)
        raise AssertionError("the own-term check did not refuse a density moved by 0.01")
    except PC.PCRefuse as exc:
        assert "own-term check" in str(exc), exc
    assert not os.path.exists(PC.paths(PC.load(path))["nodes"])
    # control: the unchanged copy passes
    look2, _dst2 = _copied_look(F)
    path = _cfg([lab], look_config=look2)
    _a, js3, _l, _ = _run(path, lab)
    assert js3["own_max_abs_nats"] <= 2e-3


def test_zz_fixture_untouched():
    F = PF.fixture()
    files = _tree_files(F["dir"])
    now = dict((p, PC.sha256(p)) for p in files)
    if "fixture_hashes" not in _STATE:
        raise Skip("no hashes taken at the start")
    assert now == _STATE["fixture_hashes"], "the fixture's tree changed"


TESTS = [test_nn2_known_answer, test_nn5_pool_index, test_nn3_brute_force, test_nn4_against_l1,
         test_nn1_contract, test_nn6_flags, test_nn7_determinism_refusals,
         test_zz_fixture_untouched]


def main():
    F = PF.fixture()
    _STATE["fixture_hashes"] = dict((p, PC.sha256(p)) for p in _tree_files(F["dir"]))
    counts = {"PASS": 0, "FAIL": 0, "SKIP": 0}
    for t in TESTS:
        try:
            t()
            st, msg = "PASS", ""
        except Skip as exc:
            st, msg = "SKIP", str(exc)
        except Exception:
            st, msg = "FAIL", traceback.format_exc()
        counts[st] += 1
        print("%-5s  %s%s" % (st, t.__name__, ("  " + msg.strip().splitlines()[0]) if st == "SKIP"
                                                else ""))
        if st == "FAIL":
            print(msg)
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)
    print("-- %d pass, %d fail, %d skip" % (counts["PASS"], counts["FAIL"], counts["SKIP"]))
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
