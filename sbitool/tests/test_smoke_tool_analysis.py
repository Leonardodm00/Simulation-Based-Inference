#!/usr/bin/env python3
"""Smoke test of block 67: the computations of the working layouts
(specs/SPEC.md block 67, "Test oracles", checks T67*).

Every check is written from the oracles of the block's entry in
specs/SPEC.md. A check that cannot run here is not deleted: it raises
unittest.SkipTest("<reason>"), so the summary shows why. Every tolerance is
justified where it is used; the measured differences are printed.

Checks
    test_t67a_isi          isi_histogram against the bars SpikeInterface's
                           plot_isi_distribution draws (matplotlib, Agg) on a
                           NumpySorting of the same trains, for three (window,
                           bin) pairs, and the empty and one-spike trains
    test_t67b_kde          kde against scipy.stats.gaussian_kde called directly;
                           h against c n^(-1/5) numpy.std(v, ddof=1); None cases
    test_t67c_box          box against matplotlib.cbook.boxplot_stats(v, whis=1.5)
                           on 200 seeded samples of sizes 1 to 300 (ties, heavy tails)
    test_t67d_harmonic     harmonic_fill: the neighbour-mean residual, the known
                           cells bit for bit, a dense numpy.linalg.solve of the
                           same system on 50 random masks, a linear field with
                           holes, the full and the empty mask
    test_t67e_map          map_fields: a linear field reproduced at the pixel
                           centres, the opacity around holes, a constant field
                           under smoothing, the smoothing itself, the shapes
    test_t67f_traces       envelope and the two views against plain loops; the
                           envelope's view contains the samples' view (200 random
                           views) and equals it on coinciding columns;
                           view_columns at the recording's two ends
    test_t67g_small        mean_isi, column_bounds, mid_range, voltage_scale,
                           line_amplitude on values worked by hand
    test_t67h_refusals     every refusal raises AnalysisError (a ValueError)
    test_t73a_histogram    block 73: histogram against numpy.histogram called
                           directly on the defined values; its None cases and
                           refusals
    test_t86d_bin_rules    block 86: the rule names against
                           numpy.histogram_bin_edges and numpy.histogram; the
                           cap of 200 bins (100 close values and one outlier),
                           also where numpy could not allocate the edges

Run
    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 \
        python3 sbitool/tests/test_smoke_tool_analysis.py [check ...]
        (T67a needs spikeinterface 0.106 and matplotlib, T67c matplotlib;
        without them those checks SKIP.) Prints a PASS / FAIL / ERROR /
        TODO / SKIP table, then the full message of every failure. Exit 1 if
        any check failed, errored or is still TODO.

Pure ASCII, LF only.
"""

import math
import os
import sys
import time
import traceback
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

SEED = 20261130  # every random number of this file derives from it

import numpy as np  # noqa: E402

from sbitool import analysis as A  # noqa: E402


def _rng(k):
    return np.random.default_rng([SEED, k])


def _raises(fn, *args, **kw):
    """True when fn(*args, **kw) raises AnalysisError (checked a ValueError)."""
    try:
        fn(*args, **kw)
    except A.AnalysisError as exc:
        assert isinstance(exc, ValueError)
        return True
    return False


# ------------------------------------------------------------------ T67a

def test_t67a_isi():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from spikeinterface.core import NumpySorting
        from spikeinterface.widgets import plot_isi_distribution
        import spikeinterface
    except ImportError as exc:
        raise unittest.SkipTest("spikeinterface or matplotlib not importable: %s" % exc)
    fs = 20000.0
    rng = _rng(1)
    trains = {
        1: np.sort(rng.choice(200000, size=400, replace=False)).astype(np.int64),   # ~ 20 Hz over 10 s
        2: np.sort(rng.choice(200000, size=1500, replace=False)).astype(np.int64),  # busy, many short ISIs
        3: np.cumsum(rng.integers(1, 3000, size=60)).astype(np.int64),              # sparse
        4: np.array([], dtype=np.int64),                                            # empty train
        5: np.array([12345], dtype=np.int64),                                       # one spike
        6: np.array([0, 40000, 90000], dtype=np.int64),                             # intervals all beyond the window
    }
    uids = sorted(trains)
    n_bars = 0
    for (w, b) in [(100.0, 1.0), (50.0, 0.5), (200.0, 2.5)]:
        srt = NumpySorting.from_unit_dict([trains], sampling_frequency=fs)
        wdg = plot_isi_distribution(srt, unit_ids=uids, window_ms=w, bin_ms=b, backend="matplotlib")
        for k, u in enumerate(uids):
            ax = wdg.axes.flatten()[k]
            xs = np.array([p.get_x() for p in ax.patches], dtype=np.float64)
            hs = np.array([p.get_height() for p in ax.patches], dtype=np.float64)
            ws = np.array([p.get_width() for p in ax.patches], dtype=np.float64)
            r = A.isi_histogram(trains[u], fs, window_ms=w, bin_ms=b)
            e = r["edges_ms"]
            B = e.size - 1
            assert e.dtype == np.float64 and r["counts"].dtype == np.int64 and r["counts"].shape == (B,), r
            assert np.array_equal(e, np.arange(0, w, b)), (w, b)
            # the bars: left edges and widths exactly, heights exactly (the same numpy.histogram call)
            assert xs.size == B and np.array_equal(xs, e[:-1]), (u, w, b, xs.size, B)
            assert np.all(ws == b), (u, w, b)
            isi = np.diff(trains[u] / fs * 1000.0)
            assert r["n_intervals"] == isi.size, (u, r["n_intervals"])
            assert r["n_in_window"] == int(np.sum((isi >= e[0]) & (isi <= e[-1]))), (u, w, b)
            assert np.array_equal(r["counts"], np.histogram(isi, bins=e)[0]), (u, w, b)
            if r["n_in_window"] == 0:
                assert r["density"] is None, (u, w, b)
                assert np.all(np.isnan(hs)), (u, w, b, hs[:5])   # the widget's 0 / 0
            else:
                d = r["density"]
                assert d.dtype == np.float64 and d.shape == (B,)
                assert np.array_equal(d, hs), (u, w, b, float(np.max(np.abs(d - hs))))
                # the density is counts / (n_in_window * bin widths): float64 roundoff of one
                # division and one product, so 1e-12 relative
                ref = r["counts"] / (r["n_in_window"] * np.diff(e))
                assert np.allclose(d, ref, rtol=1e-12, atol=0), (u, w, b)
            n_bars += B
        plt.close("all")
    print("[T67a] isi_histogram equals the widget's bars bit for bit (spikeinterface %s): "
          "3 (window, bin) pairs x 6 trains (empty, one spike, none in the window), %d bars"
          % (spikeinterface.__version__, n_bars))


# ------------------------------------------------------------------ T67b

def test_t67b_kde():
    from scipy.stats import gaussian_kde
    rng = _rng(2)
    worst_f, worst_h, worst_hk, n_cases = 0.0, 0.0, 0.0, 0
    for case in range(40):
        n = int(rng.integers(2, 200))
        v = rng.normal(5.0, 2.0, size=n) if case % 2 else rng.lognormal(0.0, 1.0, size=n)
        if case % 5 == 0:
            v = np.round(v, 1)                        # ties
        if np.unique(v).size < 2:
            continue
        c = float(rng.uniform(0.3, 3.0))
        npts = int(rng.integers(2, 60))
        lst = list(v) + [None, float("nan")]          # undefined electrodes are dropped
        r = A.kde(lst, c=c, n_points=npts)
        kd = gaussian_kde(v, bw_method=c * n ** (-1 / 5))
        xs = np.linspace(v.min(), v.max(), npts)
        assert r["n"] == n and r["xs"].shape == (npts,) and r["f"].shape == (npts,)
        assert np.array_equal(r["xs"], xs)
        worst_f = max(worst_f, float(np.max(np.abs(r["f"] - kd(xs)))))
        assert np.array_equal(r["f"], kd(xs)), case
        h = c * n ** (-1 / 5) * np.std(v, ddof=1)
        # the estimator's covariance is factor^2 times numpy.cov (ddof 1), so h agrees to a few ulps
        worst_h = max(worst_h, abs(r["h"] - h) / h)
        worst_hk = max(worst_hk, abs(r["h"] - math.sqrt(kd.covariance[0, 0])))
        n_cases += 1
    assert worst_f == 0.0 and worst_hk == 0.0
    assert worst_h <= 1e-12, worst_h
    # None: n < 2 (after dropping), all values equal
    for bad in ([], [1.0], [None, 2.0, float("nan")], [3.0, 3.0, 3.0], [None, 4.0, 4.0]):
        assert A.kde(bad) is None, bad
    print("[T67b] kde: %d cases equal to gaussian_kde (max |f diff| %g); h vs c n^(-1/5) sd(ddof 1): "
          "max relative diff %.2e (tolerance 1e-12); 5 None cases" % (n_cases, worst_f, worst_h))


# ------------------------------------------------------------------ T67c

def test_t67c_box():
    try:
        from matplotlib.cbook import boxplot_stats
        import matplotlib
    except ImportError as exc:
        raise unittest.SkipTest("matplotlib not importable: %s" % exc)
    rng = _rng(3)
    worst = 0.0
    n_fall, n_fliers = 0, 0
    sizes = np.concatenate([np.arange(1, 21), rng.integers(1, 301, size=180)])
    for i, n in enumerate(sizes):
        n = int(n)
        kind = i % 4
        if kind == 0:
            v = rng.normal(size=n)
        elif kind == 1:
            v = rng.standard_cauchy(size=n)                   # heavy tails
        elif kind == 2:
            v = rng.integers(0, 4, size=n).astype(float)      # many ties
        else:
            v = np.round(rng.standard_t(1.5, size=n), 1)      # ties and heavy tails
        r = A.box(list(v) + [None])
        m = boxplot_stats(v, whis=1.5)[0]
        assert r["n"] == n
        for key in ("q1", "med", "q3", "whislo", "whishi", "iqr"):
            d = abs(r[key] - float(m[key]))
            worst = max(worst, d)
            # numpy.quantile (q 0.25, 0.5, 0.75) and matplotlib's numpy.percentile (q 25, 50, 75)
            # run the same linear interpolation on exactly representable q: bit for bit
            assert d == 0.0, (i, n, key, r[key], m[key])
        fl = np.sort(np.asarray(m["fliers"], dtype=np.float64))
        assert np.array_equal(r["fliers"], fl), (i, n, r["fliers"], fl)
        n_fliers += fl.size
        n_fall += (r["whishi"] == r["q3"]) + (r["whislo"] == r["q1"])
    # the fallback, made sure of: no value in [q3, q3 + 1.5 iqr] (whishi = q3 = 2.5) and none in
    # [q1 - 1.5 iqr, q1] (whislo = q1 = -2.5)
    for v, key, val in (([0.0, 0.0, 0.0, 10.0], "whishi", 2.5), ([0.0, 0.0, 0.0, -10.0], "whislo", -2.5)):
        r, m = A.box(v), boxplot_stats(np.asarray(v), whis=1.5)[0]
        assert r[key] == val == float(m[key]) and r["fliers"].size == 1, (v, r, m)
    assert A.box([]) is None and A.box([None, float("nan")]) is None
    print("[T67c] box equals boxplot_stats (matplotlib %s) on %d samples of sizes %d..%d: max |diff| %g; "
          "%d fliers; %d whiskers at q1 / q3 (the fallback or a value there); None for n = 0"
          % (matplotlib.__version__, sizes.size, int(sizes.min()), int(sizes.max()), worst, n_fliers, n_fall))


# ------------------------------------------------------------------ T67d

def _dense_fill(V, M):
    """The reference's dense system (an_ref.py's loop) on an R x C grid."""
    R, C = V.shape
    unk = [(r, c) for r in range(R) for c in range(C) if M[r, c] != 1]
    idx = {q: i for i, q in enumerate(unk)}
    Ad = np.zeros((len(unk), len(unk)))
    b = np.zeros(len(unk))
    for i, (r, c) in enumerate(unk):
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            rr, cc = r + dr, c + dc
            if 0 <= rr < R and 0 <= cc < C:
                Ad[i, i] += 1
                if M[rr, cc] == 1:
                    b[i] += V[rr, cc]
                else:
                    Ad[i, idx[(rr, cc)]] -= 1
    Vs = V.astype(np.float64).copy()
    if unk:
        x = np.linalg.solve(Ad, b)
        for i, q in enumerate(unk):
            Vs[q] = x[i]
    return Vs


def _neighbour_mean(X, r, c):
    R, C = X.shape
    vals = [X[r + dr, c + dc] for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))
            if 0 <= r + dr < R and 0 <= c + dc < C]
    return sum(vals) / len(vals)


def test_t67d_harmonic():
    rng = _rng(4)
    worst_res, worst_dense, n_holes = 0.0, 0.0, 0
    for case in range(50):
        R, C = int(rng.integers(1, 13)), int(rng.integers(1, 10))
        V = rng.normal(0.0, 10.0, size=(R, C))
        M = (rng.random((R, C)) > rng.uniform(0.1, 0.9)).astype(np.float64)
        if M.sum() == 0:
            M[int(rng.integers(R)), int(rng.integers(C))] = 1.0
        V[M == 0] = np.nan                       # V is ignored where M = 0
        V0, M0 = V.copy(), M.copy()
        Vs = A.harmonic_fill(V, M)
        assert np.array_equal(V, V0, equal_nan=True) and np.array_equal(M, M0)   # inputs untouched
        assert Vs.shape == (R, C) and Vs.dtype == np.float64 and np.all(np.isfinite(Vs))
        k = M == 1
        assert np.array_equal(Vs[k], V[k]), case          # the known cells bit for bit
        for r, c in zip(*np.nonzero(M == 0)):
            d = abs(Vs[r, c] - _neighbour_mean(Vs, r, c))
            worst_res = max(worst_res, d)
            n_holes += 1
        # the Laplacian's condition number on a 12 x 9 grid is O(100); values O(10): roundoff
        # is O(1e-13), so 1e-10 absolute
        D = _dense_fill(np.where(M == 1, V, 0.0), M)
        worst_dense = max(worst_dense, float(np.max(np.abs(Vs - D))))
    assert worst_res <= 1e-10, worst_res
    assert worst_dense <= 1e-10, worst_dense
    # a linear field a + b r + c c is harmonic: interior holes are reproduced
    R, C = 12, 9
    rr, cc = np.meshgrid(np.arange(R), np.arange(C), indexing="ij")
    L = 3.5 - 1.25 * rr + 0.75 * cc
    M = np.ones((R, C))
    for (r, c) in [(1, 1), (2, 1), (2, 2), (5, 4), (5, 5), (6, 5), (9, 7), (10, 7), (10, 6)]:
        M[r, c] = 0.0
    Vl = np.where(M == 1, L, -999.0)
    lin = float(np.max(np.abs(A.harmonic_fill(Vl, M) - L)))
    assert lin <= 1e-10, lin
    full = A.harmonic_fill(L, np.ones((R, C), dtype=np.int64))
    assert np.array_equal(full, L)
    assert A.harmonic_fill(L, np.zeros((R, C))) is None
    print("[T67d] harmonic_fill on 50 random masks (grids up to 12 x 9, %d holes): neighbour-mean "
          "residual %.2e, vs dense solve %.2e (tolerance 1e-10); known cells bit for bit; "
          "linear field with 9 interior holes %.2e; full mask returns V; empty mask None"
          % (n_holes, worst_res, worst_dense, lin))


# ------------------------------------------------------------------ T67e

def test_t67e_map():
    from scipy.ndimage import gaussian_filter
    pitch = 100.0
    # a linear field without holes, at the pixel centres
    worst_lin = 0.0
    for (R, C, k) in [(5, 4, 1), (4, 6, 4), (8, 8, 7), (2, 2, 3)]:
        rr, cc = np.meshgrid(np.arange(R), np.arange(C), indexing="ij")
        V = 2.0 + 0.5 * rr - 1.5 * cc
        f = A.map_fields(V, np.ones((R, C)), pitch, k)
        ps = pitch / k
        assert f["pixel_um"] == ps
        assert f["colour"].shape == ((R - 1) * k, (C - 1) * k) == f["opacity"].shape
        assert f["filled"].shape == (R, C) and np.array_equal(f["filled"], V)
        y = (np.arange((R - 1) * k) + 0.5) * ps / pitch      # in electrode units
        x = (np.arange((C - 1) * k) + 0.5) * ps / pitch
        Y, X = np.meshgrid(y, x, indexing="ij")
        # bilinear interpolation of a linear field is exact: float64 roundoff of O(10) values
        worst_lin = max(worst_lin, float(np.max(np.abs(f["colour"] - (2.0 + 0.5 * Y - 1.5 * X)))))
        assert np.all(np.abs(f["opacity"] - 1.0) <= 1e-12)
    assert worst_lin <= 1e-10, worst_lin
    # the opacity: 1 (to 1e-12) where no hole is within one pitch (in both coordinates: the
    # pixel's cell has no hole at a corner), below 1 around a hole; the smallest corner
    # weight is (0.5 / k)^2 >= 0.0039 for k <= 8, so "below" is tested as < 1 - 1e-6
    R, C, k = 7, 6, 4
    M = np.ones((R, C))
    holes = [(0, 0), (3, 2), (3, 3), (6, 5)]
    for h in holes:
        M[h] = 0.0
    V = _rng(5).normal(size=(R, C))
    f = A.map_fields(V, M, pitch, k)
    ps = pitch / k
    yc = (np.arange((R - 1) * k) + 0.5) * ps
    xc = (np.arange((C - 1) * k) + 0.5) * ps
    n_one = n_below = 0
    for i, yy in enumerate(yc):
        for j, xx in enumerate(xc):
            near = any(abs(yy - hr * pitch) < pitch and abs(xx - hc * pitch) < pitch for hr, hc in holes)
            o = f["opacity"][i, j]
            if near:
                assert o < 1.0 - 1e-6, (i, j, o)
                n_below += 1
            else:
                assert abs(o - 1.0) <= 1e-12, (i, j, o)
                n_one += 1
    assert np.all(f["opacity"] >= 0.0)
    # the smoothing is gaussian_filter of the unsmoothed colour, bit for bit; the opacity unchanged
    g = A.map_fields(V, M, pitch, k, smooth_um=37.5)
    assert np.array_equal(g["colour"], gaussian_filter(f["colour"], 37.5 / ps, mode="reflect", truncate=4.0))
    assert np.array_equal(g["opacity"], f["opacity"]) and np.array_equal(g["filled"], f["filled"])
    # a constant field stays constant under smoothing (holes filled with the constant); the
    # filter's weights sum to 1 to roundoff: 1e-12 relative
    Vc = np.full((R, C), 3.25)
    Vc[M == 0] = np.nan
    h = A.map_fields(Vc, M, pitch, k, smooth_um=120.0)
    const = float(np.max(np.abs(h["colour"] - 3.25)))
    assert const <= 3.25 * 1e-12, const
    assert A.map_fields(V, np.zeros((R, C)), pitch, k) is None
    print("[T67e] map_fields: linear field at the pixel centres %.2e (tolerance 1e-10); opacity 1 on %d "
          "pixels, < 1 on %d near 4 holes; smoothing = gaussian_filter bit for bit; constant field "
          "under smoothing %.2e; shapes; empty mask None" % (worst_lin, n_one, n_below, const))


# ------------------------------------------------------------------ T67f

def _loop_columns(n, fs, v0, v1, npx):
    """The pixel columns as an_ref.py computes them, in plain Python."""
    out = []
    for j in range(npx):
        sa = math.floor((v0 + (v1 - v0) * j / npx) * fs)
        sb = max(sa + 1, math.floor((v0 + (v1 - v0) * (j + 1) / npx) * fs))
        sa = max(0, min(n - 1, sa))
        sb = max(sa + 1, min(n, sb))
        out.append((sa, sb))
    return out


def test_t67f_traces():
    rng = _rng(6)
    n, nch, fs = 3001, 3, 1000.0
    tr = rng.normal(size=(n, nch)).astype(np.float32) * 50.0
    # the envelope against plain loops
    for ncol in (1, 7, 100, 3001):
        env = A.envelope(tr, ncol)
        assert env.shape == (nch, ncol, 2) and env.dtype == np.float32
        bnd = [(j * n) // ncol for j in range(ncol + 1)]
        assert A.column_bounds(n, ncol).tolist() == bnd
        for ch in range(nch):
            for j in (0, ncol // 2, ncol - 1):
                seg = [float(x) for x in tr[bnd[j]:bnd[j + 1], ch]]
                assert env[ch, j, 0] == min(seg) and env[ch, j, 1] == max(seg), (ncol, ch, j)
    ncol = 100
    env = A.envelope(tr, ncol)
    bnd = A.column_bounds(n, ncol).tolist()
    # the views against plain loops, and the containment, on 200 random views
    n_views, n_cols_checked = 0, 0
    for it in range(200):
        span = float(rng.choice([0.005, 0.05, 0.4, 3.5]))
        v0 = float(rng.uniform(-0.2, n / fs - 0.001))
        v1 = v0 + span * float(rng.uniform(0.2, 1.0))
        npx = int(rng.integers(1, 120))
        cols = A.view_columns(n, fs, v0, v1, npx)
        assert cols.dtype == np.int64 and cols.shape == (npx, 2)
        lc = _loop_columns(n, fs, v0, v1, npx)
        assert cols.tolist() == [list(x) for x in lc], (v0, v1, npx)
        ve = A.view_from_envelope(env, n, fs, v0, v1, npx)
        assert ve.shape == (nch, npx, 2) and ve.dtype == np.float32
        for j, (sa, sb) in enumerate(lc):
            c0 = max(k for k in range(ncol) if bnd[k] <= sa)
            c1 = max(c0, max(k for k in range(ncol) if bnd[k] < sb))
            for ch in range(nch):
                assert ve[ch, j, 0] == min(float(env[ch, k, 0]) for k in range(c0, c1 + 1))
                assert ve[ch, j, 1] == max(float(env[ch, k, 1]) for k in range(c0, c1 + 1))
        # the samples' view from a window holding the columns' range
        lo, hi = min(a for a, _ in lc), max(b for _, b in lc)
        k0 = max(0, lo - int(rng.integers(0, 5)))
        k1 = min(n, hi + int(rng.integers(0, 5)))
        vs = A.view_from_samples(tr[k0:k1], k0, n, fs, v0, v1, npx)
        assert vs.shape == (nch, npx, 2) and vs.dtype == np.float32
        for j, (sa, sb) in enumerate(lc):
            for ch in range(nch):
                seg = [float(x) for x in tr[sa:sb, ch]]
                assert vs[ch, j, 0] == min(seg) and vs[ch, j, 1] == max(seg), (it, j, ch)
        # containment: the envelope's view contains the samples' view
        assert np.all(ve[:, :, 0] <= vs[:, :, 0]) and np.all(ve[:, :, 1] >= vs[:, :, 1]), it
        n_views += 1
        n_cols_checked += npx
    # coinciding columns: fs and the column width powers of 2, so the floors are exact
    fs2, m, ncol2 = 1024.0, 16, 64
    n2 = m * ncol2
    tr2 = rng.normal(size=(n2, 2)).astype(np.float32)
    env2 = A.envelope(tr2, ncol2)
    n_eq = 0
    for (ca, cb, per) in [(0, 64, 1), (3, 11, 1), (10, 30, 2), (40, 64, 4), (5, 6, 1)]:
        v0, v1 = ca * m / fs2, cb * m / fs2
        npx = (cb - ca) // per
        cols = A.view_columns(n2, fs2, v0, v1, npx)
        assert cols.tolist() == [[(ca + per * j) * m, (ca + per * (j + 1)) * m] for j in range(npx)], (ca, cb)
        ve = A.view_from_envelope(env2, n2, fs2, v0, v1, npx)
        vs = A.view_from_samples(tr2, 0, n2, fs2, v0, v1, npx)
        assert np.array_equal(ve, vs), (ca, cb, per)
        n_eq += 1
    # view_columns at the recording's two ends
    c = A.view_columns(1000, 1000.0, -0.5, 0.01, 4)          # starts before the recording
    assert c.tolist() == [[0, 1], [0, 1], [0, 1], [0, 10]], c.tolist()
    c = A.view_columns(1000, 1000.0, 0.99, 1.5, 4)           # ends after it
    assert c.tolist() == [[990, 1000], [999, 1000], [999, 1000], [999, 1000]], c.tolist()
    c = A.view_columns(1000, 1000.0, 0.0, 1.0, 1)            # the whole recording in one column
    assert c.tolist() == [[0, 1000]]
    c = A.view_columns(1000, 1000.0, 0.998, 1.0, 5)          # columns narrower than a sample, at the end
    assert c.tolist() == [[998, 999], [998, 999], [998, 999], [999, 1000], [999, 1000]], c.tolist()
    c = A.view_columns(1000, 1000.0, 0.0, 0.002, 4)          # and at the start
    assert c.tolist() == [[0, 1], [0, 1], [1, 2], [1, 2]], c.tolist()
    # a view that lies wholly outside: every column the first or the last sample
    assert A.view_columns(1000, 1000.0, 5.0, 6.0, 3).tolist() == [[999, 1000]] * 3
    assert A.view_columns(1000, 1000.0, -6.0, -5.0, 3).tolist() == [[0, 1]] * 3
    print("[T67f] envelope = plain loops (4 column counts); view_columns, view_from_envelope and "
          "view_from_samples = plain loops on %d random views (%d pixel columns); the envelope's "
          "view contains the samples' view on all; equal on %d views of coinciding columns; "
          "view_columns at the two ends (7 cases)" % (n_views, n_cols_checked, n_eq))


# ------------------------------------------------------------------ T67g

def test_t67g_small():
    assert A.mean_isi([]) is None and A.mean_isi([1.5]) is None
    assert A.mean_isi([1.0, 2.0, 4.0, 7.0]) == 2.0                    # (7 - 1) / 3
    assert A.mean_isi(np.array([0.5, 0.5])) == 0.0
    assert A.column_bounds(10, 3).tolist() == [0, 3, 6, 10]
    assert A.column_bounds(5, 5).tolist() == [0, 1, 2, 3, 4, 5]
    assert A.column_bounds(7, 1).dtype == np.int64
    view = np.array([[[-2.0, 4.0], [1.0, 1.5]], [[-10.0, -3.0], [0.0, 0.0]]], dtype=np.float32)
    mr = A.mid_range(view)
    assert mr.dtype == np.float32 and mr.tolist() == [[1.0, 1.25], [-6.5, 0.0]]
    assert A.line_amplitude(view) == 10.0
    assert A.line_amplitude(np.array([[[0.5, 3.0]]])) == 3.0
    # the mean of the defined noise levels: (2 + 4 + 6) / 3 = 4, times 5
    assert A.voltage_scale([2.0, None, 4.0, float("nan"), 6.0], 5.0) == 20.0
    assert A.voltage_scale(np.array([1.5, 2.5]), 4) == 8.0
    print("[T67g] mean_isi, column_bounds, mid_range, line_amplitude, voltage_scale on hand-worked values")


# ------------------------------------------------------------------ T67h

def test_t67h_refusals():
    tr = np.zeros((10, 2), dtype=np.float32)
    env = A.envelope(tr, 5)
    V, M = np.zeros((3, 3)), np.ones((3, 3))
    cases = [
        ("mean_isi unsorted", A.mean_isi, ([2.0, 1.0],), {}),
        ("mean_isi NaN", A.mean_isi, ([1.0, float("nan")],), {}),
        ("mean_isi 2-D", A.mean_isi, (np.zeros((2, 2)),), {}),
        ("isi fs 0", A.isi_histogram, ([1, 2], 0.0), {}),
        ("isi fs nan", A.isi_histogram, ([1, 2], float("nan")), {}),
        ("isi window == bin", A.isi_histogram, ([1, 2], 1000.0), {"window_ms": 1.0, "bin_ms": 1.0}),
        ("isi window < bin", A.isi_histogram, ([1, 2], 1000.0), {"window_ms": 0.5, "bin_ms": 1.0}),
        ("isi bin 0", A.isi_histogram, ([1, 2], 1000.0), {"bin_ms": 0.0}),
        ("isi bin negative", A.isi_histogram, ([1, 2], 1000.0), {"bin_ms": -1.0}),
        ("isi samples 2-D", A.isi_histogram, (np.zeros((2, 2)), 1000.0), {}),
        ("isi samples strings", A.isi_histogram, (["a", "b"], 1000.0), {}),
        ("kde c 0", A.kde, ([1.0, 2.0],), {"c": 0.0}),
        ("kde c inf", A.kde, ([1.0, 2.0],), {"c": float("inf")}),
        ("kde n_points 1", A.kde, ([1.0, 2.0],), {"n_points": 1}),
        ("kde n_points float", A.kde, ([1.0, 2.0],), {"n_points": 31.0}),
        ("kde inf value", A.kde, ([1.0, float("inf")],), {}),
        ("kde string value", A.kde, ([1.0, "2"],), {}),
        ("box whis negative", A.box, ([1.0, 2.0],), {"whis": -1.0}),
        ("box inf value", A.box, ([1.0, float("-inf")],), {}),
        ("box not a sequence", A.box, (3.0,), {}),
        ("fill shapes", A.harmonic_fill, (np.zeros((3, 3)), np.ones((3, 2))), {}),
        ("fill M not 0/1", A.harmonic_fill, (V, np.full((3, 3), 0.5)), {}),
        ("fill V NaN where known", A.harmonic_fill, (np.full((3, 3), np.nan), M), {}),
        ("fill 1-D", A.harmonic_fill, (np.zeros(3), np.ones(3)), {}),
        ("fill empty", A.harmonic_fill, (np.zeros((0, 3)), np.ones((0, 3))), {}),
        ("map R 1", A.map_fields, (np.zeros((1, 3)), np.ones((1, 3)), 100.0, 2), {}),
        ("map pitch 0", A.map_fields, (V, M, 0.0, 2), {}),
        ("map px 0", A.map_fields, (V, M, 100.0, 0), {}),
        ("map px float", A.map_fields, (V, M, 100.0, 2.0), {}),
        ("map px bool", A.map_fields, (V, M, 100.0, True), {}),
        ("map smooth negative", A.map_fields, (V, M, 100.0, 2), {"smooth_um": -1.0}),
        ("bounds n_cols 0", A.column_bounds, (10, 0), {}),
        ("bounds n_cols > n", A.column_bounds, (10, 11), {}),
        ("bounds n 0", A.column_bounds, (0, 1), {}),
        ("envelope 1-D", A.envelope, (np.zeros(10), 2), {}),
        ("envelope n_cols > n", A.envelope, (tr, 11), {}),
        ("columns v1 == v0", A.view_columns, (10, 1000.0, 0.5, 0.5, 3), {}),
        ("columns v1 < v0", A.view_columns, (10, 1000.0, 0.5, 0.4, 3), {}),
        ("columns n_px 0", A.view_columns, (10, 1000.0, 0.0, 0.01, 0), {}),
        ("columns fs 0", A.view_columns, (10, 0.0, 0.0, 0.01, 3), {}),
        ("columns v0 nan", A.view_columns, (10, 1000.0, float("nan"), 0.01, 3), {}),
        ("columns n 0", A.view_columns, (0, 1000.0, 0.0, 0.01, 3), {}),
        ("samples outside (before)", A.view_from_samples, (tr[2:], 2, 10, 1000.0, 0.0, 0.01, 3), {}),
        ("samples outside (after)", A.view_from_samples, (tr[:8], 0, 10, 1000.0, 0.0, 0.01, 3), {}),
        ("samples k0 negative", A.view_from_samples, (tr, -1, 10, 1000.0, 0.0, 0.01, 3), {}),
        ("envelope view shape", A.view_from_envelope, (env[:, :, :1], 10, 1000.0, 0.0, 0.01, 3), {}),
        ("envelope view n_cols > n", A.view_from_envelope, (env, 4, 1000.0, 0.0, 0.004, 3), {}),
        ("mid_range shape", A.mid_range, (np.zeros((2, 3, 3)),), {}),
        ("voltage_scale none defined", A.voltage_scale, ([None, float("nan")], 5.0), {}),
        ("voltage_scale thr nan", A.voltage_scale, ([1.0], float("nan")), {}),
        ("line_amplitude empty", A.line_amplitude, (np.zeros((0, 3, 2)),), {}),
    ]
    missed = [name for name, fn, args, kw in cases if not _raises(fn, *args, **kw)]
    assert not missed, "not refused: %s" % missed
    # a refused computation leaves its inputs untouched; the view inside the window is accepted
    assert A.view_from_samples(tr, 0, 10, 1000.0, 0.0, 0.01, 3).shape == (2, 3, 2)
    print("[T67h] %d refusals, each an AnalysisError (a ValueError)" % len(cases))


# ------------------------------------------------------------------ T73a

def test_t73a_histogram():
    rng = _rng(73)
    n_cases = 0
    for case in range(40):
        n = int(rng.integers(1, 300))
        v = rng.normal(5.0, 2.0, size=n) if case % 2 else rng.lognormal(0.0, 1.0, size=n)
        if case % 5 == 0:
            v = np.round(v, 1)                        # ties, some on the edges
        if case % 7 == 0:
            v = np.full(n, 3.25)                      # one value: numpy's widened range
        bins = int(rng.integers(1, 50))
        lst = list(v) + [None, float("nan")]          # undefined electrodes are dropped
        r = A.histogram(lst, bins=bins)
        counts, edges = np.histogram(v, bins=bins)
        assert set(r) == {"counts", "edges", "n"} and r["n"] == n, case
        assert r["counts"].dtype == np.int64 and r["counts"].shape == (bins,), case
        assert r["edges"].dtype == np.float64 and r["edges"].shape == (bins + 1,), case
        assert np.array_equal(r["counts"], counts) and np.array_equal(r["edges"], edges), case
        assert int(r["counts"].sum()) == n, case
        n_cases += 1
    # the default bins, and a numpy array with NaN
    v = rng.normal(size=50)
    w = np.concatenate([v, [np.nan]])
    assert np.array_equal(A.histogram(w)["counts"], np.histogram(v, bins=20)[0])
    # None: no defined value
    for bad in ([], [None], [float("nan"), None], np.array([np.nan])):
        assert A.histogram(bad) is None, bad
    cases = [("bins 0", ([1.0, 2.0],), {"bins": 0}), ("bins -3", ([1.0],), {"bins": -3}),
             ("bins float", ([1.0],), {"bins": 2.0}), ("bins bool", ([1.0],), {"bins": True}),
             ("bins str", ([1.0],), {"bins": "auto"}), ("bins list", ([1.0],), {"bins": [0, 1]}),
             ("inf value", ([1.0, float("inf")],), {}), ("text value", ([1.0, "a"],), {}),
             ("not a sequence", (3.0,), {})]
    missed = [name for name, args, kw in cases if not _raises(A.histogram, *args, **kw)]
    assert not missed, "not refused: %s" % missed
    print("[T73a] histogram: %d cases equal to numpy.histogram (counts and edges bit for bit); "
          "4 None cases; %d refusals" % (n_cases, len(cases)))


def test_t86d_bin_rules():
    rng = _rng(86)
    assert A.BIN_RULES == ("sturges", "sqrt", "fd") and A.HIST_BINS_MAX == 200
    n_cases, sizes = 0, set()
    for case in range(60):
        n = int(rng.integers(1, 300))
        v = rng.normal(5.0, 2.0, size=n) if case % 2 else rng.lognormal(0.0, 1.0, size=n)
        if case % 5 == 0:
            v = np.round(v, 1)
        if case % 7 == 0:
            v = np.full(n, 3.25)
        for rule in A.BIN_RULES:
            r = A.histogram(list(v) + [None, float("nan")], bins=rule)
            edges = np.histogram_bin_edges(v, bins=rule)
            assert edges.size <= 201
            assert np.array_equal(r["edges"], edges) and r["edges"].dtype == np.float64, case
            assert np.array_equal(r["counts"], np.histogram(v, bins=rule)[0]), (case, rule)
            assert r["counts"].dtype == np.int64 and int(r["counts"].sum()) == n == r["n"]
            sizes.add(edges.size - 1)
            n_cases += 1
    # 100 close values and one outlier: "fd" asks for thousands of bins, then for 1e14 or more
    close = rng.normal(1.0, 1e-3, size=100)
    asked = np.histogram_bin_edges(np.append(close, 50.0), bins="fd").size - 1
    assert asked > 10000, asked
    for v in (np.append(close, 50.0), np.append(close, 1e12), np.append(close, 1.35)):
        r = A.histogram(v, bins="fd")
        counts, edges = np.histogram(v, bins=200)
        assert np.array_equal(r["edges"], edges) and np.array_equal(r["counts"], counts)
    # around the cap: 200 bins stay the rule's own, 201 are cut
    seen = set()
    for hi in np.linspace(1.05, 1.15, 200):
        v = np.append(close, hi)
        nb = np.histogram_bin_edges(v, bins="fd").size - 1
        seen.add(nb)
        want = np.histogram_bin_edges(v, bins="fd" if nb <= 200 else 200)
        assert np.array_equal(A.histogram(v, bins="fd")["edges"], want), nb
    assert min(seen) < 200 < max(seen), (min(seen), max(seen))
    assert A.histogram([None], bins="fd") is None
    for bad in ("auto", "Sturges", ""):
        assert _raises(A.histogram, [1.0, 2.0], bins=bad), bad
    print("[T86d] %d histograms by rule equal to numpy's (1 to %d bins); the outlier case, %d "
          "bins asked, gives 200; so does one beyond numpy's memory; %d to %d bins around the "
          "cap" % (n_cases, max(sizes), asked, min(seen), max(seen)))


CHECKS = [("test_t67a_isi", test_t67a_isi),
          ("test_t67b_kde", test_t67b_kde),
          ("test_t67c_box", test_t67c_box),
          ("test_t67d_harmonic", test_t67d_harmonic),
          ("test_t67e_map", test_t67e_map),
          ("test_t67f_traces", test_t67f_traces),
          ("test_t67g_small", test_t67g_small),
          ("test_t67h_refusals", test_t67h_refusals),
          ("test_t73a_histogram", test_t73a_histogram),
          ("test_t86d_bin_rules", test_t86d_bin_rules)]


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
            rows.append((name, "FAIL", str(exc)[:3000] or traceback.format_exc()[-3000:], time.time() - t1))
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
