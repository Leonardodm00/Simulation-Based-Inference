"""Block W2 (specs/LINDDUP_WINDOW_TEST.md sec. 2.2 and 6): the windows of a
patch -- per-electrode counts and smoothed traces, then the reference,
equalised and normalised poolings over windows of W bins (D-257).

CONTRACT (wave 1): the signatures below are fixed. Pure functions; the
smoothing is SBI's compute_ifr_trace through wt_common.ifr_primitive().

Pure ASCII, LF only.
"""

import numpy as np


def electrode_traces(spike_times, T_rec, w_size, gaussian_window):
    """(counts (n_e, K) float64, smoothed (n_e, K) float64): (W1), (W2).
    spike_times: list of n_e float64 arrays [s]; T_rec [s]; w_size,
    gaussian_window [s]; K = int(T_rec / w_size). counts and smoothed in
    spikes per bin."""
    raise NotImplementedError


def window_starts(K, W):
    """list of int: (W3), j W for j = 0..floor((K - W) / W); [] if K < W."""
    raise NotImplementedError


def pool_windows(counts, smoothed, W, pool):
    """(x (n_win, W) float32, info): pool in {"R", "E", "N"}, (W4)-(W8).
    info: dict of (n_all,) arrays over every window start -- start (int64),
    mbar (float64, spikes per bin), n_fired (int64), kept (bool); x holds
    the kept windows only (n_fired > 0), in start order."""
    raise NotImplementedError


def patch_windows(spike_times, T_rec, w_size, gaussian_window, W, variants):
    """dict variant -> (x float32 (n_kept, W), info): every variant of
    `variants` ({name: {"pool": "R"|"E"|"N", "scale": a}}), x = a * pool,
    the same kept windows in every variant."""
    raise NotImplementedError
