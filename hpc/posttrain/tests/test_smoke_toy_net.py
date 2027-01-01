"""Smoke test for the toy's estimator -- Block 2 in specs/POSTTRAIN.md.

Each check names the oracle (1 to 8) of the Block 2 entry it holds:
    1  test_invariants_norm
    2  test_known_answer
    3  test_reference_jacobian
    4  test_reference_uniform_hpd, test_reference_hpd
    5  test_training_lowers_loss, test_training_stops_and_restores
    6  test_frozen_encoder
    7  test_draw_batch_hook
    8  test_contract, test_determinism
    9  test_edge_cases_hook
    10 test_divergence, test_divergence_after_progress
test_edge_cases, test_edge_cases_configs and test_edge_cases_types hold the
entry's refusals. The inputs are synthetic tensors;
Block 1 (toy.py) is not imported.

Run
    OMP_NUM_THREADS=1 python hpc/posttrain/tests/test_smoke_toy_net.py
        Prints the environment and a PASS / FAIL / ERROR / TODO / SKIP table
        with the measured value and, in brackets, its bound; then the full
        message of every failure. Exit code 1 if any check failed.
    python -m pytest hpc/posttrain/tests/test_smoke_toy_net.py -q

Debug
    A failed check_close() saves both arrays to artifacts/<check name>.npz
    beside this file.

Pure ASCII, LF only.
"""
from __future__ import annotations

import importlib.metadata
import platform
import re
import sys
import time
import traceback
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

import torch
from scipy.stats import kstest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _ptpath  # noqa: E402,F401
import toy_net  # noqa: E402

torch.set_num_threads(1)

SEED = 12345
REPORT_PACKAGES = ("numpy", "scipy", "torch", "zuko")
ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"
_SAVED_ARTIFACTS = []  # files written by check_close during this run
_NOTES = []  # measured values of the running check, see report()
_TRAINED = {}  # the shared training, see trained_net()


# --------------------------------------------------------------- helpers ---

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


def report(text):
    """Keep a measured value, printed beside the check's row of the table."""
    _NOTES.append(text)


def make_net(seed, **sizes):
    """An untrained net; the weights come from torch's global generator."""
    torch.manual_seed(seed)
    return toy_net.ToyNet(toy_net.NetConfig(**sizes))


def synthetic_pairs(n, seed):
    """Pairs whose window carries theta: x = A theta + 0.1 eps, A fixed; float32."""
    gen = torch.Generator().manual_seed(seed)
    mix = 2.0 * torch.randn(16, 3, generator=torch.Generator().manual_seed(99))
    theta = torch.rand(n, 3, generator=gen).clamp(1e-6, 1.0 - 1e-6)
    return theta, (theta - 0.5) @ mix.T + 0.1 * torch.randn(n, 16, generator=gen)


def flow_logit(theta, pad):
    """u(theta) written independently of the module, by torch.logit."""
    return torch.logit((theta + pad) / (1.0 + 2.0 * pad))


def selection_loss(net, theta, x, w=None):
    """The (weighted) mean of - log q, recomputed from the public API."""
    with torch.no_grad():
        nll = -net.log_q(theta, net.embed(x)).double().numpy()
    return float(np.average(nll, weights=w))


def refusal(call):
    """The message of the ValueError `call` raises; None if it returns. Any other
    exception propagates."""
    try:
        call()
    except ValueError as exc:
        return str(exc)
    return None


def trained_net():
    """One small joint training shared by oracles 4 and 5 (made once)."""
    if not _TRAINED:
        net = make_net(3)
        theta, x = synthetic_pairs(4096, 1)
        theta_sel, x_sel = synthetic_pairs(1024, 2)
        at_start = selection_loss(net, theta_sel, x_sel)
        out = toy_net.fit(net, theta, x, theta_sel, x_sel, toy_net.FitConfig(epochs=3),
                          torch.Generator().manual_seed(4), train_encoder=True)
        _TRAINED.update(net=net, out=out, at_start=at_start,
                        theta_sel=theta_sel, x_sel=x_sel)
    return _TRAINED


# ---------------------------------------------------------------- checks ---

def test_known_answer():
    """Oracle 2: q(. | z) integrates to 1 over the widened box."""
    net = make_net(0)
    pad, k = net.cfg.pad, 64
    mid = -pad + (1.0 + 2.0 * pad) * (torch.arange(k) + 0.5) / k
    grid = torch.cartesian_prod(mid, mid, mid)
    cell = ((1.0 + 2.0 * pad) / k) ** 3
    z = net.embed(torch.randn(4, 16, generator=torch.Generator().manual_seed(5)))
    with torch.no_grad():
        mass = [float(net.log_q(grid, zi.expand(len(grid), -1)).double().exp().sum()) * cell
                for zi in z]
    report("mass %.5f to %.5f (1 +- 0.01)" % (min(mass), max(mass)))
    # 0.01: the midpoint error of a smooth density on cells of side 1/64 (the
    # entry observed at most 4e-4), far below any missing term of the change of
    # variables (3 log(1.04) alone is 12 %).
    check_close("oracle_2_mass", mass, np.ones(4), rtol=0.0, atol=0.01)


def test_reference_jacobian():
    """Oracle 3: the change of variables against autograd's Jacobian."""
    net = make_net(1)
    pad = net.cfg.pad
    gen = torch.Generator().manual_seed(6)
    theta = -pad + (1.0 + 2.0 * pad) * torch.rand(16, 3, generator=gen)
    z = net.embed(torch.randn(16, 16, generator=gen))
    with torch.no_grad():
        got = net.log_q(theta, z) - net.flow(z).log_prob(flow_logit(theta, pad))
    want = [float(torch.linalg.slogdet(torch.autograd.functional.jacobian(
        lambda t: flow_logit(t, pad), row))[1]) for row in theta.double()]
    err = np.abs(got.double().numpy() - want).max()
    report("max error %.1e (<= 1e-4)" % err)
    # 1e-4: float32 log densities of size ~10 carry ~1e-6 each, and the two
    # float32 routes to u differ by a few ulp.
    check_close("oracle_3_logdet", got.double().numpy(), want, rtol=0.0, atol=1e-4)


def test_reference_hpd():
    """Oracle 4, added: hpd against a row-by-row loop on a TRAINED net, whose
    posteriors differ between rows, so draws paired with a wrong row would show."""
    net = trained_net()["net"]
    theta, x = synthetic_pairs(30, 8)
    m = 1000
    got = toy_net.hpd(net, x, theta, m, seed=9)
    want = np.empty(30)
    with torch.no_grad():
        z = net.embed(x)
        for i in range(30):
            draws = net.draw(z[i], m, seed=1000 + i)
            log_q = net.log_q(draws, z[i].expand(m, -1))
            want[i] = float((log_q >= net.log_q(theta[i:i + 1], z[i:i + 1])).double().mean())
    err = np.abs(got - want).max()
    report("max difference %.4f (<= 0.112)" % err)
    # Two independent shares of m draws differ with a standard deviation of at
    # most sqrt(2 * 0.25 / m) = 0.0224; 0.112 is five of them.
    check_close("oracle_4_hpd_loop", got, want, rtol=0.0, atol=0.112)


def test_reference_uniform_hpd():
    """Oracle 4: theta_i ~ q(. | z_i) gives uniform HPD values; no clipping."""
    net = make_net(0)
    pad = net.cfg.pad
    x = torch.randn(2000, 16, generator=torch.Generator().manual_seed(10))
    with torch.no_grad():
        z = net.embed(x)
    theta = torch.cat([net.draw(zi, 1, seed=10000 + i) for i, zi in enumerate(z)])
    p = kstest(toy_net.hpd(net, x, theta, 256, seed=11), "uniform").pvalue
    outside = 0
    for s in range(20):  # 20 x 25,000 draws, in parts to bound the memory
        draws = net.draw(z[s], 25000, seed=20 + s)
        assert bool(((draws > -pad) & (draws < 1.0 + pad)).all()), "draw outside the widened box"
        outside += int(((draws <= 0.0) | (draws >= 1.0)).any(dim=1).sum())
    assert bool(((theta > -pad) & (theta < 1.0 + pad)).all())
    report("KS p %.3f (> 0.001); %d of 500000 outside the unit box (>= 1)" % (p, outside))
    # p > 0.001: a correct module fails for one seed in a thousand; the seed is fixed.
    assert p > 0.001, "HPD values not uniform: KS p = %g" % p
    # Hundreds are expected, so a count of 0 means that the draws were clipped.
    assert outside >= 1, "no draw outside (0, 1)^3: clipped?"


def test_convergence():
    raise unittest.SkipTest("no discretisation in this block: no order to observe")


def test_invariants_norm():
    """Oracle 1: the embedding lies on the unit sphere."""
    x = 10.0 * torch.randn(1000, 16, generator=torch.Generator().manual_seed(12))
    with torch.no_grad():
        norms = make_net(2).embed(x).double().norm(dim=1).numpy()
    report("max |norm - 1| %.1e (<= 1e-5)" % np.abs(norms - 1.0).max())
    # 1e-5: float32 roundoff of an 8-term norm and a division is ~1e-7.
    check_close("oracle_1_norm", norms, np.ones(1000), rtol=0.0, atol=1e-5)


def test_training_lowers_loss():
    """Oracle 5: three epochs lower the selection loss; the best state is kept."""
    run = trained_net()
    out = run["out"]
    err = abs(selection_loss(run["net"], run["theta_sel"], run["x_sel"]) - out["sel_best"])
    report("selection loss %.3f -> %.3f; recomputed within %.1e (<= 1e-6)"
           % (run["at_start"], out["sel_best"], err))
    assert out["sel_best"] < run["at_start"]
    assert out["epochs"] == 3 and 1 <= out["best_epoch"] <= 3, out
    assert not run["net"].training
    # 1e-6: the same forward pass on the same state; only the average is redone.
    assert err <= 1e-6, err


def test_training_stops_and_restores():
    """Oracle 5, added: best state, patience and w_sel (PT-TOY-FIT-01)."""
    theta, x = synthetic_pairs(512, 13)
    theta_sel, x_sel = synthetic_pairs(200, 14)
    # A tenth of the selection thetas are exchanged between windows: the loss
    # first falls, then rises as the flow sharpens, so the patience runs out.
    theta_sel[:20] = theta_sel[:20].flip(0)
    w = np.random.default_rng(SEED).uniform(0.0, 3.0, 200)
    net = make_net(4)
    cfg = toy_net.FitConfig(batch=64, epochs=40, patience=3, lr=3e-3)
    out = toy_net.fit(net, theta, x, theta_sel, x_sel, cfg, torch.Generator().manual_seed(15),
                      train_encoder=True, w_sel=torch.as_tensor(w))
    err = abs(selection_loss(net, theta_sel, x_sel, w) - out["sel_best"])
    report("best epoch %d, stopped after %d; weighted loss within %.1e (<= 1e-6)"
           % (out["best_epoch"], out["epochs"], err))
    assert out["best_epoch"] >= 1, out
    assert out["epochs"] == out["best_epoch"] + cfg.patience < cfg.epochs, out
    assert err <= 1e-6, err  # as in oracle 5: one forward pass, one average


def test_frozen_encoder():
    """Oracle 6: train_encoder False moves the flow alone."""
    net = make_net(5)
    theta, x = synthetic_pairs(1024, 16)
    theta_sel, x_sel = synthetic_pairs(256, 17)
    enc = [p.detach().clone() for p in net.encoder_parameters()]
    flow = [p.detach().clone() for p in net.flow_parameters()]
    assert len(enc) + len(flow) == len(list(net.parameters()))
    out = toy_net.fit(net, theta, x, theta_sel, x_sel, toy_net.FitConfig(epochs=2, lr=3e-4),
                      torch.Generator().manual_seed(18), train_encoder=False)
    moved_enc = sum(not torch.equal(a, b) for a, b in zip(enc, net.encoder_parameters()))
    moved_flow = sum(not torch.equal(a, b) for a, b in zip(flow, net.flow_parameters()))
    report("encoder tensors changed %d (0), flow %d of %d (>= 1), best epoch %d"
           % (moved_enc, moved_flow, len(flow), out["best_epoch"]))
    assert moved_enc == 0 and moved_flow >= 1


def test_draw_batch_hook():
    """Oracle 7: the hook alone chooses the training rows."""
    n, batch, epochs = 700, 64, 2
    theta, x = synthetic_pairs(n, 19)
    theta[:, 0] = (torch.arange(n) + 0.5) / n  # the row's index, readable from theta
    theta_sel, x_sel = synthetic_pairs(100, 20)
    cfg = toy_net.FitConfig(batch=batch, epochs=epochs, patience=epochs)
    subset = torch.arange(0, n, 7)

    def run(hook):
        net, seen = make_net(6), []
        inner = net.log_q

        def recording(t, z):
            if not torch.equal(t, theta_sel):
                seen.append(torch.round(t[:, 0] * n - 0.5).long())
            return inner(t, z)

        net.log_q = recording
        toy_net.fit(net, theta, x, theta_sel, x_sel, cfg, torch.Generator().manual_seed(21),
                    train_encoder=True, draw_batch=hook)
        return seen

    calls = []

    def hook(gen):
        rows = subset[torch.randint(len(subset), (batch,), generator=gen)]
        calls.append(rows)
        return rows

    seen = run(hook)
    per_epoch = n // batch
    report("hook calls %d (%d)" % (len(calls), epochs * per_epoch))
    assert len(calls) == len(seen) == epochs * per_epoch
    assert all(torch.equal(a, b) for a, b in zip(calls, seen)), "rows other than the hook's"
    assert set(torch.cat(seen).tolist()) <= set(subset.tolist())
    # Without the hook: the consecutive batches of one fresh permutation per epoch.
    gen = torch.Generator().manual_seed(21)
    want = [torch.randperm(n, generator=gen)[:per_epoch * batch] for _ in range(epochs)]
    assert torch.equal(torch.cat(run(None)), torch.cat(want)), "not the permutation's batches"


def test_contract():
    """Oracle 8: shapes, dtypes, finiteness, inputs and global generator untouched."""
    net = make_net(7)
    theta, x = synthetic_pairs(300, 22)
    kept = theta.clone(), x.clone()
    z = net.embed(x)
    log_q = net.log_q(theta, z)
    assert z.shape == (300, 8) and z.dtype == torch.float32 and z.requires_grad
    assert log_q.shape == (300,) and log_q.dtype == torch.float32 and log_q.requires_grad
    z0 = z[0].detach()
    state = torch.random.get_rng_state()
    draws = net.draw(z0, 7, seed=23)
    values = toy_net.hpd(net, x, theta, 200, seed=24)  # 300 rows: more than one chunk
    assert torch.equal(state, torch.random.get_rng_state()), "global generator moved"
    assert draws.shape == (7, 3) and draws.dtype == torch.float32 and not draws.requires_grad
    assert values.shape == (300,) and values.dtype == np.float64
    assert values.min() >= 0.0 and values.max() <= 1.0
    for out in (z, log_q, draws, torch.as_tensor(values)):
        assert bool(torch.isfinite(out).all())
    cfg = toy_net.FitConfig(batch=100, epochs=1)
    got = toy_net.fit(net, theta, x, theta, x, cfg, torch.Generator().manual_seed(25), True)
    assert [type(got[k]) for k in ("best_epoch", "epochs", "train_last", "sel_best")] \
        == [int, int, float, float] and len(got) == 4, got
    assert torch.equal(theta, kept[0]) and torch.equal(x, kept[1]), "input modified"


def test_determinism():
    """Oracle 8: the same seeds on one thread give identical results."""
    theta, x = synthetic_pairs(512, 26)
    theta_sel, x_sel = synthetic_pairs(128, 27)

    def run():
        net = make_net(8)
        out = toy_net.fit(net, theta, x, theta_sel, x_sel, toy_net.FitConfig(batch=64, epochs=2),
                          torch.Generator().manual_seed(28), train_encoder=True)
        z0 = net.embed(x[:1])[0].detach()
        return (out, list(net.state_dict().values()), net.draw(z0, 50, seed=29),
                toy_net.hpd(net, x, theta, 64, seed=30), net.draw(z0, 50, seed=31))

    a, b = run(), run()
    assert a[0] == b[0], (a[0], b[0])
    assert all(torch.equal(p, q) for p, q in zip(a[1], b[1])), "states differ"
    assert torch.equal(a[2], b[2])
    assert_array_equal(a[3], b[3])
    assert not torch.equal(a[2], a[4]), "the seed of draw has no effect"


def test_edge_cases():
    """The refusals of the entry's Outputs and of fit's docstring: ValueError."""
    net = make_net(9)
    theta, x = synthetic_pairs(64, 32)
    z = net.embed(x).detach()
    pad = net.cfg.pad
    cfg, gen = toy_net.FitConfig(batch=32, epochs=1), torch.Generator()

    def spoiled(a, value):
        b = a.clone()
        b[3, 1] = value
        return b

    def fit(t=theta, c=x, ts=theta, cs=x, conf=cfg, **kw):
        return toy_net.fit(net, t, c, ts, cs, conf, gen, True, **kw)

    nan, inf = float("nan"), float("inf")
    bad_weight = torch.ones(64)
    bad_weight[0] = -1.0
    refused = [
        lambda: toy_net.ToyNet(toy_net.NetConfig(pad=0.0)),
        lambda: toy_net.ToyNet(toy_net.NetConfig(pad=-0.1)),
        lambda: net.embed(x[:, :15]), lambda: net.embed(x[0]),
        lambda: net.embed(spoiled(x, nan)),
        lambda: net.log_q(theta[:5], z[:1]), lambda: net.log_q(theta[:, :2], z),
        lambda: net.log_q(theta, z[:, :7]),
        lambda: net.log_q(theta, spoiled(z, inf)), lambda: net.log_q(spoiled(theta, nan), z),
        lambda: net.log_q(spoiled(theta, -pad), z), lambda: net.log_q(spoiled(theta, 1 + pad), z),
        lambda: net.log_q(spoiled(theta, 1.5), z),
        lambda: net.draw(z, 3, seed=0), lambda: net.draw(z[0], 0, seed=0),
        lambda: net.draw(z[0, :7], 3, seed=0), lambda: net.draw(z[0] * nan, 3, seed=0),
        lambda: toy_net.hpd(net, x[:5], theta, 8, 0), lambda: toy_net.hpd(net, x, theta, 0, 0),
        lambda: toy_net.hpd(net, x, spoiled(theta, 2.0), 8, 0),
        lambda: fit(t=theta[:5]), lambda: fit(ts=theta[:5]), lambda: fit(t=spoiled(theta, 1.5)),
        lambda: fit(conf=toy_net.FitConfig(batch=65)),
        lambda: fit(w_sel=torch.zeros(64)), lambda: fit(w_sel=bad_weight),
        lambda: fit(w_sel=torch.ones(63)),
        lambda: fit(draw_batch=lambda g: torch.arange(31)),
        lambda: fit(draw_batch=lambda g: torch.arange(32) + 40),
    ]
    for i, call in enumerate(refused):
        assert refusal(call) is not None, "refusal %d did not raise ValueError" % i
    # Just inside both edges (1e-6 from them) the density is finite.
    near = torch.tensor([[-pad + 1e-6, 0.5, 1.0 + pad - 1e-6]])
    assert bool(torch.isfinite(net.log_q(near, z[:1])).all())
    report("%d refusals (%d)" % (len(refused), len(refused)))


def test_edge_cases_configs():
    """Amendment 4, F4: a field outside its range raises ValueError naming it;
    the smallest allowed configs build, train and give HPD values."""
    theta, x = synthetic_pairs(64, 33)
    net, nan, inf = make_net(10), float("nan"), float("inf")
    sizes = ("dim_x", "dim_z", "hidden", "flow_hidden", "transforms", "bins")
    net_cases = [(f, v) for f in sizes for v in (0, -1, 2.0, True)]
    net_cases += [("pad", v) for v in (0.0, -0.1, nan, inf, True)]
    fit_cases = [(f, v) for f in ("batch", "epochs", "patience") for v in (0, -1, 2.0, True)]
    fit_cases += [("batch", 65)] + [("lr", v) for v in (0.0, -1e-3, nan, inf, True)]
    fit_cases += [("clip", v) for v in (-5.0, 0.0, nan, inf, True)]
    before = [p.detach().clone() for p in net.parameters()]

    def fit(field, value):
        cfg = toy_net.FitConfig(**{"batch": 32, "epochs": 1, field: value})
        return toy_net.fit(net, theta, x, theta, x, cfg, torch.Generator(), True)

    for field, value in net_cases:
        said = refusal(lambda: toy_net.ToyNet(toy_net.NetConfig(**{field: value})))
        assert said is not None and said.startswith(field + " "), (field, value, said)
    for field, value in fit_cases:
        said = refusal(lambda: fit(field, value))
        assert said is not None and said.startswith(field + " "), (field, value, said)
    assert all(torch.equal(a, b) for a, b in zip(before, net.parameters())), "trained"

    small = make_net(11, dim_x=1, dim_z=1, hidden=1, flow_hidden=1, transforms=1, bins=1)
    cfg = toy_net.FitConfig(batch=1, epochs=1, patience=1)
    out = toy_net.fit(small, theta, x[:, :1], theta, x[:, :1], cfg,
                      torch.Generator().manual_seed(34), True)
    assert out["epochs"] == 1 and np.isfinite(out["sel_best"]), out
    assert np.isfinite(toy_net.hpd(small, x[:, :1], theta, 1, 35)).all()
    report("%d NetConfig and %d FitConfig refusals, each naming its field"
           % (len(net_cases), len(fit_cases)))


def test_edge_cases_types():
    """Amendment 4, F5: only float32 tensors and int counts, else ValueError
    naming the argument."""
    net = make_net(12)
    theta, x = synthetic_pairs(64, 36)
    z = net.embed(x).detach()
    cfg = toy_net.FitConfig(batch=32, epochs=1)

    def fit(**kw):
        a = dict({"theta": theta, "x": x, "theta_sel": theta, "x_sel": x}, **kw)
        return toy_net.fit(net, a["theta"], a["x"], a["theta_sel"], a["x_sel"], cfg,
                           torch.Generator(), True)

    cases = []
    for bad in (torch.Tensor.double, torch.Tensor.numpy):
        cases += [
            ("x", lambda bad=bad: net.embed(bad(x))),
            ("theta", lambda bad=bad: net.log_q(bad(theta), z)),
            ("z", lambda bad=bad: net.log_q(theta, bad(z))),
            ("z", lambda bad=bad: net.draw(bad(z[0]), 3, seed=0)),
            ("x", lambda bad=bad: toy_net.hpd(net, bad(x), theta, 8, 0)),
            ("theta", lambda bad=bad: toy_net.hpd(net, x, bad(theta), 8, 0)),
            ("theta", lambda bad=bad: fit(theta=bad(theta))),
            ("x", lambda bad=bad: fit(x=bad(x))),
            ("theta_sel", lambda bad=bad: fit(theta_sel=bad(theta))),
            ("x_sel", lambda bad=bad: fit(x_sel=bad(x)))]
    for count in (3.0, True, 0, -1, "3"):
        cases += [("n", lambda count=count: net.draw(z[0], count, seed=0)),
                  ("n_draws", lambda count=count: toy_net.hpd(net, x, theta, count, 0))]
    for i, (name, call) in enumerate(cases):
        said = refusal(call)
        assert said is not None and said.startswith(name + " "), (i, name, said)
    report("%d refusals, each naming its argument" % len(cases))


def test_edge_cases_hook():
    """Oracle 9: a hook's result that is not an int64 torch tensor (batch,) within
    0 to n - 1 raises ValueError naming draw_batch."""
    net = make_net(13)
    theta, x = synthetic_pairs(64, 37)
    results = [list(range(32)), None, np.arange(32), torch.arange(32).float(),
               torch.arange(31), torch.arange(32) + 40, torch.arange(32) - 1]
    for train_encoder in (True, False):
        for i, rows in enumerate(results):
            said = refusal(lambda: toy_net.fit(
                net, theta, x, theta, x, toy_net.FitConfig(batch=32, epochs=1),
                torch.Generator(), train_encoder, draw_batch=lambda gen: rows))
            assert said is not None and said.startswith("draw_batch "), (i, said)
    report("%d results refused, in both stages" % len(results))


def diverging_fit(net, pairs, cfg, train_encoder, draw_batch=None):
    """The message of the RuntimeError a fit must raise."""
    theta, x, theta_sel, x_sel = pairs
    try:
        out = toy_net.fit(net, theta, x, theta_sel, x_sel, cfg,
                          torch.Generator().manual_seed(40), train_encoder, draw_batch)
    except RuntimeError as exc:
        return str(exc)
    raise AssertionError("no RuntimeError, fit returned %s" % (out,))


def check_state(net, want):
    """The net holds `want` bit for bit, finite, and is in eval mode."""
    got = list(net.parameters())
    assert all(bool(torch.isfinite(p).all()) for p in got), "non-finite parameter left"
    assert len(got) == len(want) and all(torch.equal(a, b) for a, b in zip(got, want))
    assert not net.training


def test_divergence():
    """Oracle 10: lr = 1e30 diverges in the first epoch, in both stages; the net
    is left as it was before training."""
    pairs = synthetic_pairs(256, 38) + synthetic_pairs(64, 39)
    # (train_encoder, batch, what is found not finite). With one batch per epoch
    # the joint stage meets the selection rows' embeddings first.
    cases = [(True, 64, "an embedding"), (True, 256, "an embedding"),
             (False, 64, "a batch's training loss")]
    for train_encoder, batch, what in cases:
        net = make_net(14)
        start = [p.detach().clone() for p in net.parameters()]
        said = diverging_fit(net, pairs, toy_net.FitConfig(batch=batch, lr=1e30), train_encoder)
        assert "epoch 1: " + what in said, said
        check_state(net, start)
    report("%d fits raised RuntimeError in epoch 1, start state restored" % len(cases))


def test_divergence_after_progress():
    """Oracle 10: a divergence in epoch 3, made by a hook that spoils one weight,
    leaves the best state of epochs 0 to 2, known from a run stopped there. A NaN
    selection loss with finite embeddings is no divergence."""
    pairs = synthetic_pairs(256, 38) + synthetic_pairs(64, 39)
    n, batch = 256, 64

    def hook_spoiling(net, call, part):
        calls = []

        def hook(gen):
            calls.append(1)
            if len(calls) == call:
                with torch.no_grad():
                    getattr(net, part)()[0].fill_(float("nan"))
            return torch.randint(n, (batch,), generator=gen)
        return hook

    for train_encoder, part, what in ((True, "encoder_parameters", "an embedding"),
                                      (True, "flow_parameters", "a batch's training loss"),
                                      (False, "flow_parameters", "a batch's training loss")):
        net = make_net(15)
        out = toy_net.fit(net, *pairs, toy_net.FitConfig(batch=batch, epochs=2),
                          torch.Generator().manual_seed(40), train_encoder,
                          hook_spoiling(net, 0, part))
        assert out["best_epoch"] >= 1, out  # else the start state would do as well
        want = [p.detach().clone() for p in net.parameters()]
        net = make_net(15)
        said = diverging_fit(net, pairs, toy_net.FitConfig(batch=batch, epochs=5), train_encoder,
                             hook_spoiling(net, 2 * (n // batch) + 2, part))
        assert "epoch 3: " + what in said, said
        check_state(net, want)

    # One flow-only step at lr = 1e30: the training loss was finite before it, the
    # selection loss after it is NaN; fit returns with the start state.
    net = make_net(15)
    start = [p.detach().clone() for p in net.parameters()]
    out = toy_net.fit(net, *pairs, toy_net.FitConfig(batch=n, lr=1e30, epochs=1),
                      torch.Generator().manual_seed(40), False)
    assert out["best_epoch"] == 0 and out["epochs"] == 1, out
    assert np.isfinite([out["train_last"], out["sel_best"]]).all(), out
    check_state(net, start)
    report("3 fits raised in epoch 3, best state of epochs 0 to 2 restored")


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
        _NOTES.clear()
        start = time.perf_counter()
        try:
            func()
            status, detail = "PASS", "; ".join(_NOTES)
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
