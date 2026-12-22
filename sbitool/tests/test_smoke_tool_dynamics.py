#!/usr/bin/env python3
"""Smoke test of block 83: the population dynamics (specs/SPEC.md block 83, checks T83*).

A check that cannot run here is not deleted: it raises
unittest.SkipTest("<reason>"), so the summary shows why (T83a is SKIP when node
is absent; T83b when scikit-learn is absent).

Tolerances (stated before running, from the SPEC entry)
    T83a  the frame's reference: |a - b| <= 1e-10 + 1e-8 |b| (np.allclose rtol 1e-8, atol 1e-10);
          K, E, the kept ids, dropped, k*, burst_need exactly; network bursts exactly after rounding to 3 decimals
    T83b  scikit-learn's PCA: lambda to rtol 1e-10 (atol 1e-12 lambda_1); components to 1e-10 absolute
          (unit vectors), up to sign where two singular values are within 1e-8 relative; scores to
          1e-10 max|y| absolute; a component whose singular value is <= 1e-12 S_1 (a null direction of the
          centred Z, which has rank <= K - 1) is not compared (its lambda is)
    T83c  planted rank 2: lambda_1 = 9, lambda_2 = 4 to rtol 1e-10; lambda_3..q < 1e-20 lambda_1;
          F_2 = 1 to 1e-12; k* exact; projection residual of the loadings on {u, v} < 1e-12
    T83d  hand cases: counts exact; smoothing against the explicit formula to rtol 1e-12
    T83e  refusals: names and lines exact

Checks
    test_t83a_frame_reference   the frame's dyn_ref.json / dyn_data.json regenerated and reproduced
    test_t83b_sklearn_oracle    sklearn.decomposition.PCA(svd_solver="full") on Z
    test_t83c_planted_rank2     a planted rank-2 activity
    test_t83d_hand_cases        counts, smoothing with r > K, the 1 s limit, k* at F_j = f
    test_t83e_refusals          every refusal and degenerate case of the entry

Run
    PYTHONDONTWRITEBYTECODE=1 flock /tmp/heavy.lock python3 sbitool/tests/test_smoke_tool_dynamics.py [check ...]
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full
        message of every failure. Exit 1 if any check failed, errored or
        is still TODO.

Pure ASCII, LF only.
"""

import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

SEED = 20261214  # every random number of this file derives from it
FRAME_DIR = os.path.join(_REPO, "docs", "tool", "prototype", "frames", "dynamics")
_TMP = []

import numpy as np  # noqa: E402

from sbitool import dynamics as DY  # noqa: E402
from sbitool.problems import Refusal  # noqa: E402

# tolerances (see the module's docstring)
REF_RTOL, REF_ATOL = 1e-8, 1e-10
ORACLE_RTOL = 1e-10
DEGENERATE_REL = 1e-8
NULL_REL = 1e-12


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)


def _close(a, b, what, rtol=REF_RTOL, atol=REF_ATOL):
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    assert a.shape == b.shape, "%s: shape %s != %s" % (what, a.shape, b.shape)
    if not np.allclose(a, b, rtol=rtol, atol=atol):
        d = np.abs(a - b)
        i = int(np.argmax(d - rtol * np.abs(b)))
        raise AssertionError("%s: max |diff| %.3e at %d (%r vs %r)" % (what, d.max(), i, a.ravel()[i], b.ravel()[i]))


def _refused(fn, name, line=None, *args, **kw):
    try:
        fn(*args, **kw)
    except DY.DynamicsRefused as exc:
        assert isinstance(exc, Refusal) and isinstance(exc, ValueError)
        assert exc.name == name, "name %r != %r (%s)" % (exc.name, name, exc)
        if line is not None:
            assert exc.line == line, "line %r != %r" % (exc.line, line)
        assert str(exc) == exc.line + ": " + exc.what
        p = exc.as_problem()
        assert p["severity"] == "refuse" and p["name"] == name
        return exc
    raise AssertionError("not refused: %s %r %r" % (getattr(fn, "__name__", fn), args, kw))


def _planted(var_a, var_b, E=12, K=2000, seed=SEED):
    """x = a(t) u^T + b(t) v^T + mu: u, v orthonormal; a, b exactly centred and
    orthogonal with sample variances (ddof 1) var_a and var_b."""
    rng = np.random.default_rng(seed)
    uv, _ = np.linalg.qr(rng.standard_normal((E, 2)))
    u, v = uv[:, 0], uv[:, 1]
    a = rng.standard_normal(K)
    b = rng.standard_normal(K)
    a -= a.mean()
    b -= b.mean()
    b -= (a @ b) / (a @ a) * a
    a *= math.sqrt(var_a * (K - 1) / (a @ a))
    b *= math.sqrt(var_b * (K - 1) / (b @ b))
    mu = rng.uniform(1.0, 20.0, E)
    return np.outer(a, u) + np.outer(b, v) + mu, u, v


# ------------------------------------------------------------ T83a

def test_t83a_frame_reference():
    node = shutil.which("node")
    if node is None:
        raise unittest.SkipTest("node is absent: the frame's dyn_dump.js cannot regenerate the reference")
    out = _tmpdir("dynref")
    for cmd in ([node, "dyn_dump.js", out], [sys.executable, "dyn_data.py", out]):
        r = subprocess.run(cmd, cwd=FRAME_DIR, capture_output=True, text=True, timeout=300)
        assert r.returncode == 0, "%s failed:\n%s\n%s" % (cmd, r.stdout[-2000:], r.stderr[-2000:])
    ref = json.load(open(os.path.join(out, "dyn_ref.json")))
    data = json.load(open(os.path.join(out, "dyn_data.json")))
    raws = {}
    n_cases = 0
    for c in ref["cases"]:
        name, cfg = c["rec"], c["cfg"]
        if name not in raws:
            raws[name] = json.load(open(os.path.join(out, "dyn_raw_%s.json" % name)))
        R = raws[name]
        ids = R["ids"]
        active = [e for e, m in zip(ids, R["mfr"]) if m >= R["mfr_threshold_hz"]]
        want = set(cfg["electrodes"])
        chosen = active if not want else [e for e in ids if e in want]   # the probe's order
        trains = {e: np.asarray(tr, dtype=np.float64) for e, tr in zip(ids, R["trains"])}
        t0, t_end = DY.span(cfg["span_start"], cfg["span_end"], cfg["span_to_end"], float(R["T"]))
        rr = DY.rates(trains, chosen, t0, t_end, cfg["bin_s"], cfg["smooth_s"])
        P = DY.pca(rr["x"], cfg["standardise"], cfg["n_keep"], cfg["frac"])
        tag = "%s case %d" % (name, n_cases)
        assert rr["K"] == c["T"] and rr["E"] == c["E"], "%s: K, E %s %s vs %s %s" % (tag, rr["K"], rr["E"], c["T"], c["E"])
        assert rr["electrodes"] == c["ids"], tag + ": kept ids differ"
        assert len(rr["dropped"]) == c["dropped"], tag + ": dropped differ"
        _close(rr["t"][0], c["t_first"], tag + " t_first")
        _close(rr["t"][-1], c["t_last"], tag + " t_last")
        X = rr["x"]
        _close(X.sum(), c["X_sum"], tag + " X_sum")
        _close(X[[0, X.shape[0] // 2, -1]], c["X_rows"], tag + " X_rows")
        _close(rr["pop"].mean(), c["pop_mean"], tag + " pop_mean")
        _close(P["lambda"][:20], c["lam"], tag + " lambda[:20]")
        _close(P["total"], c["lam_sum"], tag + " lambda_sum")
        _close(P["cum"][:20], c["F"], tag + " F[:20]")
        assert P["k_star"] == c["kstar"], "%s: k* %d != %d" % (tag, P["k_star"], c["kstar"])
        _close(P["loadings"].T, c["V"], tag + " V")
        Y = P["scores"]
        _close(Y[[0, Y.shape[0] // 3, -1]], c["Y_rows"], tag + " Y_rows")
        _close(np.abs(Y).max(axis=0), c["Y_absmax"], tag + " |Y|max")
        n_cases += 1
    assert n_cases == 6, "%d cases, 6 expected" % n_cases
    n_b = 0
    for name, R in raws.items():
        ids = R["ids"]
        active = [e for e, m in zip(ids, R["mfr"]) if m >= R["mfr_threshold_hz"]]
        by = {e: np.asarray(b, dtype=np.float64).reshape(-1, 2) for e, b in zip(ids, R["bursts_per_electrode"])}
        NB = DY.network_bursts(by, active, float(R["T"]), data["recs"][name]["burst_share"])
        D = data["recs"][name]
        assert NB["need"] == D["burst_need"], "%s: need %d != %d" % (name, NB["need"], D["burst_need"])
        got = [[round(float(a), 3), round(float(b), 3)] for a, b in NB["bursts"]]
        assert got == D["bursts"], "%s: network bursts %s != %s" % (name, got, D["bursts"])
        n_b += len(got)
    print("[T83a] 6 cases (K, E, ids, X, pop, lambda, F, k*, V, Y) to 1e-8; network bursts of %d recordings (%d bursts) exact"
          % (len(raws), n_b))


# ------------------------------------------------------------ T83b

def _oracle(x, standardise, n_keep):
    from sklearn.decomposition import PCA
    P = DY.pca(x, standardise, n_keep, 0.8)
    Z = x - x.mean(axis=0)
    if standardise:
        Z = Z / x.std(axis=0, ddof=1)
    sk = PCA(svd_solver="full").fit(Z)
    lam = P["lambda"]
    _close(lam, sk.explained_variance_, "lambda", rtol=ORACLE_RTOL, atol=1e-12 * lam[0])
    L = P["loadings"]   # the first min(10, q) components
    C = sk.components_[:L.shape[1]].T
    S = np.sqrt(lam * (x.shape[0] - 1))
    n_sign = 0
    for j in range(L.shape[1]):
        if S[j] <= NULL_REL * S[0]:
            continue   # a zero singular value (K <= E: the centred Z has rank <= K - 1): any unit vector of the null space
        near = any(abs(S[j] - S[i]) <= DEGENERATE_REL * S[j] for i in (j - 1, j + 1) if 0 <= i < len(S))
        a, b = L[:, j], C[:, j]
        if near:
            n_sign += 1
            b = b * np.sign(a @ b)
        _close(a, b, "component %d" % (j + 1), rtol=0.0, atol=ORACLE_RTOL)
    Y = sk.transform(Z)[:, :n_keep]
    _close(P["scores"], Y, "scores", rtol=0.0, atol=ORACLE_RTOL * np.abs(Y).max())
    return n_sign


def test_t83b_sklearn_oracle():
    try:
        import sklearn  # noqa: F401
    except ImportError:
        raise unittest.SkipTest("scikit-learn is absent: the oracle cannot run")
    rng = np.random.default_rng(SEED + 1)
    runs = n_sign = 0
    # a correlated rate matrix (K = 400, E = 15), not standardised and standardised
    A = rng.standard_normal((400, 15)) @ rng.standard_normal((15, 15)) + rng.uniform(1, 10, 15)
    for st in (False, True):
        n_sign += _oracle(A, st, 5)
        runs += 1
    # smoothed binned counts through rates (K = 1500, E = 20)
    trains = {e: np.sort(rng.uniform(0, 30, rng.integers(50, 400))) for e in range(20)}
    rr = DY.rates(trains, list(range(20)), 0.0, 30.0, 0.02, 0.1)
    for st in (False, True):
        n_sign += _oracle(rr["x"], st, 3)
        runs += 1
    # K < E (q = K)
    B = rng.standard_normal((6, 14))
    n_sign += _oracle(B, False, 6)
    runs += 1
    print("[T83b] %d fits: lambda = explained_variance_, V = components_ (same sign rule; %d compared up to sign), "
          "scores = transform(Z)" % (runs, n_sign))


# ------------------------------------------------------------ T83c

def test_t83c_planted_rank2():
    x, u, v = _planted(9.0, 4.0)
    P = DY.pca(x, False, 2, 0.8)
    lam = P["lambda"]
    assert P["q"] == 12 and lam.shape == (12,)
    _close(lam[:2], [9.0, 4.0], "lambda_1, lambda_2", rtol=1e-10, atol=0.0)
    assert np.all(lam[2:] < 1e-20 * lam[0]), "lambda_3.. %s" % lam[2:]
    assert abs(P["cum"][1] - 1.0) < 1e-12, "F_2 = %r" % P["cum"][1]
    assert 9.0 / 13.0 < 0.8 and P["k_star"] == 2, "k* = %d for f = 0.8" % P["k_star"]
    assert DY.pca(x, False, 2, 0.6)["k_star"] == 1
    W = P["loadings"][:, :2]
    B = np.column_stack([u, v])
    res = np.abs(W - B @ (B.T @ W)).max()
    assert res < 1e-12, "projection residual %.3e" % res
    _close(P["held"], [9.0 / 13.0, 4.0 / 13.0], "held", rtol=1e-10, atol=0.0)
    _close(P["mean"], x.mean(axis=0), "mean", rtol=1e-14, atol=0.0)
    print("[T83c] lambda = (9, 4) to 1e-10, lambda_3..12 / lambda_1 <= %.1e, F_2 - 1 = %.1e, k* 2 / 1, residual %.1e"
          % ((lam[2:] / lam[0]).max(), P["cum"][1] - 1.0, res))


# ------------------------------------------------------------ T83d

def _loop_counts(times, edges):
    K = len(edges) - 1
    c = np.zeros(K, dtype=np.int64)
    for s in times:
        for k in range(K):
            last = k == K - 1
            if edges[k] <= s < edges[k + 1] or (last and s == edges[K]):
                c[k] += 1
                break
    return c


def _formula_smooth(c, s, dt):
    K = len(c)
    r = int(4.0 * s + 0.5)
    m = np.arange(-r, r + 1)
    w = np.exp(-m ** 2 / (2.0 * s * s))
    w /= w.sum()

    def R(i):
        i = i % (2 * K)
        return i if i < K else 2 * K - 1 - i
    return np.array([sum(w[j] * c[R(k + m[j])] for j in range(len(m))) for k in range(K)]) / dt


def test_t83d_hand_cases():
    # counts: dt = 0.25 (exact in binary), t0 = 0, t_end = 1.1 -> K = 4, b_K = 1.0
    sp = {"a": np.array([0.0, 0.1, 0.5, 0.74, 1.0, 1.05]), "b": np.array([0.25, 0.3, 0.6])}
    rr = DY.rates(sp, ["a", "b"], 0.0, 1.1, 0.25, 0.5)
    assert rr["K"] == 4 and rr["t1"] == 1.0
    assert rr["counts"][:, 0].tolist() == [2, 0, 2, 1], rr["counts"][:, 0]
    assert rr["counts"][:, 1].tolist() == [0, 2, 1, 0], rr["counts"][:, 1]
    for e in "ab":
        j = rr["electrodes"].index(e)
        assert rr["counts"][:, j].tolist() == _loop_counts(sp[e], rr["edges"]).tolist()
    # counts against the loop on random trains
    rng = np.random.default_rng(SEED + 2)
    tr = {e: np.sort(rng.uniform(-1, 12, 300)) for e in range(3)}
    rr = DY.rates(tr, [2, 0, 1], 0.5, 10.37, 0.05, 0.1)
    assert rr["electrodes"] == [2, 0, 1]
    for j, e in enumerate(rr["electrodes"]):
        assert rr["counts"][:, j].tolist() == _loop_counts(tr[e], rr["edges"]).tolist()
    _close(rr["t"], 0.5 + (np.arange(rr["K"]) + 0.5) * 0.05, "t_k", rtol=1e-15, atol=0.0)
    _close(rr["pop"], rr["x"].mean(axis=1), "pop", rtol=1e-15, atol=0.0)
    # smoothing with r > K: K = 3, dt = 0.25, sigma = 1.25 -> s = 5, r = 20
    sp = {"a": np.array([0.1, 0.6, 0.7]), "b": np.array([0.3, 0.35, 0.4, 0.55])}
    rr = DY.rates(sp, ["a", "b"], 0.0, 0.75, 0.25, 1.25)
    assert rr["K"] == 3 and rr["radius_bins"] == 20 and rr["kernel_exceeds_span"] is True
    for j in range(2):
        _close(rr["x"][:, j], _formula_smooth(rr["counts"][:, j], 5.0, 0.25), "smoothing r > K", rtol=1e-12, atol=0.0)
    # and a usual case, r < K
    rr = DY.rates(tr, [0, 1], 0.0, 10.0, 0.05, 0.1)
    assert rr["kernel_exceeds_span"] is False
    _close(rr["x"][:, 0], _formula_smooth(rr["counts"][:, 0], 2.0, 0.05), "smoothing r < K", rtol=1e-12, atol=1e-12)
    # the span at the 1 s limit
    assert DY.span(0.0, 1.0, False, 30.0) == (0.0, 1.0)
    assert DY.span(2.0, None, True, 3.0) == (2.0, 3.0)
    assert DY.span(0.0, 50.0, False, 30.0) == (0.0, 30.0)
    _refused(DY.span, "Span too short", "1.0 s of the recording", 0.0, 1.0 - 1e-9, False, 30.0)
    # k* at F_j = f: variances 3 and 1 -> F_1 = 0.75
    x, _, _ = _planted(3.0, 1.0)
    P = DY.pca(x, False, 2, 0.75)
    assert abs(P["cum"][0] - 0.75) < 1e-13, P["cum"][0]
    assert P["k_star"] == 1, P["k_star"]
    assert DY.pca(x, False, 2, 0.75 + 1e-9)["k_star"] == 2
    print("[T83d] counts on edges and against a loop; smoothing = the formula with R(i) (r = 20 > K = 3); "
          "span 1 s accepted, 1 - 1e-9 refused; k* = 1 at F_1 = f = 0.75 (F_1 - f = %.1e)" % (P["cum"][0] - 0.75))


# ------------------------------------------------------------ T83e

def test_t83e_refusals():
    n = 0
    sp = {1: np.array([0.5, 1.5]), 2: np.array([0.2, 2.2, 2.3]), 3: np.array([])}
    # span
    _refused(DY.span, "Span too short", "0.5 s of the recording", 0.0, 0.5, False, 30.0)
    _refused(DY.span, "Span too short", "it lies after the recording's end (30.0 s)", 31.0, None, True, 30.0)
    # an end before the start is said as such (ruling P99-1), unless the start is beyond the end
    x = _refused(DY.span, "Span too short", "the span ends before it starts", 10.0, 5.0, False, 30.0)
    assert x.values == {"start_s": 10.0, "end_s": 5.0, "T_rec_s": 30.0, "min_s": 1.0}, x.values
    _refused(DY.span, "Span too short", "0.0 s of the recording", 10.0, 10.0, False, 30.0)
    _refused(DY.span, "Span too short", "it lies after the recording's end (30.0 s)", 31.0, 5.0,
             False, 30.0)
    n += 3
    _refused(DY.span, "Invalid setting", None, -0.1, None, True, 30.0)
    _refused(DY.span, "Invalid setting", None, float("nan"), None, True, 30.0)
    _refused(DY.span, "Invalid setting", None, 0.0, float("inf"), False, 30.0)
    _refused(DY.span, "Invalid setting", None, 0.0, None, True, 0.0)
    n += 6
    # rates
    e = _refused(DY.rates, "Too few electrodes", "1 electrode chosen", sp, [1], 0.0, 3.0, 0.1, 0.2)
    assert e.key == "dynamics.electrodes"
    e = _refused(DY.rates, "Too few electrodes", "0 electrodes chosen", sp, [], 0.0, 3.0, 0.1, 0.2)
    assert e.what == "PCA needs at least two electrodes; 0 are chosen.", e.what
    _refused(DY.rates, "Invalid setting", None, sp, [1, 9], 0.0, 3.0, 0.1, 0.2)
    _refused(DY.rates, "Invalid setting", None, sp, [1, 1], 0.0, 3.0, 0.1, 0.2)
    _refused(DY.rates, "Invalid setting", None, sp, [1, 2], 0.0, 3.0, 0.0, 0.2)
    _refused(DY.rates, "Invalid setting", None, sp, [1, 2], 0.0, 3.0, 0.1, -0.2)
    _refused(DY.rates, "Invalid setting", None, sp, [1, 2], 0.0, 3.0, float("nan"), 0.2)
    _refused(DY.rates, "Span too short", "1 bin of 0.1 s", sp, [1, 2], 0.0, 0.15, 0.1, 0.2)
    _refused(DY.rates, "Invalid data", None, {1: np.array([0.1, np.nan]), 2: sp[2]}, [1, 2], 0.0, 3.0, 0.1, 0.2)
    _refused(DY.rates, "Invalid data", None, {1: np.array([0.5, 0.1]), 2: sp[2]}, [1, 2], 0.0, 3.0, 0.1, 0.2)
    n += 10
    # degenerate: no spike, constant counts -> dropped; then pca refuses
    const = {4: 0.0 + (np.arange(30) + 0.5) * 0.1}
    rr = DY.rates({**sp, **const}, [3, 1, 4, 2], 0.0, 3.0, 0.1, 0.2)
    assert rr["dropped"] == [3, 4] and rr["electrodes"] == [1, 2] and rr["E"] == 2, rr["dropped"]
    assert rr["x"].shape == (30, 2) and rr["counts"].shape == (30, 2)
    rr = DY.rates({**sp, **const}, [3, 4, 2], 0.0, 3.0, 0.1, 0.2)
    assert rr["E"] == 1 and rr["dropped"] == [3, 4]
    _refused(DY.pca, "Too few electrodes", "1 electrode with activity", rr["x"], False, 1, 0.8)
    rr = DY.rates({**sp, **const}, [3, 4], 0.0, 3.0, 0.1, 0.2)
    assert rr["E"] == 0 and rr["x"].shape == (30, 0) and np.all(np.isnan(rr["pop"]))
    n += 3
    # pca
    rng = np.random.default_rng(SEED + 3)
    x3 = rng.standard_normal((50, 3))
    e = _refused(DY.pca, "More components than electrodes", "4 components from 3 electrodes", x3, False, 4, 0.8)
    assert e.key == "dynamics.pca.n_components"
    _refused(DY.pca, "Invalid setting", None, x3, False, 0, 0.8)
    _refused(DY.pca, "Invalid setting", None, x3, False, 1.5, 0.8)
    _refused(DY.pca, "Invalid setting", None, x3, False, True, 0.8)
    _refused(DY.pca, "Invalid setting", None, x3, False, 2, 0.0)
    _refused(DY.pca, "Invalid setting", None, x3, False, 2, 1.0)
    _refused(DY.pca, "Invalid setting", None, x3, "yes", 2, 0.8)
    _refused(DY.pca, "Span too short", None, x3[:1], False, 1, 0.8)
    x_bad = x3.copy()
    x_bad[4, 1] = np.inf
    _refused(DY.pca, "Invalid data", None, x_bad, False, 2, 0.8)
    x_c = x3.copy()
    x_c[:, 2] = 7.0
    _refused(DY.pca, "Invalid data", None, x_c, True, 2, 0.8)
    n += 10
    # K < E: q = K
    xs = rng.standard_normal((3, 5))
    P = DY.pca(xs, False, 3, 0.8)
    assert P["q"] == 3 and P["lambda"].shape == (3,) and P["loadings"].shape == (5, 3) and P["scores"].shape == (3, 3)
    _refused(DY.pca, "More components than electrodes", "4 components from 5 electrodes", xs, False, 4, 0.8)
    n += 1
    # interval means and inside / outside
    t = np.array([0.5, 1.5, 2.5, 3.5])
    Y = np.array([[1.0, 10.0], [2.0, 20.0], [3.0, 30.0], [4.0, 40.0]])
    m = DY.interval_means(Y, t, [(1.5, 2.5), (5.0, 6.0), (0.0, 0.5)])
    assert m["n"] == [2, 0, 1] and m["means"][1] is None
    _close(m["means"][0], [2.5, 25.0], "interval mean")
    _close(m["means"][2], [1.0, 10.0], "interval mean closed")
    io = DY.inside_outside(Y[:, 0], t, [(1.5, 2.5)])
    assert io == {"inside": 2.5, "outside": 2.5, "n_inside": 2}, io
    io = DY.inside_outside(Y[:, 0], t, [])
    assert io["inside"] is None and io["outside"] == 2.5 and io["n_inside"] == 0
    io = DY.inside_outside(Y[:, 0], t, [(0.0, 10.0)])
    assert io["outside"] is None and io["inside"] == 2.5
    _refused(DY.interval_means, "Invalid data", None, Y, t, [(2.0, 1.0)])
    _refused(DY.inside_outside, "Invalid data", None, Y[:, 0], t[:3], [])
    n += 5
    # network bursts
    nb = DY.network_bursts({}, [], 10.0, 0.05)
    assert nb["bursts"].shape == (0, 2) and nb["need"] == 0 and nb["n_active"] == 0
    grid = np.arange(0.0, 10.0, 0.001)
    nb = DY.network_bursts({7: np.array([[0.1, 0.2], [1.0, 1.0005]])}, [7], 10.0, 0.05)
    assert nb["need"] == 1 and nb["n_active"] == 1
    assert nb["bursts"].tolist() == [[grid[100], grid[200]], [grid[1000], grid[1000]]], nb["bursts"]
    touching = {7: np.array([[0.1, 0.2], [0.2, 0.3]])}
    nb = DY.network_bursts(touching, [7, 8], 10.0, 1.0)   # 8 absent: no burst; need = 2
    assert nb["need"] == 2 and nb["bursts"].shape == (0, 2), nb   # the shared instant 0.2 counted once
    nb = DY.network_bursts({**touching, 8: np.array([[0.15, 0.25]])}, [7, 8], 10.0, 1.0)
    assert nb["bursts"].tolist() == [[grid[150], grid[250]]], nb["bursts"]
    _refused(DY.network_bursts, "Invalid setting", None, {}, [1], 10.0, 0.0)
    _refused(DY.network_bursts, "Invalid setting", None, {}, [1], 10.0, 1.5)
    _refused(DY.network_bursts, "Invalid setting", None, {}, [1], 0.0, 0.05)
    n += 7
    print("[T83e] %d refusal and degenerate cases" % n)


CHECKS = [("test_t83a_frame_reference", test_t83a_frame_reference),
          ("test_t83b_sklearn_oracle", test_t83b_sklearn_oracle),
          ("test_t83c_planted_rank2", test_t83c_planted_rank2),
          ("test_t83d_hand_cases", test_t83d_hand_cases),
          ("test_t83e_refusals", test_t83e_refusals)]


def main():
    rows, bad = [], 0
    t0 = time.time()
    only = set(sys.argv[1:])
    try:
        for name, fn in CHECKS:
            if only and name not in only:
                continue
            t1 = time.time()
            try:
                fn()
                rows.append((name, "PASS", "", time.time() - t1))
            except NotImplementedError as exc:
                bad += 1
                rows.append((name, "TODO", str(exc), time.time() - t1))
            except unittest.SkipTest as exc:
                rows.append((name, "SKIP", str(exc), time.time() - t1))
            except AssertionError as exc:
                bad += 1
                rows.append((name, "FAIL", str(exc)[:3000], time.time() - t1))
            except Exception:
                bad += 1
                rows.append((name, "ERROR", traceback.format_exc()[-3000:], time.time() - t1))
    finally:
        _cleanup()
    print("| check | result | seconds |")
    print("|---|---|---|")
    for name, res, msg, dt in rows:
        print("| %s | %s | %.1f |" % (name, res, dt))
    for name, res, msg, dt in rows:
        if msg:
            print("\n== %s: %s\n%s" % (name, res, msg))
    print("\n%d of %d checks pass in %.0f s" % (sum(1 for r in rows if r[1] == "PASS"), len(rows),
                                               time.time() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
