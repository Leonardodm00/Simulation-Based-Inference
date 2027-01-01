"""Spec-derived tests of Block 2 of specs/POSTTRAIN.md (hpc/posttrain/toy_net.py). ASCII, LF only."""
import sys
from pathlib import Path

import numpy as np
import pytest
import torch
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "hpc" / "posttrain"))
import _ptpath  # noqa: E402,F401
import toy_net as tn  # noqa: E402

SMALL = dict(dim_x=6, dim_z=4, hidden=32, flow_hidden=32, transforms=2, bins=6)


def gen(s):
    return torch.Generator().manual_seed(s)


def make(seed=0, **kw):
    torch.manual_seed(seed)
    return tn.ToyNet(tn.NetConfig(**{**SMALL, **kw}))


def pairs(n, seed, noise=0.2):
    g = gen(seed)
    th = torch.rand(n, 3, generator=g).clamp(1e-6, 1 - 1e-6)
    x = torch.cat([th, torch.zeros(n, 3)], 1) + noise * torch.randn(n, 6, generator=g)
    return th, x


def test_embed_unit_norm():
    z = make().embed(torch.randn(100, 6, generator=gen(0)))
    assert z.dtype == torch.float32 and z.shape == (100, 4)
    np.testing.assert_allclose(z.detach().norm(dim=1).numpy(), 1, atol=1e-5)


@pytest.mark.parametrize("pad", [0.02, 0.2])
def test_density_integrates_to_one_and_matches_the_draws(pad):
    net = make(1, pad=pad)
    z = net.embed(torch.randn(1, 6, generator=gen(0))).detach()[0]
    k = 64
    ax = -pad + (1 + 2 * pad) * (torch.arange(k) + 0.5) / k
    th = torch.cartesian_prod(ax, ax, ax)
    with torch.no_grad():
        p = net.log_q(th, z.expand(k ** 3, -1)).double().exp() * ((1 + 2 * pad) / k) ** 3
    assert abs(float(p.sum()) - 1) < 0.01  # the entry's oracle 2
    d = net.draw(z, 200000, 3)
    assert d.dtype == torch.float32 and bool((d > -pad).all()) and bool((d < 1 + pad).all())
    # halves and quarters of the box: the draws' share against the density's mass,
    # five binomial standard errors (0.0056) and the grid's 0.002
    mid = 0.5
    for sel in (lambda t: t[:, 0] < mid, lambda t: t[:, 1] < mid, lambda t: t[:, 2] < mid,
                lambda t: (t[:, 0] < mid) & (t[:, 1] > mid), lambda t: (t[:, 1] < mid) & (t[:, 2] < mid)):
        assert abs(float(sel(d).double().mean()) - float(p[sel(th)].sum())) < 0.0076


def test_hpd_against_brute_force():
    net = make(2)
    th, x = pairs(6, 0)
    got = tn.hpd(net, x, th, 20000, 5)
    assert got.dtype == np.float64 and got.shape == (6,)
    with torch.no_grad():
        z = net.embed(x)
        for i in range(6):
            d = net.draw(z[i], 20000, 100 + i)
            ld = net.log_q(d, z[i].expand(20000, -1))
            ref = float((ld >= net.log_q(th[i:i + 1], z[i:i + 1])).double().mean())
            assert abs(got[i] - ref) < 5 * np.sqrt(0.5 / 20000)  # difference of two shares, 5 se at most


def test_hpd_values_are_shares_and_follow_the_seed():
    net = make(2)
    th, x = pairs(700, 0)
    a = tn.hpd(net, x, th, 64, 1)  # 700 * 64 > 32768: more than one pass
    assert np.array_equal(a, tn.hpd(net, x, th, 64, 1)) and not np.array_equal(a, tn.hpd(net, x, th, 64, 2))
    np.testing.assert_array_equal(a * 64, np.round(a * 64))


def test_fit_sel_best_is_the_returned_nets_weighted_loss():
    th, x = pairs(1000, 0)
    ths, xs = pairs(300, 1)
    w = torch.rand(300, generator=gen(3))
    w[:100] = 0
    cfg = tn.FitConfig(batch=100, epochs=3)
    net = make(0)
    out = tn.fit(net, th, x, ths, xs, cfg, gen(4), True, w_sel=w)
    assert set(out) == {"best_epoch", "epochs", "train_last", "sel_best"} and out["epochs"] == 3
    with torch.no_grad():
        nl = -net.log_q(ths, net.embed(xs)).double().numpy()
    ww = w.double().numpy()
    assert abs((ww * nl).sum() / ww.sum() - out["sel_best"]) < 1e-5  # float32 evaluation
    net2 = make(0)  # zero weight = the row dropped; the weights' scale does not matter
    out2 = tn.fit(net2, th, x, ths[100:], xs[100:], cfg, gen(4), True, w_sel=7 * w[100:])
    assert abs(out2["sel_best"] - out["sel_best"]) < 1e-5


def test_patience_and_epochs():
    th, x = pairs(200, 0)
    ths, xs = pairs(50, 1)
    net = make(0)
    out = tn.fit(net, th, x, ths, xs, tn.FitConfig(batch=100, lr=1e-12, epochs=30, patience=4), gen(0), True)
    assert out["epochs"] == 4  # nothing moves: no decrease above 1e-6
    assert out["best_epoch"] >= 0 and isinstance(out["train_last"], float)
    # the smallest training the entry allows: one epoch of one batch of every row
    out = tn.fit(make(0), th, x, ths, xs, tn.FitConfig(batch=200, epochs=1, patience=1), gen(0), True)
    assert out["epochs"] == 1 and [type(out[k]) for k in ("best_epoch", "epochs", "train_last", "sel_best")] \
        == [int, int, float, float] and np.isfinite(out["train_last"])


def test_every_row_at_most_once_per_epoch_and_floor_batches():
    th, x = pairs(230, 0)
    ths, xs = pairs(20, 1)
    net = make(0)
    seen, orig = [], net.log_q

    def spy(t, z):
        if t.shape[0] == 50:
            seen.append(t[:, 0].clone())
        return orig(t, z)
    net.log_q = spy
    tn.fit(net, th, x, ths, xs, tn.FitConfig(batch=50, epochs=2), gen(0), True)
    assert len(seen) == 8  # floor(230 / 50) = 4 per epoch
    e1, e2 = torch.cat(seen[:4]), torch.cat(seen[4:])
    assert len(set(e1.tolist())) == 200 and len(set(e2.tolist())) == 200
    assert not torch.equal(e1, e2)


def test_clipping_reaches_the_step():
    """clip = 1e-20 makes every gradient vanish beside Adam's eps = 1e-8: nothing moves."""
    th, x = pairs(200, 0)
    net = make(0)
    before = [p.detach().clone() for p in net.parameters()]
    orig, after = net.log_q, []
    net.log_q = lambda t, z: (after.append([p.detach().clone() for p in net.parameters()]), orig(t, z))[1]
    tn.fit(net, th, x, th, x, tn.FitConfig(batch=100, epochs=2, clip=1e-20), gen(0), True)
    assert all(torch.allclose(a, b, atol=1e-9) for a, b in zip(before, after[-1]))


def test_encoder_frozen_or_trained():
    th, x = pairs(400, 0)
    for train in (False, True):
        net = make(0)
        enc = [p.detach().clone() for p in net.encoder_parameters()]
        flow = [p.detach().clone() for p in net.flow_parameters()]
        out = tn.fit(net, th, x, th, x, tn.FitConfig(batch=100, epochs=2), gen(0), train)
        assert out["best_epoch"] > 0
        assert all(torch.equal(a, b) for a, b in zip(enc, net.encoder_parameters())) is (not train)
        assert not all(torch.equal(a, b) for a, b in zip(flow, net.flow_parameters()))


def test_the_score_approaches_the_exact_entropy_and_does_not_beat_it():
    """x = (theta, 0) + s eps: the posterior is a product of truncated normals, known."""
    s = 0.2
    th, x = pairs(6000, 0, s)
    ths, xs = pairs(1000, 1, s)
    tht, xt = pairs(4000, 2, s)
    net = make(0, hidden=64, flow_hidden=64)
    tn.fit(net, th, x, ths, xs, tn.FitConfig(batch=200, epochs=25), gen(0), True)
    m = xt[:, :3].double().numpy()
    exact = stats.truncnorm.logpdf(tht.double().numpy(), -m / s, (1 - m) / s, loc=m, scale=s).sum(1)
    with torch.no_grad():
        diff = exact - net.log_q(tht, net.embed(xt)).double().numpy()  # mean = E KL >= 0
    se = diff.std() / np.sqrt(diff.size)
    assert diff.mean() > -4 * se
    assert diff.mean() < 0.35  # about 0.1 is lost to the widened box alone; an untrained net loses > 1


def test_global_generator_seed_and_inputs():
    net = make(0)
    th, x = pairs(20, 0)
    th0, x0 = th.clone(), x.clone()
    z = net.embed(x).detach()
    s = torch.get_rng_state()
    a = net.draw(z[0], 10, 1)
    tn.hpd(net, x, th, 10, 1)
    assert torch.equal(s, torch.get_rng_state())
    assert torch.equal(a, net.draw(z[0], 10, 1)) and not torch.equal(a, net.draw(z[0], 10, 2))
    r = [tn.fit(make(0), th, x, th, x, tn.FitConfig(batch=10, epochs=2), gen(9), True) for _ in range(2)]
    assert r[0] == r[1] and torch.equal(th, th0) and torch.equal(x, x0)


def test_refusals():
    net = make(0)
    th, x = pairs(20, 0)
    z = net.embed(x).detach()
    nan = float("nan")
    cfg = tn.FitConfig(batch=10, epochs=1)
    bad_th = th.clone()
    bad_th[0, 0] = 1.03
    nan_x = x.clone()
    nan_x[0, 0] = nan
    calls = [lambda: net.embed(nan_x), lambda: net.embed(x[:, :5]), lambda: net.log_q(bad_th, z),
             lambda: net.log_q(th[:5], z), lambda: net.log_q(th, z * nan), lambda: net.draw(z, 3, 0),
             lambda: net.draw(z[0], 0, 0), lambda: tn.hpd(net, x, th, 0, 0), lambda: tn.hpd(net, x, bad_th, 5, 0),
             lambda: tn.hpd(net, nan_x, th, 5, 0), lambda: make(0, pad=0.0), lambda: make(0, pad=nan)]

    def f(**k):
        a = dict(theta=th, x=x, theta_sel=th, x_sel=x, cfg=cfg, gen=gen(0), train_encoder=True)
        a.update(k)
        return lambda: tn.fit(net, **a)
    calls += [f(theta=bad_th), f(x=nan_x), f(theta_sel=th[:0], x_sel=x[:0]), f(theta=th[:5]),
              f(cfg=tn.FitConfig(batch=21)), f(cfg=tn.FitConfig(batch=0)), f(w_sel=-torch.ones(20)),
              f(w_sel=torch.zeros(20)), f(w_sel=torch.full((20,), nan)), f(w_sel=torch.ones(19)),
              f(draw_batch=lambda g: torch.zeros(9, dtype=torch.int64)), f(draw_batch=lambda g: torch.zeros(10)),
              f(draw_batch=lambda g: torch.full((10,), 20)), f(draw_batch=lambda g: torch.full((10,), -1))]
    for i, c in enumerate(calls):
        with pytest.raises(ValueError):
            c()
            pytest.fail("call %d was not refused" % i)


NAN, INF = float("nan"), float("inf")
BAD_INT, BAD_POS = (0, -1, 2.5, 2.0, True, None, NAN), (0.0, -1.0, NAN, INF, None, "1")


@pytest.mark.parametrize("field", ["dim_x", "dim_z", "hidden", "flow_hidden", "transforms", "bins", "pad"])
def test_net_config_ranges(field):
    for v in (BAD_POS if field == "pad" else BAD_INT):
        with pytest.raises(ValueError, match=field):
            tn.ToyNet(tn.NetConfig(**{**SMALL, field: v}))


@pytest.mark.parametrize("field", ["batch", "epochs", "patience", "lr", "clip"])
def test_fit_config_ranges(field):
    th, x = pairs(20, 0)
    net = make(0)
    before = [p.detach().clone() for p in net.parameters()]
    for v in (BAD_POS if field in ("lr", "clip") else BAD_INT) + ((21,) if field == "batch" else ()):
        with pytest.raises(ValueError, match=field):
            tn.fit(net, th, x, th, x, tn.FitConfig(**{"batch": 10, "epochs": 1, field: v}), gen(0), True)
    assert all(torch.equal(a, b) for a, b in zip(before, net.parameters()))  # refused before any step


@pytest.mark.parametrize("convert", [lambda t: t.double(), lambda t: t.half(), lambda t: t.numpy(),
                                     lambda t: t.tolist(), lambda t: t.long()])
def test_what_is_not_a_float32_tensor_is_refused_by_name(convert):
    net = make(0)
    th, x = pairs(20, 0)
    z = net.embed(x).detach()
    cfg = tn.FitConfig(batch=10, epochs=1)
    c = convert
    for name, call in (("x", lambda: net.embed(c(x))), ("theta", lambda: net.log_q(c(th), z)),
                       ("z", lambda: net.log_q(th, c(z))), ("z", lambda: net.draw(c(z[0]), 2, 0)),
                       ("x", lambda: tn.hpd(net, c(x), th, 5, 0)), ("theta", lambda: tn.hpd(net, x, c(th), 5, 0)),
                       ("theta", lambda: tn.fit(net, c(th), x, th, x, cfg, gen(0), True)),
                       ("x", lambda: tn.fit(net, th, c(x), th, x, cfg, gen(0), True)),
                       ("theta_sel", lambda: tn.fit(net, th, x, c(th), x, cfg, gen(0), True)),
                       ("x_sel", lambda: tn.fit(net, th, x, th, c(x), cfg, gen(0), True))):
        with pytest.raises(ValueError, match=r"^%s\b" % name):
            call()


@pytest.mark.parametrize("n", [0, -3, 2.5, 2.0, True, None, "3"])
def test_numbers_of_draws_are_ints_of_one_or_more(n):
    net = make(0)
    th, x = pairs(4, 0)
    with pytest.raises(ValueError, match="n must"):
        net.draw(net.embed(x).detach()[0], n, 0)
    with pytest.raises(ValueError, match="n_draws"):
        tn.hpd(net, x, th, n, 0)


def test_numpy_numbers_are_accepted():
    net = make(0)
    assert net.draw(net.embed(pairs(4, 0)[1]).detach()[0], np.int64(3), 0).shape == (3, 3)


# ---- amendment 5: the hook's result, and a training that diverges (PT-TOY-FIT-01) ----

@pytest.mark.parametrize("train", [True, False])
@pytest.mark.parametrize("result", [
    list(range(10)), tuple(range(10)), None, 3, "rows", range(10), np.arange(10), torch.arange(10).float(),
    torch.arange(10).int(), torch.ones(10, dtype=torch.bool), torch.arange(9), torch.arange(10)[None], torch.tensor(3),
    torch.arange(10) + 11, torch.arange(10) - 1])
def test_every_wrong_hook_result_is_a_value_error_naming_it(train, result):
    th, x = pairs(20, 0)
    with pytest.raises(ValueError, match="draw_batch"):
        tn.fit(make(0), th, x, th, x, tn.FitConfig(batch=10, epochs=1), gen(0), train, lambda g: result)


def poison(net, part, call, value, rows):
    """A hook that returns `rows` and, at its call number `call`, sets one weight of `part` to `value`."""
    k = [0]

    def hook(g):
        k[0] += 1
        if k[0] == call:
            with torch.no_grad():
                getattr(net, part)()[-1].view(-1)[0] = value
        return torch.randint(0, rows, (50,), generator=g)
    return hook


def state(net):
    return [p.detach().clone() for p in net.parameters()]


def same(a, b):
    return all(torch.equal(p, q) for p, q in zip(a, b))


@pytest.mark.parametrize("train,part,value", [
    (True, "encoder_parameters", NAN), (True, "encoder_parameters", INF), (True, "flow_parameters", NAN),
    (False, "flow_parameters", NAN), (False, "flow_parameters", INF)])
@pytest.mark.parametrize("call", [1, 3, 9, 12])
def test_divergence_restores_the_best_state_and_names_the_epoch(train, part, value, call):
    """4 batches per epoch. The best state of the epochs completed before is that of a run stopped there
    (the same seeds, the same draws of the hook)."""
    th, x = pairs(200, 0)
    ths, xs = pairs(60, 1)
    done = (call - 1) // 4
    want = make(0)
    if done:
        out = tn.fit(want, th, x, ths, xs, tn.FitConfig(batch=50, epochs=done), gen(5), train,
                     poison(want, part, 0, value, 200))
        assert out["best_epoch"] == done  # the loss still falls: the start state would be told apart
    net = make(0)
    with pytest.raises(RuntimeError, match=r"epoch %d\b" % (done + 1)):
        tn.fit(net, th, x, ths, xs, tn.FitConfig(batch=50, epochs=6), gen(5), train, poison(net, part, call, value, 200))
    assert same(state(net), state(want)) and not net.training
    assert all(bool(torch.isfinite(p).all()) for p in net.parameters())
    out = tn.fit(net, th, x, ths, xs, tn.FitConfig(batch=50, epochs=1), gen(5), train)  # usable afterwards
    assert np.isfinite(out["train_last"])


def test_the_best_state_is_not_the_last_when_the_loss_had_risen():
    """Selection pairs whose x says the opposite of theta: training makes their loss rise, epoch 0 is the best."""
    th, x = pairs(200, 0, 0.05)
    net = make(0)
    start = state(net)
    bad = torch.cat([1 - th, torch.zeros(200, 3)], 1)
    tn.fit(make(0), th, x, th, x, tn.FitConfig(batch=50, epochs=1), gen(0), True)
    with pytest.raises(RuntimeError, match=r"epoch 6\b"):
        tn.fit(net, th, x, th, bad, tn.FitConfig(batch=50, epochs=8, lr=3e-2), gen(5), True,
               poison(net, "flow_parameters", 22, NAN, 200))
    ref = make(0)
    out = tn.fit(ref, th, x, th, bad, tn.FitConfig(batch=50, epochs=5, lr=3e-2), gen(5), True,
                 poison(ref, "flow_parameters", 0, NAN, 200))
    assert out["best_epoch"] < 5 and same(state(net), state(ref))
    assert start is not None


@pytest.mark.parametrize("train", [True, False])
def test_divergence_by_the_learning_rate(train):
    th, x = pairs(200, 0)
    net = make(0)
    start = state(net)
    with pytest.raises(RuntimeError, match=r"epoch 1\b"):
        tn.fit(net, th, x, th, x, tn.FitConfig(batch=50, epochs=3, lr=1e30), gen(0), train)
    assert same(state(net), start) and not net.training


def test_a_nan_selection_loss_with_finite_embeddings_is_no_divergence():
    """The flow spoiled by the one step of the only epoch: the training loss before it was finite."""
    th, x = pairs(200, 0)
    net = make(0)
    start = state(net)
    out = tn.fit(net, th, x, th, x, tn.FitConfig(batch=200, epochs=1, lr=1e30), gen(0), False)
    assert out["best_epoch"] == 0 and out["epochs"] == 1 and same(state(net), start) and not net.training
    assert np.isfinite([out["train_last"], out["sel_best"]]).all()


def test_an_embedding_that_overflows_before_any_training():
    """Joint stage: RuntimeError naming epoch 0. Flow-only stage: ValueError, for a training row when drawn."""
    th, x = pairs(20, 0)
    big = x.clone()
    big[3] = 3e38  # finite float32; h(x) overflows
    net = make(0)
    with torch.no_grad():
        assert not torch.isfinite(net.embed(big)).all()
    start = state(net)
    cfg = tn.FitConfig(batch=10, epochs=2)
    with pytest.raises(RuntimeError, match=r"epoch 0\b"):
        tn.fit(net, th, x, th, big, cfg, gen(0), True)
    assert same(state(net), start) and not net.training
    with pytest.raises(ValueError):
        tn.fit(net, th, x, th, big, cfg, gen(0), False)
    with pytest.raises(RuntimeError, match=r"epoch 1\b"):
        tn.fit(net, th, big, th, x, cfg, gen(0), True)
    assert same(state(net), start)
    with pytest.raises(ValueError):
        tn.fit(net, th, big, th, x, cfg, gen(0), False)
    hook = [0]

    def avoid(g):  # row 3 is never drawn: the training runs
        hook[0] += 1
        return torch.arange(10) + 10
    assert tn.fit(make(0), th, big, th, x, cfg, gen(0), False, avoid)["epochs"] == 2 and hook[0] == 4
