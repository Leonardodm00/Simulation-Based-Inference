"""Block 67: the computations of the working layouts (specs/SPEC.md block 67;
D-224).

The numbers the two working layouts draw, as pure functions: arrays in,
arrays out; no file, no state, no network, no plotting. Each is made with the
library call the prototypes' reference used
(docs/tool/prototype/frames/analysis/an_ref.py): numpy.histogram (the ISI
histogram, as SpikeInterface 0.106.0's plot_isi_distribution),
scipy.stats.gaussian_kde (the kernel density), numpy.quantile with
matplotlib's whisker rule (the box plot), scipy.sparse.linalg.spsolve (the
harmonic fill), scipy.interpolate.RegularGridInterpolator and
scipy.ndimage.gaussian_filter (the map's fields), and numpy's minima and
maxima (the envelope and the views of the raw traces).

Units: spike samples [samples], fs_hz [Hz], times [s], ISI windows and bins
[ms], pitches and smoothing [um], traces and views in the recording's unit.
Every function refuses with AnalysisError (a ValueError) what it cannot
compute; in a list of per-electrode values, None and NaN mean "not defined
for this electrode" and are dropped before any statistic.

CONTRACT (wave V1): the names and signatures below are fixed; the bodies are
the implementer's.

Pure ASCII, LF only.
"""

import math
import numbers

import numpy as np
import scipy.sparse
import scipy.sparse.linalg
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import gaussian_filter
from scipy.stats import gaussian_kde


BIN_RULES = ("sturges", "sqrt", "fd")   # the rules of numpy.histogram_bin_edges `histogram` takes
HIST_BINS_MAX = 200                     # a rule that asks for more bins gets this many equal ones


class AnalysisError(ValueError):
    """Arguments a computation refuses."""


# ------------------------------------------------------------------ helpers

def _real(x, name, positive=False, nonneg=False):
    """x as a finite float; refused when not a real number (bools refused)."""
    if isinstance(x, (bool, np.bool_)) or not isinstance(x, numbers.Real):
        raise AnalysisError("%s must be a real number, got %r" % (name, x))
    v = float(x)
    if not math.isfinite(v):
        raise AnalysisError("%s must be finite, got %r" % (name, x))
    if positive and not v > 0.0:
        raise AnalysisError("%s must be > 0, got %r" % (name, x))
    if nonneg and not v >= 0.0:
        raise AnalysisError("%s must be >= 0, got %r" % (name, x))
    return v


def _int(x, name, lo=None):
    """x as a Python int; refused when not an integer (bools refused)."""
    if isinstance(x, (bool, np.bool_)) or not isinstance(x, numbers.Integral):
        raise AnalysisError("%s must be an integer, got %r" % (name, x))
    v = int(x)
    if lo is not None and v < lo:
        raise AnalysisError("%s must be >= %d, got %r" % (name, lo, x))
    return v


def _defined(values, name):
    """The defined values of a per-electrode list as a 1-D float64 array: None
    and NaN dropped; +-inf refused (a value, not "undefined", that no statistic
    here can use)."""
    if isinstance(values, np.ndarray):
        seq = values.ravel().tolist() if values.dtype == object else values.ravel()
    else:
        try:
            seq = list(values)
        except TypeError:
            raise AnalysisError("%s must be a sequence of numbers, got %r" % (name, values))
    out = []
    for x in seq:
        if x is None:
            continue
        if isinstance(x, (bool, np.bool_)) or not isinstance(x, numbers.Real):
            raise AnalysisError("%s holds a value that is not a number: %r" % (name, x))
        v = float(x)
        if math.isnan(v):
            continue
        if math.isinf(v):
            raise AnalysisError("%s holds an infinite value" % (name,))
        out.append(v)
    return np.asarray(out, dtype=np.float64)


def _array(a, name, ndim):
    """a as a numeric ndarray of the given number of dimensions (no copy when
    it already is one)."""
    arr = np.asarray(a)
    if arr.dtype == object or arr.dtype.kind not in "biuf":
        raise AnalysisError("%s must be a numeric array, got dtype %s" % (name, arr.dtype))
    if arr.ndim != ndim:
        raise AnalysisError("%s must have %d dimensions, got shape %s" % (name, ndim, arr.shape))
    return arr


# ------------------------------------------------------------------ spike trains

def mean_isi(times_s):
    """(s_n - s_1) / (n - 1) [s] for n >= 2 sorted spike times [s]; None for
    n < 2. Refused: times that are not finite or not in non-decreasing order."""
    t = _array(times_s, "times_s", 1).astype(np.float64, copy=False)
    if not np.all(np.isfinite(t)):
        raise AnalysisError("times_s must be finite")
    n = int(t.size)
    if n < 2:
        return None
    if np.any(np.diff(t) < 0.0):
        raise AnalysisError("times_s must be sorted in non-decreasing order")
    return float((t[-1] - t[0]) / (n - 1))


def isi_histogram(spike_samples, fs_hz, window_ms=100.0, bin_ms=1.0):
    """The ISI histogram as SpikeInterface 0.106.0's plot_isi_distribution
    computes it (one segment): bins = numpy.arange(0, window_ms, bin_ms) [ms]
    (B + 1 edges), the intervals numpy.diff(spike_samples / fs_hz * 1000.0)
    [ms].

    Returns {"edges_ms": (B + 1,) float64, "counts": (B,) int64,
    "density": (B,) float64 or None when no interval falls in the bins,
    "n_intervals": int, "n_in_window": int (the intervals the bins count;
    numpy.histogram closes its last bin)}. Requires window_ms > bin_ms > 0,
    fs_hz > 0."""
    fs = _real(fs_hz, "fs_hz", positive=True)
    w = _real(window_ms, "window_ms", positive=True)
    b = _real(bin_ms, "bin_ms", positive=True)
    if not w > b:
        raise AnalysisError("window_ms (%r) must be > bin_ms (%r)" % (window_ms, bin_ms))
    s = _array(spike_samples, "spike_samples", 1)
    bins = np.arange(0, w, b)
    times_ms = s / fs * 1000.0
    isi = np.diff(times_ms)
    counts, _ = np.histogram(isi, bins=bins)
    counts = counts.astype(np.int64)
    n_in = int(counts.sum())
    density = None
    if n_in > 0:
        density, _ = np.histogram(isi, bins=bins, density=True)
        density = density.astype(np.float64)
    return {"edges_ms": bins.astype(np.float64), "counts": counts, "density": density,
            "n_intervals": int(isi.size), "n_in_window": n_in}


# ------------------------------------------------------------------ per-electrode statistics

def kde(values, c=1.0, n_points=31):
    """The kernel density of the n defined values v:
    scipy.stats.gaussian_kde(v, bw_method=c * n ** (-1 / 5)) (Scott's factor
    times c), evaluated at numpy.linspace(min v, max v, n_points).

    Returns {"xs": (n_points,) float64, "f": (n_points,) float64, "h": the
    kernel's standard deviation c n^(-1/5) sd(v) (sd with ddof 1, read from
    the estimator's covariance), "n": n}; None when n < 2 or all values are
    equal. Requires c > 0, n_points an integer >= 2."""
    cc = _real(c, "c", positive=True)
    npts = _int(n_points, "n_points", lo=2)
    v = _defined(values, "values")
    n = int(v.size)
    if n < 2 or float(v.min()) == float(v.max()):
        return None
    kd = gaussian_kde(v, bw_method=cc * n ** (-1 / 5))
    xs = np.linspace(v.min(), v.max(), npts)
    return {"xs": xs, "f": np.asarray(kd(xs), dtype=np.float64),
            "h": float(np.sqrt(kd.covariance[0, 0])), "n": n}


def box(values, whis=1.5):
    """The box plot of the n defined values: q1, med, q3 = numpy.quantile(v,
    [0.25, 0.5, 0.75]) (method "linear"), iqr = q3 - q1, the whiskers by
    matplotlib's boxplot_stats rule (whislo the smallest value >= q1 - whis
    iqr, q1 when there is none or it is above q1; whishi the largest value <=
    q3 + whis iqr, q3 when there is none or it is below q3), fliers the values
    outside [whislo, whishi], sorted.

    Returns {"q1", "med", "q3", "iqr", "whislo", "whishi": floats, "fliers":
    (k,) float64, "n": int}; None for n = 0. Requires whis >= 0."""
    w = _real(whis, "whis", nonneg=True)
    v = _defined(values, "values")
    n = int(v.size)
    if n == 0:
        return None
    q1, med, q3 = np.quantile(v, [0.25, 0.5, 0.75], method="linear")
    iqr = q3 - q1
    lo, hi = q1 - w * iqr, q3 + w * iqr
    below = v[v <= hi]
    whishi = q3 if below.size == 0 or np.max(below) < q3 else np.max(below)
    above = v[v >= lo]
    whislo = q1 if above.size == 0 or np.min(above) > q1 else np.min(above)
    fliers = np.sort(v[(v < whislo) | (v > whishi)])
    return {"q1": float(q1), "med": float(med), "q3": float(q3), "iqr": float(iqr),
            "whislo": float(whislo), "whishi": float(whishi), "fliers": fliers, "n": n}


def _rule_edges(v, rule):
    """The edges numpy.histogram_bin_edges(v, bins=rule) of the non-empty
    float64 v, or the integer HIST_BINS_MAX when the rule asks for more bins."""
    if rule == "fd":
        # Custom: the Freedman-Diaconis width 2 IQR n^(-1/3), only to decide the cap before
        # numpy allocates the edges (close values and one outlier can ask for 1e15 of them:
        # out of memory). Checked: no public numpy function gives the number without the edges.
        width = 2.0 * float(np.subtract(*np.percentile(v, [75, 25]))) * v.size ** (-1.0 / 3.0)
        if float(v.max()) - float(v.min()) > (HIST_BINS_MAX + 1) * width > 0.0:
            return HIST_BINS_MAX
    edges = np.histogram_bin_edges(v, bins=rule)
    return edges if edges.size - 1 <= HIST_BINS_MAX else HIST_BINS_MAX


def histogram(values, bins=20):
    """The histogram of the n defined values v (block 73; the rule names block
    86): numpy.histogram(v, bins=bins), equal-width bins over [min v, max v]
    (numpy widens a zero range to [v - 0.5, v + 0.5]; the last bin closed).

    bins: their number n_b, an integer >= 1; or a rule's name in BIN_RULES,
    the edges then numpy.histogram_bin_edges(v, bins=rule), unless the rule
    asks for more than HIST_BINS_MAX bins: then HIST_BINS_MAX equal bins.

    Returns {"counts": (n_b,) int64, "edges": (n_b + 1,) float64, "n": n};
    None for n = 0."""
    if isinstance(bins, str):
        if bins not in BIN_RULES:
            raise AnalysisError("bins must be an integer or one of %s, got %r"
                                % (", ".join(BIN_RULES), bins))
        b = bins
    else:
        b = _int(bins, "bins", lo=1)
    v = _defined(values, "values")
    n = int(v.size)
    if n == 0:
        return None
    if isinstance(b, str):
        b = _rule_edges(v, b)
    counts, edges = np.histogram(v, bins=b)
    return {"counts": counts.astype(np.int64), "edges": edges.astype(np.float64), "n": n}


# ------------------------------------------------------------------ the map

def _grid(V, M):
    """V as float64 (R, C), M as a 0/1 float64 (R, C); refused otherwise."""
    Va = _array(V, "V", 2).astype(np.float64)       # a copy: the input is never changed
    Ma = _array(M, "M", 2)
    if Va.shape != Ma.shape:
        raise AnalysisError("V and M must have the same shape, got %s and %s" % (Va.shape, Ma.shape))
    if Va.size == 0:
        raise AnalysisError("V and M must not be empty, got shape %s" % (Va.shape,))
    Mf = Ma.astype(np.float64)
    if not np.all((Mf == 0.0) | (Mf == 1.0)):
        raise AnalysisError("M must hold only 0 and 1")
    known = Mf == 1.0
    if not np.all(np.isfinite(Va[known])):
        raise AnalysisError("V must be finite where M = 1")
    return Va, Mf, known


def harmonic_fill(V, M):
    """V* of shape (R, C), float64: V where M = 1; on the cells with M = 0 the
    joint solution of "each such cell equals the mean of its grid neighbours
    (up, down, left, right; those inside the grid)", one sparse linear system
    solved by scipy.sparse.linalg.spsolve. V is ignored where M = 0. None when
    M has no 1."""
    Va, Mf, known = _grid(V, M)
    if not known.any():
        return None
    out = Va.copy()
    unk = np.flatnonzero(~known.ravel())
    if unk.size == 0:
        return out
    R, C = Va.shape
    # Custom: the assembly of the discrete Laplace equation on the masked
    # cells. Checked: scipy.interpolate (griddata, RBFInterpolator,
    # RegularGridInterpolator: no harmonic fill on a mask), scikit-image's
    # inpaint_biharmonic (biharmonic, another definition); the system is
    # solved by scipy.sparse.linalg.spsolve. Row i, for the unknown cell u_i
    # with d_i in-grid neighbours: d_i u_i - sum(unknown neighbours) =
    # sum(known neighbours' V).
    index = -np.ones(R * C, dtype=np.int64)
    index[unk] = np.arange(unk.size, dtype=np.int64)
    ur, uc = np.divmod(unk, C)
    rows, cols, vals = [], [], []
    deg = np.zeros(unk.size, dtype=np.float64)
    rhs = np.zeros(unk.size, dtype=np.float64)
    me = np.arange(unk.size, dtype=np.int64)
    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nr, nc = ur + dr, uc + dc
        inside = (nr >= 0) & (nr < R) & (nc >= 0) & (nc < C)
        deg += inside
        nflat = nr[inside] * C + nc[inside]
        nknown = known.ravel()[nflat]
        # known neighbour: its value goes to the right-hand side
        np.add.at(rhs, me[inside][nknown], Va.ravel()[nflat[nknown]])
        # unknown neighbour: -1 in the row
        rows.append(me[inside][~nknown])
        cols.append(index[nflat[~nknown]])
        vals.append(-np.ones(int((~nknown).sum()), dtype=np.float64))
    rows.append(me)
    cols.append(me)
    vals.append(deg)
    A = scipy.sparse.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                                shape=(unk.size, unk.size)).tocsc()
    x = np.atleast_1d(scipy.sparse.linalg.spsolve(A, rhs))
    out.ravel()[unk] = x
    return out


def map_fields(V, M, pitch_um, px_per_pitch, smooth_um=0.0):
    """The map's fields on (R - 1) px_per_pitch by (C - 1) px_per_pitch pixels
    of size ps = pitch_um / px_per_pitch [um], whose centres are at ((i + 0.5)
    ps, (j + 0.5) ps) from electrode (0, 0) (i the row, j the column):
    "colour" the bilinear field of V* = harmonic_fill(V, M) at the pixel
    centres (RegularGridInterpolator, "linear"), smoothed when smooth_um > 0 by
    gaussian_filter(sigma = smooth_um / ps, mode "reflect", truncate 4.0);
    "opacity" the bilinear field of M, never smoothed; "filled" V*;
    "pixel_um" ps. None when M has no 1. Requires R, C >= 2, pitch_um > 0,
    px_per_pitch an integer >= 1, smooth_um >= 0."""
    pitch = _real(pitch_um, "pitch_um", positive=True)
    k = _int(px_per_pitch, "px_per_pitch", lo=1)
    sm = _real(smooth_um, "smooth_um", nonneg=True)
    Va, Mf, known = _grid(V, M)
    R, C = Va.shape
    if R < 2 or C < 2:
        raise AnalysisError("the map needs R, C >= 2, got shape %s" % (Va.shape,))
    Vs = harmonic_fill(Va, Mf)
    if Vs is None:
        return None
    ps = pitch / k
    gr, gc = np.arange(R) * pitch, np.arange(C) * pitch
    cr, cc = (np.arange((R - 1) * k) + 0.5) * ps, (np.arange((C - 1) * k) + 0.5) * ps
    YY, XX = np.meshgrid(cr, cc, indexing="ij")
    pts = np.stack([YY.ravel(), XX.ravel()], axis=1)
    shape = (cr.size, cc.size)
    colour = RegularGridInterpolator((gr, gc), Vs, method="linear")(pts).reshape(shape)
    opacity = RegularGridInterpolator((gr, gc), Mf, method="linear")(pts).reshape(shape)
    if sm > 0.0:
        colour = gaussian_filter(colour, sm / ps, mode="reflect", truncate=4.0)
    return {"colour": colour, "opacity": opacity, "filled": Vs, "pixel_um": ps}


# ------------------------------------------------------------------ raw traces

def column_bounds(n_samples, n_cols):
    """(n_cols + 1,) int64: b_j = (j n_samples) // n_cols. Requires 1 <=
    n_cols <= n_samples (so the columns are never empty)."""
    n = _int(n_samples, "n_samples", lo=1)
    c = _int(n_cols, "n_cols", lo=1)
    if c > n:
        raise AnalysisError("n_cols (%d) must be <= n_samples (%d)" % (c, n))
    return (np.arange(c + 1, dtype=np.int64) * n) // c


def envelope(traces, n_cols):
    """(n_channels, n_cols, 2) float32: for each channel and column j, the
    minimum and the maximum of the samples [b_j, b_{j+1}) of traces
    (n_samples, n_channels); b = column_bounds(n_samples, n_cols)."""
    tr = _array(traces, "traces", 2)
    b = column_bounds(tr.shape[0], n_cols)
    # the columns are never empty (n_cols <= n_samples), so reduceat over the
    # starts b_0 .. b_{n_cols - 1} reduces exactly [b_j, b_{j+1})
    mn = np.minimum.reduceat(tr, b[:-1], axis=0)
    mx = np.maximum.reduceat(tr, b[:-1], axis=0)
    return np.ascontiguousarray(np.stack([mn.T, mx.T], axis=2).astype(np.float32))


def view_columns(n_samples, fs_hz, v0, v1, n_px):
    """(n_px, 2) int64: the sample range [sa_j, sb_j) that pixel column j of a
    view of the span [v0, v1) [s] covers: sa_j = floor((v0 + (v1 - v0) j /
    n_px) fs_hz), sb_j = max(sa_j + 1, floor((v0 + (v1 - v0) (j + 1) / n_px)
    fs_hz)), then sa_j clipped to [0, n_samples - 1] and sb_j to [sa_j + 1,
    n_samples]. Requires v1 > v0, n_px >= 1, n_samples >= 1, fs_hz > 0."""
    n = _int(n_samples, "n_samples", lo=1)
    fs = _real(fs_hz, "fs_hz", positive=True)
    a = _real(v0, "v0")
    b = _real(v1, "v1")
    if not b > a:
        raise AnalysisError("v1 (%r) must be > v0 (%r)" % (v1, v0))
    npx = _int(n_px, "n_px", lo=1)
    # Custom: the pixel columns' sample ranges (SPEC block 67), in float64
    # (integers below 2**53 are exact) and cast at the end; the order of the
    # operations is the spec's, (v0 + ((v1 - v0) j) / n_px) fs_hz. Checked:
    # no library maps a pixel grid onto sample ranges.
    j = np.arange(npx + 1, dtype=np.float64)
    edge = np.floor((a + (b - a) * j / npx) * fs)
    sa = edge[:-1]
    sb = np.maximum(sa + 1.0, edge[1:])
    sa = np.clip(sa, 0.0, float(n - 1))
    sb = np.minimum(np.maximum(sb, sa + 1.0), float(n))
    return np.stack([sa, sb], axis=1).astype(np.int64)


def view_from_samples(traces, k0, n_samples, fs_hz, v0, v1, n_px):
    """(n_channels, n_px, 2) float32: the minimum and the maximum of the
    samples [sa_j, sb_j) of each pixel column (view_columns), read from
    traces (L, n_channels), which hold the samples [k0, k0 + L) of the
    recording. Refused when a column's range is not inside [k0, k0 + L)."""
    tr = _array(traces, "traces", 2)
    kk = _int(k0, "k0", lo=0)
    cols = view_columns(n_samples, fs_hz, v0, v1, n_px)
    L = tr.shape[0]
    if L == 0:
        raise AnalysisError("traces hold no sample")
    if int(cols[:, 0].min()) < kk or int(cols[:, 1].max()) > kk + L:
        raise AnalysisError("the view's sample range [%d, %d) is not inside the samples held [%d, %d)"
                            % (int(cols[:, 0].min()), int(cols[:, 1].max()), kk, kk + L))
    out = np.empty((tr.shape[1], cols.shape[0], 2), dtype=np.float32)
    for j, (sa, sb) in enumerate(cols - kk):
        seg = tr[sa:sb]
        out[:, j, 0] = seg.min(axis=0)
        out[:, j, 1] = seg.max(axis=0)
    return out


def view_from_envelope(env, n_samples, fs_hz, v0, v1, n_px):
    """(n_channels, n_px, 2) float32: for pixel column j, over the envelope
    columns c0 .. c1 (c0 the last column that starts at or before sa_j, c1 the
    last that starts before sb_j, c1 >= c0), the minimum of their minima and
    the maximum of their maxima; env (n_channels, n_cols, 2) as envelope
    returns it for the whole recording of n_samples samples."""
    e = _array(env, "env", 3)
    if e.shape[2] != 2:
        raise AnalysisError("env must have shape (n_channels, n_cols, 2), got %s" % (e.shape,))
    bnd = column_bounds(n_samples, e.shape[1])
    cols = view_columns(n_samples, fs_hz, v0, v1, n_px)
    n_env = e.shape[1]
    c0 = np.searchsorted(bnd, cols[:, 0], side="right") - 1
    c1 = np.searchsorted(bnd, cols[:, 1], side="left") - 1
    # the bounds are strictly increasing, 0 <= sa < sb <= n_samples: so 0 <= c0
    # <= c1 <= n_cols - 1 already; the clip states it
    c0 = np.clip(c0, 0, n_env - 1)
    c1 = np.clip(np.maximum(c1, c0), 0, n_env - 1)
    out = np.empty((e.shape[0], cols.shape[0], 2), dtype=np.float32)
    for j in range(cols.shape[0]):
        seg = e[:, c0[j]:c1[j] + 1, :]
        out[:, j, 0] = seg[:, :, 0].min(axis=1)
        out[:, j, 1] = seg[:, :, 1].max(axis=1)
    return out


def mid_range(view):
    """(n_channels, n_px) float32: (min + max) / 2 of a view (n_channels,
    n_px, 2), computed in float64."""
    vw = _array(view, "view", 3)
    if vw.shape[2] != 2:
        raise AnalysisError("view must have shape (n_channels, n_px, 2), got %s" % (vw.shape,))
    v64 = vw.astype(np.float64)
    return ((v64[:, :, 0] + v64[:, :, 1]) / 2.0).astype(np.float32)


def voltage_scale(noise_levels, detect_threshold):
    """c = detect_threshold times the mean of the defined noise levels (the
    raw-traces map's scale is +-c). Refused when no noise level is defined."""
    thr = _real(detect_threshold, "detect_threshold")
    v = _defined(noise_levels, "noise_levels")
    if v.size == 0:
        raise AnalysisError("no noise level is defined")
    return float(thr * float(np.mean(v)))


def line_amplitude(view):
    """A = the largest |value| in a view (the lines' common scale; their pitch
    is 1.5 A, as SpikeInterface's vspacing). Refused for an empty view."""
    vw = np.asarray(view)
    if vw.dtype == object or vw.dtype.kind not in "biuf":
        raise AnalysisError("view must be a numeric array, got dtype %s" % (vw.dtype,))
    if vw.size == 0:
        raise AnalysisError("the view is empty")
    return float(np.max(np.abs(vw.astype(np.float64))))
