#!/usr/bin/env python3
"""Smoke test of block 84: the node's posterior -- density, draws, structure (specs/SPEC.md block
84, "Smoke test", and the orchestrator's rulings P4 and P5). No bundle is needed.

Targets. (a) Products of |I_n| Gaussian windows restricted to the box, whose product is known in
closed form: DIAG (diagonal, risk test B's V1: exact moments by scipy.stats.truncnorm), CORR
(risk test B's V2: a sloppy spectrum, eigenvalue ratio 1e-3, largest |r| 0.86) and MILD (the same
with ratio 0.05, largest |r| 0.63; added after the first run, because CORR yields some 20 effective
draws of 10,000, too few for its moments to be a test). (b) A product of two-mode windows.
(c) Untrained members built by the pipeline's joint_model.build_joint_model with an identity
embedding (risk test B's stand-in), for the density's interface.

Tolerances, fixed before the first run (the entry's): with e = `ess_min`,
|mean_k - mu_k| <= 4 s_k / sqrt(e), |var_k / s_k^2 - 1| <= 4 sqrt(2 / e), |r_ab - r| <= 4 / sqrt(e).

Checks
    test_t84a_density        logq_windows == ev_sample.logq_draws_of + logsumexp - log M (1e-4 nats)
    test_t84b_rules          -inf at and outside the box where the raw flow is finite; NaN -> -inf
    test_t84c_candidates     candidates and the best vector by hand; ties; refusal
    test_t84d_moments        DIAG, MILD, CORR: the known moments, 10 chains, warm-up 300, keep 1000
    test_t84e_resume         cancel and resume, extension, global seed, groups' order: bit-equal
    test_t84f_diagnostic     AR(1) theory, independent and shifted chains; ArviZ where importable
    test_t84g_correlated     CORR at the default length (400 kept) is NOT mixed
    test_t84h_structure      quantiles, marginals, pairs, correlation, orders, stiff / sloppy, members
    test_t84i_calls          sampler_calls within 5 % of the calls counted on DIAG
    test_t84j_sbi_sampler    the facts about sbi's SliceSamplerVectorized that the module relies on
    test_t84k_starts         ruling P4: which candidates the chains start at
    test_t84l_warmup         ruling P4 (i): warm-up 300 from these starts reaches R-hat < 1.01: DIAG (3
                             seeds) at the default 400 kept, MILD at 1000; 200 is printed
    test_t84m_two_modes      ruling P4 (ii): starts in both modes: mixed False
    test_t84n_refusals       every refusal, and the starts without a finite density
    test_t84o_whitened       whiten=True: known moments (DIAG, |r| 0.77), R-hat < 1.01 at 400 kept where
                             the unwhitened run is not mixed, the two modes still flagged
    test_t84p_whiten_resume  whiten=True: cancel in every phase, resume, extension: bit-equal; the
                             schedule; no whitening on a singular covariance
    test_t84q_unchanged      whiten=False: the stored draws of the module before the option

Run
    cd <repo> && PYTHONDONTWRITEBYTECODE=1 flock /tmp/heavy.lock python3 \
        sbitool/tests/test_smoke_tool_poststruct.py [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then every failure's message. Exit 1 if any
        check failed or errored.

Not run here: any real bundle; the sampler's efficiency on real flows.

Pure ASCII, LF only.
"""

import copy
import functools
import math
import os
import sys
import time
import traceback
import unittest

import numpy as np
from scipy.special import logsumexp, ndtr
from scipy.stats import truncnorm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sbitool import poststruct as P  # noqa: E402
from sbitool.problems import Cancelled, Refusal  # noqa: E402

SEED = 20261222
CHAINS, WARMUP, KEEP = 10, 300, 400          # the default length (ruling A of 2026-12-22)
# risk test B's 14 contractions (sample_product.py, CFG["contraction"])
CONTRACTION = np.array([0.785, 0.739, 0.710, 0.703, 0.684, 0.615, 0.256, 0.196, 0.190, 0.076,
                        0.074, 0.073, 0.073, 0.036])
SIG = np.sqrt((1 - CONTRACTION) / 12.0)


# ------------------------------------------------------------ targets

class Windows:
    """A stand-in for NodeDensity: subclasses give logq_windows (B, n_used)."""
    max_pairs = 20000

    def log_joint(self, U):
        return self.logq_windows(np.asarray(U, dtype=float)).sum(axis=1)


class GaussWindows(Windows):
    """q(u | x_i) = N(u; m_i, Sigma) on the box, normalised up to a constant per window; the
    product is N(mean m_i, Sigma / n) on the box."""

    def __init__(self, ms, Sigma):
        self.ms, self.Sigma = ms, Sigma
        self.n_used, self.p = ms.shape
        self.Li = np.linalg.inv(np.linalg.cholesky(Sigma))
        self.a = ms @ self.Li.T

    def logq_windows(self, U):
        d = (U @ self.Li.T)[:, None, :] - self.a[None]
        inside = np.all((U > 0) & (U < 1), axis=1)
        return np.where(inside[:, None], -0.5 * np.einsum("bik,bik->bi", d, d), -np.inf)

    def window_draws(self, rng, n_post):
        """(n_used, n_post, p) draws of each window, by rejection from its Gaussian."""
        L, out = np.linalg.cholesky(self.Sigma), []
        for m in self.ms:
            got = np.empty((0, self.p))
            while len(got) < n_post:
                x = m + rng.normal(size=(20 * n_post, self.p)) @ L.T
                got = np.concatenate([got, x[np.all((x > 0) & (x < 1), axis=1)]])
            out.append(got[:n_post])
        return np.stack(out)


class DiagWindows(GaussWindows):
    def window_draws(self, rng, n_post):
        s = np.sqrt(np.diag(self.Sigma))
        return np.stack([truncnorm.rvs((0 - m) / s, (1 - m) / s, loc=m, scale=s,
                                       size=(n_post, self.p), random_state=rng) for m in self.ms])


@functools.lru_cache(maxsize=None)
def diag_target(n=10):
    """(target, mean, covariance): risk test B's V1, one shared u."""
    rng = np.random.default_rng(SEED)
    ms = rng.uniform(0.15, 0.85, size=SIG.size) + rng.normal(size=(n, SIG.size)) * SIG
    m, s = ms.mean(axis=0), SIG / math.sqrt(n)
    tn = truncnorm((0 - m) / s, (1 - m) / s, loc=m, scale=s)
    return DiagWindows(ms, np.diag(SIG ** 2)), tn.mean(), np.diag(tn.var())


@functools.lru_cache(maxsize=None)
def corr_target(n=10, ratio=1e-3):
    """(target, mean, covariance): risk test B's V2; the box's cut of pi_n is asserted < 1e-4.
    ratio: the smallest over the largest eigenvalue before the scaling to correlations."""
    rng = np.random.default_rng(SEED + 1)
    p, s = SIG.size, SIG * 0.4
    Q = np.linalg.qr(rng.normal(size=(p, p)))[0]
    R = Q @ np.diag(np.geomspace(1.0, ratio, p)) @ Q.T
    d = np.sqrt(np.diag(R))
    S = np.outer(s, s) * R / np.outer(d, d)
    ms = 0.5 + rng.normal(size=(n, p)) @ np.linalg.cholesky(S).T
    m, sd = ms.mean(axis=0), np.sqrt(np.diag(S) / n)
    assert np.sum(ndtr((0 - m) / sd) + ndtr((m - 1) / sd)) < 1e-4        # a union bound
    return GaussWindows(ms, S), m, S / n


def mild_target():
    return corr_target(ratio=0.05)


def strong_target():
    """Eigenvalue ratio 0.01, largest |r| 0.77."""
    return corr_target(ratio=0.01)


TARGETS = {"diag": diag_target, "mild": mild_target, "strong": strong_target, "corr": corr_target}


class TwoModes(Windows):
    """Each window: an equal mixture of N(0.25, 0.05^2 I) and N(0.75, 0.05^2 I) on the box."""
    n_used, p, modes, sd = 6, 3, (0.25, 0.75), 0.05

    def logq_windows(self, U):
        l = np.stack([-0.5 * np.sum(((U - c) / self.sd) ** 2, axis=1) for c in self.modes])
        inside = np.all((U > 0) & (U < 1), axis=1)
        return np.repeat(np.where(inside, logsumexp(l, axis=0), -np.inf)[:, None], self.n_used, 1)

    def window_draws(self, rng, n_post):
        c = rng.choice(self.modes, size=(self.n_used, n_post, 1))
        return c + self.sd * rng.normal(size=(self.n_used, n_post, self.p))


def starts_of(target, chains, seed, K_h=20, n_post=1000):
    """Candidates, best vector and the chains' starts, as block 89 will make them."""
    draws = target.window_draws(np.random.default_rng(seed), n_post).astype(np.float32)
    lq = np.stack([target.logq_windows(draws[i])[:, i] for i in range(target.n_used)])
    cand = P.candidates(draws, lq, K_h)
    best = P.best_vector(target, cand)
    return P.chain_starts(cand, best, chains)


@functools.lru_cache(maxsize=None)
def sampled(name, keep, seed=1, whiten=False):
    target = TARGETS[name]()[0]
    st = starts_of(target, CHAINS, SEED + seed)
    return P.sample_group(target, st["u"], 0, CHAINS, seed, WARMUP, keep, whiten=whiten)


class Store:
    """A checkpoint in memory; counts its saves."""

    def __init__(self, state=None):
        self.state, self.saves = state, 0

    def load(self):
        return copy.deepcopy(self.state)

    def save(self, d):
        self.state, self.saves = copy.deepcopy(d), self.saves + 1


def refused(fn, name, line=None):
    try:
        fn()
    except P.PostStructRefused as exc:
        assert isinstance(exc, Refusal) and exc.name == name, (exc.name, name, exc.line)
        assert line is None or exc.line == line, (exc.line, line)
        return
    raise AssertionError("not refused: %s" % name)


@functools.lru_cache(maxsize=None)
def flows(M=3, n=5, p=3, d_z=4):
    """(models, z (M, n, d_z), per-member inputs): untrained members, identity embedding. One
    embedding per member and window, so that a member's z is not another's."""
    from sbitool import model
    torch, _R, J, BoxUniform = model._builders()
    models = []
    with torch.random.fork_rng():
        for k in range(M):
            torch.manual_seed(SEED + k)
            prior = BoxUniform(low=torch.zeros(p), high=torch.ones(p))
            m = J.build_joint_model(torch.nn.Identity(), prior, torch.rand(64, p),
                                    torch.randn(64, d_z), hidden_features=16, num_transforms=2,
                                    num_bins=5, flow_hidden_layers=2)
            models.append(m.eval())
    z = np.random.default_rng(SEED).normal(size=(M, n, d_z)).astype(np.float32)
    return models, z


# ------------------------------------------------------------ T84a, T84b: the density

def test_t84a_density():
    """T84a: against the evaluation's own function, windows and members with different z."""
    from sbitool import _sources
    _sources.use("model", "evaluation")
    import ev_sample
    import torch
    models, z = flows()
    M, n, _ = z.shape
    U = np.random.default_rng(SEED).uniform(size=(400, 3)).astype(np.float32)
    tiled = np.tile(U, (n, 1, 1))
    ref = logsumexp(np.stack([ev_sample.logq_draws_of(m, tiled, z[k], 2)
                              for k, m in enumerate(models)]), axis=0).T - math.log(M)
    D = P.NodeDensity(models, z)
    got = D.logq_windows(U)
    assert got.shape == (400, n) and got.dtype == np.float64
    err = np.abs(got - ref).max()
    assert err <= 1e-4, err
    assert (D.p, D.M, D.n_used, D.evaluations, D.n_nan) == (3, M, n, 400 * n, 0)
    J = D.log_joint(U)
    assert np.array_equal(J, got.sum(axis=1))
    worst = 0.0
    for mp in (1, 3, 7, 64):                       # 1 and 3 also split the windows
        worst = max(worst, np.abs(P.NodeDensity(models, z, max_pairs=mp).logq_windows(U) - got).max())
    assert worst <= 1e-4, worst
    D.offset = float(J.max())
    lp = D.log_prob(torch.as_tensor(U))
    assert lp.dtype == torch.float64 and np.array_equal(lp.numpy(), J - J.max())
    assert D.log_prob(torch.as_tensor(U[0])).shape == (1,)
    print("[T84a] largest difference %.1e nats from ev_sample, %.1e over max_pairs" % (err, worst))


def test_t84b_rules():
    """T84b: the two rules the flow does not provide."""
    import torch
    models, z = flows()
    D = P.NodeDensity(models, z)
    for bad in (0.0, 1.0, -0.1, 1.1, 1.0 - 1e-12, np.nan):
        U = np.full((3, 3), 0.4)
        U[1, 1] = bad
        lq = D.logq_windows(U)
        assert np.all(lq[1] == -np.inf) and np.all(np.isfinite(lq[[0, 2]])), bad
        assert D.log_joint(U)[1] == -np.inf
        if bad in (0.0, 1.0, -0.1, 1.1):
            est = models[0].estimator
            with torch.no_grad():
                raw = est.net(torch.as_tensor(z[0])).log_prob(
                    torch.as_tensor(U[1], dtype=torch.float32).expand(z.shape[1], 3))
            assert torch.isfinite(raw).all(), "the raw flow is no longer finite at %r" % bad
    assert D.n_nan == 0 and D.evaluations == 2 * 2 * 6 * z.shape[1]
    # planted: member 1's density of window 2 is NaN where u_0 > 0.5, +infinity where u_0 < 0.1
    dist = D._dists[1][0]

    class Planted:
        def log_prob(self, u):
            lp = dist.log_prob(u).clone()
            lp[u[:, 2, 0] > 0.5, 2] = float("nan")
            lp[u[:, 2, 0] < 0.1, 2] = float("inf")
            return lp
    D._dists[1][0] = Planted()
    U = np.array([[0.6, 0.5, 0.5], [0.4, 0.5, 0.5], [0.05, 0.5, 0.5]])
    lq = D.logq_windows(U)
    assert np.array_equal(np.isneginf(lq), [[False, False, i, False, False] for i in (1, 0, 1)])
    assert D.n_nan == 2 and np.array_equal(np.isneginf(D.log_joint(U)), [True, False, True])


# ------------------------------------------------------------ T84c, T84k: candidates and starts

class Table(Windows):
    """log q_E(u | x_i) looked up by u's first coordinate times 100 (integers)."""
    p = 1

    def __init__(self, table):
        self.t = np.asarray(table, dtype=float)              # (100, n_used)
        self.n_used = self.t.shape[1]

    def logq_windows(self, U):
        return self.t[np.rint(np.asarray(U)[:, 0] * 100).astype(int)]


def test_t84c_candidates():
    """T84c: two windows, five draws, K_h = 2, integers."""
    u = np.array([[10, 11, 12, 13, 14], [20, 21, 22, 23, 24]])
    draws = (u / 100.0).astype(np.float32)[:, :, None]
    lq = np.array([[1, 5, 5, 5, 0], [np.nan, 2, np.inf, 3, -np.inf]])
    c = P.candidates(draws, lq, 2)
    assert c["window"].tolist() == [0, 0, 1, 1] and c["draw"].tolist() == [1, 2, 3, 1]
    assert np.array_equal(c["u"], draws[c["window"], c["draw"]]) and c["u"].dtype == np.float32
    assert len(P.candidates(draws, lq, 9)["u"]) == 5 + 2          # all the finite ones
    t = np.zeros((100, 2))
    t[11], t[12], t[23], t[21] = (3, 4), (5, 2), (1, 6), (-np.inf, 50)
    seen = []
    b = P.best_vector(Table(t), c, progress=lambda a, n: seen.append((a, n)))
    assert b["J_all"].tolist() == [7, 7, 7, -np.inf]
    assert (b["index"], b["J"]) == (0, 7.0) and b["logq_at_best"].tolist() == [3, 4]
    assert np.array_equal(b["u"], c["u"][0].astype(float)) and seen[-1] == (4, 4)
    refused(lambda: P.best_vector(Table(np.full((100, 2), -np.inf)), c), "No common parameter set",
            "no candidate has a finite joint density over the 2 windows")
    try:
        P.best_vector(Table(t), c, cancel=lambda: True)
        raise AssertionError("not cancelled")
    except Cancelled:
        pass


def _cand(J):
    """Candidates with the given J (n_used, k), window by window."""
    J = np.asarray(J, dtype=float)
    n, k = J.shape
    cand = {"u": (np.arange(n * k, dtype=np.float32)[:, None] + 1) / 1000,
            "window": np.repeat(np.arange(n), k), "draw": np.tile(np.arange(k), n)}
    return cand, {"J_all": J.ravel(), "index": int(np.argmax(J))}


def test_t84k_starts():
    """T84k: chain 0 at u_n; the others at the windows' best, evenly spaced; next-best rounds."""
    # more windows than chains: 9 of 90 windows, the middles of nine stretches of ten
    J = np.random.default_rng(SEED).normal(size=(90, 4))
    cand, best = _cand(J)
    s = P.chain_starts(cand, best, 10)
    assert s["window"][1:].tolist() == [5, 15, 25, 35, 45, 55, 65, 75, 85]
    assert s["index"][0] == best["index"]
    assert np.array_equal(s["index"][1:], [w * 4 + np.argmax(J[w]) for w in s["window"][1:]])
    assert np.array_equal(s["u"], cand["u"][s["index"]].astype(float))
    # as many windows as chains but one: each window once
    assert P.chain_starts(*_cand(J[:9]), 10)["window"][1:].tolist() == list(range(9))
    # fewer windows: each one's best, then second best, then evenly spaced thirds
    cand, best = _cand([[1, 9, 5], [2, -np.inf, 8], [7, 6, 3], [0, 0, 0]])
    s = P.chain_starts(cand, best, 11)
    assert s["index"].tolist() == [1, 2, 5, 6, 9, 0, 3, 7, 10, 8, 11], s["index"]
    # a window without a finite candidate is passed over; exhausted candidates begin again
    cand, best = _cand([[1], [-np.inf], [2]])
    assert P.chain_starts(cand, best, 6)["index"].tolist() == [2, 0, 0, 0, 0, 0]
    # u_n is never a second chain's start: its window gives the next best, here among many windows
    J[35, 2], J[35, 0] = 9.0, 8.0
    cand, best = _cand(J)
    s = P.chain_starts(cand, best, 10)
    assert s["index"][0] == best["index"] == 142 and s["window"][4] == 35 and s["index"][4] == 140
    assert s["window"][1:].tolist() == [5, 15, 25, 35, 45, 55, 65, 75, 85]
    for n in (2, 5, 9, 10, 40, 90):
        s = P.chain_starts(*_cand(J[90 - n:]), 10)
        assert np.sum(s["index"] == s["index"][0]) == 1, n
    # where that window has no other finite candidate it is passed over
    J[35, [0, 1, 3]] = -np.inf
    s = P.chain_starts(*_cand(J), 10)
    assert s["index"][0] == 142 and 35 not in s["window"][1:] and len(set(s["window"])) == 10
    # the only finite candidate of the node: no other point to start at
    assert P.chain_starts(*_cand([[-np.inf, 3.0]]), 4)["index"].tolist() == [1, 1, 1, 1]
    assert P.group_slices(23) == [slice(0, 10), slice(10, 20), slice(20, 23)]


# ------------------------------------------------------------ T84d, g, i, l, m: the sampler

def _moments(name, keep, seed=1, whiten=False):
    _, mu, C = TARGETS[name]()
    out = sampled(name, keep, seed, whiten)
    mix = P.mixing(out["draws"], out["log_joint"])
    X, e = out["draws"].reshape(-1, mu.size), mix["ess_min"]
    sd, Ch = np.sqrt(np.diag(C)), np.cov(X.T)
    iu = np.triu_indices(mu.size, 1)
    r, rh = C / np.outer(sd, sd), np.corrcoef(X.T)
    z = (np.max(np.abs(X.mean(0) - mu) / sd) * math.sqrt(e),
         np.max(np.abs(np.diag(Ch) / sd ** 2 - 1)) / math.sqrt(2 / e),
         np.max(np.abs(rh[iu] - r[iu])) * math.sqrt(e))
    print("[moments] %s%s: ess_min %.0f of %d, R-hat %.4f, mixed %s; mean, variance, correlation off by "
          "%.2f, %.2f, %.2f standard errors (4 allowed); %d calls, %.0f s"
          % ((name, ", whitened" if out["whitened"] else "", e, len(X), mix["rhat_max"], mix["mixed"]) + z + (out["calls"], out["elapsed_s"])))
    return z


def test_t84d_moments():
    """T84d: the known moments of the diagonal and of the two correlated products."""
    z = {name: _moments(name, 1000) for name in ("diag", "mild", "corr")}
    assert all(max(v) <= 4 for v in z.values()), z
    # the log densities returned are the target's at the draws
    out = sampled("diag", 1000)
    T = diag_target()[0]
    assert np.array_equal(out["log_joint"].ravel(), T.log_joint(out["draws"].reshape(-1, T.p)))


def test_t84g_correlated():
    """T84g: the strongly correlated product at the default length is reported NOT mixed."""
    out = sampled("corr", KEEP)
    mix = P.mixing(out["draws"], out["log_joint"])
    print("[T84g] %s" % mix["reasons"])
    assert not mix["mixed"] and mix["reasons"] and mix["ess_min"] < P.ESS_MIN


def test_t84i_calls():
    """T84i: the predicted calls, within 5 %."""
    n, want = sampled("diag", 1000)["calls"], P.sampler_calls(14, WARMUP, 1000)
    assert want == 6.1 * 14 * 1350
    print("[T84i] %d calls, %.0f predicted (%+.1f %%)" % (n, want, 100 * (n / want - 1)))
    assert abs(n / want - 1) <= 0.05


def test_t84l_warmup():
    """T84l (P4 (i)): warm-up 300 from the P4 starts reaches R-hat < 1.01 at the default 400 kept
    draws on DIAG, and at 1000 on MILD.

    At 200 the largest of 14 axes' R-hat scatters about 1.01 whatever the warm-up, also from
    exact draws of the target: the length, not the warm-up; printed, not asserted."""
    runs = [("diag", 1), ("diag", 2), ("diag", 3), ("mild", 1)]
    val = {}
    for keep in (200, KEEP, 1000):
        val[keep] = []
        for name, seed in runs:
            out = sampled(name, 1000, seed)                 # its first `keep` draws: T84e's prefix
            val[keep].append(P.mixing(out["draws"][:, :keep], out["log_joint"][:, :keep]))
        print("[T84l] %s, keep %d: R-hat %s, effective draws %s, mixed %s"
              % (runs, keep, ["%.4f" % m["rhat_max"] for m in val[keep]],
                 ["%.0f" % m["ess_min"] for m in val[keep]], [m["mixed"] for m in val[keep]]))
    assert all(m["rhat_max"] < 1.01 and m["mixed"] and not m["reasons"]
               for m in val[KEEP][:3] + val[1000]), val


def test_t84m_two_modes():
    """T84m (P4 (ii)): starts in both modes give mixed False; all in one mode leaves no trace."""
    T = TwoModes()
    u = starts_of(T, CHAINS, SEED)["u"]
    side = u[:, 0] > 0.5
    assert 0 < side.sum() < CHAINS and np.all((u > 0.5) == side[:, None]), u
    out = P.sample_group(T, u, 0, CHAINS, 1, WARMUP, KEEP)
    mix = P.mixing(out["draws"], out["log_joint"])
    print("[T84m] %d and %d chains start in the two modes: %s"
          % (side.sum(), CHAINS - side.sum(), mix["reasons"]))
    assert not mix["mixed"] and mix["rhat_max"] > 1.1
    one = P.sample_group(T, np.where(u > 0.5, u, 1 - u), 0, CHAINS, 1, WARMUP, 1000)
    assert P.mixing(one["draws"], one["log_joint"])["mixed"]        # what `mixed` cannot show


# ------------------------------------------------------------ T84e: bit-equal resume

def _same(a, b):
    return all(np.array_equal(a[k], b[k]) for k in ("draws", "log_joint", "calls"))


def test_t84e_resume():
    """T84e: every comparison is bit for bit."""
    T = diag_target()[0]
    u = starts_of(T, 14, SEED)["u"]
    gs = P.group_slices(14)

    def run(g=0, warmup=75, keep=100, **kw):
        s = u[gs[g]]
        return P.sample_group(T, s, g, len(s), 7, warmup, keep, **kw)
    seen, store = [], Store()
    full = run(checkpoint=store, progress=lambda a, n: seen.append((a, n)))
    assert seen == [(25 * i, 175) for i in range(1, 8)] and store.saves == 7
    assert full["draws"].shape == (10, 100, 14) and full["log_joint"].shape == (10, 100)
    assert _same(full, run())                                       # no checkpoint
    # cancelled in the middle of part k + 1, resumed; k = 1, 2 (warm-up), 3 (its end), 5 (kept)
    for k in (1, 2, 3, 5):
        st = Store()
        n = [0]

        def cancel():
            n[0] += st.saves >= k
            return n[0] > 100
        try:
            run(checkpoint=st, cancel=cancel)
            raise AssertionError("not cancelled")
        except Cancelled as exc:
            assert exc.name == "Cancelled"
        assert st.saves == k and st.state["done"] == (25 * k if k <= 3 else 25 * (k - 3))
        np.random.seed(k)                                           # numpy's global state
        assert _same(full, run(checkpoint=st)), k
    # extension: the shorter run is the prefix, and extending it equals the longer run
    st = Store()
    short = run(keep=50, checkpoint=st)
    assert np.array_equal(short["draws"], full["draws"][:, :50])
    assert _same(full, run(keep=100, checkpoint=st))
    saves = st.saves
    again = run(keep=50, checkpoint=st)                             # a finished run: no call
    assert st.saves == saves and np.array_equal(again["draws"], short["draws"])
    assert np.array_equal(again["log_joint"], short["log_joint"])
    # the groups in either order, and different from each other
    g1 = run(1)
    a0, a1 = run(0), run(1)
    assert _same(a0, full) and _same(a1, g1) and g1["draws"].shape == (4, 100, 14)
    assert not np.array_equal(g1["draws"], full["draws"][:4])
    # numpy's global generator is not touched
    np.random.seed(5)
    before = np.random.get_state()[1].copy()
    run(1, warmup=25, keep=50)
    assert np.array_equal(before, np.random.get_state()[1])
    # through the flows: the same, on the real density object
    models, z = flows()

    def flow_run(**kw):
        return P.sample_group(P.NodeDensity(models, z), np.full((4, 3), 0.5), 0, 4, 3, 25, 50, **kw)
    a, st, n = flow_run(), Store(), [0]

    def cancel2():
        n[0] += st.saves >= 2
        return n[0] > 20
    try:
        flow_run(checkpoint=st, cancel=cancel2)
        raise AssertionError("not cancelled")
    except Cancelled:
        pass
    assert _same(a, flow_run(checkpoint=st))
    assert np.all((a["draws"] > 0) & (a["draws"] < 1)) and np.all(np.isfinite(a["log_joint"]))


# ------------------------------------------------------------ T84f: the diagnostic

def _ar1(rng, C, K, phi):
    from scipy.signal import lfilter
    e = rng.normal(size=(C, K))
    e[:, 0] /= math.sqrt(1 - phi ** 2)                              # stationary from the start
    return lfilter([1.0], [1.0, -phi], e, axis=1)


def _mix1(x):
    return P.mixing(x[:, :, None], x)


def test_t84f_diagnostic():
    """T84f: theory; the lines; ArviZ on the same arrays (R-hat 1e-10; effective size 5 %: ArviZ
    adds one further rho_t at the cut and leaves out K'/(K' - 1) on rho_t)."""
    rng = np.random.default_rng(SEED)
    phi = 0.9
    ar = _ar1(rng, 10, 4000, phi)
    ratio, want = _mix1(ar)["ess"][0] / ar.size, (1 - phi) / (1 + phi)
    print("[T84f] AR(1): effective share %.4f, theory %.4f" % (ratio, want))
    assert abs(ratio / want - 1) <= 0.15
    ind = rng.normal(size=(10, 4000))
    m = _mix1(ind)
    assert 0.9 <= m["ess"][0] / ind.size <= 1.1 and m["mixed"] and m["reasons"] == [], m
    shifted = rng.normal(size=(4, 500)) + np.array([0, 0, 1, 1])[:, None]
    m = _mix1(shifted)
    assert m["rhat_max"] > 1.1 and not m["mixed"]
    assert m["reasons"][0] == "R-hat %.3f on axis 0: the chains do not agree" % m["rhat_max"]
    scaled = rng.normal(size=(4, 500)) * np.array([1, 1, 3, 3])[:, None]
    assert _mix1(scaled)["rhat_max"] > 1.1                          # seen by the folded values only
    # an axis that does not vary; the names; which axis is the worst
    U = np.stack([ind[:, :500], np.full((10, 500), 0.5), ind[:, 500:1000]], axis=2)
    m = P.mixing(U, ind[:, :500], names=["a", "b", "c"])
    assert m["rhat"][1] == np.inf and m["ess"][1] == 0 and m["worst_axis"] == 1 and not m["mixed"]
    assert m["reasons"] == ["R-hat inf on b: the chains do not agree",
                            "0 effective draws on b, of 5000: too few"]
    assert type(m["mixed"]) is bool and type(m["rhat_max"]) is float
    try:
        import arviz
    except ImportError:
        print("[T84f] SKIPPED: the comparison with ArviZ (arviz is not importable here)")
        return
    out = sampled("diag", KEEP)
    slow = sampled("corr", KEEP)
    cases = {"ar1": ar, "independent": ind, "shifted": shifted, "scaled": scaled,
             "odd K": ar[:, :75], "ties": np.round(ar[:, :300]),
             "diag axis 0": out["draws"][:, :, 0], "diag J": out["log_joint"],
             "corr axis 0": slow["draws"][:, :, 0], "corr J": slow["log_joint"]}
    worst = [0.0, 0.0]
    for name, x in cases.items():
        m = _mix1(x)
        dr = abs(m["rhat"][0] - float(arviz.rhat(x)))
        de = abs(m["ess"][0] / float(arviz.ess(x)) - 1)
        assert dr <= 1e-10 and de <= 0.05, (name, dr, de)
        worst = [max(worst[0], dr), max(worst[1], de)]
    print("[T84f] ArviZ %s, %d arrays: R-hat within %.1e, effective size within %.2f %%"
          % (arviz.__version__, len(cases), worst[0], 100 * worst[1]))


# ------------------------------------------------------------ T84h: structure

def test_t84h_structure():
    """T84h: a planted Gaussian, against numpy, scipy and the evaluation's own functions."""
    from sbitool import _sources
    _sources.use("evaluation")
    from ev_rec_metrics import window_summary
    from scipy.stats import truncexpon
    rng = np.random.default_rng(SEED)
    p, S = 4, 6000
    A = rng.normal(size=(p, p))
    U = np.clip(0.5 + 0.04 * rng.normal(size=(S, p)) @ A.T, 0.001, 0.999)
    bounds = [[0.01, 1.0], [-5.0, 3.0], [2.0, 2.5], [0.0, 7.0]]
    b = np.array(bounds)
    theta = P.to_physical(U, bounds)
    assert np.array_equal(theta, b[:, 0] + U * (b[:, 1] - b[:, 0]))
    assert np.array_equal(P.to_physical(U, None), U)
    q, ws = P.quantiles(U), window_summary(U[None])
    for k, w in (("q05", "q05"), ("q50", "q50"), ("q95", "q95"), ("mean", "mhat"), ("sd", "sigma"),
                 ("contraction", "contraction")):
        assert np.allclose(q[k], ws[w][0], rtol=1e-12, atol=1e-14), k
    m = P.marginals(U, 40)
    assert np.array_equal(m["counts"][2], np.histogram(U[:, 2], np.linspace(0, 1, 41))[0])
    assert m["counts"].sum(1).tolist() == [S] * p and np.allclose(m["density"].mean(1), 1.0)
    lim = P.limits(U)
    r0 = np.ptp(U[:, 0])
    assert np.allclose(lim[0], [max(0, U[:, 0].min() - 0.05 * r0), min(1, U[:, 0].max() + 0.05 * r0)])
    H = P.pair_hists(U, lim)
    assert H.shape == (6, 20, 20) and H.dtype == np.int32 and H.sum(axis=(1, 2)).tolist() == [S] * 6
    ia, ib = (np.minimum(((U[:, k] - lim[k, 0]) / (lim[k, 1] - lim[k, 0]) * 20).astype(int), 19)
              for k in (1, 3))
    by_hand = np.zeros((20, 20), int)
    np.add.at(by_hand, (ia, ib), 1)
    assert np.abs(H[4] - by_hand).sum() <= 2                        # (1, 3) is pair 4; edges' rounding
    # correlation: u and theta alike; the error
    c = P.correlation(U, ess=np.array([100.0, 400.0, 900.0, 1600.0]))
    assert np.abs(c["r"] - np.corrcoef(theta.T)).max() <= 1e-12
    assert np.isclose(c["se"][1, 2], (1 - c["r"][1, 2] ** 2) / 20)
    assert np.isclose(P.correlation(U)["se"][0, 1], (1 - c["r"][0, 1] ** 2) / math.sqrt(S))
    # orders
    assert P.order_contraction([0.1, 0.9, 0.9, 0.5]).tolist() == [1, 2, 3, 0]
    R = np.eye(6)
    for grp in ((0, 3), (1, 4), (2, 5)):
        R[grp[0], grp[1]] = R[grp[1], grp[0]] = 0.9
    R[R == 0] = -0.2
    o = P.order_angular(R).tolist()
    assert sorted(o) == list(range(6))
    pos = {k: i for i, k in enumerate(o)}
    assert sum(abs(pos[a] - pos[a + 3]) == 1 for a in range(3)) >= 2, o       # partners side by side
    e1, e2 = np.linalg.eigh(c["r"])[1][:, [-1, -2]].T
    ang = np.arctan2(e2, e1)[P.order_angular(c["r"])]
    turn = np.diff(np.append(ang, ang[0])) % (2 * math.pi)
    assert np.isclose(turn.sum(), 2 * math.pi) and np.argmax(turn) == p - 1    # once round, cut at the gap
    # stiff and sloppy: a known covariance in y
    s = P.stiff_sloppy(U, bounds)
    assert s["y_kind"] == ["log", "scaled", "log", "scaled"]
    Y = np.stack([np.log(theta[:, 0]), theta[:, 1] / 8, np.log(theta[:, 2]), theta[:, 3] / 7], 1)
    V, lam = s["V"], s["lambda"]
    assert np.allclose(V @ np.diag(lam) @ V.T, np.cov(Y.T), atol=1e-14)
    assert np.all(np.diff(lam) >= 0) and np.all(V[np.abs(V).argmax(0), range(p)] > 0)
    big = 400000
    true_lam, Q = np.array([1e-4, 4e-4, 1.6e-3]), np.linalg.qr(rng.normal(size=(3, 3)))[0]
    g = P.stiff_sloppy(0.5 + rng.normal(size=(big, 3)) * np.sqrt(true_lam) @ Q.T, None)
    assert np.all(np.abs(g["lambda"] / true_lam - 1) <= 5 * math.sqrt(2 / big))
    assert np.all(np.abs(np.sum(g["V"] * Q, axis=0)) > 0.9999) and g["y_kind"] == ["scaled"] * 3
    assert np.allclose(g["prior_var"], 1 / 12)
    # the prior's variance: midpoints, the entry's formula, scipy
    for k in (0, 2):
        lo, hi = bounds[k]
        N = 2 * 10 ** 6
        mid = np.log(lo + (np.arange(N) + 0.5) / N * (hi - lo))
        assert abs(s["prior_var"][k] / mid.var() - 1) <= 1e-6

        def F(t):
            return t * (math.log(t) - 1)

        def H2(t):
            return t * (math.log(t) ** 2 - 2 * math.log(t) + 2)
        entry = (H2(hi) - H2(lo)) / (hi - lo) - ((F(hi) - F(lo)) / (hi - lo)) ** 2
        assert abs(s["prior_var"][k] / entry - 1) <= 1e-9
        assert np.isclose(s["prior_var"][k], truncexpon(math.log(hi / lo)).var(), rtol=1e-9)
    assert round(s["prior_var"][0], 5) == 0.78362
    assert "Fisher" in P.STIFF_NOTE
    # members
    d = rng.uniform(size=(3, 40, 2))
    who = np.repeat([0, 1], 20)
    w = P.members(d, who, 2)
    assert np.allclose(w["q50"][1], np.median(d[:, 20:].reshape(-1, 2), axis=0))
    a05, a95 = np.quantile(d.reshape(-1, 2), [0.05, 0.95], axis=0)
    assert np.allclose(w["spread"], np.abs(w["q50"][0] - w["q50"][1]) / (a95 - a05))


# ------------------------------------------------------------ T84j: the library's sampler

def test_t84j_sbi_sampler():
    """T84j: the facts of 84.3 about SliceSamplerVectorized, run and not assumed."""
    from sbi.samplers.mcmc.slice_numpy import SliceSamplerVectorized as V
    calls = [0]

    def f(X, limit=None):
        calls[0] += 1
        if limit is not None and calls[0] > limit:
            raise TimeoutError
        return np.where(np.all((X > 0) & (X < 1), axis=1),
                        -0.5 * np.sum(((X - 0.5) / 0.1) ** 2, axis=1), -np.inf)

    def make(fn=f, x=None, rng=None, **kw):
        opt = dict(num_chains=3, thin=1, tuning=0, verbose=False, init_width=0.05)
        s = V(fn, np.full((3, 2), 0.5) if x is None else x, **dict(opt, **kw))
        if rng is not None:
            s.rng = np.random.RandomState(rng)
        return s
    # 1. (chains, num_samples, p), after its own tuning iterations
    s = make(tuning=7, rng=1)
    X = s.run(20)
    assert X.shape == (3, 20, 2) and all(s.state[c]["t"] == 27 for c in range(3))
    # the tuned widths (fact 6): (p,) per chain, not shared
    w = [s.state[c]["width"] for c in range(3)]
    assert all(v.shape == (2,) for v in w) and not np.array_equal(w[0], w[1])
    s2 = make(init_width=np.array([0.1, 0.2]), rng=1)
    s2.run(2)
    assert np.array_equal(s2.state[0]["width"], [0.1, 0.2])         # kept when tuning = 0
    # 2. thin only strides
    assert make(thin=5, rng=1).run(20).shape == (3, 4, 2)
    # 3. a second run of the same object samples nothing: at most one update per chain
    s = make(rng=1)
    s.run(20)
    calls[0] = 0
    s.run(20)
    assert calls[0] < 40, calls[0]                                  # 20 iterations need about 240
    # 4. the global generator unless `rng` is replaced
    np.random.seed(3)
    a = make().run(5)
    np.random.seed(3)
    assert np.array_equal(a, make().run(5)) and not np.array_equal(a, make().run(5))
    np.random.seed(4)
    b = make(rng=9).run(5)
    np.random.seed(5)
    assert np.array_equal(b, make(rng=9).run(5))
    # 5. a start of log density -infinity never ends
    calls[0] = 0
    try:
        make(fn=lambda X: f(X, 20000), x=np.full((3, 2), 1.5), rng=1).run(1)
        raise AssertionError("the sampler left a start of density 0")
    except TimeoutError:
        pass
    # NaN is accepted: why NodeDensity turns it into -infinity
    X = make(fn=lambda X: np.where(X[:, 0] > 0.6, np.nan, f(X)), rng=1).run(200)
    assert np.mean(X[:, :, 0] > 0.6) > 0.3
    # the cuts matter: one run of 20 differs from two objects of 10 on one generator
    r = np.random.RandomState(1)
    s = make()
    s.rng = r
    first = s.run(10)
    s = make(x=first[:, -1])
    s.rng = r
    whole = make(rng=1).run(20)
    assert np.array_equal(first[:, :3], whole[:, :3])
    assert not np.array_equal(s.run(10), whole[:, 10:])


# ------------------------------------------------------------ T84n: refusals

def test_t84n_refusals():
    """T84n: each with its name; the starts."""
    U = np.random.default_rng(1).uniform(size=(30, 3))
    out, nan = U.copy(), U.copy()
    out[0, 0], nan[0, 0] = 1.2, np.nan
    D, S, F = "Invalid data", "Invalid setting", "Too few draws"
    for bad in (out, nan, U[0], U[:0]):
        for fn in (P.quantiles, P.limits, P.correlation, lambda u: P.marginals(u, 5),
                   lambda u: P.stiff_sloppy(u, None), lambda u: P.to_physical(u, None),
                   lambda u: P.pair_hists(u, np.tile([0.0, 1.0], (3, 1)))):
            refused(lambda: fn(bad), D)
    refused(lambda: P.marginals(U, 0), S)
    refused(lambda: P.pair_hists(U, np.tile([0.0, 1.0], (3, 1)), 0), S)
    refused(lambda: P.pair_hists(U, np.zeros((2, 2))), D)
    refused(lambda: P.stiff_sloppy(U[:3], None), F, "3 draws for 3 parameters")
    refused(lambda: P.stiff_sloppy(U, [[0, 1]] * 2), D)
    refused(lambda: P.stiff_sloppy(U, [[1, 1]] * 3), D)
    refused(lambda: P.quantiles(U[:1]), F)
    refused(lambda: P.correlation(U, ess=np.ones(2)), D)
    refused(lambda: P.order_angular(np.ones((2, 3))), D)
    refused(lambda: P.members(U[None], np.zeros(30, int), 2), D)
    refused(lambda: P.mixing(U[None], np.zeros((1, 29))), D)
    refused(lambda: P.mixing(U[None, :3], np.zeros((1, 3))), D)
    refused(lambda: P.candidates(U[None], np.zeros((1, 30)), 0), S)
    refused(lambda: P.candidates(U[None], np.zeros((1, 29)), 2), D)
    refused(lambda: P.chain_starts({}, {}, 3), S)
    refused(lambda: P.group_slices(3), S)
    models, z = flows()
    refused(lambda: P.NodeDensity(models[:2], z), D)
    refused(lambda: P.NodeDensity(models, np.full_like(z, np.nan)), D)
    refused(lambda: P.NodeDensity(models, z, max_pairs=0), S)
    refused(lambda: P.NodeDensity(models, z).log_joint(np.zeros((2, 4))), D)
    T = TwoModes()

    def go(u=np.full((4, 3), 0.25), g=0, n=4, seed=1, w=25, k=50, **kw):
        return P.sample_group(T, u, g, n, seed, w, k, **kw)
    for kw in (dict(w=0), dict(w=30), dict(k=25), dict(k=60), dict(n=11), dict(seed=-1), dict(g=-1),
               dict(seed=1.5)):
        refused(lambda: go(**kw), S)
    refused(lambda: go(u=np.full(3, 0.25)), D)                      # one point is not one per chain
    refused(lambda: go(checkpoint=Store({"x": 0})), D)
    st = Store()
    go(checkpoint=st)
    refused(lambda: go(u=np.full((5, 3), 0.25), n=5, checkpoint=st), D)

    # starts: a density finite at exactly the start only, then nowhere
    class Point(Windows):
        p, n_used = 1, 1

        def logq_windows(self, U):
            return np.where(U == 0.5, 0.0, -np.inf)
    x, ok = P._start(Point().log_joint, np.array([[0.5], [0.3]]), np.random.RandomState(1))
    assert x.tolist() == [[0.5], [0.3]] and ok.tolist() == [True, False]
    refused(lambda: P.sample_group(Point(), np.array([[0.3]]), 0, 1, 1, 25, 50),
            "The sampler cannot start", "the best vector has no finite density")
    refused(lambda: P.sample_group(Point(), np.array([[0.3]]), 1, 1, 1, 25, 50),
            "The sampler cannot start", "the start of chain 11 has no finite density")


# ------------------------------------------------------------ T84o, p, q: whitened coordinates

WHITE_SEED = 17         # not among the seeds of the study that chose the method (1 to 16)


def test_t84o_whitened():
    """T84o: the entry's tolerances (4 standard errors), one seed fixed before the first run."""
    z = {n: _moments(n, 1000, WHITE_SEED, True) for n in ("diag", "strong")}
    assert all(max(v) <= 4 for v in z.values()), z
    out = sampled("strong", 1000, WHITE_SEED, True)
    T = strong_target()[0]
    assert out["whitened"] and out["c"].shape == (14,) and out["L"].shape == (14, 14)
    assert np.all(np.triu(out["L"], 1) == 0) and np.all(np.diag(out["L"]) > 0)
    assert np.allclose(out["log_joint"].ravel(), T.log_joint(out["draws"].reshape(-1, 14)), atol=1e-9)
    want = P.sampler_calls(14, WARMUP, 1000, whiten=True)
    assert abs(out["calls"] / want - 1) <= 0.05, (out["calls"], want)
    white = P.mixing(out["draws"][:, :KEEP], out["log_joint"][:, :KEEP])
    plain = sampled("strong", KEEP, WHITE_SEED)
    assert plain["whitened"] is False and "L" not in plain
    plain = P.mixing(plain["draws"], plain["log_joint"])
    print("[T84o] |r| 0.77, keep %d: R-hat %.4f whitened, %.4f not; effective draws %.0f, %.0f"
          % (KEEP, white["rhat_max"], plain["rhat_max"], white["ess_min"], plain["ess_min"]))
    assert white["mixed"] and white["rhat_max"] < 1.01 and not plain["mixed"]
    T = TwoModes()
    u = starts_of(T, CHAINS, SEED)["u"]
    two = P.sample_group(T, u, 0, CHAINS, WHITE_SEED, WARMUP, KEEP, whiten=True)
    mix = P.mixing(two["draws"], two["log_joint"])
    print("[T84o] two modes, whitened: %s" % mix["reasons"])
    assert two["whitened"] and not mix["mixed"] and mix["rhat_max"] > 1.1


def _gauss(p, sd=0.05):
    """A small correlated product of 3 windows, r = 0.6 between all axes."""
    ms = np.random.default_rng(SEED).normal(0.5, 0.02, size=(3, p))
    return GaussWindows(ms, sd ** 2 * (0.4 * np.eye(p) + 0.6))


def test_t84p_whiten_resume():
    """T84p: every comparison is bit for bit."""
    assert P.whiten_schedule(300) == (150, 100) and P.whiten_schedule(150) == (50, 50)
    for w in range(150, 1025, 25):
        a, b = P.whiten_schedule(w)
        assert a + P.TUNING + b == w and a % 25 == b % 25 == 0 and abs(a - 0.6 * (a + b)) <= 12.5
    T, u = _gauss(4), np.full((5, 4), 0.5)

    def run(keep=100, warmup=200, **kw):
        return P.sample_group(T, u, 0, 5, 3, warmup, keep, whiten=True, **kw)

    def same(a, b):
        return _same(a, b) and a["whitened"] and b["whitened"] and \
            np.array_equal(a["c"], b["c"]) and np.array_equal(a["L"], b["L"])
    seen, store = [], Store()
    full = run(checkpoint=store, progress=lambda a, n: seen.append((a, n)))
    # 4 parts in u (100), 2 in w (50) after the second tuning (50), 4 kept
    assert [a for a, _ in seen] == [25, 50, 75, 100, 175, 200, 225, 250, 275, 300]
    assert same(full, run())
    phases = []
    for k in range(1, 10):                          # cancelled in the middle of every later part
        st, n = Store(), [0]

        def cancel():
            n[0] += st.saves >= k
            return n[0] > 40
        try:
            run(checkpoint=st, cancel=cancel)
            raise AssertionError("not cancelled")
        except Cancelled:
            phases.append((st.state["phase"], st.state["done"], bool(st.state["whitened"])))
        assert st.saves == k and same(full, run(checkpoint=st)), k
    assert phases == [("warmup", 25 * i, False) for i in (1, 2, 3, 4)] + \
        [("warmup_w", 25, True), ("warmup_w", 50, True)] + [("keep", 25 * i, True) for i in (1, 2, 3)]
    # cancelled by the very call that opens the second stretch
    st = Store()
    try:
        run(checkpoint=st, cancel=lambda: st.saves >= 4)
        raise AssertionError("not cancelled")
    except Cancelled:
        assert same(full, run(checkpoint=st))
    st = Store()
    short = run(keep=50, checkpoint=st)
    assert np.array_equal(short["draws"], full["draws"][:, :50]) and same(full, run(checkpoint=st))
    # (c, L) are the last 50 of the 100 iterations' (W_u // 2), pooled over the chains
    first = P.sample_group(T, u, 0, 5, 3, 200, 50, checkpoint=(rec := Store()), whiten=False)
    assert first["whitened"] is False and "whitened" not in rec.state
    st = Store()
    try:
        run(checkpoint=st, cancel=lambda: st.saves >= 4)
    except Cancelled:
        X = st.state["pool"]
    assert X.shape == (5, 50, 4) and np.array_equal(full["c"], X.reshape(-1, 4).mean(axis=0))
    assert np.allclose(full["L"] @ full["L"].T, np.cov(X.reshape(-1, 4).T), rtol=1e-12)
    # a checkpoint of the other kind, and a warm-up too short, are refused
    refused(lambda: run(checkpoint=rec), "Invalid data")
    refused(lambda: P.sample_group(T, u, 0, 5, 3, 200, 50, checkpoint=st), "Invalid data")
    for w in (125, 160):
        refused(lambda: run(warmup=w), "Invalid setting")
        refused(lambda: P.sampler_calls(4, w, 100, whiten=True), "Invalid setting")
    # one chain, 25 pooled draws, 30 parameters: a singular covariance -> the run in u, exactly
    T30, u30, st = _gauss(30), np.full((1, 30), 0.5), Store()
    a = P.sample_group(T30, u30, 0, 1, 3, 150, 50, whiten=True, checkpoint=st)
    b = P.sample_group(T30, u30, 0, 1, 3, 150, 50)
    assert a["whitened"] is False and "L" not in a and _same(a, b) and not st.state["whitened"]


def test_t84q_unchanged():
    """T84q: the last draws and the calls of the module as merged in a4d6223, before `whiten`
    existed. To 1e-9, not to the bit: another numpy build may round an exponential otherwise."""
    out = P.sample_group(TwoModes(), np.full((4, 3), 0.25), 0, 4, 84, 75, 100)
    last = [0.25199018252222105, 0.21779341774078548, 0.21759147409337332,
            0.2596509370726499, 0.23959043020580886, 0.25001430481088116]
    assert out["calls"] == 4255 and np.allclose(out["draws"][[0, 3], -1].ravel(), last, rtol=1e-9)
    assert np.isclose(out["log_joint"].sum(), -562.1487946282042, rtol=1e-9)


CHECKS = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_t84")]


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
