"""Block W2 (specs/LINDDUP_WINDOW_TEST.md sec. 2.2 and 6): the windows of a
patch -- per-electrode counts and smoothed traces, then the reference,
equalised and normalised poolings over windows of W bins (D-257).

Pure functions. The smoothing is SBI's compute_ifr_trace, reached through
wt_common.ifr_primitive() on one electrode at a time (never copied). The only
custom numerics is the equalised pooling (W7), a weighted mean.

Units: counts and smoothed traces in spikes per bin; x^R and x^E in spikes
per bin per electrode; x^N dimensionless.

Pure ASCII, LF only.
"""

import numpy as np

import wt_common as WC

POOLS = ("R", "E", "N")


def electrode_traces(spike_times, T_rec, w_size, gaussian_window):
    """(counts (n_e, K) float64, smoothed (n_e, K) float64): (W1), (W2).
    spike_times: list of n_e float64 arrays [s]; T_rec [s]; w_size,
    gaussian_window [s]; K = int(T_rec / w_size). counts and smoothed in
    spikes per bin."""
    if len(spike_times) == 0:
        raise ValueError("no electrode")
    if not (T_rec > 0 and w_size > 0 and gaussian_window > 0):
        raise ValueError("T_rec, w_size and gaussian_window must be positive")
    st = [np.asarray(s, dtype=np.float64).ravel() for s in spike_times]
    for i, s in enumerate(st):
        if s.size and not (np.all(np.isfinite(s)) and s.min() >= 0.0 and s.max() <= T_rec):
            raise ValueError("electrode %d: a spike time outside [0, T_rec]" % i)
    K = int(T_rec / w_size)
    n_e = len(st)
    counts = np.zeros((n_e, K), dtype=np.float64)
    smoothed = np.zeros((n_e, K), dtype=np.float64)
    if K == 0:
        return counts, smoothed
    edges = np.arange(K + 1, dtype=np.float64) * w_size
    ifr = WC.ifr_primitive()
    for i, s in enumerate(st):
        if s.size:
            counts[i] = np.histogram(s, bins=edges)[0]
        smoothed[i] = ifr([s], T_rec, w_size, gaussian_window)[0].astype(np.float64)
    return counts, smoothed


def window_starts(K, W):
    """list of int: (W3), j W for j = 0..floor((K - W) / W); [] if K < W."""
    if W < 1:
        raise ValueError("W must be >= 1")
    if K < W:
        return []
    return [j * W for j in range((K - W) // W + 1)]


def _pool64(counts, smoothed, W, pool):
    """Float64 pooling of the kept windows and the info over all windows."""
    if pool not in POOLS:
        raise ValueError("unknown pool %r (one of %s)" % (pool, POOLS))
    if W < 1:
        raise ValueError("W must be >= 1")
    counts = np.asarray(counts, dtype=np.float64)
    smoothed = np.asarray(smoothed, dtype=np.float64)
    if counts.ndim != 2 or counts.shape != smoothed.shape or counts.shape[0] < 1:
        raise ValueError("counts and smoothed must be (n_e >= 1, K) arrays of one shape")
    n_e, K = counts.shape
    starts = np.asarray(window_starts(K, W), dtype=np.int64)
    nw = starts.size
    if nw == 0:
        info = {"start": starts, "mbar": np.zeros(0), "n_fired": np.zeros(0, dtype=np.int64),
                "kept": np.zeros(0, dtype=bool)}
        return np.zeros((0, W)), info
    c = counts[:, :nw * W].reshape(n_e, nw, W)
    s = smoothed[:, :nw * W].reshape(n_e, nw, W)
    m = c.mean(axis=2)                         # (W4) (n_e, nw), spikes per bin
    fired = m > 0
    n_fired = fired.sum(axis=0).astype(np.int64)   # (W5)
    mbar = m.mean(axis=0)                      # all electrodes, silent included
    kept = n_fired > 0
    if pool == "R":                            # (W6)
        x = s.mean(axis=0)
    else:                                      # (W7), (W8)
        with np.errstate(divide="ignore", invalid="ignore"):
            wgt = np.where(fired, mbar[None, :] / m, 0.0)      # (n_e, nw)
            x = (wgt[:, :, None] * s).sum(axis=0) / n_fired[:, None]
        if pool == "N":
            x = x / mbar[:, None]
    info = {"start": starts, "mbar": mbar, "n_fired": n_fired, "kept": kept}
    return x[kept], info


def pool_windows(counts, smoothed, W, pool):
    """(x (n_win, W) float32, info): pool in {"R", "E", "N"}, (W4)-(W8).
    info: dict of (n_all,) arrays over every window start -- start (int64),
    mbar (float64, spikes per bin), n_fired (int64), kept (bool); x holds
    the kept windows only (n_fired > 0), in start order."""
    x, info = _pool64(counts, smoothed, W, pool)
    return x.astype(np.float32), info


def patch_windows(spike_times, T_rec, w_size, gaussian_window, W, variants):
    """dict variant -> (x float32 (n_kept, W), info): every variant of
    `variants` ({name: {"pool": "R"|"E"|"N", "scale": a}}), x = a * pool,
    the same kept windows in every variant."""
    if W < 1:
        raise ValueError("W must be >= 1")
    for name, spec in variants.items():
        if spec["pool"] not in POOLS:
            raise ValueError("variant %s: unknown pool %r" % (name, spec["pool"]))
    counts, smoothed = electrode_traces(spike_times, T_rec, w_size, gaussian_window)
    cache = {}
    out = {}
    for name, spec in variants.items():
        p = spec["pool"]
        if p not in cache:
            cache[p] = _pool64(counts, smoothed, W, p)
        x64, info = cache[p]
        out[name] = ((float(spec["scale"]) * x64).astype(np.float32),
                     {k: v.copy() for k, v in info.items()})
    return out
