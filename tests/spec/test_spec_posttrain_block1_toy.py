"""Spec-derived tests of Block 1 of specs/POSTTRAIN.md (hpc/posttrain/toy.py).

References: a NumPy transcription of the entry's formulas and tensor
Gauss-Legendre quadrature; never the code under test. ASCII, LF only.
"""
import math
import sys
from pathlib import Path

import numpy as np
import pytest
import torch
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "hpc" / "posttrain"))
import _ptpath  # noqa: E402,F401
import toy  # noqa: E402


def f_ref(t):
    t = np.asarray(t, dtype=np.float64)
    g = lambda u: 6 * (np.exp(3 * u) - 1) / (np.exp(3) - 1)  # noqa: E731
    a, b, c = g(t[..., 0]), g(t[..., 1]), 2 * t[..., 2] - 1
    return np.stack([a, b, 1.5 * np.sin(a - b), 2 * c * np.cos(np.pi * (a + b) / 6),
                     np.sin(2 * a) * np.cos(b)], axis=-1)


def gl_posterior(y, sigma, n=(240, 240, 48)):
    """(log Z, mean, entropy) of the posterior by Gauss-Legendre quadrature on (0, 1)^3."""
    nodes, weights = zip(*[np.polynomial.legendre.leggauss(k) for k in n])
    u = [(v + 1) / 2 for v in nodes]
    w = [v / 2 for v in weights]
    th = np.stack(np.meshgrid(*u, indexing="ij"), axis=-1)
    ww = w[0][:, None, None] * w[1][None, :, None] * w[2][None, None, :]
    lik = -((f_ref(th) - y) ** 2).sum(-1) / (2 * sigma ** 2)
    top = lik.max()
    e = ww * np.exp(lik - top)
    z = e.sum()
    log_z = math.log(z) + top
    p = e / z
    return log_z, (p[..., None] * th).sum((0, 1, 2)), -(p * (lik - log_z)).sum()


def gen(s):
    return torch.Generator().manual_seed(s)


def test_signals_formula_dtype_and_leading_shape():
    t = np.random.default_rng(0).uniform(1e-3, 1 - 1e-3, (4, 50, 3))
    out = toy.signals(torch.from_numpy(t))
    assert out.dtype == torch.float64 and out.shape == (4, 50, 5)
    np.testing.assert_allclose(out.numpy(), f_ref(t), rtol=0, atol=1e-12)  # float64, values <= 6
    t32 = torch.from_numpy(t.astype(np.float32))
    out32 = toy.signals(t32)
    assert out32.dtype == torch.float32
    # float32 eps 1.2e-7, slopes <= 38, a few operations
    np.testing.assert_allclose(out32.numpy(), f_ref(t32.numpy()), rtol=0, atol=3e-5)


@pytest.mark.parametrize("d", [6, 16, 20])
def test_B_is_the_q_factor_of_the_generators_normals(d):
    sim = toy.Simulator(toy.ToyConfig(dim_x=d), gen(5))
    a = torch.randn(d, d, generator=gen(5), dtype=torch.float64).numpy()
    q = np.linalg.qr(a)[0][:, :5]  # LAPACK householder, as torch.linalg.qr
    assert sim.B.dtype == torch.float32 and tuple(sim.B.shape) == (d, 5)
    np.testing.assert_allclose(sim.B.numpy(), q, atol=1e-6)


def test_noise_is_standard_normal_and_independent_at_other_sigma():
    cfg = toy.ToyConfig(dim_x=7, sigma=0.05)
    sim = toy.Simulator(cfg, gen(1))
    th = toy.prior_draws(20000, gen(2))
    x = sim.sample(th, gen(3))
    assert x.dtype == torch.float32 and x.shape == (20000, 7)
    eps = (x.numpy() - f_ref(th.numpy()) @ sim.B.numpy().T.astype(float)) / 0.05
    assert stats.kstest(eps.ravel(), "norm").pvalue > 1e-3
    # covariance entries: standard error 1/sqrt(n) = 0.007 (0.01 on the diagonal); five of them
    np.testing.assert_allclose(np.cov(eps.T), np.eye(7), atol=0.05)


def test_log_lik_formula_and_constant():
    sim = toy.Simulator(toy.ToyConfig(), gen(1))
    th = toy.prior_draws(200, gen(2))
    x = sim.sample(th[:1], gen(3))[0]
    got = sim.log_lik(th, x)
    assert got.dtype == torch.float64 and got.shape == (200,)
    B, xx, f = sim.B.numpy().astype(float), x.numpy().astype(float), f_ref(th.numpy())
    np.testing.assert_allclose(got.numpy(), -((B.T @ xx - f) ** 2).sum(1) / 0.18, rtol=1e-10, atol=1e-9)
    full = -((xx - f @ B.T) ** 2).sum(1) / 0.18
    d = full - got.numpy()
    # constant in theta up to B^T B - I (float32 storage, 1e-7) times |f|^2 / (2 sigma^2) <= 500
    assert np.ptp(d) < 1e-3


def test_log_evidence_against_gauss_legendre_second_order():
    sim = toy.Simulator(toy.ToyConfig(), gen(4))
    B = sim.B.double()
    for t in ((0.3, 0.6, 0.4), (0.8, 0.5, 0.7), (0.97, 0.98, 0.5)):
        f = f_ref(np.array(t))
        x = B @ torch.from_numpy(f)
        ref = gl_posterior((B.T @ x).numpy(), 0.3)[0]
        e1 = sim.log_evidence(x) - ref
        e2 = sim.log_evidence(x, (192, 192, 64)) - ref
        assert isinstance(sim.log_evidence(x), float)
        assert abs(e1) < 0.02 and abs(e2) < 0.005  # sec. 4: corner median 0.0056, second order
        if abs(e1) > 1e-4:
            assert 3.5 < e1 / e2 < 5  # the interval of oracle 7(a)


def test_posterior_draws_weights_density_and_moments():
    cfg = toy.ToyConfig()
    sim = toy.Simulator(cfg, gen(4))
    for s, t in enumerate(((0.3, 0.6, 0.4), (0.8, 0.5, 0.7), (0.97, 0.98, 0.5))):
        x = sim.sample(torch.tensor([t]), gen(s))[0]
        y = sim.B.numpy().astype(float).T @ x.numpy().astype(float)
        th, lp, w = sim.posterior_draws(x, 20000, gen(10 + s))
        assert (th.dtype, lp.dtype, w.dtype) == (torch.float32, torch.float64, torch.float64)
        assert th.shape == (20000, 3) and lp.shape == w.shape == (20000,)
        t64, g = th.numpy().astype(float), np.array(cfg.grid)
        lik = -((f_ref(t64) - y) ** 2).sum(1) / 0.18
        centre = (np.floor(t64 * g) + 0.5) / g
        r = np.exp(lik + ((f_ref(centre) - y) ** 2).sum(1) / 0.18)
        # the float32 cast can move a draw over a cell border: leave those few out
        safe = np.abs(t64 * g - np.round(t64 * g)).min(1) > 1e-4
        ratio = w.numpy()[safe] / r[safe]
        np.testing.assert_allclose(ratio, ratio[0], rtol=1e-8)
        np.testing.assert_allclose(lp.numpy(), lik - sim.log_evidence(x), atol=1e-8)
        log_z, mean, ent = gl_posterior(y, 0.3)
        w = w.numpy()
        m = w @ t64
        se = np.sqrt((w[:, None] ** 2 * (t64 - m) ** 2).sum(0))
        assert np.all(np.abs(m - mean) < 5 * se + 1e-5)
        _, h = toy.kl_and_entropy(lp[None], torch.zeros(1, 20000), w[None])
        # noise about 1.2/sqrt(20000) = 0.009 (five of them) and the grid's 0.02
        assert abs(h[0] - ent) < 0.065


def test_one_cell_grid_is_importance_sampling_from_the_prior():
    sim = toy.Simulator(toy.ToyConfig(grid=(1, 1, 1), sigma=3.0), gen(0))
    x = sim.sample(torch.tensor([[0.5, 0.5, 0.5]]), gen(1))[0]
    th, _, w = sim.posterior_draws(x, 4000, gen(2))
    for j in range(3):
        assert stats.kstest(th[:, j].numpy(), "uniform").pvalue > 1e-3
    lik = sim.log_lik(th, x)
    np.testing.assert_allclose(w.numpy(), torch.softmax(lik, 0).numpy(), rtol=1e-10)


def test_simulation_based_calibration():
    """theta ~ pi, x | theta: the posterior CDF at theta_j is uniform for j = 1, 2, 3."""
    sim = toy.Simulator(toy.ToyConfig(grid=(64, 64, 24)), gen(7))
    g = gen(8)
    th = toy.prior_draws(400, g)
    x = sim.sample(th, g)
    u = np.empty((400, 3))
    for i in range(400):
        d, _, w = sim.posterior_draws(x[i], 512, g)
        u[i] = (w[:, None] * (d < th[i])).sum(0).numpy()
    for j in range(3):
        assert stats.kstest(u[:, j], "uniform").pvalue > 1e-3


def test_kl_and_entropy_by_hand():
    kl, h = toy.kl_and_entropy([[1.0, 2.0], [0.0, -1.0]], [[0.0, 4.0], [0.5, 0.5]], [[0.25, 0.75], [1.0, 0.0]])
    np.testing.assert_allclose(kl, [0.25 - 1.5, -0.5], atol=1e-15)
    np.testing.assert_allclose(h, [-1.75, 0.0], atol=1e-15)
    assert kl.dtype == h.dtype == np.float64 and kl.shape == (2,)


def test_corner():
    cfg = toy.ToyConfig(kappa=0.5)
    t = torch.tensor([[0.5, 0.9, 0.1], [0.6, 0.6, 0.1], [0.9, 0.5, 0.1], [0.4, 0.9, 0.1]])
    assert toy.in_corner(t, cfg).tolist() == [False, True, False, False]  # strict at kappa
    for kappa in (0.5, 0.943, 0.999):
        c = toy.ToyConfig(kappa=kappa)
        d = toy.corner_draws(20000, c, gen(3))
        assert d.dtype == torch.float32 and bool(toy.in_corner(d, c).all()) and bool((d < 1).all())
        v = d.double().numpy()
        for j in range(2):
            assert stats.kstest((v[:, j] - kappa) / (1 - kappa), "uniform").pvalue > 1e-3
        assert stats.kstest(v[:, 2], "uniform").pvalue > 1e-3


def test_seeds_and_inputs_unchanged():
    sim = toy.Simulator(toy.ToyConfig(), gen(4))
    th = toy.prior_draws(5, gen(1))
    assert torch.equal(th, toy.prior_draws(5, gen(1))) and not torch.equal(th, toy.prior_draws(5, gen(2)))
    th0 = th.clone()
    x = sim.sample(th, gen(2))
    x0 = x.clone()
    state = torch.get_rng_state()
    a, b = sim.posterior_draws(x[0], 50, gen(3)), sim.posterior_draws(x[0], 50, gen(3))
    assert all(torch.equal(p, q) for p, q in zip(a, b))
    assert torch.equal(th, th0) and torch.equal(x, x0) and torch.equal(state, torch.get_rng_state())


def test_refusals():
    cfg = toy.ToyConfig()
    sim = toy.Simulator(cfg, gen(0))
    ok, x = torch.full((2, 3), 0.5), torch.zeros(16)
    nan = float("nan")
    for bad in (torch.tensor([[0.0, .5, .5]]), torch.tensor([[1.0, .5, .5]]), torch.tensor([[nan, .5, .5]]),
                torch.full((2, 4), 0.5), torch.full((2, 3), 0.5, dtype=torch.float16)):
        for call in (toy.signals, lambda t: sim.sample(t, gen(0)), lambda t: sim.log_lik(t, x),
                     lambda t: toy.in_corner(t, cfg)):
            with pytest.raises(ValueError):
                call(bad)
    for bad in (torch.zeros(15), torch.zeros(1, 16), torch.full((16,), nan)):
        for call in (lambda v: sim.log_lik(ok, v), sim.log_evidence, lambda v: sim.posterior_draws(v, 4, gen(0))):
            with pytest.raises(ValueError):
                call(bad)
    for kw in (dict(dim_x=5), dict(sigma=0.0), dict(sigma=-1.0), dict(sigma=nan), dict(grid=(0, 1, 1)),
               dict(grid=(4, 4)), dict(kappa=0.0), dict(kappa=1.0), dict(kappa=nan)):
        with pytest.raises(ValueError):
            toy.Simulator(toy.ToyConfig(**kw), gen(0))
    for n in (0, -1, 2.5):
        for call in (lambda m: toy.prior_draws(m, gen(0)), lambda m: toy.corner_draws(m, cfg, gen(0)),
                     lambda m: sim.posterior_draws(x, m, gen(0))):
            with pytest.raises(ValueError):
                call(n)
    with pytest.raises(ValueError):
        sim.log_evidence(x, (4, 4, 0))
    for a, b, w in (([[0.]], [[0.]], [[0.5]]), ([[nan]], [[0.]], [[1.]]), ([0.], [0.], [1.]),
                    ([[1., 2.]], [[0., 0.]], [[2., -1.]]), ([[1., 2.]], [[0., 0.]], [[1. + 1e-12, -1e-12]]),
                    ([[0., 0.]], [[0.]], [[1.]])):
        with pytest.raises(ValueError):
            toy.kl_and_entropy(a, b, w)
