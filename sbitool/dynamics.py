"""Block 83: the population dynamics -- computations (specs/SPEC.md block 83; CONTRACT V13).

The Neuronal dynamics frame's method as pure functions, exactly as the frame
computes it (its `info.formal` texts and `dyn_data.py`'s numpy reference):
binned counts, Gaussian smoothing, the population rate, centring and optional
standardisation, PCA by SVD (scores, eigenvalues, cumulative fraction, k*,
loadings), the mean state over intervals, and the recording's network bursts
by the frame's own rule (D-280 Q11 (a)).

Libraries (no custom numerical method): numpy.histogram (the counts),
scipy.ndimage.gaussian_filter1d (the smoothing, mode "reflect", truncate 4),
numpy.linalg.svd (the PCA). scikit-learn is NOT used at run time; its PCA is
the test's independent oracle.

Notation (units in brackets; shapes in parentheses)
    e = 1..E_0       the CHOSEN electrode ids, in the caller's order
    s_{e,i}          spike times of electrode e [s], seconds from the recording's start, sorted
    t_0, T_rec       the span's start and the recording's duration [s]
    t_end            T_rec when `to_end`, else min(end_s, T_rec) [s]; L = t_end - t_0 [s]
    dt               the bin width [s] (dynamics.rates.bin_s)
    K                floor(L / dt + 1e-9), the number of bins
    b_k              t_0 + k dt, k = 0..K, the edges [s]; t_k = t_0 + (k + 1/2) dt the centres [s]
    c_e[k]           #{i : b_k <= s_{e,i} < b_{k+1}}, the last bin closed (numpy.histogram);
                     spikes outside [b_0, b_K] are not counted [dimensionless]
    sigma            the smoothing width [s] (dynamics.rates.smoothing_s); s = sigma / dt [bins]
    r                int(4 s + 0.5), the kernel's radius [bins]
    w_m              exp(-m^2 / (2 s^2)) / sum_{|j| <= r} exp(-j^2 / (2 s^2)), |m| <= r
    R(i)             i mod 2K if < K, else 2K - 1 - (i mod 2K) (scipy's "reflect")
    x_e(t_k)         (1 / dt) sum_{|m| <= r} w_m c_e[R(k + m)], the smoothed rate [Hz]
    E                the kept electrodes: those whose counts are not all equal over the span
    X                (K, E), X_{ke} = x_e(t_k) [Hz]; p(t_k) = (1 / E) sum_e X_{ke} the population rate [Hz]
    mu_e, sd_e       column mean [Hz] and ddof-1 standard deviation [Hz]
    Z                X - mu [Hz], or (X - mu) / sd [dimensionless] when standardised
    Z = U S V^T      q = min(K, E); U (K, q), S_1 >= ... >= S_q >= 0, V (E, q)
    sign             for each j, the first e of max |V_{ej}|: if V_{ej} < 0 the j-th columns of U and V are negated
    y_j(t_k)         (U S)_{kj}, the scores [Hz, or dimensionless when standardised], j = 1..n_keep
    lambda_j         S_j^2 / (K - 1), j = 1..q [Hz^2, or dimensionless]
    F_j              sum_{i <= j} lambda_i / sum_{i <= q} lambda_i; h_j = lambda_j / sum_i lambda_i
    k*               min{j : F_j >= f}, f = dynamics.pca.variance_fraction (searchsorted(F, f - 1e-12) + 1, <= q)
    loadings         V_{ej}, j = 1..min(10, q) [dimensionless]

Refusals are `DynamicsRefused` (a `problems.Refusal`), with the frame's problem
names where the frame has one.

Pure ASCII, LF only.
"""

import math
import numbers

import numpy as np
from scipy.ndimage import gaussian_filter1d

from sbitool.problems import Refusal

# ------------------------------------------------------------ constants (the frame's values)

MIN_SPAN_S = 1.0          # a trajectory needs at least 1 s of bins (dyn_layout.js `span-empty`)
BIN_COUNT_EPS = 1e-9      # K = floor(L / dt + 1e-9) (dyn_layout.js `rates`, dyn_data.py)
SMOOTH_TRUNCATE = 4.0     # scipy's truncate: radius int(4 s + 0.5) bins
SMOOTH_MODE = "reflect"   # scipy's half-sample symmetric boundary
MIN_ELECTRODES = 2        # PCA needs at least two electrodes
MIN_BINS = 2              # the ddof-1 variance needs K >= 2
KSTAR_EPS = 1e-12         # a fraction equal to f up to rounding reaches f (dyn_data.py)
LOADINGS_MAX = 10         # loadings returned for the first 10 components (dyn_data.py V[:, :10])
BURST_GRID_S = 0.001      # the network bursts' grid [s] (dyn_data.py)

# the configuration keys a refusal names (block 81's table, section "dynamics")
KEY_BIN = "dynamics.rates.bin_s"
KEY_SMOOTH = "dynamics.rates.smoothing_s"
KEY_SPAN_START = "dynamics.span.start_s"
KEY_SPAN_END = "dynamics.span.end_s"
KEY_ELECTRODES = "dynamics.electrodes"
KEY_STANDARDISE = "dynamics.pca.standardise"
KEY_N_COMPONENTS = "dynamics.pca.n_components"
KEY_FRACTION = "dynamics.pca.variance_fraction"
KEY_MIN_FRACTION = "dynamics.network_bursts.min_fraction"

NAME_SPAN = "Span too short"
NAME_FEW = "Too few electrodes"
NAME_MORE = "More components than electrodes"
NAME_SETTING = "Invalid setting"
NAME_DATA = "Invalid data"


class DynamicsRefused(Refusal):
    """The population dynamics refuse their input (name, line, what, key)."""


# ------------------------------------------------------------ helpers

def _f1(v):
    """The frame's one-decimal format (dyn_layout.js f1)."""
    return "%.1f" % v


def _real(v, label, key=None):
    """v as a finite float, else DynamicsRefused."""
    if isinstance(v, (bool, np.bool_)) or not isinstance(v, numbers.Real) or not math.isfinite(float(v)):
        raise DynamicsRefused(NAME_SETTING, "%s is %r" % (label, v),
                              "%s must be a finite number." % label, key=key)
    return float(v)


def _positive(v, label, key=None):
    v = _real(v, label, key)
    if v <= 0:
        raise DynamicsRefused(NAME_SETTING, "%s is %s" % (label, v),
                              "%s must be greater than 0." % label, key=key)
    return v


def _plural(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def _no_duplicates(ids, label, key):
    seen = set()
    for e in ids:
        if e in seen:
            raise DynamicsRefused(NAME_SETTING, "electrode %r listed twice" % (e,),
                                  "Each of the %s must be listed once." % label, key=key)
        seen.add(e)


def _times(v, e):
    """Electrode e's spike times as a (n,) float64, finite and non-decreasing."""
    a = np.asarray(v, dtype=np.float64)
    if a.ndim != 1:
        raise DynamicsRefused(NAME_DATA, "spike times of electrode %r are not a list" % (e,),
                              "The spike times must be a one-dimensional array [s].")
    if a.size and not np.all(np.isfinite(a)):
        raise DynamicsRefused(NAME_DATA, "spike times of electrode %r are not finite" % (e,),
                              "Every spike time must be a finite number of seconds.")
    if a.size > 1 and np.any(np.diff(a) < 0):
        raise DynamicsRefused(NAME_DATA, "spike times of electrode %r decrease" % (e,),
                              "The spike times must be sorted in increasing order.")
    return a


def _intervals(intervals):
    """[(a, b)] as floats with a <= b, finite; else DynamicsRefused."""
    out = []
    for i, iv in enumerate(intervals):
        try:
            a, b = iv
            a, b = float(a), float(b)
        except (TypeError, ValueError):
            raise DynamicsRefused(NAME_DATA, "interval %d is %r" % (i, iv),
                                  "An interval is a pair (a, b) of times [s].")
        if not (math.isfinite(a) and math.isfinite(b)) or a > b:
            raise DynamicsRefused(NAME_DATA, "interval %d is [%r, %r]" % (i, a, b),
                                  "An interval needs finite ends with a <= b [s].")
        out.append((a, b))
    return out


# ------------------------------------------------------------ the span

def span(t0, end_s, to_end, T_rec):
    """(t_0, t_end) [s]: t_end = T_rec when `to_end`, else min(end_s, T_rec)
    (dyn_layout.js spanEnd). `end_s` may be None when `to_end` is true.

    Refused (DynamicsRefused): a non-finite value, t0 < 0, T_rec <= 0, and
    L = t_end - t_0 < MIN_SPAN_S ("Span too short", the frame's `span-empty`; its
    line says which: after the recording's end, an end before the start, or L).
    """
    T_rec = _positive(T_rec, "the recording's duration")
    t0 = _real(t0, "the span's start", KEY_SPAN_START)
    if t0 < 0:
        raise DynamicsRefused(NAME_SETTING, "the span starts at %s s" % t0,
                              "The span's start must be at least 0 s.", key=KEY_SPAN_START)
    if to_end:
        t_end = T_rec
    else:
        t_end = min(_real(end_s, "the span's end", KEY_SPAN_END), T_rec)
    L = t_end - t0
    if L < MIN_SPAN_S:
        line = ("it lies after the recording's end (%s s)" % _f1(T_rec)) if t0 >= T_rec else \
            "the span ends before it starts" if L < 0 else (_f1(L) + " s of the recording")
        where = "the recording's end" if to_end else \
            "the span end you set, at most the recording's %.2f s" % T_rec
        what = ("The span runs from %s s to %s s (%s): %s A trajectory needs at least 1 s of bins."
                % (_f1(t0), _f1(t_end), where,
                   "less than the 1 s the step needs." if L > 0 else "nothing of the recording."))
        raise DynamicsRefused(NAME_SPAN, line, what, key=KEY_SPAN_START,
                              values={"start_s": t0, "end_s": t_end, "T_rec_s": T_rec,
                                      "min_s": MIN_SPAN_S})
    return t0, t_end


# ------------------------------------------------------------ the rates

def rates(spike_times, electrodes, t0, t_end, bin_s, sigma_s):
    """The binned counts and the smoothed rates of the chosen electrodes.

    spike_times: {id: (n_e,) [s], sorted}; electrodes: the chosen ids, in order
    (each a key of spike_times); t0, t_end: the span [s] (`span`); bin_s: dt [s];
    sigma_s: sigma [s].

    Returns {"t": (K,) t_k [s], "edges": (K+1,) b_k [s], "counts": (K, E) int64,
    "x": (K, E) X [Hz], "pop": (K,) p [Hz] (NaN when E = 0), "electrodes": the E
    kept ids in order, "dropped": the ids left out (counts all equal), "K", "E",
    "dt", "t0", "t1": b_K [s], "radius_bins": r, "kernel_exceeds_span": 2r+1 > K}.
    """
    electrodes = list(electrodes)
    n = len(electrodes)
    if n < MIN_ELECTRODES:
        raise DynamicsRefused(NAME_FEW, _plural(n, "electrode") + " chosen",
                              "PCA needs at least two electrodes; %d are chosen." % n,
                              key=KEY_ELECTRODES, values={"chosen": n, "min": MIN_ELECTRODES})
    _no_duplicates(electrodes, "chosen electrodes", KEY_ELECTRODES)
    for e in electrodes:
        if e not in spike_times:
            raise DynamicsRefused(NAME_SETTING, "electrode %r is not in the recording" % (e,),
                                  "Every chosen electrode must have spike times.", key=KEY_ELECTRODES)
    dt = _positive(bin_s, "the bin width", KEY_BIN)
    sigma = _positive(sigma_s, "the smoothing width", KEY_SMOOTH)
    t0 = _real(t0, "the span's start", KEY_SPAN_START)
    t_end = _real(t_end, "the span's end", KEY_SPAN_END)
    K = int(math.floor((t_end - t0) / dt + BIN_COUNT_EPS))
    if K < MIN_BINS:
        raise DynamicsRefused(NAME_SPAN, "%s of %s s" % (_plural(max(K, 0), "bin"), dt),
                              "The rates need at least %d bins over the span." % MIN_BINS, key=KEY_BIN,
                              values={"bins": max(K, 0), "min": MIN_BINS, "bin_s": dt})
    edges = t0 + np.arange(K + 1) * dt
    counts = np.empty((K, n), dtype=np.int64)
    for j, e in enumerate(electrodes):
        counts[:, j] = np.histogram(_times(spike_times[e], e), bins=edges)[0]
    s = sigma / dt
    x_all = gaussian_filter1d(counts.astype(np.float64), s, axis=0, mode=SMOOTH_MODE,
                              truncate=SMOOTH_TRUNCATE) / dt
    keep = ~np.all(counts == counts[0:1, :], axis=0)
    x = np.ascontiguousarray(x_all[:, keep])
    E = int(keep.sum())
    pop = x.mean(axis=1) if E else np.full(K, np.nan)
    r = int(SMOOTH_TRUNCATE * s + 0.5)
    return {"t": t0 + (np.arange(K) + 0.5) * dt, "edges": edges,
            "counts": np.ascontiguousarray(counts[:, keep]), "x": x, "pop": pop,
            "electrodes": [e for e, k in zip(electrodes, keep) if k],
            "dropped": [e for e, k in zip(electrodes, keep) if not k],
            "K": K, "E": E, "dt": dt, "t0": t0, "t1": float(edges[-1]),
            "radius_bins": r, "kernel_exceeds_span": bool(2 * r + 1 > K)}


# ------------------------------------------------------------ the PCA

def pca(x, standardise, n_keep, frac):
    """PCA of the rates X (K, E) [Hz] by the SVD of Z (centred; divided by the
    ddof-1 sd when `standardise`).

    Returns {"scores": (K, n_keep) y, "loadings": (E, min(10, q)) V, "lambda": (q,),
    "cum": (q,) F, "held": (n_keep,) h, "k_star": int (1-based), "total": sum lambda,
    "mean": (E,) mu [Hz], "sd": (E,) [Hz] or None, "K", "E", "q"}.
    """
    x = np.asarray(x, dtype=np.float64)
    if x.ndim != 2:
        raise DynamicsRefused(NAME_DATA, "the rates are not a matrix",
                              "PCA needs the rates as a (bins, electrodes) matrix.")
    K, E = x.shape
    if E < MIN_ELECTRODES:
        raise DynamicsRefused(NAME_FEW, _plural(E, "electrode") + " with activity",
                              "PCA needs at least two electrodes with activity over the span.",
                              key=KEY_ELECTRODES)
    if K < MIN_BINS:
        raise DynamicsRefused(NAME_SPAN, _plural(K, "bin"),
                              "PCA needs at least %d bins." % MIN_BINS, key=KEY_BIN)
    if not np.all(np.isfinite(x)):
        raise DynamicsRefused(NAME_DATA, "the rates are not finite",
                              "Every rate must be a finite number [Hz].")
    if not isinstance(standardise, (bool, np.bool_)):
        raise DynamicsRefused(NAME_SETTING, "standardise is %r" % (standardise,),
                              "standardise must be true or false.", key=KEY_STANDARDISE)
    if isinstance(n_keep, (bool, np.bool_)) or not isinstance(n_keep, numbers.Integral) or n_keep < 1:
        raise DynamicsRefused(NAME_SETTING, "%r components" % (n_keep,),
                              "The number of components must be an integer of at least 1.",
                              key=KEY_N_COMPONENTS)
    n_keep = int(n_keep)
    q = min(K, E)
    if n_keep > q:
        raise DynamicsRefused(NAME_MORE, "%d components from %d electrodes" % (n_keep, E),
                              "PCA of %d electrodes over %d bins has at most %d components; %d are asked for."
                              % (E, K, q, n_keep), key=KEY_N_COMPONENTS,
                              values={"components": n_keep, "electrodes": E, "bins": K, "max": q})
    f = _real(frac, "the variance fraction", KEY_FRACTION)
    if not 0.0 < f < 1.0:
        raise DynamicsRefused(NAME_SETTING, "the variance fraction is %s" % f,
                              "The variance fraction must lie strictly between 0 and 1.", key=KEY_FRACTION)
    mu = x.mean(axis=0)
    Z = x - mu
    sd = None
    if standardise:
        sd = x.std(axis=0, ddof=1)
        if np.any(sd == 0):
            raise DynamicsRefused(NAME_DATA, "an electrode's rate is constant",
                                  "A standardised column needs a non-zero standard deviation.",
                                  key=KEY_STANDARDISE)
        Z = Z / sd
    U, S, Vt = np.linalg.svd(Z, full_matrices=False)
    V = Vt.T
    for j in range(V.shape[1]):
        i = int(np.argmax(np.abs(V[:, j])))
        if V[i, j] < 0:
            V[:, j] *= -1
            U[:, j] *= -1
    lam = S ** 2 / (K - 1)
    total = float(lam.sum())
    F = np.cumsum(lam) / total
    k_star = min(int(np.searchsorted(F, f - KSTAR_EPS) + 1), q)
    return {"scores": U[:, :n_keep] * S[:n_keep], "loadings": np.ascontiguousarray(V[:, :min(LOADINGS_MAX, q)]),
            "lambda": lam, "cum": F, "held": lam[:n_keep] / total, "k_star": k_star, "total": total,
            "mean": mu, "sd": sd, "K": int(K), "E": int(E), "q": int(q)}


# ------------------------------------------------------------ interval means

def interval_means(scores, t, intervals):
    """m(a, b): the mean of y(t_k) over the k with a <= t_k <= b, per interval.

    scores: (K, n) [Hz or dimensionless]; t: (K,) [s]; intervals: [(a, b)] [s].
    Returns {"means": [(n,) or None per interval], "n": [int per interval]}.
    """
    Y = np.asarray(scores, dtype=np.float64)
    t = np.asarray(t, dtype=np.float64)
    if Y.ndim != 2 or t.ndim != 1 or Y.shape[0] != t.shape[0]:
        raise DynamicsRefused(NAME_DATA, "scores %s against times %s" % (Y.shape, t.shape),
                              "The scores need one row per bin centre.")
    means, counts = [], []
    for a, b in _intervals(intervals):
        m = (t >= a) & (t <= b)
        k = int(m.sum())
        counts.append(k)
        means.append(Y[m].mean(axis=0) if k else None)
    return {"means": means, "n": counts}


def inside_outside(y1, t, intervals):
    """The mean of y_1(t_k) over the t_k inside any interval [a, b] (closed),
    and over the others. Returns {"inside", "outside": float or None, "n_inside"}."""
    y = np.asarray(y1, dtype=np.float64)
    t = np.asarray(t, dtype=np.float64)
    if y.ndim != 1 or y.shape != t.shape:
        raise DynamicsRefused(NAME_DATA, "y1 %s against times %s" % (y.shape, t.shape),
                              "The first score needs one value per bin centre.")
    inside = np.zeros(t.shape, dtype=bool)
    for a, b in _intervals(intervals):
        inside |= (t >= a) & (t <= b)
    n_in = int(inside.sum())
    n_out = int(t.size - n_in)
    return {"inside": float(y[inside].mean()) if n_in else None,
            "outside": float(y[~inside].mean()) if n_out else None,
            "n_inside": n_in}


# ------------------------------------------------------------ network bursts

def network_bursts(bursts_by_electrode, active, T_rec, min_fraction, grid_s=BURST_GRID_S):
    """The recording's bursts by the frame's rule (Q11 (a)): the maximal runs of
    the grid tau_i = arange(0, T_rec, g)[i] on which at least need =
    ceil(min_fraction |A|) active electrodes are inside one of their own bursts
    (closed intervals [a, b] [s], `panels.bursts`), an electrode counted once.

    Returns {"bursts": (B, 2) [tau_i, tau_j] [s], "need": int, "n_active": |A|}.
    An id of `active` absent from the dict counts as an electrode with no burst.
    """
    T_rec = _positive(T_rec, "the recording's duration")
    g = _positive(grid_s, "the grid step")
    phi = _real(min_fraction, "the network burst fraction", KEY_MIN_FRACTION)
    if not 0.0 < phi <= 1.0:
        raise DynamicsRefused(NAME_SETTING, "the network burst fraction is %s" % phi,
                              "The fraction must lie in (0, 1].", key=KEY_MIN_FRACTION)
    active = list(active)
    _no_duplicates(active, "active electrodes", KEY_ELECTRODES)
    if not active:
        return {"bursts": np.zeros((0, 2), dtype=np.float64), "need": 0, "n_active": 0}
    need = int(math.ceil(phi * len(active)))
    grid = np.arange(0.0, T_rec, g)
    n_in = np.zeros(grid.size, dtype=np.int64)
    for e in active:
        iv = np.asarray(bursts_by_electrode.get(e, np.zeros((0, 2))), dtype=np.float64).reshape(-1, 2)
        if iv.size and not np.all(np.isfinite(iv)):
            raise DynamicsRefused(NAME_DATA, "bursts of electrode %r are not finite" % (e,),
                                  "Every burst's first and last spike time must be finite [s].")
        mask = np.zeros(grid.size, dtype=bool)
        lo = np.searchsorted(grid, iv[:, 0], side="left")    # first tau >= a
        hi = np.searchsorted(grid, iv[:, 1], side="right")   # first tau > b
        for i, j in zip(lo, hi):
            mask[i:j] = True
        n_in += mask
    on = np.concatenate([[0], (n_in >= need).astype(np.int64), [0]])
    d = np.diff(on)
    starts, stops = np.where(d == 1)[0], np.where(d == -1)[0]
    out = np.column_stack([grid[starts], grid[stops - 1]]) if starts.size else np.zeros((0, 2))
    return {"bursts": np.ascontiguousarray(out, dtype=np.float64), "need": need, "n_active": len(active)}
