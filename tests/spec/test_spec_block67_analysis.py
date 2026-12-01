"""Spec tests for block 67 (sbitool.analysis), written from SPEC block 67
and sec. 2.8 (D-224) before the module was read. Oracles: the library calls
the entry names (numpy.histogram, scipy.stats.gaussian_kde,
matplotlib.cbook.boxplot_stats, scipy's RegularGridInterpolator), a dense
numpy.linalg.solve of the harmonic system assembled here independently, and
plain Python loops for the views.

Run: python3 -m pytest -q tests/spec/test_spec_block67_analysis.py
"""

import math
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from sbitool import analysis as AN  # noqa: E402


def test_mean_isi():
    assert AN.mean_isi(np.array([1.0])) is None
    assert AN.mean_isi(np.array([], dtype=float)) is None
    t = np.array([0.5, 0.75, 1.5, 2.5])
    assert AN.mean_isi(t) == (2.5 - 0.5) / 3
    with pytest.raises(AN.AnalysisError):
        AN.mean_isi(np.array([1.0, 0.5]))


@pytest.mark.parametrize("window_ms,bin_ms", [(100.0, 1.0), (50.0, 2.5), (30.0, 0.5)])
def test_isi_histogram_numpy(window_ms, bin_ms):
    # O67.1: bins = arange(0, window, bin); intervals diff(samples / fs * 1000)
    rng = np.random.default_rng(3)
    fs = 20000.0
    s = np.sort(rng.choice(200000, size=400, replace=False)).astype(np.int64)
    out = AN.isi_histogram(s, fs, window_ms, bin_ms)
    bins = np.arange(0, window_ms, bin_ms)
    isi = np.diff(s / fs * 1000.0)
    c, _ = np.histogram(isi, bins=bins)
    np.testing.assert_array_equal(out["edges_ms"], bins)
    np.testing.assert_array_equal(out["counts"], c)
    assert out["counts"].dtype == np.int64
    dens, _ = np.histogram(isi, bins=bins, density=True)
    np.testing.assert_array_equal(out["density"], dens)
    assert out["n_intervals"] == s.size - 1
    assert out["n_in_window"] == int(c.sum())


def test_isi_histogram_empty_and_one_spike():
    for s in (np.zeros(0, dtype=np.int64), np.array([5], dtype=np.int64)):
        out = AN.isi_histogram(s, 1000.0)
        assert out["density"] is None and out["n_intervals"] == 0
        assert int(out["counts"].sum()) == 0
    with pytest.raises(AN.AnalysisError):
        AN.isi_histogram(np.array([1, 2]), 1000.0, window_ms=1.0, bin_ms=1.0)


def test_isi_histogram_equals_spikeinterface_bars():
    # O67.1 (b): the bars SpikeInterface 0.106.0's plot_isi_distribution draws
    si = pytest.importorskip("spikeinterface")
    import matplotlib
    matplotlib.use("Agg")
    import spikeinterface.core as sc
    import spikeinterface.widgets as sw
    rng = np.random.default_rng(5)
    fs = 10000.0
    s = np.sort(rng.choice(50000, size=300, replace=False)).astype(np.int64)
    sorting = sc.NumpySorting.from_samples_and_labels([s], [np.zeros(s.size, dtype=np.int64)], fs)
    w = sw.plot_isi_distribution(sorting, window_ms=40.0, bin_ms=2.0, backend="matplotlib")
    ax = w.axes.ravel()[0] if hasattr(w, "axes") and w.axes is not None else w.ax
    heights = np.array([p.get_height() for p in ax.patches])
    out = AN.isi_histogram(s, fs, 40.0, 2.0)
    # the library draws numpy.histogram(..., density=True) (read in its source)
    np.testing.assert_array_equal(heights, out["density"])


def test_kde_scott_times_c():
    from scipy.stats import gaussian_kde
    rng = np.random.default_rng(7)
    v = list(rng.normal(3.0, 2.0, size=57)) + [None, float("nan")]
    vv = np.array([x for x in v if x is not None and not (isinstance(x, float) and math.isnan(x))])
    for c in (0.5, 1.0, 2.0):
        out = AN.kde(v, c=c, n_points=17)
        n = vv.size
        kd = gaussian_kde(vv, bw_method=c * n ** (-1 / 5))
        xs = np.linspace(vv.min(), vv.max(), 17)
        np.testing.assert_array_equal(out["xs"], xs)
        np.testing.assert_allclose(out["f"], kd(xs), rtol=0, atol=0)
        # h = c n^(-1/5) sd(v, ddof 1); 1e-12 relative (the SPEC's tolerance)
        assert abs(out["h"] - c * n ** (-0.2) * np.std(vv, ddof=1)) <= 1e-12 * out["h"]
        assert out["n"] == n
    assert AN.kde([1.0]) is None
    assert AN.kde([2.0, 2.0, 2.0]) is None
    assert AN.kde([None, float("nan"), 1.0]) is None


def test_box_equals_matplotlib():
    from matplotlib.cbook import boxplot_stats
    rng = np.random.default_rng(9)
    for i in range(200):
        n = int(rng.integers(1, 300))
        kind = i % 4
        if kind == 0:
            v = rng.normal(size=n)
        elif kind == 1:
            v = rng.standard_cauchy(size=n)
        elif kind == 2:
            v = rng.integers(0, 4, size=n).astype(float)        # ties
        else:
            v = np.exp(rng.normal(0, 2, size=n))                 # heavy right tail
        out = AN.box(list(v))
        ref = boxplot_stats(v, whis=1.5)[0]
        for k in ("q1", "med", "q3", "whislo", "whishi"):
            assert out[k] == pytest.approx(float(ref[k]), rel=0, abs=0), (i, k)
        np.testing.assert_array_equal(np.sort(out["fliers"]), np.sort(ref["fliers"]))
        assert out["n"] == n
    assert AN.box([None, float("nan")]) is None
    with pytest.raises(AN.AnalysisError):
        AN.box([1.0, float("inf")])


def _harmonic_dense(V, M):
    R, C = V.shape
    unk = [(r, c) for r in range(R) for c in range(C) if M[r, c] == 0]
    idx = {rc: i for i, rc in enumerate(unk)}
    A = np.zeros((len(unk), len(unk)))
    b = np.zeros(len(unk))
    for i, (r, c) in enumerate(unk):
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            rr, cc = r + dr, c + dc
            if 0 <= rr < R and 0 <= cc < C:
                A[i, i] += 1
                if M[rr, cc] == 1:
                    b[i] += V[rr, cc]
                else:
                    A[i, idx[(rr, cc)]] -= 1
    x = np.linalg.solve(A, b) if unk else np.zeros(0)
    out = V.astype(float).copy()
    for i, (r, c) in enumerate(unk):
        out[r, c] = x[i]
    return out


def test_harmonic_fill_dense_solve_and_mean_property():
    rng = np.random.default_rng(13)
    for _ in range(50):
        R, C = int(rng.integers(2, 13)), int(rng.integers(2, 10))
        M = (rng.random((R, C)) > rng.uniform(0.1, 0.8)).astype(float)
        if M.sum() == 0:
            M[0, 0] = 1
        V = rng.normal(size=(R, C))
        V_in = V.copy()
        out = AN.harmonic_fill(V, M)
        np.testing.assert_array_equal(V, V_in)          # the input is not changed
        np.testing.assert_array_equal(out[M == 1], V[M == 1])
        ref = _harmonic_dense(V, M)
        # 1e-10: a direct sparse solve against a dense one of a well conditioned
        # Laplacian system on <= 108 unknowns
        np.testing.assert_allclose(out, ref, rtol=0, atol=1e-10)
        for r in range(R):
            for c in range(C):
                if M[r, c] == 0:
                    nb = [out[rr, cc] for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1))
                          if 0 <= rr < R and 0 <= cc < C]
                    assert abs(out[r, c] - np.mean(nb)) < 1e-10
    assert AN.harmonic_fill(np.ones((3, 3)), np.zeros((3, 3))) is None
    V = np.arange(12.0).reshape(3, 4)
    np.testing.assert_array_equal(AN.harmonic_fill(V, np.ones((3, 4))), V)


def test_harmonic_fill_linear_field_with_interior_holes():
    R, C = 9, 7
    rr, cc = np.meshgrid(np.arange(R), np.arange(C), indexing="ij")
    V = 2.0 + 0.5 * rr - 1.25 * cc
    M = np.ones((R, C))
    M[2:5, 2:4] = 0
    M[6, 5] = 0
    W = V.copy()
    W[M == 0] = np.nan
    np.testing.assert_allclose(AN.harmonic_fill(W, M), V, rtol=0, atol=1e-10)


def test_map_fields_linear_field_and_opacity():
    from scipy.interpolate import RegularGridInterpolator
    R, C, pitch, k = 4, 5, 100.0, 4
    rr, cc = np.meshgrid(np.arange(R), np.arange(C), indexing="ij")
    V = 1.0 + 3.0 * rr + 2.0 * cc
    M = np.ones((R, C))
    out = AN.map_fields(V, M, pitch, k)
    ps = pitch / k
    assert out["pixel_um"] == ps
    assert out["colour"].shape == ((R - 1) * k, (C - 1) * k)
    yc = (np.arange((R - 1) * k) + 0.5) * ps
    xc = (np.arange((C - 1) * k) + 0.5) * ps
    Y, X = np.meshgrid(yc, xc, indexing="ij")
    exp = 1.0 + 3.0 * Y / pitch + 2.0 * X / pitch
    np.testing.assert_allclose(out["colour"], exp, rtol=0, atol=1e-12)
    np.testing.assert_array_equal(out["opacity"], np.ones_like(exp))
    # a hole: opacity < 1 within one pitch of it, == 1 where no hole is within one pitch
    M2 = M.copy()
    M2[1, 1] = 0
    out2 = AN.map_fields(V, M2, pitch, k)
    near = (np.abs(Y - 1 * pitch) < pitch) & (np.abs(X - 1 * pitch) < pitch)
    assert np.all(out2["opacity"][near] < 1.0)
    np.testing.assert_array_equal(out2["opacity"][~near], 1.0)
    ref = RegularGridInterpolator((np.arange(R) * pitch, np.arange(C) * pitch), M2)(
        np.stack([Y.ravel(), X.ravel()], 1)).reshape(Y.shape)
    np.testing.assert_allclose(out2["opacity"], ref, rtol=0, atol=0)
    # a constant field stays constant under smoothing; the opacity is never smoothed
    out3 = AN.map_fields(np.full((R, C), 7.0), M2, pitch, k, smooth_um=150.0)
    np.testing.assert_allclose(out3["colour"], 7.0, rtol=0, atol=1e-12)
    np.testing.assert_array_equal(out3["opacity"], out2["opacity"])
    assert AN.map_fields(V, np.zeros((R, C)), pitch, k) is None
    with pytest.raises(AN.AnalysisError):
        AN.map_fields(np.ones((1, 3)), np.ones((1, 3)), pitch, k)


def test_column_bounds_and_envelope_loops():
    rng = np.random.default_rng(17)
    tr = rng.normal(size=(1003, 3)).astype(np.float32)
    for ncol in (1, 7, 100, 1003):
        b = AN.column_bounds(1003, ncol)
        assert b.dtype == np.int64 and b.shape == (ncol + 1,)
        np.testing.assert_array_equal(b, [(j * 1003) // ncol for j in range(ncol + 1)])
        env = AN.envelope(tr, ncol)
        assert env.shape == (3, ncol, 2) and env.dtype == np.float32
        for ch in range(3):
            for j in range(ncol):
                seg = tr[b[j]:b[j + 1], ch]
                assert env[ch, j, 0] == seg.min() and env[ch, j, 1] == seg.max()
    with pytest.raises(AN.AnalysisError):
        AN.column_bounds(5, 6)


def _cols_by_spec(n, fs, v0, v1, npx):
    out = []
    for j in range(npx):
        sa = math.floor((v0 + (v1 - v0) * j / npx) * fs)
        sb = max(sa + 1, math.floor((v0 + (v1 - v0) * (j + 1) / npx) * fs))
        sa = min(max(sa, 0), n - 1)
        sb = min(max(sb, sa + 1), n)
        out.append((sa, sb))
    return out


def test_view_columns_and_views():
    rng = np.random.default_rng(19)
    n, fs = 5000, 1000.0
    tr = rng.normal(size=(n, 4)).astype(np.float32)
    env = AN.envelope(tr, 333)
    for i in range(200):
        v0 = float(rng.uniform(-0.5, 5.0))
        v1 = v0 + float(rng.uniform(0.001, 3.0))
        npx = int(rng.integers(1, 400))
        cols = AN.view_columns(n, fs, v0, v1, npx)
        assert cols.tolist() == [list(x) for x in _cols_by_spec(n, fs, v0, v1, npx)]
        vs = AN.view_from_samples(tr, 0, n, fs, v0, v1, npx)
        for j, (sa, sb) in enumerate(cols):
            np.testing.assert_array_equal(vs[:, j, 0], tr[sa:sb].min(axis=0))
            np.testing.assert_array_equal(vs[:, j, 1], tr[sa:sb].max(axis=0))
        ve = AN.view_from_envelope(env, n, fs, v0, v1, npx)
        assert np.all(ve[:, :, 0] <= vs[:, :, 0]) and np.all(ve[:, :, 1] >= vs[:, :, 1])
    # the ends of the recording
    cols = AN.view_columns(n, fs, 4.999, 5.0, 3)
    assert cols[-1, 1] == n and np.all(cols[:, 1] > cols[:, 0])
    cols = AN.view_columns(n, fs, 0.0, 0.0005, 2)
    assert cols[0, 0] == 0
    # coinciding columns: the envelope's view equals the samples' view
    env10 = AN.envelope(tr, 10)            # columns of 500 samples = 0.5 s
    ve = AN.view_from_envelope(env10, n, fs, 0.0, 5.0, 10)
    vs = AN.view_from_samples(tr, 0, n, fs, 0.0, 5.0, 10)
    np.testing.assert_array_equal(ve, vs)
    with pytest.raises(AN.AnalysisError):
        AN.view_from_samples(tr[100:200], 100, n, fs, 0.0, 1.0, 10)


def test_mid_range_voltage_scale_line_amplitude():
    view = np.array([[[-3.0, 1.0], [2.0, 6.0]]], dtype=np.float32)
    np.testing.assert_array_equal(AN.mid_range(view), np.array([[-1.0, 4.0]], dtype=np.float32))
    assert AN.voltage_scale([1.0, None, 3.0, float("nan")], 5.0) == 10.0
    assert AN.line_amplitude(view) == 6.0
