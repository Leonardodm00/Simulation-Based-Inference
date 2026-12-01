"""Spec tests for block 64 (the burst statistic, SPEC sec. 2.8 "The burst
statistic (D-217)" and block 64's entry). Written from the SPEC before the
module was read. The oracle `ref_bursts` below is the tester's own
implementation of the three phases, written from the definition's text with
plain Python loops (no numpy cumulative tricks), so that it shares no code
with sbitool.bursts.

Run: python3 -m pytest -q tests/spec/test_spec_block64_bursts.py
"""

import math
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from sbitool import bursts as BU  # noqa: E402

DEF = {"max_begin_isi_s": 0.17, "max_end_isi_s": 0.3, "min_ibi_s": 0.2,
       "min_duration_s": 0.01, "min_spikes": 3}


def ref_bursts(s, a, b, g, dmin, m):
    """Sec. 2.8, D-217, by the letter (0-based indices)."""
    n = len(s)
    if n < 2:
        return []
    d = [s[i + 1] - s[i] for i in range(n - 1)]
    # phase 1: pieces [u, v] cut at every i with d_i > b
    pieces = []
    u = 0
    for i in range(n - 1):
        if d[i] > b:
            pieces.append((u, i))
            u = i + 1
    pieces.append((u, n - 1))
    cand = []
    for (u, v) in pieces:
        if v <= u:
            continue
        p = None
        for i in range(u, v):          # i in {u, ..., v - 1}
            if d[i] < a:
                p = i
                break
        if p is not None:
            cand.append([p, v])
    # phase 2: merge k into k-1 iff s[p_k] - s[q_{k-1}] < g (q_{k-1}: the candidate's own end)
    merged = []
    for k, (p, q) in enumerate(cand):
        if k > 0 and s[p] - s[cand[k - 1][1]] < g:
            merged[-1][1] = q
        else:
            merged.append([p, q])
    # phase 3: kept iff q - p + 1 >= m and s_q - s_p >= D_min
    return [(p, q) for p, q in merged if q - p + 1 >= m and s[q] - s[p] >= dmin]


def _detect(s, params=DEF):
    return [tuple(int(x) for x in r) for r in BU.detect(np.asarray(s, dtype=np.float64), params)]


def _ref(s, params=DEF):
    return ref_bursts(list(map(float, s)), params["max_begin_isi_s"], params["max_end_isi_s"],
                      params["min_ibi_s"], params["min_duration_s"], params["min_spikes"])


def test_defaults_and_shape():
    # O64.1: the five defaults of sec. 2.8 and the empty result's shape and dtype
    assert BU.DEFAULTS == DEF
    out = BU.detect(np.array([], dtype=np.float64))
    assert out.shape == (0, 2) and out.dtype == np.int64
    out = BU.detect(np.array([1.0]))
    assert out.shape == (0, 2) and out.dtype == np.int64


@pytest.mark.parametrize("regime", ["poisson", "bursty", "regular", "dense_params", "merge_params"])
def test_random_trains_equal_definition(regime):
    # O64.2: exact equality of the index pairs with the definition on seeded trains.
    rng = np.random.default_rng({"poisson": 1, "bursty": 2, "regular": 3,
                                 "dense_params": 4, "merge_params": 5}[regime])
    n_found = 0
    for trial in range(150):
        if regime == "poisson":
            s = np.cumsum(rng.exponential(1.0 / rng.uniform(0.5, 20.0), size=rng.integers(0, 80)))
            params = DEF
        elif regime == "bursty":
            parts, t = [], 0.0
            for _ in range(rng.integers(1, 8)):
                t += rng.uniform(0.0, 2.0)
                k = rng.integers(1, 12)
                parts.append(t + np.cumsum(rng.uniform(0.001, 0.25, size=k)))
                t = parts[-1][-1]
            s = np.concatenate(parts)
            params = DEF
        elif regime == "regular":
            s = np.arange(rng.integers(0, 40)) * rng.choice([0.05, 0.1, 0.17, 0.2, 0.3, 0.31])
            params = DEF
        elif regime == "dense_params":
            s = np.cumsum(rng.exponential(0.5, size=rng.integers(0, 60)))
            params = {"max_begin_isi_s": 2.0, "max_end_isi_s": 3.0, "min_ibi_s": 0.0,
                      "min_duration_s": 0.0, "min_spikes": 2}
        else:
            # g > b so phase 2 can merge
            s = np.cumsum(rng.exponential(0.2, size=rng.integers(0, 80)))
            params = {"max_begin_isi_s": 0.1, "max_end_isi_s": 0.15, "min_ibi_s": 0.6,
                      "min_duration_s": 0.05, "min_spikes": 3}
        s = np.sort(s)
        got, exp = _detect(s, params), _ref(s, params)
        assert got == exp, (regime, trial, s.tolist())
        n_found += len(exp)
    assert n_found > 0


def test_thresholds_strict_on_each_side():
    # O64.3: an interval placed exactly on each threshold, on each side
    # (dyadic values so that the differences are exact in float64).
    p = {"max_begin_isi_s": 0.125, "max_end_isi_s": 0.25, "min_ibi_s": 0.5,
         "min_duration_s": 0.25, "min_spikes": 3}
    # a: d < a starts; d == a does not
    s_eq = [0.0, 0.125, 0.25, 0.375]           # every d == a: no start
    assert _detect(s_eq, p) == []
    s_lt = [0.0, 0.0625, 0.1875, 0.3125]        # d0 < a starts; others <= b
    assert _detect(s_lt, p) == [(0, 3)] == _ref(s_lt, p)
    # b: d > b cuts; d == b does not cut
    s_b_eq = [0.0, 0.0625, 0.3125, 0.375]       # d = .0625, .25, .0625: one piece
    assert _detect(s_b_eq, p) == [(0, 3)]
    s_b_gt = [0.0, 0.0625, 0.3125 + 2 ** -10, 0.375 + 2 ** -10]  # middle d > b: cut
    assert _detect(s_b_gt, p) == _ref(s_b_gt, p)
    # min_spikes: exactly m kept, m - 1 rejected
    assert _detect([0.0, 0.0625, 0.25], p) == [(0, 2)]          # 3 spikes, duration .25 == Dmin
    assert _detect([0.0, 0.0625], p) == []                       # 2 spikes < m
    # D_min: duration == Dmin kept, below rejected
    assert _detect([0.0, 0.0625, 0.125], p) == []                # duration .125 < .25
    # g: gap == g does not merge, gap < g merges (b < g needed)
    p2 = dict(p, min_ibi_s=0.5, min_duration_s=0.0)
    left = [0.0, 0.0625, 0.125]
    right_eq = [0.625, 0.6875, 0.75]           # gap .625 - .125 = .5 == g: no merge
    right_lt = [0.5, 0.5625, 0.625]            # gap .375 < g: merge
    assert _detect(left + right_eq, p2) == [(0, 2), (3, 5)]
    assert _detect(left + right_lt, p2) == [(0, 5)]


def test_g_le_b_never_merges():
    # O64.4: with g <= b phase 2 never merges (each candidate is its own piece's)
    rng = np.random.default_rng(11)
    for _ in range(200):
        s = np.sort(np.cumsum(rng.exponential(0.15, size=rng.integers(2, 60))))
        p = {"max_begin_isi_s": 0.1, "max_end_isi_s": 0.3, "min_ibi_s": 0.3,
             "min_duration_s": 0.0, "min_spikes": 2}
        p_nomerge = dict(p, min_ibi_s=0.0)
        assert _detect(s, p) == _detect(s, p_nomerge)


def test_summary_by_hand():
    # O64.5: count, rate per minute, fraction; None only for n = 0; 0 for no burst
    out = BU.summary(10, np.array([[0, 2], [5, 8]], dtype=np.int64), 0.0, 30.0)
    assert out["burst_count"] == 2
    assert out["burst_rate_per_min"] == pytest.approx(2 / 0.5, rel=0, abs=0)   # 2 / (30 / 60)
    assert out["burst_spike_fraction"] == pytest.approx(7 / 10, rel=0, abs=0)
    z = BU.summary(0, np.zeros((0, 2), dtype=np.int64), 1.0, 2.0)
    assert z["burst_count"] == 0 and z["burst_rate_per_min"] == 0.0
    assert z["burst_spike_fraction"] is None
    z = BU.summary(2, np.zeros((0, 2), dtype=np.int64), 1.0, 2.0)
    assert z["burst_spike_fraction"] == 0.0


@pytest.mark.parametrize("bad", [
    {"max_begin_isi_s": 0.0},                       # a > 0
    {"max_begin_isi_s": 0.4},                       # a <= b
    {"min_ibi_s": -0.1},                            # g >= 0
    {"min_duration_s": -1e-9},                      # D_min >= 0
    {"min_spikes": 1},                              # m >= 2
    {"min_spikes": 2.0},                            # an integer
    {"min_spikes": True},
    {"max_end_isi_s": float("nan")},
    {"max_end_isi_s": float("inf")},
    {"extra": 1},
])
def test_validate_refuses(bad):
    # O64.6: the bounds of sec. 2.8 (as corrected 2026-11-30)
    p = dict(DEF)
    p.update(bad)
    assert BU.validate(p)
    with pytest.raises(BU.BurstError):
        BU.detect(np.array([0.0, 0.01, 0.02]), p)


def test_validate_accepts_boundaries():
    # g = 0 and D_min = 0 allowed; a == b allowed; m = 2 allowed
    p = dict(DEF, min_ibi_s=0.0, min_duration_s=0.0, max_end_isi_s=0.17, min_spikes=2)
    assert BU.validate(p) == []
    missing = dict(DEF)
    missing.pop("min_spikes")
    assert BU.validate(missing)


def test_unsorted_or_nonfinite_refused():
    for s in ([0.0, 0.2, 0.1], [0.0, float("nan")], [[0.0, 1.0]]):
        with pytest.raises(BU.BurstError):
            BU.detect(np.asarray(s, dtype=np.float64))


def test_long_regular_train_is_one_burst():
    # sec. 2.8: a train whose intervals stay below a is one long burst
    s = np.arange(100) * 0.1
    assert _detect(s) == [(0, 99)]
