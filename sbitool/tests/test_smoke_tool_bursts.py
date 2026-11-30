#!/usr/bin/env python3
"""Smoke test of block 64: the burst statistic (specs/SPEC.md block 64,
"Test oracles"; sec. 2.8, "The burst statistic"; D-217).

Every check is written from an oracle of block 64's entry. The index pairs are
compared exactly (integers); the rates and fractions exactly as the same float
divisions written by hand.

The reference oracle is a port of `mi.find.bursts` of the R package sjemea
(R/maxinterval.R, GPL, S. Eglen; the function the code of Cotterill et al.
2016, J Neurophysiol 116:306, calls), used here as a test oracle only:
docs/tool/checks/burst_definition_check.py holds it (`ref_port`) and a second
implementation written from the definition (`by_definition`).

Checks
    test_t64a_reference     detect == ref_port == by_definition on seeded trains of several
                            rates and regimes, defaults and random parameters
    test_t64b_planted       planted trains with known counts
    test_t64c_thresholds    an interval exactly on each of the five thresholds, on each side
    test_t64d_edges         the empty train, one spike, min_spikes - 1 spikes; shape and dtype
    test_t64e_no_merge      min_ibi_s <= max_end_isi_s never merges (and merges happen otherwise)
    test_t64f_summary       summary by hand on a small case; fraction None / 0.0
    test_t64g_refusals      unsorted times and bad parameters refused (BurstError)
    test_t64h_session       Session.statistics (3 + 3 keys) and Session.bursts on block 49's
                            planted case; bad parameters give SessionError

Run
    SBIX_CLONE=<Sbi-extractor checkout> PYTHONDONTWRITEBYTECODE=1 \
        python3 sbitool/tests/test_smoke_tool_bursts.py [check ...]
        Needs numpy only, except T64h: scipy, SBIX_CLONE (or SBIX_DIR) and
        the training environment of block 49's suite, whose planted case it
        reuses (SKIP without SBIX_CLONE / SBIX_DIR). Prints a PASS / FAIL / ERROR / TODO / SKIP table,
        then the full message of every failure. Exit 1 if any check failed,
        errored or is still TODO.

Pure ASCII, LF only.
"""

import importlib.util
import os
import sys
import time
import traceback
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sbitool import bursts as B  # noqa: E402


def _check_module():
    path = os.path.join(ROOT, "docs", "tool", "checks", "burst_definition_check.py")
    spec = importlib.util.spec_from_file_location("burst_definition_check", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CHK = _check_module()


def _par(p):
    """The check module's short names from a bursts parameter dict."""
    return dict(a=p["max_begin_isi_s"], b=p["max_end_isi_s"], g=p["min_ibi_s"],
                dmin=p["min_duration_s"], m=p["min_spikes"])


def _pairs(arr):
    return [(int(p), int(q)) for p, q in arr]


def _shape_ok(arr):
    assert isinstance(arr, np.ndarray) and arr.dtype == np.int64, (type(arr), arr.dtype)
    assert arr.ndim == 2 and arr.shape[1] == 2, arr.shape


def _with(**kw):
    p = dict(B.DEFAULTS)
    p.update(kw)
    return p


# ------------------------------------------------------------ T64a

def test_t64a_reference():
    """T64a: detect against ref_port and by_definition, exact equality of the pairs."""
    rng = np.random.default_rng(64001)
    n_trains, n_bursts, n_merge_runs, n_zero = 0, 0, 0, 0
    for trial in range(4000):
        kind = ("poisson", "gamma", "bursty", "grid")[trial % 4]
        s = CHK.random_train(rng, kind)
        if trial % 3 == 0:
            p = dict(B.DEFAULTS)
        else:
            a = float(rng.choice([0.05, 0.1, 0.17, 0.2, 0.3]))
            b = a + float(rng.choice([0.0, 0.05, 0.13, 0.3]))
            p = {"max_begin_isi_s": a, "max_end_isi_s": b,
                 "min_ibi_s": float(rng.choice([0.0, 0.1, 0.2, 0.3, 0.5, 1.0, 2.0])),
                 "min_duration_s": float(rng.choice([0.0, 0.001, 0.01, 0.05, 0.2])),
                 "min_spikes": int(rng.choice([2, 3, 4, 6]))}
        got = B.detect(s, p)
        _shape_ok(got)
        ref, n_merge = CHK.ref_port(list(s), **_par(p))
        dfn = CHK.by_definition(s, **_par(p))
        assert _pairs(got) == ref, (trial, kind, p, _pairs(got), ref)
        assert _pairs(got) == dfn, (trial, kind, p)
        if got.shape[0] > 1:
            assert np.all(got[1:, 0] > got[:-1, 1]), "bursts not in time order"
        n_trains += 1
        n_zero += int(p["min_ibi_s"] == 0.0 or p["min_duration_s"] == 0.0)
        n_bursts += got.shape[0]
        n_merge_runs += int(n_merge > 0)
    assert n_bursts > 1000 and n_merge_runs > 50 and n_zero > 300, (n_bursts, n_merge_runs,
                                                                    n_zero)
    print("[T64a] %d trains (Poisson, gamma, bursty, threshold grid): %d bursts, all equal to "
          "the R port and the definition; %d trains with merges; %d with g = 0 or D_min = 0"
          % (n_trains, n_bursts, n_merge_runs, n_zero))


# ------------------------------------------------------------ T64b

def test_t64b_planted():
    """T64b: planted trains with known counts."""
    # (1) the check's planted train: 120 isolated spikes at 1 s, 12 bursts of 5 at 20 ms
    back = np.arange(0.0, 120.0, 1.0)
    burst = np.concatenate([0.5 + 10.0 * k + 0.02 * np.arange(5) for k in range(12)])
    s = np.sort(np.concatenate([back, burst]))
    got = B.detect(s)
    assert got.shape == (12, 2), got.shape
    assert np.all(got[:, 1] - got[:, 0] + 1 == 5), got
    for k, (p, q) in enumerate(got):
        assert s[p] == 0.5 + 10.0 * k and s[q] == burst[5 * k + 4], (k, s[p], s[q])
    sm = B.summary(s.size, got, 0.0, 120.0)
    assert sm == {"burst_count": 12, "burst_rate_per_min": 12 / (120.0 / 60.0),
                  "burst_spike_fraction": 60 / 180}, sm
    # (2) bursts of varied sizes, separated by 2 s of silence: one burst each when size >= 3
    sizes = [2, 3, 4, 7, 1, 10]
    parts, t = [], 0.0
    for n in sizes:
        parts.append(t + 0.05 * np.arange(n))
        t += 2.0
    s2 = np.concatenate(parts)
    got2 = B.detect(s2)
    assert got2.shape[0] == sum(1 for n in sizes if n >= 3), got2
    # (3) a regular train above 1 / a is one long burst (sec. 2.8)
    s3 = np.arange(0.0, 10.0, 0.1)
    assert _pairs(B.detect(s3)) == [(0, s3.size - 1)]
    # (4) a regular train slower than b holds no burst
    assert B.detect(np.arange(0.0, 100.0, 0.5)).shape == (0, 2)
    print("[T64b] 12 planted bursts of 5 found with their spikes (6 per min, 1/3 of spikes); "
          "sizes %s -> %d bursts; 10 Hz regular = 1 burst; 2 Hz regular = 0" % (sizes,
                                                                                got2.shape[0]))


# ------------------------------------------------------------ T64c

def test_t64c_thresholds():
    """T64c: an interval exactly on each of the five thresholds, and just on each side.

    Dyadic thresholds (exact in binary floating point) so that a spike time
    difference equals the threshold exactly."""
    eps = 2.0 ** -10
    base = {"max_begin_isi_s": 0.125, "max_end_isi_s": 0.25, "min_ibi_s": 0.5,
            "min_duration_s": 0.0625, "min_spikes": 3}
    rows = []

    def run(name, s, p, expect):
        s = np.asarray(s, dtype=np.float64)
        got = _pairs(B.detect(s, p))
        ref, _ = CHK.ref_port(list(s), **_par(p))
        assert got == expect, (name, got, expect)
        assert got == ref, (name, got, ref)
        rows.append(name)

    a, b = base["max_begin_isi_s"], base["max_end_isi_s"]
    # a: the burst starts only where an interval is < a (strict); the later
    # intervals 0.1875 lie in [a, b], so they neither start nor end one
    for d, exp in ((a - eps, [(0, 3)]), (a, []), (a + eps, [])):
        run("a %+g" % (d - a), [0.0, d, d + 0.1875, d + 0.375], base, exp)
    # b: an interval > b ends the burst; = b keeps it
    for d, exp in ((b - eps, [(0, 3)]), (b, [(0, 3)]), (b + eps, [(0, 2)])):
        run("b %+g" % (d - b), [0.0, 0.0625, 0.125, 0.125 + d], base, exp)
    # g: needs g > b so that a merge can happen; gap G < g merges, = g does not
    pg = dict(base, min_ibi_s=0.5)
    first = [0.0, 0.0625, 0.125]
    for G, exp in ((0.5 - eps, [(0, 5)]), (0.5, [(0, 2), (3, 5)]),
                   (0.5 + eps, [(0, 2), (3, 5)])):
        t = 0.125 + G
        run("g %+g" % (G - 0.5), first + [t, t + 0.0625, t + 0.125], pg, exp)
    # D_min: kept iff duration >= D_min
    pd = dict(base, min_duration_s=0.25)
    for D, exp in ((0.25 - eps, []), (0.25, [(0, 2)]), (0.25 + eps, [(0, 2)])):
        run("D %+g" % (D - 0.25), [0.0, D - 0.125, D], dict(pd, max_begin_isi_s=0.25,
                                                            max_end_isi_s=0.25), exp)
    # m: kept iff the number of spikes >= m
    for n, exp in ((2, []), (3, [(0, 2)]), (4, [(0, 3)])):
        run("m %+d" % (n - 3), 0.0625 * np.arange(n), base, exp)
    print("[T64c] %d trains on and around a, b, g, D_min, m: strict as sec. 2.8 writes, equal "
          "to the R port" % len(rows))


# ------------------------------------------------------------ T64d

def test_t64d_edges():
    """T64d: the empty train, one spike, min_spikes - 1 spikes; shape (0, 2) int64."""
    for s in ([], np.array([]), [1.0]):
        got = B.detect(s)
        _shape_ok(got)
        assert got.shape == (0, 2), got.shape
    for m in (2, 3, 5):
        p = _with(min_spikes=m)
        s = 0.02 * np.arange(m - 1)
        got = B.detect(s, p)
        _shape_ok(got)
        assert got.shape == (0, 2), (m, got)
        assert _pairs(B.detect(0.02 * np.arange(m), p)) == [(0, m - 1)], m
    # equal times: non-decreasing is accepted; duration 0 < D_min rejects
    assert B.detect([2.0, 2.0, 2.0]).shape == (0, 2)
    assert _pairs(B.detect([0.0, 0.05, 0.1])) == [(0, 2)]
    print("[T64d] empty, one spike, m - 1 spikes (m = 2, 3, 5): shape (0, 2) int64; m spikes: "
          "one burst; three equal times rejected")


# ------------------------------------------------------------ T64e

def test_t64e_no_merge():
    """T64e: with min_ibi_s <= max_end_isi_s phase 2 never merges (sec. 2.8)."""
    rng = np.random.default_rng(64005)
    n_le, n_gt_merge = 0, 0
    for trial in range(3000):
        s = CHK.random_train(rng, ("poisson", "bursty", "grid")[trial % 3])
        b = float(rng.choice([0.1, 0.2, 0.3, 0.5]))
        a = float(rng.choice([0.05, b]))
        p_le = {"max_begin_isi_s": a, "max_end_isi_s": b,
                "min_ibi_s": float(b * rng.choice([0.25, 0.5, 1.0])),
                "min_duration_s": 0.001, "min_spikes": 2}
        p_huge = dict(p_le, min_ibi_s=1e9)
        _, n_merge = CHK.ref_port(list(s), **_par(p_le))
        assert n_merge == 0, (trial, p_le)
        # no merge: the bursts are the candidates kept by phase 3, as with merging
        # switched off -- compare with a g so small that nothing can merge
        p_tiny = dict(p_le, min_ibi_s=1e-12)
        assert _pairs(B.detect(s, p_le)) == _pairs(B.detect(s, p_tiny)), trial
        n_le += 1
        n_gt_merge += int(CHK.ref_port(list(s), **_par(p_huge))[1] > 0)
    assert n_gt_merge > 0
    print("[T64e] g <= b: no merge in %d trains (and the bursts equal those with g -> 0); "
          "control g >> b: merges in %d trains" % (n_le, n_gt_merge))


# ------------------------------------------------------------ T64f

def test_t64f_summary():
    """T64f: summary by hand on a small case."""
    bb = np.array([[0, 2], [5, 9]], dtype=np.int64)       # 3 + 5 = 8 spikes in bursts
    sm = B.summary(20, bb, 10.0, 40.0)                    # 30 s = 0.5 min
    assert sm == {"burst_count": 2, "burst_rate_per_min": 4.0, "burst_spike_fraction": 0.4}, sm
    assert set(sm) == {"burst_count", "burst_rate_per_min", "burst_spike_fraction"}
    assert isinstance(sm["burst_count"], int)
    none = np.zeros((0, 2), dtype=np.int64)
    s0 = B.summary(0, none, 0.0, 60.0)
    assert s0 == {"burst_count": 0, "burst_rate_per_min": 0.0, "burst_spike_fraction": None}, s0
    s1 = B.summary(7, none, 0.0, 60.0)
    assert s1["burst_spike_fraction"] == 0.0 and isinstance(s1["burst_spike_fraction"], float)
    assert s1["burst_count"] == 0 and s1["burst_rate_per_min"] == 0.0
    for args in ((5, none, 1.0, 1.0), (5, none, 2.0, 1.0)):
        try:
            B.summary(*args)
        except B.BurstError:
            pass
        else:
            raise AssertionError("summary accepted t1 <= t0: %r" % (args[2:],))
    print("[T64f] 2 bursts (3 + 5 spikes) of 20 over 30 s: 4.0 per min, fraction 0.4; "
          "0 spikes: None; spikes and no burst: 0.0; t1 <= t0 refused")


# ------------------------------------------------------------ T64g

def test_t64g_refusals():
    """T64g: unsorted times and bad parameters refused; validate lists the problems."""
    assert B.validate(dict(B.DEFAULTS)) == []
    for bad in ([0.0, 0.2, 0.1], np.array([[0.0, 0.1]]), [0.0, float("nan")], ["x", "y"]):
        try:
            B.detect(bad)
        except B.BurstError:
            pass
        else:
            raise AssertionError("detect accepted %r" % (bad,))
    faults = [("missing", {k: v for k, v in B.DEFAULTS.items() if k != "min_ibi_s"}),
              ("extra", _with(foo=1)),
              ("a = 0", _with(max_begin_isi_s=0.0)),
              ("a < 0", _with(max_begin_isi_s=-0.1)),
              ("g < 0", _with(min_ibi_s=-0.2)),
              ("D_min < 0", _with(min_duration_s=-0.01)),
              ("b < 0", _with(max_end_isi_s=-0.3)),
              ("inf time", _with(max_end_isi_s=float("inf"))),
              ("nan time", _with(min_ibi_s=float("nan"))),
              ("string time", _with(max_end_isi_s="0.3")),
              ("bool time", _with(min_ibi_s=True)),
              ("m = 1", _with(min_spikes=1)),
              ("m float", _with(min_spikes=3.0)),
              ("m bool", _with(min_spikes=True))]
    for name, p in faults:
        probs = B.validate(p)
        assert len(probs) == 1 and all(isinstance(x, str) for x in probs), (name, probs)
        try:
            B.detect([0.0, 0.01, 0.02], p)
        except B.BurstError:
            pass
        else:
            raise AssertionError("detect accepted the parameters %s" % name)
    assert B.validate(_with(min_spikes=np.int64(4))) == []
    # the bounds of sec. 2.8: g = 0, D_min = 0 and a = b accepted; a > b refused,
    # one problem naming both keys
    for p in (_with(min_ibi_s=0.0), _with(min_duration_s=0.0), _with(max_end_isi_s=0.17),
              _with(min_ibi_s=0, min_duration_s=0)):
        assert B.validate(p) == [], (p, B.validate(p))
        B.detect([0.0, 0.01, 0.02], p)
    probs = B.validate(_with(max_begin_isi_s=0.3, max_end_isi_s=0.2))
    assert len(probs) == 1 and "max_begin_isi_s" in probs[0] and "max_end_isi_s" in probs[0], \
        probs
    try:
        B.detect([0.0, 0.01, 0.02], _with(max_begin_isi_s=0.3, max_end_isi_s=0.2))
    except B.BurstError:
        pass
    else:
        raise AssertionError("detect accepted a > b")
    assert len(B.validate("x")) == 1
    print("[T64g] 4 bad trains and %d single parameter faults refused, each named once; "
          "g = 0, D_min = 0, a = b accepted; a > b refused naming both keys" % len(faults))


# ------------------------------------------------------------ T64h

def _session_suite():
    """Block 49's suite as a module, for its planted case (the bundle and the
    Session); needs the Sbi-extractor's checkout."""
    if not (os.environ.get("SBIX_CLONE") or os.environ.get("SBIX_DIR")):
        raise unittest.SkipTest("needs SBIX_CLONE or SBIX_DIR (the session's planted case)")
    path = os.path.join(HERE, "test_smoke_tool_session.py")
    spec = importlib.util.spec_from_file_location("_t49_suite", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_t64h_session():
    """T64h: Session.statistics keeps block 49's three keys and values and adds
    the three burst keys; Session.bursts; bad parameters give SessionError."""
    from scipy.stats import variation
    from sbitool import session
    assert session.STAT_KEYS == ("n", "rate_hz", "isi_cv")
    assert session.BURST_STAT_KEYS == ("burst_count", "burst_rate_per_min",
                                       "burst_spike_fraction")
    T49 = _session_suite()
    try:
        c = T49._case()
        S = c["S"]
        T = c["n_samples"] / T49.FS
        times = T49._times(c)
        dense = {"max_begin_isi_s": 2.0, "max_end_isi_s": 3.0, "min_ibi_s": 0.0,
                 "min_duration_s": 0.0, "min_spikes": 2}
        n_el, n_burst = 0, 0
        for par in (None, dense):
            for a, b, t0, t1 in ((None, None, 0.0, T), (2.5, 17.25, 2.5, 17.25),
                                 (0.0, 1.6, 0.0, 1.6)):
                st = S.statistics(a, b, bursts=par)
                bt = S.bursts(a, b, bursts=par)
                assert sorted(st) == sorted(times) == sorted(bt)
                for e, t in times.items():
                    v = st[e]
                    assert tuple(v)[:6] == session.STAT_KEYS + session.BURST_STAT_KEYS, tuple(v)
                    tt = t[(t >= t0) & (t < t1)]
                    # block 49's three keys, the same computation as the session's
                    assert v["n"] == tt.size and isinstance(v["n"], int)
                    assert v["rate_hz"] == tt.size / (t1 - t0)
                    cv = float(variation(np.diff(tt))) if tt.size >= 4 else None
                    assert v["isi_cv"] == cv, (e, v["isi_cv"], cv)
                    # the three new keys: bursts.detect / summary on the same spikes
                    idx = B.detect(tt, par)
                    sm = B.summary(int(tt.size), idx, t0, t1)
                    assert {k: v[k] for k in session.BURST_STAT_KEYS} == sm, (e, v, sm)
                    assert isinstance(bt[e], np.ndarray) and bt[e].dtype == np.float64
                    assert bt[e].shape == (idx.shape[0], 2), (bt[e].shape, idx.shape)
                    assert np.array_equal(bt[e], tt[idx].reshape(-1, 2))
                    n_el += 1
                    n_burst += idx.shape[0]
        assert n_burst > 0, "no burst in the planted case: the comparison is vacuous"
        # None = DEFAULTS
        assert S.statistics() == S.statistics(bursts=dict(B.DEFAULTS))
        # bad parameters, bad spans
        for bad in (_with(min_spikes=1), _with(max_begin_isi_s=0.3, max_end_isi_s=0.2),
                    {"min_spikes": 3}, "x", _with(foo=1)):
            T49._refused(lambda: S.statistics(bursts=bad))
            T49._refused(lambda: S.bursts(bursts=bad))
        T49._refused(lambda: S.bursts(2.0, 1.0))
    finally:
        T49._cleanup()
    print("[T64h] %d electrode-spans (defaults and a dense setting): block 49's 3 keys as "
          "computed by it, the 3 burst keys equal to detect/summary, %d bursts' times equal; "
          "5 bad parameter sets refused by both methods" % (n_el, n_burst))


CHECKS = [("test_t64a_reference", test_t64a_reference),
          ("test_t64b_planted", test_t64b_planted),
          ("test_t64c_thresholds", test_t64c_thresholds),
          ("test_t64d_edges", test_t64d_edges),
          ("test_t64e_no_merge", test_t64e_no_merge),
          ("test_t64f_summary", test_t64f_summary),
          ("test_t64g_refusals", test_t64g_refusals),
          ("test_t64h_session", test_t64h_session)]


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
