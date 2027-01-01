"""Smoke test for the rule of need -- Block 3 in specs/POSTTRAIN.md.

Every test oracle of the block's entry, under its number there:
    test_oracle_01_gap_known_answer       every HPD value 0.5: g = 5 / 19
    test_oracle_02_gap_population_limit   HPD = u^(1 / 2.5), 200,000 rows
    test_oracle_03_gap_reference          against ev_metrics.coverage_curve
    test_oracle_04_size                   share of p <= 0.05, calibrated region
    test_oracle_05_power                  the same, overconfident region
    test_oracle_06_region_brute_force     region_rows against numpy argsort
    test_oracle_07_verdicts               the verdicts and the adjusted p-values
    test_oracle_08_invariance             the order of the rows does not matter
    test_oracle_09_refusals               ValueError naming the argument
    test_oracle_10_contract_determinism   types, ranges, seeds, inputs untouched
    test_oracle_11_as_the_bulk            how often "as the bulk" is said, rightly and wrongly
    test_convergence                      skipped: nothing is discretised

Inputs are built here (simulated HPD values, random embeddings): no other
block's code is imported.

Run
    python3 hpc/posttrain/tests/test_smoke_need.py
        Prints the environment and a PASS / FAIL / ERROR / TODO / SKIP table
        with the measured values, then the full message of every failure.
        Exit code 1 if any check failed, errored or is still TODO.
    python3 -m pytest hpc/posttrain/tests/test_smoke_need.py -q
        The same checks through pytest.

Debug
    A failed check_close() saves both arrays to
        hpc/posttrain/tests/artifacts/<check name>.npz

Pure ASCII, LF only.
"""
from __future__ import annotations

import copy
import importlib.metadata
import platform
import re
import sys
import time
import traceback
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal  # noqa: F401
from scipy.optimize import brentq

POSTTRAIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(POSTTRAIN))
import _ptpath  # noqa: E402,F401
import need  # noqa: E402

SEED = 12345
REPORT_PACKAGES = ("numpy", "scipy", "scikit-learn")
ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"
_SAVED_ARTIFACTS = []  # files written by check_close during this run
_MEASURED = []  # what the running check measured, for the table


# --------------------------------------------------------------- helpers ---

def make_rng(seed: int = SEED) -> np.random.Generator:
    """Fresh generator, to be passed explicitly to the code under test."""
    return np.random.default_rng(seed)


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


def measured(text, *values):
    """Note a measured value beside its bound, for the summary table."""
    _MEASURED.append(text % values)


def must_raise(argument, func, *args, **kwargs):
    """func(*args, **kwargs) raises ValueError whose message names the argument."""
    try:
        func(*args, **kwargs)
    except ValueError as exc:
        assert re.search(r"\b%s\b" % argument, str(exc)), f"{argument} not named in: {exc}"
        return
    raise AssertionError(f"{func.__name__} accepted a bad {argument}")


def overconfident(rng, n, b=2.5):
    """HPD values u^(1 / b), b > 1: coverage c(a) = a^b < a, the flow too narrow."""
    return rng.random(n) ** (1.0 / b)


def population_gap(b):
    """The gap of infinitely many values u^(1 / b): the mean over the levels of |a^b - a|."""
    a = np.arange(1, 20) / 20.0
    return float(np.mean(np.abs(a ** b - a)))


def share_of_small_p(draw_region, n_region, n_trials, rng):
    """The share of trials with p <= 0.05, the bulk 1,000 uniform values, n_null = 199."""
    p = [need.null_test(draw_region(rng, n_region), rng.random(1000), 199, rng)[0]
         for _ in range(n_trials)]
    return float(np.mean(np.asarray(p) <= 0.05))


# ---------------------------------------------------------------- checks ---

def test_oracle_01_gap_known_answer():
    gap = need.calibration_gap(np.full(7, 0.5))
    # float64 roundoff of a mean of 19 terms of order 1: 1e-12 is ample
    check_close("oracle_01", gap, 5.0 / 19.0, rtol=0.0, atol=1e-12)
    # the same by hand on two values and two levels: |1/2 - 0.3| and |1/2 - 0.6|
    check_close("oracle_01_hand", need.calibration_gap([0.3, 0.9], (0.3, 0.6)), 0.15, rtol=0.0, atol=1e-12)
    measured("|g - 5/19| = %.1e (<= 1e-12)", abs(gap - 5.0 / 19.0))


def test_oracle_02_gap_population_limit():
    population = population_gap(2.5)
    check_close("oracle_02_population", population, 0.225015, rtol=0.0, atol=5e-7)  # the entry's six decimals
    gap = need.calibration_gap(overconfident(make_rng(), 200_000))
    # 0.005: twice the spread seen at 200,000 rows (the entry)
    check_close("oracle_02", gap, population, rtol=0.0, atol=0.005)
    measured("g = %.6f, population %.6f, difference %.1e (<= 0.005)", gap, population, abs(gap - population))


def test_oracle_03_gap_reference():
    saved = list(sys.path)
    try:
        sys.path.insert(0, str(POSTTRAIN.parent / "pipeline" / "evaluation"))
        from ev_metrics import coverage_curve
    except Exception as exc:  # the entry allows the skip, with the reason
        raise unittest.SkipTest(f"ev_metrics cannot be imported: {type(exc).__name__}: {exc}")
    finally:
        sys.path[:] = saved
    rng = make_rng()
    worst = 0.0
    for n in (1, 2, 30, 1001):
        # the last set lies on the levels themselves: "<=" and "<" differ there
        for hpd in (rng.random(n), overconfident(rng, n), rng.choice(need.LEVELS, n)):
            reference = float(np.mean(np.abs(coverage_curve(hpd, need.LEVELS) - np.asarray(need.LEVELS))))
            gap = need.calibration_gap(hpd)
            check_close("oracle_03", gap, reference, rtol=0.0, atol=1e-12)  # float64 roundoff
            worst = max(worst, abs(gap - reference))
    measured("12 sets, largest difference %.1e (<= 1e-12)", worst)


def test_oracle_04_size():
    rng = make_rng()
    shares = [share_of_small_p(lambda g, n: g.random(n), n_r, 2000, rng) for n_r in (30, 60, 200)]
    measured("share of p <= 0.05 at n_r = 30, 60, 200: %.4f, %.4f, %.4f (in [0.035, 0.065])", *shares)
    # 0.05 and three standard errors of a share over 2,000 trials, sqrt(0.05 * 0.95 / 2000) = 0.0049
    assert all(0.035 <= share <= 0.065 for share in shares), shares


def test_oracle_05_power():
    share = share_of_small_p(overconfident, 30, 300, make_rng())
    measured("share of p <= 0.05 at n_r = 30: %.4f (>= 0.95)", share)
    # 0.997 measured in sec. 4; one standard error at 0.95 over 300 trials is 0.013
    assert share >= 0.95, share


def test_oracle_06_region_brute_force():
    rng = make_rng()
    n_members, n_w, n_pool, k = 2, 5, 200, 4
    z_node = rng.normal(size=(n_members, n_w, 3))
    z_pool = rng.normal(size=(n_members, n_pool, 3))
    donor = rng.permutation(np.arange(n_pool) // 3)  # 3 rows each (the last donor: 2)
    several, tied, worst = 0, 0, 0.0
    for eligible in (None, rng.random(n_pool) < 0.3):
        allowed = np.ones(n_pool, dtype=bool) if eligible is None else eligible
        hits, radius = np.zeros(n_pool, dtype=int), np.empty((n_members, n_w))
        for m in range(n_members):
            for w in range(n_w):
                distance = np.sqrt(((z_pool[m] - z_node[m, w]) ** 2).sum(axis=1))
                distance[~allowed] = np.inf
                nearest = np.argsort(distance)[:k]
                hits[nearest] += 1
                radius[m, w] = distance[nearest[-1]]
        rows = []
        for d in np.unique(donor):
            members = [r for r in range(n_pool) if donor[r] == d and hits[r] >= 1]
            if members:
                best = max(hits[r] for r in members)
                rows.append(min(r for r in members if hits[r] == best))
                several += len(members) > 1
                tied += sum(hits[r] == best for r in members) > 1
        rows = sorted(rows)
        out = need.region_rows(z_node, z_pool, donor, k, eligible)
        assert_array_equal(out["rows"], rows)
        assert_array_equal(out["hits"], hits[rows])
        assert out["n_candidates"] == int((hits >= 1).sum())
        # scikit-learn expands |a - b|^2: an error of about sqrt(eps) = 1.5e-8 at worst, below 1e-6
        check_close("oracle_06_radius", out["radius"], radius, rtol=0.0, atol=1e-6)
        worst = max(worst, float(np.abs(out["radius"] - radius).max()))
        assert np.unique(donor[out["rows"]]).size == out["rows"].size, "a donor twice"
        assert np.all(allowed[out["rows"]]), "an ineligible row"
    assert several and tied, "the random case does not exercise the one-per-donor rule and its ties"
    # the most hits beat the smaller index: donor 0 holds rows 0 (1 hit) and 1 (2 hits)
    out = need.region_rows([[[0.0], [3.0], [-1.0]]], [[[-1.1], [1.0], [9.0]]], np.array([0, 0, 1]), 1)
    assert_array_equal(out["rows"], [1])
    assert_array_equal(out["hits"], [2])
    assert out["n_candidates"] == 2
    measured("same rows, hits, n_candidates in 2 cases (%d donors with several candidates, %d tied); "
             "radius difference %.1e (<= 1e-6)", several, tied, worst)


def _hand_made(p, bound=None, excess=None, sensitivity=None):
    return {"p": p, "bound": bound, "excess": excess, "sensitivity": sensitivity}


def test_oracle_07_verdicts():
    cfg = need.NeedConfig()
    too_small = need.node_need(np.full(cfg.n_min - 1, 0.5), np.full(50, 0.5), cfg, make_rng())
    # the last two: the bound alone decides, e + s being on the other side of delta = 0.05 each time
    out = need.verdicts([too_small, _hand_made(0.001, 0.22, 0.20, 0.02), _hand_made(0.6, 0.04, 0.03, 0.03),
                         _hand_made(0.6, 0.06, 0.01, 0.03)], cfg)
    assert [o["verdict"] for o in out] == ["too few to tell", "worse than the bulk", "as the bulk",
                                           "too few to tell"], out
    assert out[0]["q"] is None
    at_delta = need.verdicts([_hand_made(0.6, cfg.delta, 0.0, 0.0)], cfg)
    assert at_delta[0]["verdict"] == need.AS_BULK, at_delta  # b <= delta, equality included
    rng = make_rng()
    drawn = need.node_need(overconfident(rng, 60), rng.random(500), need.NeedConfig(n_null=199), rng)
    bound = drawn["gap_region"] + drawn["sensitivity"] - drawn["gap_bulk"]
    check_close("oracle_07_bound", drawn["bound"], bound, rtol=0.0, atol=1e-15)  # roundoff of values below 1
    q = [o["q"] for o in need.verdicts([_hand_made(p, 0.3) for p in (0.001, 0.02, 0.04, 0.5)], cfg)]
    # by hand, p * 4 / rank: 0.004, 0.04, 0.16 / 3, 0.5; float64 roundoff
    check_close("oracle_07_q", q, [0.004, 0.04, 0.16 / 3.0, 0.5], rtol=0.0, atol=1e-12)
    measured("four strings as expected; |b - (g_R + s - g_B)| = %.1e (<= 1e-15)", abs(drawn["bound"] - bound))
    measured("q = (%.3f, %.3f, %.6f, %.3f)", *q)


def test_oracle_08_invariance():
    rng = make_rng()
    region, bulk = rng.random(60), rng.random(1000)
    region_2, bulk_2 = rng.permutation(region), rng.permutation(bulk)
    gap_change = max(abs(need.calibration_gap(a) - need.calibration_gap(b))
                     for a, b in ((region, region_2), (bulk, bulk_2)))
    assert gap_change <= 1e-15, gap_change  # the coverage is a count: the order cannot enter
    p = need.null_test(region, bulk, 1999, make_rng())[0]
    p_2 = need.null_test(region_2, bulk_2, 1999, make_rng())[0]
    measured("gap change %.1e (<= 1e-15); p = %.4f and %.4f (apart by <= 0.05)", gap_change, p, p_2)
    # three Monte Carlo spreads of a difference, sqrt(2 * 0.25 / 1999) = 0.016 at p = 0.5
    assert abs(p - p_2) <= 0.05, (p, p_2)


def test_oracle_09_refusals():
    good, cfg = np.linspace(0.1, 0.9, 40), need.NeedConfig()
    bad_hpd = (np.array([]), np.array([0.5, np.nan]), np.array([0.5, np.inf]), np.array([0.5, 1.01]),
               np.array([-0.01, 0.5]), np.full((2, 20), 0.5))
    for bad in bad_hpd:
        must_raise("hpd", need.calibration_gap, bad)
        must_raise("hpd_region", need.null_test, bad, good, 199, make_rng())
        must_raise("hpd_bulk", need.null_test, good, bad, 199, make_rng())
        must_raise("hpd_region", need.node_need, bad, good, cfg, make_rng())
        must_raise("hpd_bulk", need.node_need, good, bad, cfg, make_rng())
    for levels in ((), (0.5, 0.4), (0.5, 0.5), (0.0, 0.5), (0.5, 1.0), (0.5, np.nan)):
        must_raise("levels", need.calibration_gap, good, levels)
        must_raise("levels", need.null_test, good, good, 199, make_rng(), levels)
    for n_null in (0, 199.0, True):
        must_raise("n_null", need.null_test, good, good, n_null, make_rng())
    # the null that cannot be drawn: fewer than two values, or no more than n_null distinct partitions
    # (30 + 2 values: 496, refused at n_null = 496 and accepted at 495); the message names both arrays
    for region, bulk, n_null in ((good, good[:1], 199), (good[:1], good, 199), (good[:30], good[:2], 2000),
                                 (good[:30], good[:2], 496)):
        must_raise("hpd_region", need.null_test, region, bulk, n_null, make_rng())
        must_raise("hpd_bulk", need.null_test, region, bulk, n_null, make_rng())
    assert need.null_test(good[:30], good[:2], 495, make_rng())[1].shape == (495,)

    rng = make_rng()
    z_node, z_pool, donor = rng.normal(size=(2, 3, 4)), rng.normal(size=(2, 10, 4)), np.arange(10)
    z_nan, z_inf = z_node.copy(), z_pool.copy()
    z_nan[0, 0, 0], z_inf[1, 2, 3] = np.nan, np.inf
    must_raise("z_node", need.region_rows, z_nan, z_pool, donor, 2)
    must_raise("z_pool", need.region_rows, z_node, z_inf, donor, 2)
    must_raise("z_node", need.region_rows, z_node[:, :0], z_pool, donor, 2)
    must_raise("z_node", need.region_rows, z_node[0], z_pool, donor, 2)
    must_raise("z_pool", need.region_rows, z_node, z_pool[:1], donor, 2)
    must_raise("z_pool", need.region_rows, z_node, z_pool[:, :, :3], donor, 2)
    must_raise("donor", need.region_rows, z_node, z_pool, donor[:9], 2)
    must_raise("eligible", need.region_rows, z_node, z_pool, donor, 2, np.ones(9, dtype=bool))
    must_raise("eligible", need.region_rows, z_node, z_pool, donor, 2, donor)  # row indices, not a mask
    must_raise("k", need.region_rows, z_node, z_pool, donor, 0)
    must_raise("k", need.region_rows, z_node, z_pool, donor, 11)
    must_raise("k", need.region_rows, z_node, z_pool, donor, 2.0)
    must_raise("donor", need.region_rows, z_node, z_pool, donor.astype(float), 2)
    must_raise("k", need.region_rows, z_node, z_pool, donor, 5, donor < 4)

    # J >= alpha (1 + n_null) = 0.05 * 200 = 10 is refused, equality included; untested nodes do not count
    small = need.NeedConfig(n_null=199)

    def one_bad_of(n_nodes):
        return [_hand_made(1.0 / 200.0, 0.3)] + [_hand_made(0.9, 0.01)] * (n_nodes - 1)

    out = need.verdicts(one_bad_of(9) + [_hand_made(None)] * 5, small)
    assert len(out) == 14 and out[0]["verdict"] == need.WORSE, out[0]
    must_raise("n_null", need.verdicts, one_bad_of(10), small)
    must_raise("n_null", need.verdicts, one_bad_of(11), small)
    # equality where alpha (1 + n_null) is rounded: J = n * alpha exactly, for every n of a grid
    for hundreds in range(2, 41):
        for alpha, n_nodes in ((0.05, 5 * hundreds), (0.01, hundreds), (0.07, 7 * hundreds)):
            must_raise("n_null", need.verdicts, one_bad_of(n_nodes),
                       need.NeedConfig(n_null=100 * hundreds - 1, alpha=alpha))

    bad_fields = {"k": (0, 101, 8.0), "levels": ((), (0.5, 0.4), (0.0, 0.5)), "n_null": (198, 2000.0),
                  "alpha": (0.0, 0.51, np.nan), "delta": (0.0, 0.5, np.nan), "n_min": (9, 30.0)}
    assert set(bad_fields) == set(vars(cfg)), "a NeedConfig field without a refusal"
    for field, values in bad_fields.items():
        for value in values:
            bad_cfg = need.NeedConfig(**{field: value})
            must_raise(field, need.node_need, good, good, bad_cfg, make_rng())
            must_raise(field, need.verdicts, [], bad_cfg)
    edges = need.NeedConfig(k=100, n_null=199, alpha=0.5, n_min=10)  # the closed ends are inside
    assert need.node_need(good, good, edges, make_rng())["p"] is not None
    measured("every refusal raises ValueError naming its argument; J = 9 finds the bad node, 10 and 11 refused")


def test_oracle_10_contract_determinism():
    assert need.LEVELS == tuple(j / 20.0 for j in range(1, 20))
    rng, cfg = make_rng(), need.NeedConfig(n_null=199)
    region, bulk = rng.random(40), rng.random(300)
    region_0, bulk_0 = region.copy(), bulk.copy()

    gap = need.calibration_gap(region)
    assert type(gap) is float and 0.0 <= gap <= 1.0
    p, null = need.null_test(region, bulk, 199, make_rng())
    p_2, null_2 = need.null_test(region, bulk, 199, make_rng())
    assert type(p) is float and 0.0 < p <= 1.0
    assert null.shape == (199,) and null.dtype == np.float64 and null.min() >= 0.0 and null.max() <= 1.0
    assert p == p_2
    assert_array_equal(null, null_2)
    # the definition of p, recomputed; 1e-13 counts sets whose gap equals g_R but for roundoff
    assert p == (1 + int((null >= gap - 1e-13).sum())) / 200.0

    keys = ["n_region", "n_bulk", "gap_region", "gap_bulk", "null_median", "null_q95", "excess",
            "sensitivity", "bound", "p"]
    full = need.node_need(region, bulk, cfg, make_rng())
    assert list(full) == keys
    assert [type(full[key]) for key in keys] == [int] * 2 + [float] * 8
    assert (full["n_region"], full["n_bulk"], full["p"]) == (40, 300, p)
    # float64 roundoff
    check_close("oracle_10_sizes", [full["excess"], full["sensitivity"]],
                [gap - np.median(null), np.quantile(null, 0.95) - np.median(null)], rtol=0.0, atol=1e-15)
    untouched = make_rng()
    few = need.node_need(region[:29], bulk, cfg, untouched)
    assert [few[key] for key in keys[4:]] == [None] * 6 and type(few["gap_region"]) is float
    assert untouched.bit_generator.state == make_rng().bit_generator.state, "rng used without a null"

    needs = [full, few]
    needs_0 = copy.deepcopy(needs)
    out = need.verdicts(needs, cfg)
    assert needs == needs_0 and out[0] is not full
    assert list(out[0]) == keys + ["q", "verdict"] and type(out[0]["q"]) is float and out[1]["q"] is None
    assert need.verdicts([few], cfg)[0]["verdict"] == need.TOO_FEW and need.verdicts([], cfg) == []

    z_node, z_pool = rng.normal(size=(2, 3, 4)).astype(np.float32), rng.normal(size=(2, 50, 4)).astype(np.float32)
    donor, eligible = np.arange(50) // 2, np.arange(50) % 5 != 0
    before = [x.copy() for x in (z_node, z_pool, donor, eligible)]
    near = need.region_rows(z_node, z_pool, donor, 3, eligible)
    assert sorted(near) == ["hits", "n_candidates", "radius", "rows"]
    assert near["rows"].dtype == near["hits"].dtype == np.int64 and near["rows"].shape == near["hits"].shape
    assert np.all(np.diff(near["rows"]) > 0) and near["hits"].min() >= 1
    assert near["radius"].shape == (2, 3) and near["radius"].dtype == np.float64
    assert type(near["n_candidates"]) is int and near["n_candidates"] >= near["rows"].size
    for x, x_0 in zip((region, bulk, z_node, z_pool, donor, eligible), [region_0, bulk_0] + before):
        assert_array_equal(x, x_0)
    measured("types, shapes and ranges hold; same seed, same p (%.3f) and null; inputs unmodified", p)


def test_oracle_11_as_the_bulk():
    cfg, rng = need.NeedConfig(n_null=199), make_rng()
    b = brentq(lambda x: population_gap(x) - 0.08, 1.0, 5.0)  # the root above 1: too narrow near the node

    def share_as_bulk(draw_region, n_region):
        needs = [need.node_need(draw_region(rng, n_region), rng.random(2000), cfg, rng) for _ in range(200)]
        return float(np.mean([need.verdicts([one], cfg)[0]["verdict"] == need.AS_BULK for one in needs]))

    worse = share_as_bulk(lambda g, n: overconfident(g, n, b), 200)
    same = share_as_bulk(lambda g, n: g.random(n), 400)
    measured("called 'as the bulk': gap 0.08 (b = %.4f), 200 rows: %.3f (<= 0.05)", b, worse)
    measured("uniform, 400 rows: %.3f (>= 0.85)", same)
    # observed 0.01 and 0.96 over 300 trials (sec. 4); one standard error over 200: 0.007 and 0.014
    assert worse <= 0.05, worse
    assert same >= 0.85, same


def test_convergence():
    raise unittest.SkipTest("not a discretisation: no step size to refine")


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
        del _MEASURED[:]
        start = time.perf_counter()
        try:
            func()
            status, detail = "PASS", "; ".join(_MEASURED)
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
