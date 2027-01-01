"""Spec-derived tests of Block 3 of specs/POSTTRAIN.md (hpc/posttrain/need.py). ASCII, LF only."""
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "hpc" / "posttrain"))
import _ptpath  # noqa: E402,F401
import need  # noqa: E402

LV = [round(0.05 * i, 2) for i in range(1, 20)]


def gap_ref(h, levels=LV):
    return sum(abs(sum(1 for v in h if v <= a) / len(h) - a) for a in levels) / len(levels)


def node(p, b=0.0, n=100, e=0.0, s=0.0):
    return {"n_region": n, "n_bulk": 1000, "gap_region": 0.1, "gap_bulk": 0.02, "null_median": 0.02,
            "null_q95": 0.02 + (s or 0), "excess": e, "sensitivity": s, "bound": b, "p": p}


def test_levels_are_the_decimals_and_shares_on_a_level_count():
    assert isinstance(need.LEVELS, tuple) and list(need.LEVELS) == LV
    # an HPD value is a share i / n_draws: where it equals a level it is covered (<=)
    for n_draws in (20, 40, 100, 1000):
        for i in range(1, 20):
            v = (i * n_draws // 20) / n_draws
            assert need.calibration_gap([v], [LV[i - 1]]) == pytest.approx(1 - LV[i - 1], abs=1e-15)


def test_gap_by_hand_and_against_a_loop():
    assert need.calibration_gap([0.2, 0.6], (0.5,)) == 0.0
    assert need.calibration_gap([0.2, 0.3], (0.25, 0.5)) == pytest.approx(0.375)
    rng = np.random.default_rng(0)
    for n in (1, 7, 300):
        h = np.round(rng.random(n), 2)
        assert need.calibration_gap(h) == pytest.approx(gap_ref(h), abs=1e-14)
    assert need.calibration_gap([0.0]) == pytest.approx(0.5)
    assert need.calibration_gap([1.0]) == pytest.approx(0.5)


def test_null_p_from_the_returned_null_and_against_own_permutations():
    rng = np.random.default_rng(1)
    r, b = rng.random(40) ** (1 / 1.5), rng.random(200)
    p, null = need.null_test(r, b, 1999, np.random.default_rng(2))
    assert null.shape == (1999,) and null.dtype == np.float64 and isinstance(p, float)
    g = gap_ref(r)
    assert p == pytest.approx((1 + np.sum(null >= g - 1e-12)) / 2000, abs=1e-15)
    u = np.concatenate([r, b])
    own = np.array([gap_ref(u[rng.permutation(240)[:40]]) for _ in range(1999)])
    # gaps are discrete (ties): a two-sample KS test is then conservative
    assert stats.ks_2samp(null, own).pvalue > 1e-3


def test_p_bounds_and_ties():
    p, _ = need.null_test(np.ones(50), np.linspace(0, 1, 500), 499, np.random.default_rng(0))
    assert p == pytest.approx(1 / 500)
    p, _ = need.null_test(np.full(50, 0.5), np.full(50, 0.5), 499, np.random.default_rng(0))
    assert p == 1.0  # every set ties with the region


def test_size_with_hpd_values_that_are_shares_of_few_draws():
    rng = np.random.default_rng(3)
    ps = np.array([need.null_test(rng.integers(0, 21, 40) / 20, rng.integers(0, 21, 300) / 20, 199, rng)[0]
                   for _ in range(600)])
    for a in (0.05, 0.2, 0.5):
        assert np.mean(ps <= a) <= a + 3 * math.sqrt(a * (1 - a) / 600)  # validity, three standard errors


def test_partition_limit():
    rng = np.random.default_rng(0)
    r, b = rng.random(2), rng.random(28)  # C(30, 2) = 435 partitions
    with pytest.raises(ValueError):
        need.null_test(r, b, 435, rng)
    p, null = need.null_test(r, b, 434, rng)
    assert null.size == 434 and p >= 1 / 435
    with pytest.raises(ValueError):
        need.null_test(r[:1], rng.random(5000), 199, rng)


def test_node_need_numbers():
    rng = np.random.default_rng(0)
    r, b = rng.random(60) ** 0.5, rng.random(900)
    cfg = need.NeedConfig()
    out = need.node_need(r, b, cfg, np.random.default_rng(7))
    p, null = need.null_test(r, b, 2000, np.random.default_rng(7))
    assert out["p"] == p and out["n_region"] == 60 and out["n_bulk"] == 900
    assert out["gap_region"] == pytest.approx(gap_ref(r)) and out["gap_bulk"] == pytest.approx(gap_ref(b))
    srt = np.sort(null)
    med = (srt[999] + srt[1000]) / 2
    q95 = srt[1899] + 0.05 * (srt[1900] - srt[1899])  # linear rule: position 0.95 * 1999 = 1899.05
    assert out["excess"] == pytest.approx(gap_ref(r) - med) and out["sensitivity"] == pytest.approx(q95 - med)
    assert abs(out["bound"] - (out["gap_region"] + out["sensitivity"] - out["gap_bulk"])) <= 1e-15
    assert set(out) == {"n_region", "n_bulk", "gap_region", "gap_bulk", "null_median", "null_q95", "excess",
                        "sensitivity", "bound", "p"}
    assert need.node_need(r[:30], b, cfg, rng)["p"] is not None  # n_region = n_min is tested
    few = need.node_need(r[:29], b, cfg, rng)
    assert all(few[k] is None for k in ("null_median", "null_q95", "excess", "sensitivity", "bound", "p"))
    assert few["gap_region"] is not None


def test_verdicts_against_scipy_and_boundaries():
    rng = np.random.default_rng(0)
    cfg = need.NeedConfig()
    ps = np.round(rng.random(12) ** 3, 4) + 0.0005
    needs = [node(float(p), 0.03) for p in ps] + [node(None, None, 12, None, None)]
    out = need.verdicts(needs, cfg)
    np.testing.assert_allclose([o["q"] for o in out[:-1]], stats.false_discovery_control(ps), atol=1e-14)
    assert out[-1]["q"] is None and out[-1]["verdict"] == "too few to tell"
    for o in out[:-1]:
        assert o["verdict"] == ("worse than the bulk" if o["q"] < 0.05 else "as the bulk")
    assert "q" not in needs[0]
    one = lambda *a: need.verdicts([node(*a)], cfg)[0]["verdict"]  # noqa: E731
    assert one(0.05, 0.04) == "as the bulk"  # q < alpha is strict
    assert one(0.049, 0.04) == one(0.049, 0.2) == one(0.049, -0.1) == "worse than the bulk"
    assert one(0.5, 0.05) == one(0.5, -0.2) == "as the bulk"  # b <= delta is closed
    assert one(0.5, np.nextafter(0.05, 1)) == "too few to tell"
    assert one(0.5, 0.06, 100, -0.1, 0.0) == "too few to tell"  # revision 01: e + s decided
    assert one(0.5, 0.04, 100, 0.3, 0.3) == "as the bulk"
    assert need.verdicts([], cfg) == []


@pytest.mark.parametrize("alpha,n_null,j_bad", [(0.05, 199, 10), (0.05, 1999, 100), (0.1, 299, 30), (0.3, 199, 60)])
def test_family_limit(alpha, n_null, j_bad):
    """The smallest refused J is alpha (1 + n_null); the untested nodes do not count."""
    cfg = need.NeedConfig(alpha=alpha, n_null=n_null)
    few = [node(None, None, 5, None, None)] * 7
    with pytest.raises(ValueError):
        need.verdicts([node(0.5)] * j_bad + few, cfg)
    out = need.verdicts([node(1 / (1 + n_null))] + [node(1.0)] * (j_bad - 2) + few, cfg)
    assert out[0]["verdict"] == "worse than the bulk"


def brute(z_node, z_pool, donor, k, eligible):
    hits, rad = Counter(), np.empty(z_node.shape[:2])
    rows = np.flatnonzero(eligible)
    for m in range(z_node.shape[0]):
        for w in range(z_node.shape[1]):
            d = np.sqrt(((z_pool[m, rows] - z_node[m, w]) ** 2).sum(1))
            o = np.argsort(d)[:k]
            rad[m, w] = d[o[-1]]
            hits.update(rows[o].tolist())
    best = {}
    for r in sorted(hits):
        d = int(donor[r])
        if d not in best or hits[r] > hits[best[d]]:
            best[d] = r
    rr = sorted(best.values())
    return rr, [hits[r] for r in rr], rad, len(hits)


@pytest.mark.parametrize("seed", range(5))
def test_region_rows_against_brute_force(seed):
    rng = np.random.default_rng(seed)
    unit = lambda a: (a / np.linalg.norm(a, axis=-1, keepdims=True)).astype(np.float32)  # noqa: E731
    z_node, z_pool = unit(rng.normal(size=(3, 9, 4))), unit(rng.normal(size=(3, 150, 4)))
    donor = rng.choice([-5, 3, 7, 10 ** 12, 20, 21, 22, 23, 24, 25] + list(range(100, 130)), 150)
    el = rng.random(150) < 0.7
    keep = (z_node.copy(), z_pool.copy(), donor.copy(), el.copy())
    out = need.region_rows(z_node, z_pool, donor, 5, el)
    rr, hh, rad, nc = brute(z_node.astype(float), z_pool.astype(float), donor, 5, el)
    assert out["rows"].tolist() == rr and out["hits"].tolist() == hh and out["n_candidates"] == nc
    assert out["rows"].dtype == out["hits"].dtype == np.int64 and out["radius"].shape == (3, 9)
    np.testing.assert_allclose(out["radius"], rad, atol=1e-6)
    assert all(np.array_equal(a, b) for a, b in zip(keep, (z_node, z_pool, donor, el)))


def test_refusals():
    rng = np.random.default_rng(0)
    r, b = rng.random(50), rng.random(500)
    nan = float("nan")
    for bad in ([], [nan], [1.1], [-0.1], [[0.5]]):
        for call in (lambda v: need.calibration_gap(v), lambda v: need.null_test(v, b, 199, rng),
                     lambda v: need.null_test(r, v, 199, rng), lambda v: need.node_need(v, b, need.NeedConfig(), rng)):
            with pytest.raises(ValueError):
                call(bad)
    for lv in ((), (0.0, 0.5), (0.5, 1.0), (0.5, 0.5), (0.6, 0.5), (nan,)):
        with pytest.raises(ValueError):
            need.calibration_gap(r, lv)
    for kw in (dict(k=0), dict(k=101), dict(n_null=198), dict(alpha=0.0), dict(alpha=0.51), dict(alpha=nan),
               dict(delta=0.0), dict(delta=0.5), dict(n_min=9), dict(levels=(0.5, 0.4)), dict(n_null=500.0)):
        with pytest.raises(ValueError):
            need.node_need(r, b, need.NeedConfig(**kw), rng)
        with pytest.raises(ValueError):
            need.verdicts([node(0.5)], need.NeedConfig(**kw))
    for n in (0, 2.5, True):
        with pytest.raises(ValueError):
            need.null_test(r, b, n, rng)
    zn, zp, d = rng.normal(size=(1, 2, 3)), rng.normal(size=(1, 20, 3)), np.arange(20)
    bad = [(zn[:, :0], zp, d, 2, None), (zn, zp[:, :, :2], d, 2, None), (zn * nan, zp, d, 2, None),
           (zn, zp * nan, d, 2, None), (zn, zp, d.astype(float), 2, None), (zn, zp, d[:5], 2, None),
           (zn, zp, d, 0, None), (zn, zp, d, 21, None), (zn, zp, d, 2.0, None), (zn, zp, d, 2, np.ones(20)),
           (zn, zp, d, 11, np.arange(20) < 10), (zn[0], zp, d, 2, None)]
    for a in bad:
        with pytest.raises(ValueError):
            need.region_rows(*a)


def own_bound(r, b, n_null, rng):
    """g_R + s - g_B with the null drawn as bin counts (multivariate hypergeometric), not by permuting rows."""
    a = np.array(LV)
    edges = np.concatenate([[-np.inf], a, [np.inf]])
    cr, cb = (np.histogram(-v, bins=-edges[::-1])[0][::-1] for v in (r, b))  # bins (a_l, a_l+1]
    gap = lambda c: np.abs(np.cumsum(c, -1)[..., :-1] / c.sum(-1, keepdims=True) - a).mean(-1)  # noqa: E731
    null = gap(rng.multivariate_hypergeometric(cr + cb, r.size, n_null))
    p = (1 + np.sum(null >= gap(cr) - 1e-12)) / (1 + n_null)
    return gap(cr) + np.quantile(null, 0.95) - np.median(null) - gap(cb), p


def test_the_bound_against_an_own_null():
    """Both bounds use 20,000 draws: the 0.95 quantile's Monte Carlo error is then below 0.0006."""
    rng = np.random.default_rng(5)
    for n_r, n_b, c in ((60, 500, 1.0), (200, 2000, 1.3), (400, 1000, 0.8)):
        r, b = rng.random(n_r) ** (1 / c), rng.random(n_b)
        out = need.node_need(r, b, need.NeedConfig(n_null=20000), rng)
        own, p = own_bound(r, b, 20000, rng)
        assert abs(out["bound"] - own) < 0.003
        assert abs(out["p"] - p) < 0.018  # five standard errors of the difference at p = 0.5


@pytest.mark.parametrize("n,n_b,stated", [(120, 2000, 0.049), (200, 500, 0.064)])
def test_the_stated_rate_of_as_the_bulk_by_the_bulks_size(n, n_b, stated):
    """Sec. 4, the table of amendment 5: a region too wide, truly worse by 0.07, one node, n_null 499.
    400 trials; the stated share and four binomial standard errors of the two runs (400 and 1,000 trials)."""
    lev = np.arange(1, 20) / 20
    lo, hi = 0.05, 0.9999
    for _ in range(60):  # bisection of the population gap, decreasing in c for c < 1
        c = (lo + hi) / 2
        lo, hi = (c, hi) if np.abs(lev - lev ** c).mean() > 0.07 else (lo, c)
    rng = np.random.default_rng(21)
    cfg = need.NeedConfig(n_null=499)
    k = sum(need.verdicts([need.node_need(rng.random(n) ** (1 / c), rng.random(n_b), cfg, rng)], cfg)[0]["verdict"]
            == need.AS_BULK for _ in range(400))
    assert abs(k / 400 - stated) < 4 * np.sqrt(stated * (1 - stated) * (1 / 400 + 1 / 1000))
