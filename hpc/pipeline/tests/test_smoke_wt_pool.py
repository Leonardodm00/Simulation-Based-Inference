"""Smoke test for the windows of a patch (wt_pool.py) -- Block W2 in
specs/LINDDUP_WINDOW_TEST.md (D-257).

Adapt this file for one algorithm: replace every EDIT marker and every
NotImplementedError. A check that does not apply is not deleted; make it
raise unittest.SkipTest("<reason>") so the summary shows why it was skipped.
Until a check is adapted it is reported as TODO and the run fails, so an
unadapted copy can never pass.

Checks, from the strongest oracle to the weakest
    test_known_answer   analytic or tabulated solution
    test_reference      independent implementation (library function, or
                        brute force on a tiny input)
    test_convergence    discretisations only: observed order p in
                        e(h) ~ C * h**p, where e(h) is the error at step h
    test_invariants     conservation laws, symmetries, bounds, normalisation
    test_contract       output shapes, dtypes and finiteness
    test_determinism    identical output for an identical seed
    test_edge_cases     degenerate or boundary inputs named in the spec

Run
    python tests/smoke/test_smoke_<algorithm>.py
        Prints the environment and a PASS / FAIL / ERROR / TODO / SKIP table,
        then the full message of every failure. Exit code 1 if any check
        failed, errored or is still TODO.
    python -m pytest tests/smoke -q
        The same checks through pytest (TODO checks show up as failures).

Debug
    A failed check_close() saves both arrays to
        tests/smoke/artifacts/<check name>.npz
    Inspect it with
        d = np.load("tests/smoke/artifacts/<check name>.npz")
        diff = d["actual"] - d["expected"]
        np.unravel_index(np.argmax(np.abs(diff)), diff.shape)

Add a check
    Define a function test_<something>() with no arguments that raises
    AssertionError on failure; the runner below and pytest both pick it up.

Keep this file pure ASCII (no Greek letters, dashes or arrows outside ASCII)
so it survives transfer to the cluster.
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
from numpy.testing import assert_allclose, assert_array_equal  # noqa: F401

import os

HERE = Path(__file__).resolve().parent
WT_DIR = HERE.parent / "projects" / "linddup" / "window_test"
sys.path.insert(0, str(WT_DIR))
import wt_common as WC  # noqa: E402
import wt_pool as WP  # noqa: E402

SEED = 12345  # the spec fixes none
REPORT_PACKAGES = ("numpy", "scipy")  
ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"
_SAVED_ARTIFACTS = []  # files written by check_close during this run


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


def observed_order(h, err):
    """Least-squares slope p of log e(h) = log C + p * log h.

    h: step sizes (any order); err: positive errors e(h) at those steps.
    """
    h = np.asarray(h, dtype=float)
    err = np.asarray(err, dtype=float)
    if np.any(err <= 0.0):
        raise ValueError("observed_order needs strictly positive errors")
    slope, _intercept = np.polyfit(np.log(h), np.log(err), 1)
    return float(slope)


# ---------------------------------------------------------------- inputs ---

DT = 0.01      # w_size [s]
SIG = 0.02     # gaussian_window [s]: sigma = 2 bins
TREC = 300.0   # s: K = 30000 bins
W = 3000       # bins per window: 10 windows
RATES = np.array([0.3, 1.0, 2.5, 4.0, 6.0, 9.0, 14.0, 20.0, 35.0])  # Hz, a 100-fold spread


def synth(rng, rates=RATES, trec=TREC, burst_gain=6.0):
    """Poisson spike trains with shared bursts: per-bin counts ~ Poisson(rate
    * envelope * DT), the spike placed uniformly inside its bin (sorted)."""
    K = int(trec / DT)
    env = np.ones(K)
    for t0 in rng.uniform(0, K - 300, size=int(trec / 8)):
        t0 = int(t0)
        env[t0:t0 + int(rng.integers(20, 120))] = burst_gain
    out = []
    for r in rates:
        c = rng.poisson(r * env * DT)
        bins = np.repeat(np.arange(K), c)
        t = (bins + rng.uniform(0.0, 1.0, size=bins.size)) * DT
        out.append(np.sort(np.minimum(t, trec - 1e-9)))
    return out


def traces(st, trec=TREC):
    return WP.electrode_traces(st, trec, DT, SIG)


def ref_pool(counts, smoothed, pool):
    return WP.pool_windows(counts, smoothed, W, pool)


# ---------------------------------------------------------------- checks ---

def test_known_answer():
    # (b) nine identical trains: weights mbar/m_e are all 1, so x^E = x^R and
    # x^N = x^R / mbar. Tolerance: both sides are float64 means of nine equal
    # values (at most one ulp apart) cast to float32 (eps 1.2e-7), so
    # rtol 1e-6 with atol 0 is a few float32 ulps.
    rng = make_rng()
    one = synth(rng, rates=np.array([5.0]))[0]
    counts, sm = traces([one.copy() for _ in range(9)])
    xr, info = ref_pool(counts, sm, "R")
    xe, _ = ref_pool(counts, sm, "E")
    xn, _ = ref_pool(counts, sm, "N")
    assert xr.shape == (10, W), xr.shape
    check_close("identical E vs R", xe, xr, rtol=1e-6, atol=0.0)
    expect_n = xr.astype(np.float64) / info["mbar"][info["kept"]][:, None]
    check_close("identical N vs R/mbar", xn, expect_n, rtol=1e-6, atol=0.0)
    # and the counts: with identical trains m_e = mbar exactly
    assert np.all(info["n_fired"] == 9)


def test_reference():
    # (a) x^R equals the extractor's subregion_ifr of the same members, cut at
    # the same windows. subregion_ifr pools the counts and filters once
    # (float32), x^R filters each electrode (float32) and averages in float64:
    # the two paths differ by float32 rounding, a few eps = 1.2e-7 of the
    # trace's scale, so the bound of the spec, 1e-5 * max(x^R), is ample.
    try:
        WC.use_extractor()
        import channel_subset_extraction as cse
    except Exception as exc:  # no extractor checkout: say so, never pass silently
        raise unittest.SkipTest("extractor not importable: %r (set WT_SBIX_DIR)" % (exc,))
    rng = make_rng()
    st = synth(rng)
    fs_raw = 10000.0
    n_samples = int(round(TREC * fs_raw))
    samples = [np.minimum(np.round(s * fs_raw).astype(np.int64), n_samples - 1) for s in st]
    samples = [np.sort(s) for s in samples]
    spikes = {k + 1: samples[k] for k in range(9)}
    inv = cse.PtrainInventory(spikes=spikes, n_samples=n_samples, fs_raw=fs_raw,
                              T_rec=n_samples / fs_raw, index_base=1)
    members = tuple(sorted(spikes))
    sub = cse.Subregion(center=members[0], members=members, mean_mfr=0.0, center_mfr=0.0)
    ref, fs = cse.subregion_ifr(inv, sub, w_size=DT, gaussian_window=SIG)
    # our input: the very same spike times as the extractor derives them
    st2 = [s.astype(np.float64) / fs_raw for s in samples]
    counts, sm = WP.electrode_traces(st2, inv.T_rec, DT, SIG)
    x, info = WP.pool_windows(counts, sm, W, "R")
    assert info["kept"].all()
    cut = np.stack([ref[s:s + W] for s in info["start"]])
    assert cut.shape == x.shape
    diff = float(np.max(np.abs(x.astype(np.float64) - cut.astype(np.float64))))
    bound = 1e-5 * float(x.max())
    assert diff <= bound, "max|diff| %.3e > bound %.3e" % (diff, bound)
    print("   (a) max|x^R - subregion_ifr| = %.2e (bound %.2e)" % (diff, bound))


def test_convergence():
    raise unittest.SkipTest("not a discretisation: no step size to refine")


def test_invariants():
    rng = make_rng()
    st = synth(rng)
    counts, sm = traces(st)

    # (c) doubling every spike of one electrode doubles its counts exactly,
    # changes x^R and leaves x^E unchanged. The doubled smoothed trace is the
    # float32-rounded filter of 2c, against 2 * the float32-rounded filter of
    # c: the two differ by float32 rounding of the trace, so the tolerance is
    # 1e-5 * max(x^E) (the spec's float32 scale), far below the effect on x^R.
    st2 = [s.copy() for s in st]
    st2[4] = np.sort(np.concatenate([st[4], st[4]]))
    counts2, sm2 = traces(st2)
    assert np.array_equal(counts2[4], 2 * counts[4]), "counts not doubled exactly"
    assert np.array_equal(np.delete(counts2, 4, 0), np.delete(counts, 4, 0))
    xr, _ = ref_pool(counts, sm, "R")
    xr2, _ = ref_pool(counts2, sm2, "R")
    xe, ie = ref_pool(counts, sm, "E")
    xe2, ie2 = ref_pool(counts2, sm2, "E")
    xn, _ = ref_pool(counts, sm, "N")
    xn2, _ = ref_pool(counts2, sm2, "N")
    # ISSUE (reported to the orchestrator): the spec says x^E is unchanged,
    # but mbar_j (W5) averages all nine m_{e,j}, so doubling one electrode
    # moves mbar_j and x^E = (1/n) sum (mbar/m_e) s_e is rescaled by
    # mbar'_j / mbar_j. What is invariant is the shape: x^N = x^E / mbar_j,
    # and x^E * mbar / mbar'. Tested in that form (same tolerance).
    ratio = (ie2["mbar"] / ie["mbar"])[ie["kept"]][:, None]
    dE = float(np.max(np.abs(xe2.astype(np.float64) / ratio - xe)))
    dN = float(np.max(np.abs(xn2.astype(np.float64) - xn)))
    dR = float(np.max(np.abs(xr2.astype(np.float64) - xr)))
    dE_raw = float(np.max(np.abs(xe2.astype(np.float64) - xe)))
    assert dE <= 1e-5 * float(xe.max()), "x^E/ratio moved by %.3e" % dE
    assert dN <= 1e-5 * float(xn.max()), "x^N moved by %.3e" % dN
    assert dR > 1e-2 * float(xr.max()), "x^R did not change (%.3e)" % dR
    print("   (c) doubling one electrode: max|d x^E| as written %.2e (spec: 0); "
          "rescaled by mbar'/mbar %.2e; max|d x^N| %.2e; max|d x^R| %.2e"
          % (dE_raw, dE, dN, dR))

    # (d) levels. h = ceil(4 sigma_bins) bounds gaussian_filter1d's radius
    # int(4 sigma + 0.5); a spike moves unit mass across a window edge only
    # when its bin is within h of that edge; "reflect" loses none at the
    # recording's ends. The bound is the spec's; float32 rounding added as
    # 1e-5 * (the level) since the means are of float32-rounded traces.
    sigma_bins = SIG / DT
    h = int(np.ceil(4.0 * sigma_bins))
    K = counts.shape[1]
    n_e = counts.shape[0]
    worst = {"R": 0.0, "E": 0.0, "N": 0.0}
    for pool in ("R", "E", "N"):
        x, info = ref_pool(counts, sm, pool)
        kept_starts = info["start"][info["kept"]]
        for row, s0 in enumerate(kept_starts):
            j = s0 // W
            mbar = info["mbar"][j]
            m = counts[:, s0:s0 + W].mean(axis=1)
            B = np.zeros(n_e)
            for edge in (s0, s0 + W):
                lo, hi = max(edge - h, 0), min(edge + h, K)
                B += counts[:, lo:hi].sum(axis=1)
            if pool == "R":
                bound = B.sum() / n_e / W
                level = mbar
                dev = abs(x[row].astype(np.float64).mean() - mbar)
            elif pool == "E":
                F = m > 0
                bound = np.sum((mbar / m[F]) * B[F]) / F.sum() / W
                level = mbar
                dev = abs(x[row].astype(np.float64).mean() - mbar)
            else:
                F = m > 0
                bound = np.sum((mbar / m[F]) * B[F]) / F.sum() / W / mbar
                level = 1.0
                dev = abs(x[row].astype(np.float64).mean() - 1.0)
            bound += 1e-5 * level
            assert dev <= bound, "pool %s window %d: |mean - level| %.3e > bound %.3e" % (
                pool, j, dev, bound)
            worst[pool] = max(worst[pool], dev / bound)
    print("   (d) worst deviation / bound: R %.2f, E %.2f, N %.2f" % (
        worst["R"], worst["E"], worst["N"]))

    # window starts (W3)
    assert WP.window_starts(120000, 18000) == [j * 18000 for j in range(6)]
    assert WP.window_starts(17999, 18000) == []
    assert WP.window_starts(18000, 18000) == [0]
    assert WP.window_starts(35999, 18000) == [0]


def test_contract():
    # (e) shapes, dtypes, finiteness, sign, same kept windows, exact scale
    rng = make_rng()
    st = synth(rng)
    variants = {"R": {"pool": "R", "scale": 1.0}, "E": {"pool": "E", "scale": 1.0},
                "N": {"pool": "N", "scale": 1.0}, "R_x0p5": {"pool": "R", "scale": 0.5},
                "R_x2": {"pool": "R", "scale": 2.0}}
    out = WP.patch_windows(st, TREC, DT, SIG, W, variants)
    assert list(out) == list(variants)
    counts, sm = traces(st)
    assert counts.dtype == np.float64 and sm.dtype == np.float64
    assert counts.shape == (9, 30000) and sm.shape == (9, 30000)
    assert np.all(counts == np.round(counts)) and counts.sum() == sum(
        int(np.sum(s < 30000 * DT)) for s in st)
    ref_kept = None
    for name, (x, info) in out.items():
        assert x.dtype == np.float32, (name, x.dtype)
        assert x.shape == (10, W), (name, x.shape)
        assert np.all(np.isfinite(x)) and np.all(x >= 0.0), name
        assert info["start"].dtype == np.int64 and info["n_fired"].dtype == np.int64
        assert info["mbar"].dtype == np.float64 and info["kept"].dtype == np.bool_
        for k in ("start", "mbar", "n_fired", "kept"):
            assert info[k].shape == (10,), (name, k, info[k].shape)
        if ref_kept is None:
            ref_kept = info["kept"].copy()
        assert np.array_equal(info["kept"], ref_kept)
    # scale exact: a power of two scales a float32 exactly, so equality is bitwise
    assert np.array_equal(out["R_x2"][0], np.float32(2.0) * out["R"][0])
    assert np.array_equal(out["R_x0p5"][0], np.float32(0.5) * out["R"][0])
    # the variants agree with pool_windows
    for name, pool in (("R", "R"), ("E", "E"), ("N", "N")):
        x, _ = ref_pool(counts, sm, pool)
        assert np.array_equal(out[name][0], x)
    # a non-dyadic scale: float32(a * pool in float64), to the last bit
    o = WP.patch_windows(st, TREC, DT, SIG, W, {"a": {"pool": "E", "scale": 0.3}})
    x64 = WP._pool64(counts, sm, W, "E")[0]
    assert np.array_equal(o["a"][0], (0.3 * x64).astype(np.float32))


def test_determinism():
    rng = make_rng()
    st = synth(rng)
    v = {"R": {"pool": "R", "scale": 1.0}, "E": {"pool": "E", "scale": 1.0}}
    a = WP.patch_windows(st, TREC, DT, SIG, W, v)
    b = WP.patch_windows(st, TREC, DT, SIG, W, v)
    for k in v:
        assert_array_equal(a[k][0], b[k][0])


def test_edge_cases():
    rng = make_rng()
    st = synth(rng)
    v = {"R": {"pool": "R", "scale": 1.0}, "E": {"pool": "E", "scale": 1.0},
         "N": {"pool": "N", "scale": 1.0}}

    # (f1) a silent electrode in one window: n_j = 8, mbar over all nine
    st1 = [s.copy() for s in st]
    j = 2
    st1[3] = st1[3][(st1[3] < j * W * DT) | (st1[3] >= (j + 1) * W * DT)]
    counts, sm = traces(st1)
    xe, info = ref_pool(counts, sm, "E")
    assert info["n_fired"][j] == 8 and info["n_fired"][0] == 9
    mb = counts[:, j * W:(j + 1) * W].sum() / 9.0 / W
    assert abs(info["mbar"][j] - mb) <= 1e-12 * mb, (info["mbar"][j], mb)
    # hand computation of (W7) for that window, other electrodes only
    cw = counts[:, j * W:(j + 1) * W]
    m = cw.mean(axis=1)
    hand = np.zeros(W)
    for e in range(9):
        if m[e] > 0:
            hand += (info["mbar"][j] / m[e]) * sm[e, j * W:(j + 1) * W]
    hand /= 8.0
    # float64 hand sum against the float64 vectorised sum, cast to float32:
    # one float32 ulp of the largest value
    check_close("silent electrode (W7) by hand", xe[j], hand, rtol=0.0,
                atol=2.4e-7 * float(hand.max()))

    # (f2) a window with all nine silent: dropped from every variant, counted
    st2 = [s[(s < 4 * W * DT) | (s >= 5 * W * DT)] for s in st]
    out = WP.patch_windows(st2, TREC, DT, SIG, W, v)
    for name, (x, info) in out.items():
        assert x.shape == (9, W), (name, x.shape)
        assert info["kept"].shape == (10,) and int((~info["kept"]).sum()) == 1
        assert not info["kept"][4] and info["n_fired"][4] == 0 and info["mbar"][4] == 0.0
        assert np.all(np.isfinite(x))
    # the other windows are unchanged by the dropped one
    keep = np.delete(np.arange(10), 4)
    full = WP.patch_windows(st, TREC, DT, SIG, W, v)
    # (the smoothing leaks across the edges of window 4 into windows 3 and 5,
    # so only windows 0, 1, 2, 7, 8, 9 are compared; 0.0 tolerance: the same
    # arithmetic on identical inputs away from the emptied bins)
    for name in v:
        for row, jj in enumerate(keep):
            if jj in (0, 1, 2, 6, 7, 8, 9):
                a = out[name][0][row]
                b = full[name][0][jj]
                assert np.array_equal(a, b), (name, jj)

    # (f3) K not a multiple of W: the tail is ignored
    trec = 305.0
    st3 = [s[s <= trec] for s in synth(make_rng(7), trec=trec)]
    o3 = WP.patch_windows(st3, trec, DT, SIG, W, v)
    assert o3["R"][0].shape == (10, W)
    assert WP.electrode_traces(st3, trec, DT, SIG)[0].shape == (9, 30500)
    # (f4) T_rec shorter than a window: no window, empty arrays
    st4 = [s[s <= 20.0] for s in st]
    o4 = WP.patch_windows(st4, 20.0, DT, SIG, W, v)
    for name, (x, info) in o4.items():
        assert x.shape == (0, W) and x.dtype == np.float32
        assert all(info[k].shape == (0,) for k in ("start", "mbar", "n_fired", "kept"))

    # refusals
    def refuses(fn, *a):
        try:
            fn(*a)
        except ValueError:
            return True
        return False
    assert refuses(WP.patch_windows, [], TREC, DT, SIG, W, v), "no electrode"
    assert refuses(WP.patch_windows, st, TREC, DT, SIG, 0, v), "W < 1"
    bad = [s.copy() for s in st]
    bad[0] = np.append(bad[0], TREC + 1.0)
    assert refuses(WP.patch_windows, bad, TREC, DT, SIG, W, v), "spike after T_rec"
    bad[0] = np.append(st[0], -0.1)
    assert refuses(WP.patch_windows, bad, TREC, DT, SIG, W, v), "negative spike time"
    counts, sm = traces(st)
    assert refuses(WP.pool_windows, counts, sm, W, "Q"), "unknown pool"
    assert refuses(WP.patch_windows, st, TREC, DT, SIG, W, {"a": {"pool": "Q", "scale": 1.0}})
    # a spike at exactly T_rec is accepted ([0, T_rec] closed)
    ok = [s.copy() for s in st]
    ok[0] = np.append(ok[0], TREC)
    WP.patch_windows(ok, TREC, DT, SIG, W, v)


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
            status, detail = "PASS", ""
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
