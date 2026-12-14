"""Smoke test of block N2, posterior_checks/pc_marginals.py
(specs/POSTERIOR_CHECKS.md sec. 2.4, sec. 5 "Block N2"; oracles NM1-NM6).

No torch, no network: the test writes block N1's node files itself (npz and
json in N1's format, with pc_common's atomic writers), a minimal valid look
configuration (pc_common.load checks it) and a checks configuration.

Run:  python3 hpc/pipeline/tests/test_smoke_pc_marginals.py
Prints one PASS / FAIL line per check and a summary; exit 1 on a failure.
"""

import csv
import io
import json
import os
import shutil
import sys
import tempfile
import traceback
from contextlib import redirect_stdout

import numpy as np
from scipy import stats as SS

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(_HERE), "posterior_checks"))

import pc_common as PC  # noqa: E402
import pc_marginals as N2  # noqa: E402

LEVELS = [{"name": "well", "by": ["well"]}, {"name": "group", "by": ["cls"]}]
NAMES = ["a0", "a1", "a2"]
BOUNDS = [[-1.0, 3.0], [0.0, 2.0], [-5.0, 0.0]]       # axis 2 is ln in the bank


# ---------------------------------------------------------------- fixtures

def _look_config(d):
    """A minimal look configuration that look_common.load accepts (the keys
    of pc_fixture._look_config; nothing is read from its out_root here)."""
    cfg = {"ensemble": "E", "bank": None, "out_root": os.path.join(d, "look_out"), "seed": 1,
           "n_post": 40, "batch_rows": 5, "candidates_per_window": 3, "oracle_rows": 8,
           "oracle_tol": 2e-3, "sim_ref_max_rows": 12, "sim_ref_rows_per_network": 3,
           "n_shards": 2, "ann": {"campaign_root": os.path.join(d, "no_campaign"),
                                  "n_iter_files": 1},
           "jobs": {"queue": "test", "sample": {"ncpus": 1, "mem": "1gb", "walltime": "00:10:00"},
                    "finish": {"ncpus": 1, "mem": "1gb", "walltime": "00:10:00"}}}
    path = os.path.join(d, "look_config.json")
    with open(path, "w") as fh:
        json.dump(cfg, fh)
    return path


def _checks(d, nodes, pairs, **over):
    os.makedirs(d, exist_ok=True)
    cfg = {"look_config": _look_config(d), "out_root": os.path.join(d, "out"), "levels": LEVELS,
           "nodes": list(nodes), "pairs": [list(p) for p in pairs], "exclude_flagged": False,
           "eval_sim_npz": None, "physical": None, "ess_min": 5.0,
           "marginals": {"bins": 10, "quantiles": [0.05, 0.5, 0.95], "member_repeat": True}}
    cfg.update(over)
    path = os.path.join(d, "checks.json")
    with open(path, "w") as fh:
        json.dump(cfg, fh)
    return path


def _axes(physical):
    if physical:
        return {"names": NAMES, "bounds": BOUNDS, "log_axes": [NAMES[2]],
                "units": ["mV", "", "nS"]}
    return {"names": NAMES, "bounds": BOUNDS, "log_axes": None, "units": None}


def _write_node(cfg, label, u, logw, logw_member, pool_member, M, level, physical=False,
                axes=None, n_used=2):
    """Block N1's node file (npz + json, json last) for a synthetic pool."""
    N = u.shape[0]
    w = PC.normalised(logw)
    ess_m = []
    for m in range(M):
        sel = pool_member == m
        ess_m.append(PC.ess(PC.normalised(logw_member[sel])))
    arrays = {"rows": np.arange(n_used, dtype=np.int64),
              "pool_win": (np.arange(N) % n_used).astype(np.int64),
              "pool_draw": np.arange(N, dtype=np.int64),
              "pool_member": pool_member.astype(np.int64),
              "pool_u": u.astype(np.float32), "joint": logw.astype(np.float32),
              "log_g": np.zeros(N, dtype=np.float32), "logw": logw.astype(np.float32),
              "joint_member": logw_member.astype(np.float32),
              "logw_member": logw_member.astype(np.float32),
              "ess_member": np.asarray(ess_m, dtype=np.float32)}
    npz, jsp = PC.node_paths(cfg, label)
    PC.write_npz_atomic(npz, arrays)
    e = PC.ess(PC.normalised(arrays["logw"]))
    js = {"schema": PC.NODE_SCHEMA, "label": label, "level": level, "ensemble": "E",
          "bank": None, "M": M, "n_post": 40, "p": u.shape[1], "n_windows": n_used,
          "n_contaminated": 0, "n_flagged": 0, "n_used": n_used, "exclude_flagged": False,
          "N": N, "draws_per_window_member": 1, "ess": e, "ess_min": 5.0,
          "reliable": e >= 5.0, "ess_member": ess_m, "own_max_abs_nats": None,
          "nonfinite_joint": 0, "axes": axes if axes is not None else _axes(physical),
          "shards": [], "checks": "", "config": "", "eval_config": "", "seconds": 0.0,
          "ncpus": 1}
    PC.write_json_atomic(jsp, js)
    return arrays, js


A_LAB, B_LAB, C_LAB = "well:well=0", "well:well=1", "group:cls=2"
M_ = 2


def _pool(rng, N, shift, conc, weighted=True):
    """A pool of N points in (0, 1)^3 with members alternating, and random
    importance weights."""
    u = np.clip(rng.beta(conc, conc, size=(N, 3)) * 0.8 + shift, 1e-4, 1 - 1e-4)
    pm = (np.arange(N) % M_).astype(np.int64)
    logw = rng.normal(0, 0.5, N) if weighted else np.zeros(N)
    logw_m = rng.normal(0, 0.5, N) if weighted else np.zeros(N)
    return u, logw, logw_m, pm


def _build(physical=False, repeat=True, low_ess_node=None, seed=0):
    """Three nodes (A, B, C), pairs (A, B) and (C, A); returns (checks path,
    cfg, {label: arrays})."""
    d = tempfile.mkdtemp(prefix="pc_marg_")
    over = {}
    if physical:
        over["physical"] = {"log_axes": [NAMES[2]], "units": {NAMES[0]: "mV", NAMES[2]: "nS"}}
    over["marginals"] = {"bins": 10, "quantiles": [0.05, 0.5, 0.95], "member_repeat": repeat}
    path = _checks(d, [A_LAB, B_LAB, C_LAB], [[A_LAB, B_LAB], [C_LAB, A_LAB]], **over)
    cfg = PC.load(path)
    rng = np.random.default_rng(seed)
    arr = {}
    for lab, shift, conc, lvl in ((A_LAB, 0.15, 3.0, "well"), (B_LAB, 0.05, 4.0, "well"),
                                  (C_LAB, 0.1, 2.0, "group")):
        u, lw, lwm, pm = _pool(rng, 400, shift, conc)
        if lab == low_ess_node:
            lw = np.full(400, -np.inf)
            lw[:3] = 0.0                       # ESS 3 < ess_min 5
            lwm = lw.copy()
            lwm[3] = 0.0                       # each member: 2 finite weights
        arr[lab] = _write_node(cfg, lab, u, lw, lwm, pm, M_, lvl, physical=physical)[0]
    return path, cfg, arr


def _run(path):
    lines = []
    doc = N2.run(path, log=lines.append)
    return doc, lines


def _csv(path):
    with open(path) as fh:
        return list(csv.DictReader(fh))


def _f(x):
    return float(x)


def _mix_set(a):
    return np.asarray(a["pool_u"], dtype=np.float64), PC.normalised(a["logw"])


def _member_set(a, m):
    sel = a["pool_member"] == m
    return np.asarray(a["pool_u"][sel], dtype=np.float64), PC.normalised(a["logw_member"][sel])


# ---------------------------------------------------------------- reference loops

def _ref_wquantile(u, w, q):
    order = sorted(range(len(u)), key=lambda i: (u[i], i))
    W = 0.0
    for i in order:
        W += w[i]
        if W >= q:
            return u[i]
    return u[order[-1]]


def _ref_overlap(ua, wa, ub, wb, bins):
    ha, hb = [0.0] * bins, [0.0] * bins
    for x, ww in zip(ua, wa):
        ha[min(int(x * bins), bins - 1)] += ww
    for x, ww in zip(ub, wb):
        hb[min(int(x * bins), bins - 1)] += ww
    return sum(min(a, b) for a, b in zip(ha, hb))


def _ref_psup(ua, wa, ub, wb):
    s = 0.0
    for x, va in zip(ua, wa):
        for y, vb in zip(ub, wb):
            s += va * vb * (1.0 if x > y else (0.5 if x == y else 0.0))
    return s


# ---------------------------------------------------------------- the oracles

def test_nm1_contract():
    for physical in (False, True):
        path, cfg, arr = _build(physical=physical)
        doc, lines = _run(path)
        P = PC.paths(cfg)["marginals"]
        names = sorted(os.listdir(P))
        assert names == ["marginals.json", "marginals_hist.npz", "marginals_nodes.csv",
                         "marginals_pairs.csv"], names
        assert lines[-1] == ("PC MARGINALS OK: 3 node(s), 2 pair(s), 0 unreliable node(s), "
                             "member repeat on"), lines[-1]
        rows = _csv(os.path.join(P, "marginals_nodes.csv"))
        with open(os.path.join(P, "marginals_nodes.csv")) as fh:
            header = fh.readline().strip().split(",")
        want = (list(N2.NODE_BASE_COLUMNS) + ["q5_u", "q50_u", "q95_u", "q5_t", "q50_t", "q95_t"]
                + (["q5_v", "q50_v", "q95_v", "unit"] if physical else []))
        assert header == want, header
        assert len(rows) == 3 * (M_ + 1) * 3
        assert [r["member"] for r in rows[:9]] == ["-1"] * 3 + ["0"] * 3 + ["1"] * 3
        assert [r["axis"] for r in rows[:3]] == NAMES
        assert rows[0]["reliable"] in ("True", "False") and rows[0]["node"] == A_LAB
        assert rows[18]["level"] == "group"
        with open(os.path.join(P, "marginals_pairs.csv")) as fh:
            header = fh.readline().strip().split(",")
        assert header == list(N2.PAIR_COLUMNS), header
        prs = _csv(os.path.join(P, "marginals_pairs.csv"))
        assert len(prs) == 2 * (M_ + 1) * 3
        assert prs[0]["sign_agree"] != "" and prs[3]["sign_agree"] == ""
        if physical:
            assert prs[0]["unit"] == "mV" and prs[1]["unit"] == "" and prs[2]["unit"] == "nS"
            assert np.isfinite(_f(prs[2]["w1_v"]))
        else:
            assert prs[0]["dmed_v"] == "nan" and prs[0]["unit"] == ""
        with np.load(os.path.join(P, "marginals_hist.npz")) as f:
            assert sorted(f.files) == ["edges", "hist", "median_u"]
            assert f["hist"].shape == (3, M_ + 1, 3, 10) and f["hist"].dtype == np.float32
            assert f["edges"].shape == (11,) and np.allclose(f["edges"], np.linspace(0, 1, 11))
            assert f["median_u"].shape == (3, M_ + 1, 3)
            assert np.all(np.isfinite(f["hist"]))
            assert np.allclose(f["hist"].sum(axis=-1), 1.0, atol=1e-5)
            assert np.isclose(f["median_u"][0, 0, 1], _f(rows[1]["q50_u"]))
        text = open(os.path.join(P, "marginals.json")).read()
        js = json.loads(text, parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
        assert set(js) == {"schema", "nodes", "pairs", "axes", "M", "bins", "quantiles",
                           "member_repeat", "ess_min", "unreliable_nodes", "node_files",
                           "checks", "seconds"}, sorted(js)
        assert js["schema"] == "posterior_checks_marginals/1" and js["nodes"] == [A_LAB, B_LAB,
                                                                                  C_LAB]
        assert js["node_files"][A_LAB]["sha256"] == PC.sha256(PC.node_paths(cfg, A_LAB)[0])
        assert js["axes"]["names"] == NAMES and js["M"] == M_
        for fn in ("marginals_nodes.csv", "marginals_pairs.csv", "marginals.json"):
            b = open(os.path.join(P, fn), "rb").read()
            assert all(c < 128 for c in b) and b"\r" not in b, fn
    # bounds null: no _t columns; without the repeat: NaN member slices, empty M8 cells
    path, cfg, arr = _build(repeat=False)
    for lab in (A_LAB, B_LAB, C_LAB):
        npz, jsp = PC.node_paths(cfg, lab)
        js = json.load(open(jsp))
        js["axes"] = {"names": NAMES, "bounds": None, "log_axes": None, "units": None}
        PC.write_json_atomic(jsp, js)
    doc, lines = _run(path)
    assert lines[-1].endswith("member repeat off"), lines[-1]
    P = PC.paths(cfg)["marginals"]
    with open(os.path.join(P, "marginals_nodes.csv")) as fh:
        header = fh.readline().strip().split(",")
    assert header == list(N2.NODE_BASE_COLUMNS) + ["q5_u", "q50_u", "q95_u"], header
    assert len(_csv(os.path.join(P, "marginals_nodes.csv"))) == 9
    prs = _csv(os.path.join(P, "marginals_pairs.csv"))
    assert len(prs) == 6 and all(r["sign_agree"] == "" for r in prs)
    assert all(r["dmed_t"] == "nan" for r in prs)
    with np.load(os.path.join(P, "marginals_hist.npz")) as f:
        assert np.all(np.isnan(f["hist"][:, 1:])) and np.all(np.isfinite(f["hist"][:, 0]))
    # command line: exit 0, 2, 3
    path, cfg, arr = _build()
    buf = io.StringIO()
    with redirect_stdout(buf):
        assert N2.main(["--checks", path]) == 0
    assert "PC MARGINALS OK" in buf.getvalue()
    with redirect_stdout(io.StringIO()), _quiet_stderr():
        assert N2.main([]) == 2
    os.remove(PC.node_paths(cfg, B_LAB)[0])
    buf = io.StringIO()
    with redirect_stdout(buf):
        assert N2.main(["--checks", path]) == 3
    assert buf.getvalue().startswith("REFUSE: "), buf.getvalue()


class _quiet_stderr(object):
    def __enter__(self):
        self._e = sys.stderr
        sys.stderr = io.StringIO()

    def __exit__(self, *a):
        sys.stderr = self._e


def test_nm2_known_answers():
    rng = np.random.default_rng(1)
    # equal weights, B = A + 0.1: dmed 0.1 and W1 0.1 (to float64 rounding)
    a = rng.uniform(0.1, 0.8, 1001)
    w = np.full(a.size, 1.0 / a.size)
    st = N2.pair_stats(a[:, None], w, (a + 0.1)[:, None], w, 10)
    assert abs(st["dmed_u"][0] + 0.1) < 1e-12, st["dmed_u"]          # A - B = -0.1
    assert abs(st["w1_u"][0] - 0.1) < 1e-12, st["w1_u"]
    # P(A > B): disjoint intervals 0 or 1; a sample against itself 0.5 (exact up to rounding)
    lo = rng.uniform(0.0, 0.4, 300)
    hi = rng.uniform(0.6, 1.0, 200)
    wl, wh = np.full(300, 1 / 300.0), np.full(200, 1 / 200.0)
    assert N2.p_superior(hi, wh, lo, wl) == 1.0 or abs(N2.p_superior(hi, wh, lo, wl) - 1) < 1e-12
    assert abs(N2.p_superior(lo, wl, hi, wh)) < 1e-15
    ww = rng.uniform(0.1, 1, 300)
    ww /= ww.sum()
    assert abs(N2.p_superior(lo, ww, lo, ww) - 0.5) < 1e-12
    # contraction of a large uniform sample: 0 within Monte Carlo error.
    # Var of the sample variance of U(0,1): (1/80 - 1/144)/N, so sd(kappa) = 12 sqrt(...)
    # ~ 9e-4 for N = 2e5; tolerance 5 sd.
    N = 200000
    uu = rng.uniform(0, 1, N)
    k = N2.contraction(uu, np.full(N, 1.0 / N))
    tol = 5 * 12 * np.sqrt((1 / 80.0 - 1 / 144.0) / N)
    assert abs(k) < tol, (k, tol)
    # importance weights that turn a uniform pool into Beta(a, b)
    ab, bb = 3.0, 5.0
    lw = SS.beta.logpdf(uu, ab, bb)
    wb = PC.normalised(lw)
    ess = PC.ess(wb)
    B = SS.beta(ab, bb)
    # Monte Carlo errors with ESS ~ 1e5 effective draws: sd(mean) = B.std()/sqrt(ess);
    # quantile sd ~ sqrt(q(1-q)/ess)/pdf(Q); variance sd ~ sqrt(mu4 - var^2)/sqrt(ess).
    # Tolerances: 5 of these sd.
    for q in (0.05, 0.5, 0.95):
        Q = N2.wquantile(uu, wb, q)
        sd = np.sqrt(q * (1 - q) / ess) / B.pdf(B.ppf(q))
        assert abs(Q - B.ppf(q)) < 5 * sd, (q, Q, B.ppf(q), sd)
    mean, var = N2.wmoments(uu, wb)
    assert abs(mean - B.mean()) < 5 * B.std() / np.sqrt(ess)
    mu4 = B.expect(lambda x: (x - B.mean()) ** 4)
    sd_var = np.sqrt(mu4 - B.var() ** 2) / np.sqrt(ess)
    assert abs(var - B.var()) < 5 * sd_var, (var, B.var(), sd_var)
    kap = N2.contraction(uu, wb)
    assert abs(kap - (1 - 12 * B.var())) < 5 * 12 * sd_var
    print("    Beta(3,5) by weights: ESS %.0f, median %.4f vs %.4f, var %.5f vs %.5f"
          % (ess, N2.wquantile(uu, wb, 0.5), B.median(), var, B.var()))


def test_nm3_reference_loops():
    rng = np.random.default_rng(2)
    worst = 0.0
    for trial in range(5):
        na, nb = 150 + trial, 97
        ua = rng.uniform(0, 1, na)
        ub = rng.uniform(0, 1, nb)
        if trial % 2:                                    # ties within and across samples
            # (offset 0.013: off every bin edge k/bins of the bins used, where the
            # loop's floor(x bins) and numpy's edges may round a point differently)
            ua = np.round(ua, 1) * 0.9 + 0.013
            ub = np.round(ub, 1) * 0.9 + 0.013
            ua[0] = 0.0
            ub[-1] = 1.0
        wa = rng.uniform(0, 1, na)
        wa[3] = 0.0
        wa /= wa.sum()
        wb = rng.uniform(0, 1, nb)
        wb /= wb.sum()
        for q in (0.05, 0.3, 0.5, 0.95):
            d = abs(N2.wquantile(ua, wa, q) - _ref_wquantile(list(ua), list(wa), q))
            worst = max(worst, d)
            assert d <= 1e-12, (trial, q, d)
        bins = 7 + trial
        d = abs(N2.overlap(N2.hist(ua, wa, bins), N2.hist(ub, wb, bins))
                - _ref_overlap(ua, wa, ub, wb, bins))
        worst = max(worst, d)
        assert d <= 1e-12, (trial, d)
        d = abs(N2.p_superior(ua, wa, ub, wb) - _ref_psup(ua, wa, ub, wb))
        worst = max(worst, d)
        assert d <= 1e-12, (trial, d)
    # tolerance 1e-12: the same float64 sums in a different order (a few hundred terms)
    print("    max |diff| against the loops %.1e" % worst)


def test_nm4_invariants():
    path, cfg, arr = _build(physical=True)
    _run(path)
    P = PC.paths(cfg)["marginals"]
    prs = _csv(os.path.join(P, "marginals_pairs.csv"))
    rows = _csv(os.path.join(P, "marginals_nodes.csv"))
    for r in prs:
        k = NAMES.index(r["axis"])
        span = BOUNDS[k][1] - BOUNDS[k][0]
        assert abs(_f(r["w1_t"]) - _f(r["w1_u"]) * span) <= 1e-12 * span
        assert abs(_f(r["dmed_t"]) - _f(r["dmed_u"]) * span) <= 1e-12 * span
        assert 0 <= _f(r["overlap"]) <= 1 + 1e-12 and 0 <= _f(r["p_a_gt_b"]) <= 1
    # symmetry, on the pure functions with the files' samples
    ua, wa = _mix_set(arr[A_LAB])
    ub, wb = _mix_set(arr[B_LAB])
    sab = N2.pair_stats(ua, wa, ub, wb, 10)
    sba = N2.pair_stats(ub, wb, ua, wa, 10)
    assert np.allclose(sab["w1_u"], sba["w1_u"], rtol=0, atol=1e-12)
    assert np.allclose(sab["overlap"], sba["overlap"], rtol=0, atol=1e-12)
    assert np.allclose(sab["p_a_gt_b"] + sba["p_a_gt_b"], 1.0, rtol=0, atol=1e-12)
    assert np.allclose(sab["dmed_u"], -sba["dmed_u"], rtol=0, atol=0)
    saa = N2.pair_stats(ua, wa, ua, wa, 10)
    assert np.allclose(saa["overlap"], 1.0, atol=1e-12) and np.allclose(saa["w1_u"], 0)
    assert np.allclose(saa["p_a_gt_b"], 0.5, atol=1e-12)
    # the physical median equals the median of the mapped points (an increasing map);
    # and the CSV's _v quantiles are the mapped _u quantiles
    b = np.asarray(BOUNDS)
    for k in range(3):
        lm = k == 2
        v = PC.to_physical(PC.to_bank(ua[:, k], b[k]), lm)
        med_v = N2.wquantile(v, wa, 0.5)
        mapped = float(PC.to_physical(PC.to_bank(N2.wquantile(ua[:, k], wa, 0.5), b[k]), lm))
        assert abs(med_v - mapped) <= 1e-12 * max(1.0, abs(mapped)), (k, med_v, mapped)
        r = rows[k]                                                  # node A, mixture, axis k
        assert r["node"] == A_LAB and r["member"] == "-1"
        assert abs(_f(r["q50_v"]) - mapped) <= 1e-12 * max(1.0, abs(mapped))
        assert abs(_f(r["q50_t"]) - float(PC.to_bank(_f(r["q50_u"]), b[k]))) <= 1e-12
    r2 = [r for r in prs if r["a"] == A_LAB and r["member"] == "-1" and r["axis"] == "a2"][0]
    w1v = N2.w1(np.exp(PC.to_bank(ua[:, 2], b[2])), wa, np.exp(PC.to_bank(ub[:, 2], b[2])), wb)
    assert abs(_f(r2["w1_v"]) - w1v) <= 1e-12 * max(1.0, w1v)


def test_nm5_member_repeat():
    path, cfg, arr = _build()
    _run(path)
    P = PC.paths(cfg)["marginals"]
    rows = _csv(os.path.join(P, "marginals_nodes.csv"))
    prs = _csv(os.path.join(P, "marginals_pairs.csv"))
    # each member's rows from its own points and logw_member only
    for lab in (A_LAB, C_LAB):
        a = arr[lab]
        for m in range(M_):
            u, w = _member_set(a, m)
            for k in range(3):
                r = [x for x in rows if x["node"] == lab and x["member"] == str(m)
                     and x["axis"] == NAMES[k]][0]
                assert int(r["N"]) == u.shape[0]
                assert abs(_f(r["q50_u"]) - N2.wquantile(u[:, k], w, 0.5)) == 0
                assert abs(_f(r["var_u"]) - N2.wmoments(u[:, k], w)[1]) <= 1e-15
                assert abs(_f(r["ess"]) - float(a["ess_member"][m])) == 0
    # perturbing the mixture's logw and member 1's points does not move member 0's rows
    before = [r for r in rows if r["member"] == "0"]
    for lab in (A_LAB, B_LAB, C_LAB):
        a = dict(arr[lab])
        u = a["pool_u"].astype(np.float64)
        sel = a["pool_member"] == 1
        u[sel] = np.clip(u[sel] * 0.5 + 0.3, 1e-4, 1 - 1e-4)
        lw = a["logw"].astype(np.float64) + np.linspace(0, 3, u.shape[0])
        js = json.load(open(PC.node_paths(cfg, lab)[1]))
        _write_node(cfg, lab, u, lw, a["logw_member"].astype(np.float64),
                    a["pool_member"], M_, js["level"])
    _run(path)
    rows2 = _csv(os.path.join(P, "marginals_nodes.csv"))
    after = [r for r in rows2 if r["member"] == "0"]
    assert before == after
    assert [r for r in rows if r["member"] == "1"] != [r for r in rows2 if r["member"] == "1"]
    # sign_agree and the W1 range from the member rows
    prs = _csv(os.path.join(P, "marginals_pairs.csv"))
    n_checked = 0
    for A, B in ((A_LAB, B_LAB), (C_LAB, A_LAB)):
        for ax in NAMES:
            sel = [r for r in prs if r["a"] == A and r["b"] == B and r["axis"] == ax]
            mix = [r for r in sel if r["member"] == "-1"][0]
            mem = [r for r in sel if r["member"] != "-1"]
            assert len(mem) == M_ and all(r["sign_agree"] == "" for r in mem)
            dm = _f(mix["dmed_u"])
            agree = sum(1 for r in mem if _f(r["dmed_u"]) * dm >= 0)
            assert int(mix["sign_agree"]) == agree
            assert _f(mix["w1_u_member_min"]) == min(_f(r["w1_u"]) for r in mem)
            assert _f(mix["w1_u_member_max"]) == max(_f(r["w1_u"]) for r in mem)
            n_checked += 1
    # member_summary on a hand case: a zero counts as agreeing
    ag, lo, hi = N2.member_summary([0.1, -0.2, 0.0], [[0.2, 0.1, 0.3], [0.0, -0.1, -0.3]],
                                   [[1, 2, 3], [4, 0.5, 6]])
    assert ag.tolist() == [2, 1, 2] and lo.tolist() == [1, 0.5, 3] and hi.tolist() == [4, 2, 6]
    print("    %d (pair, axis) member summaries checked" % n_checked)


def test_nm6_unreliable_determinism_refusals():
    path, cfg, arr = _build(low_ess_node=B_LAB)
    doc, lines = _run(path)
    assert doc["unreliable_nodes"] == [B_LAB], doc["unreliable_nodes"]
    assert "1 unreliable node(s)" in lines[-1]
    P = PC.paths(cfg)["marginals"]
    rows = _csv(os.path.join(P, "marginals_nodes.csv"))
    prs = _csv(os.path.join(P, "marginals_pairs.csv"))
    assert all(r["reliable"] == "False" for r in rows if r["node"] == B_LAB)
    assert all(r["reliable"] == "True" for r in rows if r["node"] != B_LAB)
    assert all(r["reliable"] == "False" for r in prs if B_LAB in (r["a"], r["b"]))
    assert all(r["reliable"] == "True" for r in prs if B_LAB not in (r["a"], r["b"]))
    # determinism: the CSVs and the npz arrays are identical on a second run
    snap = dict((fn, open(os.path.join(P, fn), "rb").read())
                for fn in ("marginals_nodes.csv", "marginals_pairs.csv"))
    with np.load(os.path.join(P, "marginals_hist.npz")) as f:
        h1 = dict((k, f[k].copy()) for k in f.files)
    _run(path)
    for fn, b in snap.items():
        assert open(os.path.join(P, fn), "rb").read() == b, fn
    with np.load(os.path.join(P, "marginals_hist.npz")) as f:
        for k in f.files:
            assert np.array_equal(f[k], h1[k], equal_nan=True), k
    # refusals, nothing written: a missing node file; axes that differ
    for case in ("missing", "axes"):
        path, cfg, arr = _build()
        if case == "missing":
            os.remove(PC.node_paths(cfg, C_LAB)[1])
        else:
            jsp = PC.node_paths(cfg, C_LAB)[1]
            js = json.load(open(jsp))
            js["axes"]["bounds"] = [[-1.0, 3.0], [0.0, 2.5], [-5.0, 0.0]]
            PC.write_json_atomic(jsp, js)
        try:
            _run(path)
            raise AssertionError("not refused: %s" % case)
        except PC.PCRefuse as exc:
            assert ("missing" in str(exc)) if case == "missing" else ("axes" in str(exc)), exc
        assert not os.path.exists(PC.paths(cfg)["marginals"]), case
    shutil.rmtree(os.path.dirname(path), ignore_errors=True)


TESTS = [test_nm1_contract, test_nm2_known_answers, test_nm3_reference_loops,
         test_nm4_invariants, test_nm5_member_repeat, test_nm6_unreliable_determinism_refusals]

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
