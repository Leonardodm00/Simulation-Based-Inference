"""Smoke test for the toy problem and its exact posterior -- Block 1 of specs/POSTTRAIN.md.

Each check names the oracle of the entry it holds: test_oracle_01 to
test_oracle_10; test_oracle_07a_convergence is the template's convergence
check. test_reference is an extra (a plain-Python re-computation on a tiny
grid). About half a minute on one core.

Run
    OMP_NUM_THREADS=1 python hpc/posttrain/tests/test_smoke_toy.py
        Prints the environment and a PASS / FAIL / ERROR / TODO / SKIP table
        with the measured values beside their bounds, then the full message of
        every failure. Exit code 1 if any check failed, errored or is TODO.
    python -m pytest hpc/posttrain/tests/test_smoke_toy.py -q
        The same checks through pytest.

Debug
    A failed check_close() saves both arrays to
        hpc/posttrain/tests/artifacts/<check name>.npz
    with the keys "actual" and "expected".

Pure ASCII, LF only.
"""
from __future__ import annotations

import functools
import importlib.metadata
import math
import platform
import re
import sys
import time
import traceback
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal  # noqa: F401

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _ptpath  # noqa: E402,F401
import toy  # noqa: E402

torch.set_num_threads(1)

SEED = 12345  # the entry fixes none
REPORT_PACKAGES = ("numpy", "torch")
ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"
_SAVED_ARTIFACTS = []  # files written by check_close during this run
_NOTES = {}  # check name -> the measured values beside their bounds


# --------------------------------------------------------------- helpers ---

def make_gen(offset: int = 0) -> torch.Generator:
    """Fresh generator, to be passed explicitly to the code under test."""
    return torch.Generator().manual_seed(SEED + offset)


def note(text):
    """Record measured values for the summary, under the calling check's name."""
    _NOTES.setdefault(sys._getframe(1).f_code.co_name, []).append(text)


def at_most(label, value, bound):
    """Note `value` beside `bound`, then assert value <= bound (a NaN fails)."""
    _NOTES.setdefault(sys._getframe(1).f_code.co_name, []).append(
        "%s %.3g <= %.3g" % (label, value, bound))
    assert value <= bound, "%s: %r > %r" % (label, value, bound)


def refuses(call, *args, **kwargs):
    """Assert that the call raises ValueError."""
    try:
        call(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError("no ValueError from %r with %r %r" % (call, args, kwargs))


def windows(sim, n, corner, gen):
    """n windows, theta from the corner or from the prior."""
    theta = toy.corner_draws(n, sim.cfg, gen) if corner else toy.prior_draws(n, gen)
    return sim.sample(theta, gen)


def check_close(name, actual, expected, rtol=1e-12, atol=0.0):
    """numpy.testing.assert_allclose that keeps the evidence on failure.

    On failure both arrays are saved to ARTIFACT_DIR/<name>.npz before the
    AssertionError propagates. Justify rtol and atol at the call site
    (float64 roundoff, discretisation-error estimate, statistical spread).
    """
    actual = np.asarray(actual)
    expected = np.asarray(expected)
    try:
        assert_allclose(actual, expected, rtol=rtol, atol=atol, err_msg=name)
    except AssertionError:
        ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", name)
        path = ARTIFACT_DIR / f"{safe_name}.npz"
        np.savez(path, actual=actual, expected=expected)
        _SAVED_ARTIFACTS.append(path)
        raise


# ---------------------------------------------------------------- checks ---

def test_oracle_01_analytic_signals():
    # Points 1e-6 inside the box. g's slope is at most 18.95, so a and b move by
    # at most 1.9e-5 and the other signals by a few times that: 1e-3 is ample.
    theta = torch.tensor([[1e-6, 1e-6, 0.5], [1.0 - 1e-6] * 3], dtype=torch.float64)
    exact = np.array([[0.0] * 5, [6.0, 6.0, 0.0, 2.0, math.sin(12.0) * math.cos(6.0)]])
    got = toy.signals(theta).numpy()
    at_most("max|f - exact|", float(np.abs(got - exact).max()), 1e-3)
    check_close("oracle_01", got, exact, rtol=0.0, atol=1e-3)


def test_oracle_02_orthonormal_columns():
    # B is stored in float32: entries rounded by up to 6e-8 relative.
    B = toy.Simulator(toy.ToyConfig(), make_gen()).B.double()
    at_most("max|B'B - I|", float((B.T @ B - torch.eye(5, dtype=torch.float64)).abs().max()), 1e-6)


def test_oracle_03_simulator_moments():
    cfg, n, gen = toy.ToyConfig(), 20000, make_gen()
    sim = toy.Simulator(cfg, gen)
    theta = torch.tensor([[0.35, 0.8, 0.2]])
    x = sim.sample(theta.expand(n, 3), gen).double()
    mean = sim.B.double() @ toy.signals(theta.double())[0]
    # five standard errors of a mean of n draws
    at_most("max|mean - Bf|", float((x.mean(0) - mean).abs().max()), 5 * cfg.sigma / math.sqrt(n))
    # five standard errors of a variance, sigma^2 sqrt(2 / n) each: 5 %
    at_most("max|var/sigma^2 - 1|", float((x.var(0) / cfg.sigma ** 2 - 1).abs().max()), 0.05)


def test_oracle_04_probabilities_and_weights():
    gen = make_gen()
    sim = toy.Simulator(toy.ToyConfig(), gen)
    G, err_p, err_z, err_w = math.prod(sim.cfg.grid), 0.0, 0.0, 0.0
    for x in torch.cat([windows(sim, 4, corner, gen) for corner in (True, False)]):
        l_cells = sim._cells_log_lik(sim._project(x))
        err_p = max(err_p, abs(float(torch.softmax(l_cells, 0).sum()) - 1))
        # the same sum through the evidence: sum_c exp(l_c - log Z_grid) / G
        err_z = max(err_z, abs(float(torch.exp(l_cells - sim.log_evidence(x)).sum()) / G - 1))
        theta, _, w = sim.posterior_draws(x, 2000, gen)
        err_w = max(err_w, abs(float(w.sum()) - 1))
        assert bool(((theta > 0) & (theta < 1)).all()), "a draw outside (0, 1)^3"
        assert bool((w >= 0).all()), "a negative weight"
    # 1e-12: float64 roundoff of a (pairwise) sum of 3e5 terms, with a wide margin
    at_most("|sum P - 1|", err_p, 1e-12)
    at_most("|sum exp(l - logZ)/G - 1|", err_z, 1e-12)
    at_most("|sum w - 1|", err_w, 1e-12)


def test_oracle_05_flat_likelihood_limit():
    gen = make_gen()
    sim = toy.Simulator(toy.ToyConfig(sigma=1e4), gen)
    draws = [sim.posterior_draws(x, 256, gen) for x in windows(sim, 8, False, gen)]
    log_p, w = (torch.stack([d[k] for d in draws]) for k in (1, 2))
    kl, entropy = toy.kl_and_entropy(log_p, torch.zeros_like(log_p), w)
    # The noise of 256 draws of l, which varies over the box as 1 / sigma: at most
    # 9.8e-5 over 300 seeds; the bound is three times that (D-361).
    at_most("max|H|", float(np.abs(entropy).max()), 3e-4)
    at_most("max|KL|", float(np.abs(kl).max()), 3e-4)


def test_oracle_06_identities():
    gen = make_gen()
    sim = toy.Simulator(toy.ToyConfig(), gen)
    draws = [sim.posterior_draws(x, 256, gen) for x in windows(sim, 4, False, gen)]
    log_p, w = (torch.stack([d[k] for d in draws]) for k in (1, 2))
    kl_self, entropy = toy.kl_and_entropy(log_p, log_p, w)
    assert_array_equal(kl_self, 0.0)  # log_p - log_p is exactly 0
    note("KL(p, p) = 0 exactly")
    kl_flat, _ = toy.kl_and_entropy(log_p, torch.zeros_like(log_p), w)
    at_most("max|KL + H|", float(np.abs(kl_flat + entropy).max()), 1e-12)  # float64 roundoff


@functools.lru_cache(maxsize=1)
def grid_differences(seed):
    """(sim, {label: (x, d1)}): 32 windows per group and, for each window,
    d1 = log Z_grid on (96, 96, 32) - log Z_grid on (192, 192, 64).
    Cached: the two checks of oracle 7 share it."""
    gen = torch.Generator().manual_seed(seed)
    sim = toy.Simulator(toy.ToyConfig(), gen)
    groups = {}
    for label, corner in (("corner", True), ("prior", False)):
        x = windows(sim, 32, corner, gen)
        groups[label] = x, np.array([sim.log_evidence(v, (96, 96, 32))
                                     - sim.log_evidence(v, (192, 192, 64)) for v in x])
    return sim, groups


def test_oracle_07a_convergence():
    # The midpoint rule is second order: halving the cells divides the difference
    # by 4. Observed 3.97 to 4.43 for the worst window of a group; [3, 6] leaves
    # room for the terms of higher order (D-361).
    # OPEN, reported to the orchestrator: [3, 6] holds at this SEED, not at every
    # seed (prior windows: 6.56 at 2000, 6.15 at 4000; one halving more gives 4.43, 4.33).
    sim, groups = grid_differences(SEED)
    for label, (x, d1) in groups.items():
        worst = int(np.abs(d1).argmax())
        d2 = (sim.log_evidence(x[worst], (192, 192, 64))
              - sim.log_evidence(x[worst], (384, 384, 128)))
        ratio = float(d1[worst]) / d2
        note("%s d1/d2 %.3g/%.3g = %.3f in [3, 6]" % (label, d1[worst], d2, ratio))
        assert 3.0 <= ratio <= 6.0, "%s: d1 / d2 = %r" % (label, ratio)


def test_oracle_07bc_grid_accuracy():
    # Medians and means per seed observed at 7 seeds: medians up to 0.0064 (corner)
    # and 0.0002 (prior), |means| up to 0.0081 and 0.0024; the bounds leave a factor
    # of 2 to 5. The largest |d1| is not bounded: windows near an edge of the box
    # give a heavy tail (D-361).
    _, groups = grid_differences(SEED)
    for label, median_bound, mean_bound in (("corner", 0.015, 0.02), ("prior", 0.001, 0.01)):
        d1 = groups[label][1]
        at_most("median|d1| " + label, float(np.median(np.abs(d1))), median_bound)
        at_most("|mean d1| " + label, abs(float(d1.mean())), mean_bound)
        note("(max|d1| %.3g, not bounded)" % np.abs(d1).max())


def test_oracle_08_two_entropies():
    gen = make_gen()
    sim = toy.Simulator(toy.ToyConfig(), gen)
    G, diff = math.prod(sim.cfg.grid), []
    for x in windows(sim, 12, False, gen):
        _, log_p, w = sim.posterior_draws(x, 4096, gen)
        _, entropy = toy.kl_and_entropy(log_p[None], log_p[None], w[None])
        P = torch.softmax(sim._cells_log_lik(sim._project(x)), 0)
        diff.append(float(entropy[0]) + float(torch.special.xlogy(P, G * P).sum()))
    # Noise of 4,096 draws plus the grid's error; the entry observed at most 0.007
    # for the mean of 12 windows and 0.058 for one window.
    at_most("|mean dH|", abs(float(np.mean(diff))), 0.03)
    at_most("max|dH|", float(np.abs(diff).max()), 0.15)


def test_oracle_09_corner():
    cfg, n = toy.ToyConfig(), 10 ** 6
    mass = (1 - cfg.kappa) ** 2  # 0.003249
    share = float(toy.in_corner(toy.prior_draws(n, make_gen()), cfg).double().mean())
    # five binomial standard errors: 0.00029
    at_most("|share - 0.003249|", abs(share - mass), 5 * math.sqrt(mass * (1 - mass) / n))
    for kappa in (0.943, 0.3, 1.0 - 2.0 ** -23):  # the last leaves one float32 above kappa
        c = toy.ToyConfig(kappa=kappa)
        theta = toy.corner_draws(100000, c, make_gen(1))
        assert bool(toy.in_corner(theta, c).all()), "a corner draw outside, kappa %r" % kappa
        assert bool(((theta > 0) & (theta < 1)).all())
    # uniform on (kappa, 1) x (kappa, 1) x (0, 1): means within 5 standard errors
    u = toy.corner_draws(100000, cfg, make_gen(2)).double()
    u[:, :2] = (u[:, :2] - cfg.kappa) / (1 - cfg.kappa)
    at_most("corner max|mean - 1/2|", float((u.mean(0) - 0.5).abs().max()),
            5 / math.sqrt(12 * 100000))


def test_oracle_10_contract():
    f32, f64, gen = torch.float32, torch.float64, make_gen()
    cfg = toy.ToyConfig()
    assert cfg == toy.ToyConfig(dim_x=16, sigma=0.3, grid=(96, 96, 32), kappa=0.943)
    sim = toy.Simulator(cfg, gen)
    theta = toy.prior_draws(7, gen)
    x = sim.sample(theta, gen)
    draws, log_p, w = sim.posterior_draws(x[0], 50, gen)
    expected = [(sim.B, (16, 5), f32), (theta, (7, 3), f32), (x, (7, 16), f32),
                (toy.corner_draws(7, cfg, gen), (7, 3), f32),
                (toy.signals(theta), (7, 5), f32), (toy.signals(theta.double()), (7, 5), f64),
                (toy.signals(theta.reshape(7, 1, 3)), (7, 1, 5), f32),
                (toy.signals(theta[0]), (5,), f32), (sim.log_lik(theta, x[0]), (7,), f64),
                (draws, (50, 3), f32), (log_p, (50,), f64), (w, (50,), f64)]
    for k, (out, shape, dtype) in enumerate(expected):
        assert tuple(out.shape) == shape and out.dtype == dtype, (k, out.shape, out.dtype)
        assert bool(torch.isfinite(out).all()), k
    flags = toy.in_corner(theta, cfg)
    assert flags.dtype == torch.bool and tuple(flags.shape) == (7,)
    for grid in (None, (8, 9, 10)):
        log_z = sim.log_evidence(x[0], grid)
        assert type(log_z) is float and math.isfinite(log_z)
    for out in toy.kl_and_entropy(log_p[None], log_p[None].numpy(), w[None]):
        assert isinstance(out, np.ndarray) and out.dtype == np.float64 and out.shape == (1,)
    # the clamp: a value that rounds to 0 or 1 in float32 comes back inside
    inside = toy._to_open_box(torch.tensor([0.0, 1e-12, 1.0 - 1e-12], dtype=f64))
    assert inside.tolist() == [2.0 ** -24, 2.0 ** -24, 1.0 - 2.0 ** -24]


def test_oracle_10_determinism():
    def run():
        gen = make_gen()
        cfg = toy.ToyConfig()
        sim = toy.Simulator(cfg, gen)
        theta = torch.cat([toy.prior_draws(3, gen), toy.corner_draws(3, cfg, gen)])
        x = sim.sample(theta, gen)
        kept = theta.clone(), x.clone(), sim.B.clone()
        out = sim.posterior_draws(x[0], 100, gen)
        log_z = torch.tensor([sim.log_evidence(x[1]), sim.log_evidence(x[1], (16, 16, 8))])
        l = sim.log_lik(theta, x[2])
        toy.in_corner(theta, cfg)
        p, q, v = (t[None].clone() for t in (out[1], 2 * out[1], out[2]))
        toy.kl_and_entropy(p, q, v)
        for after, before in zip((theta, x, sim.B, p, q, v),
                                 kept + (out[1][None], 2 * out[1][None], out[2][None])):
            assert torch.equal(after, before), "an input was modified"
        return kept + out + (log_z, l)

    state = torch.random.get_rng_state()
    for a, b in zip(run(), run()):
        assert torch.equal(a, b), "the same seed gave different tensors"
    assert torch.equal(state, torch.random.get_rng_state()), "torch's global generator was used"


def test_oracle_10_refusals():
    nan, inf, gen, cfg = float("nan"), float("inf"), make_gen(), toy.ToyConfig()
    for bad in (dict(dim_x=5), dict(dim_x=16.0), dict(sigma=0.0), dict(sigma=-1.0),
                dict(sigma=nan), dict(sigma=inf), dict(grid=(96, 96)), dict(grid=(96, 0, 32)),
                dict(grid=(96, 96, 32.0)), dict(kappa=0.0), dict(kappa=1.0), dict(kappa=nan)):
        refuses(toy.Simulator, toy.ToyConfig(**bad), gen)
    sim = toy.Simulator(cfg, gen)
    good = torch.full((2, 3), 0.5)
    x = sim.sample(good, gen)[0]
    for value in (0.0, 1.0, -0.1, 1.1, nan, inf):
        bad = good.clone()
        bad[1, 2] = value
        for call in (toy.signals, lambda t: sim.sample(t, gen), lambda t: sim.log_lik(t, x),
                     lambda t: toy.in_corner(t, cfg)):
            refuses(call, bad)
    refuses(toy.signals, torch.full((2, 4), 0.5))
    refuses(toy.signals, torch.tensor(0.5))
    for call in (lambda t: sim.sample(t, gen), lambda t: sim.log_lik(t, x),
                 lambda t: toy.in_corner(t, cfg)):
        refuses(call, good[0])
    x_nan = x.clone()
    x_nan[3] = nan
    for bad in (x[:-1], x[None], x_nan):
        refuses(sim.log_lik, good, bad)
        refuses(sim.log_evidence, bad)
        refuses(sim.posterior_draws, bad, 4, gen)
    refuses(sim.log_evidence, x, (4, 4))
    refuses(sim.log_evidence, x, (4, 4, 0))
    for n in (0, -1, 2.0):
        refuses(sim.posterior_draws, x, n, gen)
        refuses(toy.prior_draws, n, gen)
        refuses(toy.corner_draws, n, cfg, gen)
    refuses(toy.corner_draws, 3, toy.ToyConfig(kappa=1.0 - 1e-12), gen)
    p, w = np.zeros((2, 4)), np.full((2, 4), 0.25)
    toy.kl_and_entropy(p, p, w)
    p_nan, w_off = p.copy(), w.copy()
    p_nan[0, 0], w_off[1, 1] = nan, 0.25 + 1e-8
    for args in ((p, p[:1], w), (p[0], p[0], w[0]), (p, p, w[:, :2]), (p_nan, p, w),
                 (p, p_nan, w), (p, p - inf, w), (p, p, p_nan), (p, p, w_off)):
        refuses(toy.kl_and_entropy, *args)


def test_reference():
    # Extra to the entry: l, log Z_grid, log_p and w re-computed with plain Python
    # loops and math on a tiny grid of three different sizes (an axis mix-up shows).
    grid = (3, 5, 2)
    gen = make_gen()
    sim = toy.Simulator(toy.ToyConfig(dim_x=7, sigma=2.0, grid=grid), gen)
    x = windows(sim, 1, False, gen)[0]
    B, xs = sim.B.double().tolist(), x.double().tolist()

    def l_ref(t):
        a, b = (6 * (math.exp(3 * u) - 1) / (math.exp(3) - 1) for u in t[:2])
        f = (a, b, 1.5 * math.sin(a - b),
             2 * (2 * t[2] - 1) * math.cos(math.pi * (a + b) / 6), math.sin(2 * a) * math.cos(b))
        return -sum((sum(B[i][j] * xs[i] for i in range(7)) - f[j]) ** 2
                    for j in range(5)) / (2 * 2.0 ** 2)

    def log_z_ref(n):
        return math.log(sum(math.exp(l_ref([(i + 0.5) / n[0], (j + 0.5) / n[1], (k + 0.5) / n[2]]))
                            for i in range(n[0]) for j in range(n[1]) for k in range(n[2]))
                        / (n[0] * n[1] * n[2]))

    # 1e-12: float64 roundoff of a few hundred operations
    check_close("log_z_cfg_grid", sim.log_evidence(x), log_z_ref(grid), rtol=0, atol=1e-12)
    check_close("log_z_other_grid", sim.log_evidence(x, (4, 3, 6)), log_z_ref((4, 3, 6)), rtol=0, atol=1e-12)
    theta, log_p, w = sim.posterior_draws(x, 400, gen)
    l_s = np.array([l_ref(t) for t in theta.double().tolist()])
    check_close("log_lik", sim.log_lik(theta, x), l_s, rtol=0, atol=1e-12)
    check_close("log_p", log_p, l_s - log_z_ref(grid), rtol=0, atol=1e-12)
    cell = [[math.floor(u * n) for u, n in zip(t, grid)] for t in theta.double().tolist()]
    l_c = np.array([l_ref([(i + 0.5) / n for i, n in zip(c, grid)]) for c in cell])
    ratio = np.exp(l_s - l_c)
    check_close("weights", w, ratio / ratio.sum(), rtol=1e-11, atol=0)
    note("logZ, l, log_p within 1e-12; w within 1e-11 relative")


# ---------------------------------------------------------------- runner ---

def _environment():
    parts = [f"python {platform.python_version()}"]
    for package in REPORT_PACKAGES:
        try:
            parts.append(f"{package} {importlib.metadata.version(package)}")
        except importlib.metadata.PackageNotFoundError:
            parts.append(f"{package} (not installed)")
    parts.append(platform.platform())
    parts.append(f"seed {SEED}")
    return " | ".join(parts)


def main():
    checks = [(name, obj) for name, obj in globals().items()
              if name.startswith("test_") and callable(obj)]
    print(f"== {Path(__file__).name}")
    print(_environment())

    results = []
    for name, func in checks:
        start = time.perf_counter()
        try:
            func()
            status, detail = "PASS", "; ".join(_NOTES.get(name, []))
        except unittest.SkipTest as exc:
            status, detail = "SKIP", str(exc)
        except NotImplementedError as exc:
            status, detail = "TODO", str(exc)
        except AssertionError as exc:
            status, detail = "FAIL", str(exc)
        except Exception:  # unexpected errors are reported, never hidden
            status, detail = "ERROR", traceback.format_exc()
        results.append((name, status, time.perf_counter() - start, detail))

    width = max([len(name) for name, _, _, _ in results] + [4])
    for name, status, seconds, detail in results:
        lines = detail.strip().splitlines()
        headline = lines[0] if lines else ""
        print(f"{status:<5}  {name:<{width}}  {seconds:8.3f}s  {headline}".rstrip())

    for name, status, _seconds, detail in results:
        if status in ("FAIL", "ERROR"):
            print(f"\n---- {status}: {name}\n{detail.strip()}")

    counts = {s: sum(1 for r in results if r[1] == s)
              for s in ("PASS", "FAIL", "ERROR", "TODO", "SKIP")}
    print("\n-- " + ", ".join(f"{n} {s.lower()}" for s, n in counts.items()))
    for path in _SAVED_ARTIFACTS:
        print(f"-- arrays from a failed comparison: {path}")
    failed = counts["FAIL"] + counts["ERROR"] + counts["TODO"]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
