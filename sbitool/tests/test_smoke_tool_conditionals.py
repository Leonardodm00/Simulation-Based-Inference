#!/usr/bin/env python3
"""Smoke test of block 85: conditionals of the node's posterior (specs/SPEC.md
block 85 with the rulings of blocks 84, 85, 89; checks T85*).

The density is a Gaussian on the open unit box written here (mean mu, precision
matrix Lambda; -infinity outside; float64), whose conditionals are known:
    u_a | u_-a       mean mu_a - (1 / Lambda_aa) sum_{k != a} Lambda_ak (u*_k - mu_k), SD Lambda_aa^{-1/2}
    (u_a, u_b) | ... covariance ([[Lambda_aa, Lambda_ab], [Lambda_ab, Lambda_bb]])^{-1}, so
    r_ab = -Lambda_ab / sqrt(Lambda_aa Lambda_bb), the same at every condition.
Its conditionals are kept at least 4 SD from the box's faces, where the box's cut
is below the tolerances.

Tolerances (stated before running; the first four are the entry's)
    T85a  conditional means and SDs to 1e-3 [u] at SD >= 1 step; normalisation to 1e-6
    T85b  r to 0.002 where narrow >= 0.6; mean matrix against sbi's conditional_corrcoeff to 1e-4
    T85c  at narrow >= 0.6 the largest error of r over the random set <= 0.002; at >= 0.5, 0.4, 0.3 it is
          <= 1.5 times the entry's figures (0.018, 0.15, 0.28: maxima of another random set), and below
          0.6 it passes 0.002, so that the rule is needed
    T85d  parts, resume, raised N: bit-equal
    T85e  product against the closed-form product: 1e-6 on r, 1e-5 of the largest value on the pictures
    T85g  grid limits: r to 0.002, means and SDs to 0.05 of the conditional's own SD

Checks
    test_t85a_distributions   1D and 2D conditionals, orientation, normalisation, p = 4 and 14, a subset
    test_t85b_correlations    closed form at every condition; sbi's oracle; the entry's statements on sbi
    test_t85c_coarse_grid     the unresolved rule, its random check, the matrix, grid_needed
    test_t85d_parts           parts, checkpoint, cancel and resume, raising N, progress
    test_t85e_product         a sum of three Gaussians' logs
    test_t85f_refusals        every refusal; evaluations against a counter
    test_t85g_limits          lo and hi per axis; a grid on a small part of the box
Skipped here: a real ensemble (no bundle on this machine).

Run
    PYTHONDONTWRITEBYTECODE=1 flock /tmp/heavy.lock python3 sbitool/tests/test_smoke_tool_conditionals.py [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then the full message of
        every failure. Exit 1 if any check failed or errored. Needs torch and sbi.

Pure ASCII, LF only.
"""

import math
import os
import sys
import time
import traceback
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np  # noqa: E402
import torch  # noqa: E402

from sbitool import conditionals as C  # noqa: E402
from sbitool import progress as PG  # noqa: E402
from sbitool.problems import CANCELLED_WHAT, Cancelled, Refusal  # noqa: E402

SEED = 20261222          # every random number of this file derives from it
G50 = 50
STEP50 = (1 - 2 * C.EPS) / (G50 - 1)
TOL_MOMENT, TOL_NORM, TOL_R, TOL_ORACLE = 1e-3, 1e-6, 0.002, 1e-4
N_RANDOM = 1500          # T85c: random Gaussian conditionals (the entry's check had 6000)
ENTRY_ERRORS = {0.5: 0.018, 0.4: 0.15, 0.3: 0.28}   # SPEC 85.2


class Gauss:
    """N(mu, Lambda^-1) on the open box; log_prob in float64 up to a constant; counts its points."""

    def __init__(self, mu, Lam):
        self.mu, self.Lam = np.asarray(mu, float), np.asarray(Lam, float)
        self.points = 0

    def log_prob(self, u):
        self.points += len(u)
        d = u.double() - torch.as_tensor(self.mu)
        out = -0.5 * ((d @ torch.as_tensor(self.Lam)) * d).sum(1)
        out[((u <= 0) | (u >= 1)).any(1)] = -math.inf
        return out

    def r(self, a, b):
        return -self.Lam[a, b] / math.sqrt(self.Lam[a, a] * self.Lam[b, b])

    def cond(self, u_star, ax):
        """Mean and covariance of u[ax] given the rest of u_star."""
        ax = list(ax)
        rest = [k for k in range(len(self.mu)) if k not in ax]
        cov = np.linalg.inv(self.Lam[np.ix_(ax, ax)])
        return self.mu[ax] - cov @ self.Lam[np.ix_(ax, rest)] @ (u_star[rest] - self.mu[rest]), cov


class Product:
    """log density = the sum of the parts' logs, as the node's density is over its windows."""

    def __init__(self, parts):
        self.parts = parts

    def log_prob(self, u):
        return sum(d.log_prob(u) for d in self.parts)


class Float32:
    """The oracle's wrapper: the same density, returned in float32."""

    def __init__(self, density):
        self.density = density

    def log_prob(self, u):
        return self.density.log_prob(u).float()


class Memory:
    """A checkpoint in memory."""

    def __init__(self):
        self.state, self.saves = None, 0

    def load(self):
        return self.state

    def save(self, state):
        self.state, self.saves = state, self.saves + 1


def gauss(p, seed, sd=(0.06, 0.09), mix=0.6):
    """A Gaussian with marginal SDs in `sd` [u], means near 0.5 and mixed correlations."""
    g = np.random.default_rng([SEED, seed])
    A = np.eye(p) + mix * g.normal(size=(p, p)) / math.sqrt(p)
    S = A @ A.T
    s = g.uniform(*sd, p) / np.sqrt(np.diag(S))
    return Gauss(g.uniform(0.45, 0.55, p), np.linalg.inv(S * np.outer(s, s)))


def draws(d, n, seed):
    """n draws of d, at most 1 SD from the mean on every axis (conditionals stay off the faces)."""
    sd = np.sqrt(np.diag(np.linalg.inv(d.Lam)))
    x = np.random.default_rng([SEED, seed]).multivariate_normal(np.zeros(len(sd)), np.linalg.inv(d.Lam), n)
    return d.mu + np.clip(x, -sd, sd)


def refused(fn, name, line, *args, **kw):
    try:
        fn(*args, **kw)
    except C.ConditionalsRefused as exc:
        assert isinstance(exc, Refusal) and exc.name == name, "%r, expected %r" % (exc.name, name)
        assert line is None or exc.line == line, "%r, expected %r" % (exc.line, line)
        return
    raise AssertionError("%s: not refused" % name)


# ------------------------------------------------------------ checks

def test_t85a_distributions():
    for p, subset in ((4, None), (14, None), (14, [1, 5, 13])):
        d = gauss(p, p)
        u = draws(d, 1, 1)[0]
        out = C.distributions(d, u, G50, subset=subset)
        axes, ab = list(range(p)) if subset is None else subset, C.pairs(p, subset)
        g, one, two = out["grid"], out["one"].astype(float), out["two"].astype(float)
        assert g.shape == one.shape == (len(axes), G50) and two.shape == (len(ab), G50, G50)
        assert out["one"].dtype == out["two"].dtype == np.float32
        assert np.abs(g - (C.EPS + np.arange(G50) * STEP50)).max() < 1e-7
        worst = 0.0
        for i, a in enumerate(axes):
            m, cov = d.cond(u, [a])
            sd = math.sqrt(cov[0, 0])
            assert sd >= STEP50, "the test's own setting: SD %g below a step" % sd
            w = one[i] * STEP50
            mean = w @ g[i]
            worst = max(worst, abs(w.sum() - 1) / TOL_NORM, abs(mean - m[0]) / TOL_MOMENT,
                        abs(math.sqrt(w @ (g[i] - mean) ** 2) - sd) / TOL_MOMENT)
            assert abs(out["narrow_one"][i] - sd / STEP50) < 0.05
        row = {a: i for i, a in enumerate(axes)}
        for i, (a, b) in enumerate(ab):
            m, cov = d.cond(u, [a, b])
            w = two[i] * STEP50 ** 2
            for marg, k, j in ((w.sum(1), a, 0), (w.sum(0), b, 1)):    # axis a FIRST
                x = g[row[k]]
                mean = marg @ x
                worst = max(worst, abs(mean - m[j]) / TOL_MOMENT,
                            abs(math.sqrt(marg @ (x - mean) ** 2) - math.sqrt(cov[j, j])) / TOL_MOMENT)
            worst = max(worst, abs(w.sum() - 1) / TOL_NORM)
            assert abs(out["narrow_two"][i] - math.sqrt(np.linalg.eigvalsh(cov)[0]) / STEP50) < 0.05
        assert worst <= 1, "worst error is %.3g of its tolerance" % worst
        want = float(d.log_prob(torch.as_tensor(u)[None])[0])
        assert out["log_joint_at_point"] == want
        print("[T85a] p = %d, %d axes: worst error %.2g of its tolerance" % (p, len(axes), worst))
    # orientation, on a pair with SDs 1.5 and 6 steps
    d = Gauss([0.4, 0.6], np.diag([(1.5 * STEP50) ** -2, (6 * STEP50) ** -2]))
    f = C.distributions(d, [0.5, 0.5], G50)["two"][0]
    assert np.unravel_index(f.argmax(), f.shape) == (round(0.4 / STEP50), round(0.6 / STEP50))
    assert (f.sum(1) > 1e-3 * f.sum(1).max()).sum() < (f.sum(0) > 1e-3 * f.sum(0).max()).sum()


def test_t85b_correlations():
    from sbi.analysis import conditional_corrcoeff
    for p, n_c in ((4, 6), (14, 3)):
        d = gauss(p, p)
        cond, ab = draws(d, n_c, 2), C.pairs(p)
        out = C.correlations_at(d, cond, G50)
        want = np.array([d.r(a, b) for a, b in ab])
        assert C.resolved(out["narrow"], out["r"]).all(), "the test's own setting is not resolved"
        err = np.abs(out["r"] - want).max()
        assert err <= TOL_R, "error of r %.3g" % err
        av = C.average(out["r"], out["narrow"], ess=1000)
        lim = torch.tensor([[C.EPS, 1 - C.EPS]] * p)
        oracle = conditional_corrcoeff(Float32(d), lim, torch.as_tensor(cond, dtype=torch.float32),
                                       resolution=G50).numpy()
        dev = np.abs(av["R"] - oracle).max()
        assert dev <= TOL_ORACLE, "against sbi %.3g" % dev
        assert np.array_equal(av["R"], av["R"].T) and av["unresolved_share"] == 0.0
        print("[T85b] p = %d: |r| up to %.2f, narrow %.2f to %.2f, worst error %.2g; against sbi %.2g"
              % (p, np.abs(want).max(), out["narrow"].min(), out["narrow"].max(), err, dev))
    # what SPEC 85.3 says of sbi 0.27.0, confirmed here
    d, u = gauss(4, 4), draws(gauss(4, 4), 1, 2)
    try:
        conditional_corrcoeff(d, torch.tensor([[C.EPS, 1 - C.EPS]] * 4), torch.as_tensor(u), resolution=8)
    except RuntimeError as exc:
        assert "source and destination dtypes match" in str(exc), exc
        print("[T85b] confirmed: sbi's conditional_corrcoeff fails on a float64 log_prob (%s)"
              % str(exc).split(",")[0])
    else:
        raise AssertionError("sbi's conditional_corrcoeff accepts a float64 log_prob: SPEC 85.3 (4) is out of date")
    ends = C._log_grid(d, u[0], np.array([[0.0, 1.0]] * 4), 0, 0, 8)
    # sbi's own margin, 1e-32, keeps the lower end off 0 (float32 holds 1e-32) but not the upper end off 1
    assert np.isfinite(ends[0]) and np.isneginf(ends[-1]), ends
    assert np.isfinite(C._log_grid(d, u[0], C._limits(0.0, 1.0, 4, 8), 0, 0, 8)).all()


def _pair(s1, s2, r, c1=0.5, c2=0.5):
    """A two-parameter Gaussian: SDs s1, s2 [steps of the 50-point grid], correlation r, centre [u]."""
    s = np.array([s1, s2]) * STEP50
    return Gauss([c1, c2], np.linalg.inv(np.array([[1, r], [r, 1]]) * np.outer(s, s)))


def test_t85c_coarse_grid():
    g = np.random.default_rng([SEED, 3])
    err, narrow = np.empty(N_RANDOM), np.empty(N_RANDOM)
    for i in range(N_RANDOM):
        r = g.uniform(-0.98, 0.98)
        d = _pair(*g.uniform(0.3, 6, 2), r, *(0.5 + STEP50 * g.uniform(-0.5, 0.5, 2)))
        out = C.correlations_at(d, [[0.5, 0.5]], G50)
        narrow[i] = out["narrow"][0, 0]
        err[i] = abs(out["r"][0, 0] - r) if np.isfinite(out["r"][0, 0]) else np.inf
    top = {t: err[narrow >= t].max() for t in (0.6, 0.5, 0.4, 0.3)}
    print("[T85c] %d random conditionals, largest error of r: %s" % (N_RANDOM, ", ".join(
        "%.4f where narrow >= %.1f (n = %d)" % (top[t], t, (narrow >= t).sum()) for t in top)))
    assert top[C.NARROW_MIN] <= TOL_R, top
    for t, e in ENTRY_ERRORS.items():
        assert top[t] <= 1.5 * e, top
    assert err[narrow < C.NARROW_MIN].max() > TOL_R

    # one narrow axis among four: SD 0.005 = 0.245 steps; its three pairs unresolved, NaN, counted
    sd = np.array([0.005, 0.08, 0.08, 0.08])
    d = Gauss([0.5] * 4, np.diag(sd ** -2.0))
    cond = np.full((4, 4), 0.5) + np.arange(4)[:, None] * 0.004
    out = C.correlations_at(d, cond, G50)
    av = C.average(out["r"], out["narrow"], ess=100)
    assert np.isnan(av["R"][0, 1:]).all() and np.isnan(av["R"][1:, 0]).all() and av["R"][0, 0] == 1
    assert np.isfinite(av["R"][1:, 1:]).all() and av["n_resolved"][0].tolist() == [4, 0, 0, 0]
    assert av["n_resolved"][1, 2] == 4 and av["unresolved_share"] == 0.5
    dist = C.distributions(d, cond[0], G50)
    assert C.resolved(dist["narrow_one"]).tolist() == [False, True, True, True]
    assert C.resolved(dist["narrow_two"]).tolist() == [False] * 3 + [True] * 3
    # grid_needed: a first guess, repeated until the conditional is resolved (module docstring)
    for centre, where in ((C.EPS + 24 * STEP50, "on a grid point"), (0.5, "between two points"),
                          (C.EPS + 24.3 * STEP50, "0.3 steps off a point")):
        d2 = Gauss([centre, 0.5], np.diag([0.005 ** -2.0, 0.08 ** -2.0]))
        G, path = G50, []
        while True:
            n = float(C.distributions(d2, [0.5, 0.5], G)["narrow_two"][0])
            path.append("G = %d: %.3g" % (G, n))
            if C.resolved(n):
                break
            if C.grid_exceeds(n, G):            # the first guess is no number: the largest grid
                assert C.grid_needed(n, G) is None and G < C.MAX_G, path
                G = C.MAX_G
                continue
            assert C.grid_needed(n, G) > G and len(path) < 8, path
            G = C.grid_needed(n, G)
        print("[T85c] SD 0.005 centred %s: narrow %s" % (where, "; ".join(path)))
    assert C.grid_needed(0.6, 50) == 50 and C.grid_needed(0.3, 50) == 99
    assert C.grid_needed(0.0, 50) is None and C.grid_needed(math.nan, 50) is None
    assert not C.grid_exceeds(0.0, 50) and not C.grid_exceeds(math.nan, 50)
    # block E3: no number above the largest grid that can be set. At G = 50 the number is
    # 1 + 49 * 0.6 / narrow: 200 at narrow = 29.4 / 199
    from sbitool import toolconfig
    assert C.MAX_G == toolconfig.row("inference.conditional.grid")["range"][1] == 200
    edge = 29.4 / 199
    assert C.grid_needed(edge * (1 + 1e-9), 50) == 200 and not C.grid_exceeds(edge * (1 + 1e-9), 50)
    for n in (edge * (1 - 1e-6), 1e-3, 4.2e-9, 1e-300):     # 4.2e-9: the 7e9 points of 2026-12-23
        assert C.grid_needed(n, 50) is None and C.grid_exceeds(n, 50), n

    # the average's rule by hand: N = 4, one pair resolved 4, 2 and 1 times
    r = np.array([[0.1, 0.2, 0.3], [0.3, 0.4, 0.5], [0.5, 9.0, 9.0], [0.7, np.nan, 9.0]])
    n = np.array([[1, 1, 1], [1, 0.6, 0.5], [1, 0.59, 0.0], [1, 1, 0.1]])
    av = C.average(r, n, ess=2.5)
    assert np.allclose(av["R"][0, 1:], [0.4, 0.3]) and np.isnan(av["R"][1, 2])
    assert np.allclose(av["se"][0], [0, np.std(r[:, 0], ddof=1) / math.sqrt(2.5), np.sqrt(0.02) / math.sqrt(2)])
    assert av["n_resolved"].tolist() == [[4, 4, 2], [4, 4, 1], [2, 1, 4]] and np.isnan(av["se"][1, 2])
    assert np.isclose(av["unresolved_share"], 5 / 12)


def test_t85d_parts():
    d, G, p = gauss(4, 4), 16, 4
    U = draws(d, 60, 5)
    idx = C.condition_indices(60, 40, 7)
    assert idx.dtype == np.int64 and len(set(idx.tolist())) == 40
    assert np.array_equal(C.condition_indices(60, 20, 7), idx[:20])
    assert not np.array_equal(C.condition_indices(60, 40, 8), idx)
    whole = C.correlations_at(d, U[idx[:20]], G)
    assert whole["r"].dtype == whole["narrow"].dtype == np.float32
    for K in (1, 3, 7, 23):                     # 23 > 20: some parts are empty
        got = {k: np.full((20, 6), np.nan, np.float32) for k in whole}
        for part in range(K):
            j = C.part_of(20, part, K)
            out = C.correlations_at(d, U[idx[:20]][j], G)
            for k in got:
                got[k][j] = out[k]
        for k in got:
            assert got[k].tobytes() == whole[k].tobytes(), "%d parts: %s differs" % (K, k)
    # cancelled after 2 conditions, resumed; then N from 20 to 40
    ck, seen = Memory(), []
    d.points = 0
    try:
        C.correlations_at(d, U[idx[:20]], G, progress=seen.append, checkpoint=ck, cancel=lambda: ck.saves == 2)
        raise AssertionError("not cancelled")
    except Cancelled as exc:
        assert exc.name == "Cancelled" and exc.line == "Conditional correlations: cancelled"
        assert exc.what == C.KEPT_WHAT
    assert ck.state["done"] == 2 and d.points == C.evaluations(p, G, 2)
    assert set(seen[0]) == set(PG.RECORD_KEYS) and seen[0]["total"] == 20 * 6
    d.points, seen = 0, []
    again = C.correlations_at(d, U[idx[:20]], G, progress=seen.append, checkpoint=ck)
    assert d.points == C.evaluations(p, G, 18)
    assert all(again[k].tobytes() == whole[k].tobytes() for k in whole)
    assert seen[-1]["done"] == seen[-1]["total"] == 120 and seen[-1]["remaining_s"] == 0.0
    d.points = 0
    more = C.correlations_at(d, U[idx], G, checkpoint=ck)
    assert d.points == C.evaluations(p, G, 20) and more["r"][:20].tobytes() == whole["r"].tobytes()
    d.points = 0
    fewer = C.correlations_at(d, U[idx[:5]], G, checkpoint=ck)      # a longer checkpoint is cut
    assert d.points == 0 and fewer["r"].tobytes() == whole["r"][:5].tobytes()
    refused(C.correlations_at, C.NAME_DATA, "the saved parts have other conditions", d, U[:20], G, checkpoint=ck)
    refused(C.correlations_at, C.NAME_DATA, "the saved parts have another G", d, U[idx], 17, checkpoint=ck)
    # the distributions: the same, by pairs
    full, ck = C.distributions(d, U[0], G), Memory()
    try:
        C.distributions(d, U[0], G, checkpoint=ck, cancel=lambda: ck.saves == 2)
        raise AssertionError("not cancelled")
    except Cancelled as exc:
        assert exc.line == "Conditional distributions: cancelled"
    d.points = 0
    out = C.distributions(d, U[0], G, checkpoint=ck)
    assert d.points == 4 * G * G and set(out) == set(full)
    for k in full:
        assert np.array_equal(out[k], full[k]), k
    refused(C.distributions, C.NAME_DATA, "the saved parts have another u_star", d, U[1], G, checkpoint=ck)
    try:
        C.distributions(d, U[0], G, cancel=lambda: True)
        raise AssertionError("not cancelled")
    except Cancelled as exc:
        assert exc.what == CANCELLED_WHAT


def test_t85e_product():
    parts = [gauss(4, s, sd=(0.10, 0.14)) for s in (11, 12, 13)]
    Lam = sum(q.Lam for q in parts)
    one = Gauss(np.linalg.solve(Lam, sum(q.Lam @ q.mu for q in parts)), Lam)
    cond = draws(one, 3, 6)
    a, b = (C.correlations_at(q, cond, G50) for q in (Product(parts), one))
    err = np.abs(a["r"] - b["r"]).max()
    assert err <= 1e-6, err
    want = np.array([one.r(i, j) for i, j in C.pairs(4)])
    assert C.resolved(a["narrow"], a["r"]).all() and np.abs(a["r"] - want).max() <= TOL_R
    a, b = (C.distributions(q, cond[0], G50) for q in (Product(parts), one))
    for k in ("one", "two"):
        assert np.abs(a[k] - b[k]).max() <= 1e-5 * b[k].max(), k
    print("[T85e] product of three: r equals the closed-form product's to %.1g" % err)


def test_t85f_refusals():
    d, u = gauss(4, 4), np.full(4, 0.5)
    refused(C.condition_indices, "More conditioning draws than draws", "11 conditioning draws of 10", 10, 11, 0)
    try:
        C.condition_indices(10, 11, 0)
    except C.ConditionalsRefused as exc:
        assert exc.values == {"N": 11, "S": 10}, exc.values
    refused(C.pairs, "Fewer than two parameters", "1 chosen", 1)
    refused(C.pairs, "Fewer than two parameters", "1 chosen", 5, [3])
    for bad in ([1, 1], [2, 0], [0, 4]):
        refused(C.pairs, C.NAME_SETTING, None, 4, bad)
    for v in (0.0, 1.0, -0.1, math.nan):
        w = u.copy()
        w[2] = v
        refused(C.distributions, "Conditioning point outside the box", "axis 2 = %g" % v, d, w, 8)
        refused(C.correlations_at, "Conditioning point outside the box", "axis 2 = %g" % v, d, [u, w], 8)
    refused(C.part_of, C.NAME_SETTING, "part 3 of 3", 10, 3, 3)
    refused(C.distributions, C.NAME_SETTING, None, d, u, 1)
    refused(C.distributions, C.NAME_DATA, None, d, [u], 8)
    refused(C.distributions, C.NAME_SETTING, None, d, u, 8, progress=1)
    for lo, hi in ((0.6, 0.4), (-0.1, 1), (0, 1.1), (0.5, 0.500001), (math.nan, 1)):
        refused(C.distributions, C.NAME_SETTING, None, d, u, 8, lo=lo, hi=hi)
    refused(C.distributions, C.NAME_DATA, None, d, u, 8, lo=[0, 0, 0])
    refused(C.average, C.NAME_DATA, None, np.zeros((3, 4)), np.ones((3, 4)), 10)
    refused(C.average, C.NAME_SETTING, None, np.zeros((3, 3)), np.ones((3, 3)), 0)

    class Slab(Gauss):
        """Zero density unless u_0 lies in a slab that falls between two grid points."""
        value = -math.inf

        def log_prob(self, x):
            out = super().log_prob(x)
            out[(x[:, 0] - 0.5).abs() > 0.001] = self.value
            return out
    s = Slab(d.mu, d.Lam)
    refused(C.distributions, "No density on the grid", "axis 0: the density is zero at every grid point", s, u, 8)

    class Edge(Gauss):
        """Zero density when u_0 and u_1 are both on the grid's points, not when one of them is 0.5."""
        def log_prob(self, x):
            out = super().log_prob(x)
            out[(x[:, 0] != 0.5) & (x[:, 1] != 0.5)] = -math.inf
            return out
    e = Edge(d.mu, d.Lam)
    refused(C.distributions, "No density on the grid",
            "axis 0 and axis 1: the density is zero at every grid point", e, u, 8)
    out = C.correlations_at(e, [u], 8)
    assert np.isnan(out["r"][0, 0]) and out["narrow"][0, 0] == 0 and np.isfinite(out["r"][0, 1:]).all()
    s.value = math.nan
    refused(C.distributions, C.NAME_DATA, "axis 0: the density is not a number", s, u, 8)
    assert np.isnan(C.correlations_at(s, [u], 8)["r"][0, 0])

    for p, subset in ((4, None), (14, [0, 3, 9])):
        d = gauss(p, p)
        q, u = p if subset is None else len(subset), draws(d, 2, 8)
        C.distributions(d, u[0], 9, subset=subset)
        assert d.points == C.evaluations(q, 9) + 1      # + 1: log_joint_at_point
        d.points = 0
        C.correlations_at(d, u, 9, subset=subset)
        assert d.points == C.evaluations(q, 9, 2)
    assert C.evaluations(14, 50, 500) == 113750000


def test_t85g_limits():
    # a grid per axis: +-5 conditional SDs, the last one the box; and a node far too narrow for the box
    for sd, tag in (((0.05, 0.08), "wide"), ((0.0008, 0.0012), "narrow")):
        d = gauss(4, 21, sd=sd)
        u, ab = draws(d, 2, 9), C.pairs(4)
        s = 1 / np.sqrt(np.diag(d.Lam))
        m = np.array([d.cond(u[0], [a])[0][0] for a in range(4)])
        half = 5 * np.sqrt(np.diag(np.linalg.inv(d.Lam)))
        lo, hi = np.maximum(d.mu - 1.2 * half, 0), np.minimum(d.mu + 1.2 * half, 1)
        out = C.distributions(d, u[0], G50, lo=lo, hi=hi)
        h = (np.minimum(hi, 1 - C.EPS) - np.maximum(lo, C.EPS)) / (G50 - 1)
        assert np.abs(out["grid"][:, 0] - np.maximum(lo, C.EPS)).max() < 1e-7
        assert np.abs(out["grid"][:, -1] - np.minimum(hi, 1 - C.EPS)).max() < 1e-7
        w = out["one"] * h[:, None]
        mean = (w * out["grid"]).sum(1)
        got = np.sqrt((w * (out["grid"] - mean[:, None]) ** 2).sum(1))
        assert np.abs(w.sum(1) - 1).max() <= TOL_NORM
        assert (np.abs(mean - m) / s).max() <= 0.05 and np.abs(got / s - 1).max() <= 0.05
        mass = out["two"].astype(float).sum((1, 2)) * h[ab[:, 0]] * h[ab[:, 1]]
        assert np.abs(mass - 1).max() <= TOL_NORM
        c = C.correlations_at(d, u, G50, lo=lo, hi=hi)
        want = np.array([d.r(a, b) for a, b in ab])
        assert C.resolved(c["narrow"], c["r"]).all()
        err = np.abs(c["r"] - want).max()
        assert err <= TOL_R, "%s: %g" % (tag, err)
        box = C.resolved(C.correlations_at(d, u, G50)["narrow"])
        assert box.all() if tag == "wide" else not box.any()
        print("[T85g] %s (grid steps %.2g to %.2g): error of r %.2g; resolved on the whole box: %s"
              % (tag, h.min(), h.max(), err, bool(box.all())))
    # the default is the whole box, given as one number or per axis
    d, u = gauss(4, 4), draws(gauss(4, 4), 1, 2)
    a, b = C.correlations_at(d, u, 16), C.correlations_at(d, u, 16, lo=np.zeros(4), hi=np.ones(4))
    assert a["r"].tobytes() == b["r"].tobytes()


CHECKS = [("test_t85a_distributions", test_t85a_distributions),
          ("test_t85b_correlations", test_t85b_correlations),
          ("test_t85c_coarse_grid", test_t85c_coarse_grid),
          ("test_t85d_parts", test_t85d_parts),
          ("test_t85e_product", test_t85e_product),
          ("test_t85f_refusals", test_t85f_refusals),
          ("test_t85g_limits", test_t85g_limits)]


def main():
    rows, bad = [], 0
    t0 = time.time()
    only = set(sys.argv[1:])
    for name, fn in CHECKS:
        if only and name not in only:
            continue
        t1 = time.time()
        try:
            fn()
            rows.append((name, "PASS", "", time.time() - t1))
        except unittest.SkipTest as exc:
            rows.append((name, "SKIP", str(exc), time.time() - t1))
        except AssertionError:
            bad += 1
            rows.append((name, "FAIL", traceback.format_exc()[-3000:], time.time() - t1))
        except Exception:
            bad += 1
            rows.append((name, "ERROR", traceback.format_exc()[-3000:], time.time() - t1))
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
