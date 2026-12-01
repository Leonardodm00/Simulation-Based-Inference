"""Block 70: the panels' numbers from a recording (specs/SPEC.md block 70).

Every number a panel of the two working layouts shows about one recording's
spikes, as functions of an `interfaces.Recording` (no bundle, no file, no
state), so that the session engine (block 49) and the workbench engine
(block 68) compute them with one code. Nothing is estimated here that
another block estimates: the burst statistic is block 64's
(sbitool.bursts), the ISI histogram, the box plot, the map's fields and the
mean ISI block 67's (sbitool.analysis), the regions, traces and windows
block 44's (sbitool.windows), the comparison with the bank block 61's
(export.compare_with_bank); the statistics are counts on the spike times
(numpy), the CV scipy.stats.variation, the amplitudes' quantiles
numpy.quantile (method "linear").

Conventions: a spike of electrode e is at t = sample / fs_raw_hz [s]; it is
in the span [t0, t1) when t0 <= t < t1; a span must satisfy 0 <= t0 < t1 <=
recording.duration_s, else PanelsError. electrodes=None means all of the
recording's, in increasing id; a list of ids is returned in increasing id,
each once.

CONTRACT (wave V2): the names and signatures below are fixed; the bodies are
the implementer's.

Pure ASCII, LF only.
"""

import copy
import numbers

import numpy as np

# the statistics per electrode (the constants moved here from sbitool.session, which keeps
# STAT_KEYS, BURST_STAT_KEYS and SIGNAL_STAT_KEYS as aliases of the first three)
SPIKE_STAT_KEYS = ("n", "rate_hz", "isi_cv")                                        # block 49
BURST_STAT_KEYS = ("burst_count", "burst_rate_per_min", "burst_spike_fraction")     # block 64
SIGNAL_STAT_KEYS = ("noise_level", "amp_median", "amp_q25", "amp_q75", "snr")       # block 60
STAT_KEYS = SPIKE_STAT_KEYS + BURST_STAT_KEYS + SIGNAL_STAT_KEYS + ("mean_isi_s",)  # block 70
CV_MIN_SPIKES = 4        # the CV of the inter-spike intervals needs n >= 4 spikes
GRID_REL_TOL = 1e-6      # lattice positions: every spacing equal to the pitch to this


class PanelsError(ValueError):
    """A span, an electrode, a grid or a setting a panel's function refuses."""


# ------------------------------------------------------------ helpers

def _one_line(exc):
    return " ".join(str(exc).split())


def _span(recording, t0, t1):
    """(t0, t1) floats with the defaults 0 and duration_s; PanelsError for a
    span outside [0, duration_s] or with t1 <= t0 (the session's rule)."""
    duration = float(recording.duration_s)
    t0 = 0.0 if t0 is None else t0
    t1 = duration if t1 is None else t1
    for name, v in (("t0", t0), ("t1", t1)):
        if isinstance(v, (bool, np.bool_)) or not isinstance(v, numbers.Real):
            raise PanelsError("%s must be a number [s], got %r" % (name, v))
    t0, t1 = float(t0), float(t1)
    if not (np.isfinite(t0) and np.isfinite(t1)):
        raise PanelsError("the span [%r, %r) is not finite" % (t0, t1))
    if not (0.0 <= t0 < t1 <= duration):
        raise PanelsError("the span [%r, %r) s is not inside [0, %r] s with t0 < t1"
                          % (t0, t1, duration))
    return t0, t1


def _ids(recording, electrodes, what="electrode(s)"):
    """The electrode ids, sorted, each once: all of the recording's for None;
    PanelsError for an id that is not an integer or that it does not hold."""
    known = sorted(int(e) for e in recording.spikes)
    if electrodes is None:
        return known
    if isinstance(electrodes, (str, bytes)) or not hasattr(electrodes, "__iter__"):
        raise PanelsError("electrodes must be an iterable of electrode ids, got %r"
                          % (electrodes,))
    have = set(known)
    ids = list(electrodes)
    bad = [e for e in ids if isinstance(e, (bool, np.bool_))
           or not isinstance(e, numbers.Integral) or int(e) not in have]
    if bad:
        raise PanelsError("the recording %r has no %s %s" % (recording.name, what, bad[:10]))
    return sorted(set(int(e) for e in ids))


def _times(recording, e):
    """Electrode e's spike times [s] = sample / fs_raw_hz, float64."""
    return np.asarray(recording.spikes[e], dtype=np.float64) / float(recording.fs_raw_hz)


def _burst_params(bursts):
    """The burst parameters (block 64): None = bursts.DEFAULTS; validated,
    PanelsError otherwise."""
    from sbitool import bursts as BU
    params = dict(BU.DEFAULTS) if bursts is None else bursts
    problems = BU.validate(params)
    if problems:
        raise PanelsError("the burst parameters are not valid: %s" % "; ".join(problems))
    return params


def _detect(t, params):
    from sbitool import bursts as BU
    try:
        return BU.detect(t, params)
    except BU.BurstError as exc:
        raise PanelsError(_one_line(exc)) from exc


def _signal_stats(recording, e, mask):
    """Block 60's SIGNAL_STAT_KEYS of electrode e for the spikes `mask`
    selects: its noise level; the median and the quartiles (numpy.quantile,
    method "linear") of their signed amplitudes, None when there is none;
    snr = |amp_median| / noise_level, None when either is None or the noise
    level is 0. All None for a recording without `signal` (spike trains)."""
    out = dict.fromkeys(SIGNAL_STAT_KEYS)
    sig = recording.signal
    if sig is None:
        return out
    noise = float(sig["noise_level"][e])
    out["noise_level"] = noise
    amp = np.asarray(sig["amplitude"][e])[mask]
    if amp.size:
        q25, q50, q75 = np.quantile(amp, (0.25, 0.5, 0.75), method="linear")
        out["amp_median"], out["amp_q25"], out["amp_q75"] = float(q50), float(q25), float(q75)
        if noise > 0:
            out["snr"] = abs(out["amp_median"]) / noise
    return out


def _defined(v):
    """A per-electrode value is defined: a real number that is not NaN (bools
    refused, PanelsError)."""
    if v is None:
        return False
    if isinstance(v, (bool, np.bool_)) or not isinstance(v, numbers.Real):
        raise PanelsError("a value must be a number or None, got %r" % (v,))
    return not np.isnan(float(v))


# ------------------------------------------------------------ the spikes

def statistics(recording, t0=None, t1=None, bursts=None, electrodes=None):
    """{e: {key: value}} with the keys of STAT_KEYS in that order, over the
    electrode's spikes in [t0, t1): "n" the count, "rate_hz" n / (t1 - t0)
    [Hz], "isi_cv" scipy.stats.variation of the n - 1 intervals (ddof 0) for
    n >= CV_MIN_SPIKES, None otherwise (block 49); block 64's three
    (sbitool.bursts.summary of bursts.detect with the parameters `bursts`,
    None = bursts.DEFAULTS, validated); block 60's five (_signal_stats; None
    for a recording without `signal`); "mean_isi_s" analysis.mean_isi of the
    spikes in the span [s] (None for n < 2)."""
    from scipy.stats import variation
    from sbitool import analysis as AN
    from sbitool import bursts as BU
    t0, t1 = _span(recording, t0, t1)
    params = _burst_params(bursts)
    ids = _ids(recording, electrodes)
    out = {}
    for e in ids:
        tall = _times(recording, e)
        mask = (tall >= t0) & (tall < t1)
        t = tall[mask]
        n = int(t.size)
        cv = float(variation(np.diff(t))) if n >= CV_MIN_SPIKES else None
        d = {"n": n, "rate_hz": n / (t1 - t0), "isi_cv": cv}
        sm = BU.summary(n, _detect(t, params), t0, t1)
        for k in BURST_STAT_KEYS:
            d[k] = sm[k]
        d.update(_signal_stats(recording, e, mask))
        d["mean_isi_s"] = AN.mean_isi(t)
        out[e] = d
    return out


def spike_times(recording, t0=None, t1=None, electrodes=None):
    """{e: (n,) float64}: the electrode's spike times [s] in [t0, t1)."""
    t0, t1 = _span(recording, t0, t1)
    out = {}
    for e in _ids(recording, electrodes):
        t = _times(recording, e)
        out[e] = t[(t >= t0) & (t < t1)]
    return out


def bursts(recording, t0=None, t1=None, bursts=None, electrodes=None):
    """{e: (K, 2) float64}: the first and the last spike time [s] of each
    burst (block 64) of the electrode's spikes in [t0, t1), with the burst
    parameters `bursts` (None = bursts.DEFAULTS)."""
    t0, t1 = _span(recording, t0, t1)
    params = _burst_params(bursts)
    out = {}
    for e in _ids(recording, electrodes):
        t = _times(recording, e)
        t = t[(t >= t0) & (t < t1)]
        idx = _detect(t, params)
        out[e] = np.ascontiguousarray(t[idx].reshape(-1, 2), dtype=np.float64)
    return out


def burst_sizes(recording, t0=None, t1=None, bursts=None, electrodes=None):
    """{e: (K_e,) int64}: the number of spikes of each burst, q_k - p_k + 1,
    with (p_k, q_k) block 64's index pairs (bursts.detect) of the
    electrode's spikes in [t0, t1), in the order of bursts() (block 74)."""
    t0, t1 = _span(recording, t0, t1)
    params = _burst_params(bursts)
    out = {}
    for e in _ids(recording, electrodes):
        t = _times(recording, e)
        idx = np.asarray(_detect(t[(t >= t0) & (t < t1)], params), dtype=np.int64).reshape(-1, 2)
        out[e] = np.ascontiguousarray(idx[:, 1] - idx[:, 0] + 1, dtype=np.int64)
    return out


def isi(recording, electrodes, t0=None, t1=None, window_ms=100.0, bin_ms=1.0):
    """{e: analysis.isi_histogram(...)} of the electrode's spike samples in
    [t0, t1) at the recording's fs_raw_hz (window_ms, bin_ms [ms]);
    analysis' refusals as PanelsError."""
    from sbitool import analysis as AN
    t0, t1 = _span(recording, t0, t1)
    fs = float(recording.fs_raw_hz)
    out = {}
    for e in _ids(recording, electrodes):
        s = np.asarray(recording.spikes[e])
        t = _times(recording, e)
        try:
            out[e] = AN.isi_histogram(s[(t >= t0) & (t < t1)], fs, window_ms=window_ms,
                                      bin_ms=bin_ms)
        except AN.AnalysisError as exc:
            raise PanelsError(_one_line(exc)) from exc
    return out


# ------------------------------------------------------------ the device

def grid(recording):
    """{"rows", "cols", "pitch_um", "cell": {e: [r, c]}}. From
    recording.grid (grid_width, index_base, pitch_um): i = e - index_base,
    (r, c) = divmod(i, grid_width), cols = grid_width, rows = 1 + the largest
    r, pitch_um the grid's (None when it is not known). Else from
    positions_um when the distinct x and the distinct y values are each
    equally spaced with one common pitch (relative tolerance GRID_REL_TOL):
    c and r the ranks of x and y among them, cols and rows their numbers,
    pitch_um that spacing (None for a single electrode). PanelsError when
    the recording has neither, its positions are not such a lattice, or two
    electrodes are at one position (one cell; the error names both). From a
    grid two ids cannot share a cell (distinct ids, distinct indices)."""
    ids = sorted(int(e) for e in recording.spikes)
    if recording.grid is not None:
        width, base, pitch = recording.grid
        width, base = int(width), int(base)
        cell = {}
        for e in ids:
            i = e - base
            if i < 0:
                raise PanelsError("the recording %r: electrode %d is below its grid's "
                                  "index_base %d" % (recording.name, e, base))
            r, c = divmod(i, width)
            cell[e] = [int(r), int(c)]
        rows = 1 + max(r for r, _c in cell.values()) if cell else 0
        return {"rows": int(rows), "cols": width,
                "pitch_um": None if pitch is None else float(pitch), "cell": cell}
    pos = recording.positions_um
    if pos is None:
        raise PanelsError("the recording %r has neither a grid nor electrode positions"
                          % (recording.name,))
    missing = [e for e in ids if e not in pos]
    if missing:
        raise PanelsError("the recording %r has no position for electrode(s) %s"
                          % (recording.name, missing[:10]))
    xy = np.array([pos[e] for e in ids], dtype=np.float64).reshape(-1, 2)
    if not np.all(np.isfinite(xy)):
        raise PanelsError("the recording %r has a position that is not finite"
                          % (recording.name,))
    ux, uy = np.unique(xy[:, 0]), np.unique(xy[:, 1])
    steps = np.concatenate([np.diff(ux), np.diff(uy)])
    pitch = None
    if steps.size:
        p = float(steps[0])
        if not np.all(np.isclose(steps, p, rtol=GRID_REL_TOL, atol=0.0)):
            raise PanelsError("the recording %r: its positions are not a lattice (the distinct "
                              "x and y values are not equally spaced with one pitch: spacings "
                              "from %.9g to %.9g um)" % (recording.name, float(steps.min()),
                                                         float(steps.max())))
        pitch = float(np.mean(steps))
    col = np.searchsorted(ux, xy[:, 0])
    row = np.searchsorted(uy, xy[:, 1])
    cell, at = {}, {}
    for k, e in enumerate(ids):
        rc = (int(row[k]), int(col[k]))
        if rc in at:      # two electrodes at one position (block 75, S5): one cell, refused
            raise PanelsError("the recording %r: electrodes %d and %d are at one position "
                              "(%.9g, %.9g) um, so they would share one cell of the grid"
                              % (recording.name, at[rc], e, float(xy[k, 0]), float(xy[k, 1])))
        at[rc] = e
        cell[e] = [rc[0], rc[1]]
    return {"rows": int(uy.size), "cols": int(ux.size), "pitch_um": pitch, "cell": cell}


def map(recording, values, excluded=(), px_per_pitch=8, smooth_um=0.0):
    """The map of one value per electrode on the device's grid: V (rows,
    cols) float64 the value where M = 1 (NaN elsewhere), M 1 where the cell
    holds an electrode of the recording that is not in `excluded` and whose
    value is defined (not None, not NaN), 0 elsewhere; returns
    analysis.map_fields(V, M, pitch_um, px_per_pitch, smooth_um) with "grid"
    (grid(recording)), "V" and "M" added, None when map_fields returns None
    (no defined cell). values {e: number or None}, an absent electrode
    undefined. PanelsError for a grid without a pitch, an electrode the
    recording does not hold, a value that is not a number, and analysis'
    refusals."""
    from sbitool import analysis as AN
    g = grid(recording)
    if g["pitch_um"] is None:
        raise PanelsError("the recording %r: its grid has no pitch, the map needs one"
                          % (recording.name,))
    if not isinstance(values, dict):
        raise PanelsError("values must be a dict electrode id -> number or None, got %r"
                          % (type(values).__name__,))
    _ids(recording, list(values), "electrode(s) (values)")
    left_out = set(_ids(recording, excluded if excluded is not None else (),
                        "electrode(s) to exclude"))
    V = np.full((g["rows"], g["cols"]), np.nan, dtype=np.float64)
    M = np.zeros((g["rows"], g["cols"]), dtype=np.float64)
    for e, (r, c) in g["cell"].items():
        v = values.get(e)
        if e in left_out or not _defined(v):
            continue
        V[r, c] = float(v)
        M[r, c] = 1.0
    try:
        out = AN.map_fields(V, M, g["pitch_um"], px_per_pitch, smooth_um)
    except AN.AnalysisError as exc:
        raise PanelsError(_one_line(exc)) from exc
    if out is None:
        return None
    out["grid"] = g
    out["V"] = V
    out["M"] = M
    return out


# ------------------------------------------------------------ several recordings

def boxes(recordings, t0, t1, stats, bursts=None, excluded=None):
    """The box plots of statistics compared over recordings (D-224).
    recordings: a list of Recordings, the open one first; for recording r of
    duration T_r the span is [t0, min(t1, T_r)), and r is left out when T_r
    <= t0. excluded: {name: ids} or None, those electrodes left out of r's
    values. stats: names of STAT_KEYS.

    Returns {"spans": {name: [t0, t1_r] or None}, "stats": {stat: {"lo",
    "hi", "rows": [{"recording": name, "values": {e: value or None}, "box":
    analysis.box(values) or None}]}}}, one row per recording not left out,
    in the order given; lo and hi the smallest and largest defined value
    over all the rows of that stat (None when there is none)."""
    from sbitool import analysis as AN
    if isinstance(recordings, (str, bytes)) or not hasattr(recordings, "__iter__"):
        raise PanelsError("recordings must be a list of Recordings, got %r" % (recordings,))
    recordings = list(recordings)
    if not recordings:
        raise PanelsError("recordings is empty: at least the open one is needed")
    names = [r.name for r in recordings]
    if len(set(names)) != len(names):
        raise PanelsError("two recordings share a name: %s" % (names,))
    for name, v in (("t0", t0), ("t1", t1)):
        if isinstance(v, (bool, np.bool_)) or not isinstance(v, numbers.Real) \
                or not np.isfinite(float(v)):
            raise PanelsError("%s must be a finite number [s], got %r" % (name, v))
    t0, t1 = float(t0), float(t1)
    if not 0.0 <= t0 < t1:
        raise PanelsError("the span [%r, %r) s needs 0 <= t0 < t1" % (t0, t1))
    if isinstance(stats, (str, bytes)) or not hasattr(stats, "__iter__"):
        raise PanelsError("stats must be a list of names of STAT_KEYS, got %r" % (stats,))
    stats = list(stats)
    unknown = [s for s in stats if s not in STAT_KEYS]
    if unknown:
        raise PanelsError("unknown statistic(s) %s; they are %s" % (unknown, ", ".join(STAT_KEYS)))
    excluded = {} if excluded is None else excluded
    if not isinstance(excluded, dict):
        raise PanelsError("excluded must be {recording name: ids} or None, got %r"
                          % (excluded,))
    stray = [n for n in excluded if n not in names]
    if stray:
        raise PanelsError("excluded names recording(s) not given: %s" % (stray,))
    spans = {}
    per_rec = []
    for r in recordings:
        T = float(r.duration_s)
        if T <= t0:
            spans[r.name] = None
            continue
        t1_r = min(t1, T)
        spans[r.name] = [t0, t1_r]
        left_out = set(_ids(r, excluded.get(r.name, ()), "electrode(s) to exclude"))
        st = statistics(r, t0, t1_r, bursts=bursts)
        per_rec.append((r.name, {e: v for e, v in st.items() if e not in left_out}))
    out = {}
    for s in stats:
        rows, defined = [], []
        for name, st in per_rec:
            vals = {e: v[s] for e, v in st.items()}
            for v in vals.values():
                if _defined(v):
                    defined.append(float(v))
            try:
                bx = AN.box(list(vals.values()))
            except AN.AnalysisError as exc:
                raise PanelsError(_one_line(exc)) from exc
            rows.append({"recording": name, "values": vals, "box": bx})
        out[s] = {"lo": min(defined) if defined else None,
                  "hi": max(defined) if defined else None, "rows": rows}
    return {"spans": spans, "stats": out}


# ------------------------------------------------------------ the electrodes' status

STATUSES = ("ok", "hand", "below", "above")


def _threshold(extraction, key, optional):
    v = extraction.get(key) if optional else extraction[key]
    if v is None and optional:
        return None
    if isinstance(v, (bool, np.bool_)) or not isinstance(v, numbers.Real) \
            or not np.isfinite(float(v)) or float(v) < 0:
        raise PanelsError("%s must be a finite number >= 0 [Hz], got %r" % (key, v))
    return float(v)


def status(recording, extraction, excluded=(), t0=None, t1=None):
    """The status of each electrode (D-224 (b), (c); block 74): {"scope",
    "span": [t0, t1], "status": {e: "ok" | "hand" | "below" | "above"},
    "rate_hz": {e: MFR_e}, "counts": {status: number of electrodes}}.

    MFR_e = N_e / T [Hz]. Both t0 and t1 None: scope "whole", over the whole
    recording, the rate windows.subregions uses -- the extractor's own
    mean_firing_rates on the recording's inventory, T = T_rec = n_samples /
    fs_raw_hz; span [0, T_rec]. Else scope "span": N_e the spikes in [t0,
    t1) (t0 None = 0, t1 None = the end), T = t1 - t0.
    An electrode in `excluded` is "hand"; else "below" when MFR_e <
    mfr_threshold_hz; else "above" when mfr_max_hz is not None and MFR_e >
    mfr_max_hz; else "ok" (both thresholds inclusive, block 63).
    extraction: a dict holding "mfr_threshold_hz" and possibly "mfr_max_hz"
    (an extraction block, or the workbench's settings' extraction); only
    these two keys are read. PanelsError for an id the recording does not
    hold, a bad span or threshold."""
    if not isinstance(extraction, dict) or "mfr_threshold_hz" not in extraction:
        raise PanelsError("extraction must be a dict holding mfr_threshold_hz, got %r"
                          % (extraction,))
    lo = _threshold(extraction, "mfr_threshold_hz", False)
    hi = _threshold(extraction, "mfr_max_hz", True)
    if hi is not None and hi < lo:
        raise PanelsError("mfr_max_hz %r is below mfr_threshold_hz %r: the interval holds no "
                          "rate" % (hi, lo))
    hand = set(_ids(recording, excluded if excluded is not None else (),
                    "electrode(s) to exclude"))
    ids = _ids(recording, None)
    if t0 is None and t1 is None:
        from sbitool import windows as WIN
        cse = WIN._cse()
        inv = WIN._inventory(recording, WIN._base_of(recording))   # keyed by electrode id
        rates = {int(e): float(v) for e, v in cse.mean_firing_rates(inv, inv.T_rec).items()}
        scope, span = "whole", [0.0, float(inv.T_rec)]
    else:
        a, b = _span(recording, t0, t1)
        rates = {}
        for e in ids:
            t = _times(recording, e)
            rates[e] = int(np.count_nonzero((t >= a) & (t < b))) / (b - a)
        scope, span = "span", [a, b]
    st = {}
    for e in ids:
        r = rates[e]
        if e in hand:
            st[e] = "hand"
        elif r < lo:
            st[e] = "below"
        elif hi is not None and r > hi:
            st[e] = "above"
        else:
            st[e] = "ok"
    counts = {k: sum(1 for v in st.values() if v == k) for k in STATUSES}
    return {"scope": scope, "span": span, "status": st, "rate_hz": {e: rates[e] for e in ids},
            "counts": counts}


# ------------------------------------------------------------ the extraction

def _subs(recording, extraction, excluded):
    from sbitool import windows as WIN
    try:
        return WIN.subregions(recording, extraction, exclude=excluded)
    except WIN.WindowsError as exc:
        raise PanelsError(_one_line(exc)) from exc


def _as_regions(subs):
    return [{"center": int(s.center), "members": [int(m) for m in s.members]} for s in subs]


def regions(recording, extraction, excluded=()):
    """[{"center", "members"}]: block 44's subregions (windows.subregions)
    of the recording under the extraction, the electrodes `excluded` left
    out; its refusals as PanelsError."""
    return _as_regions(_subs(recording, extraction, excluded))


def trace(recording, extraction, excluded=()):
    """{"fs_hz": the traces' rate 1 / w_size_s [Hz], "regions": as
    regions(), "x": (n_regions, K) float32}: block 44's traces
    (windows.traces) of those regions [spikes per bin per electrode]."""
    from sbitool import windows as WIN
    subs = _subs(recording, extraction, excluded)
    try:
        x, fs = WIN.traces(recording, subs, extraction)
    except WIN.WindowsError as exc:
        raise PanelsError(_one_line(exc)) from exc
    return {"fs_hz": float(fs), "regions": _as_regions(subs), "x": x}


def _n_bins(duration_s, w_size_s):
    """K, the number of bins windows.traces gives a recording of duration
    duration_s [s] at the bin width w_size_s [s], read from that code, not
    restated: windows.traces -> the extractor's subregion_ifrs ->
    subregion_ifr, which builds its parameters with _ifr_params(T_rec,
    w_size, gaussian_window) and calls the IFR primitive compute_ifr_trace;
    the same two calls here, on one silent train, give a trace of length K
    (the smoothing width does not change K: w_size_s is passed for it)."""
    from sbitool import windows as WIN
    cse = WIN._cse()
    params = cse._ifr_params(duration_s, w_size_s, w_size_s)
    trace_, _fs = cse._gbd_import().compute_ifr_trace([np.zeros(0, dtype=np.float64)], params)
    return int(np.asarray(trace_).shape[-1])


def window_bands(duration_s, w_size_s, W):
    """{"n", "window_s", "bands": (n, 2) float64}: the time spans [s] of the
    windows block 44 cuts a recording of duration duration_s into: K the
    number of bins windows.traces gives it (_n_bins), the starts
    windows.windows_of(K, W) [bins], band i = [start_i w_size_s, (start_i +
    W) w_size_s]; window_s = W w_size_s."""
    from sbitool import windows as WIN
    for name, v in (("duration_s", duration_s), ("w_size_s", w_size_s)):
        if isinstance(v, (bool, np.bool_)) or not isinstance(v, numbers.Real) \
                or not np.isfinite(float(v)) or not float(v) > 0:
            raise PanelsError("%s must be a positive finite number [s], got %r" % (name, v))
    if isinstance(W, (bool, np.bool_)) or not isinstance(W, numbers.Integral) or int(W) < 1:
        raise PanelsError("W must be an integer >= 1 [bins], got %r" % (W,))
    w, W = float(w_size_s), int(W)
    K = _n_bins(float(duration_s), w)
    starts = np.asarray(WIN._windows_of()(K, W), dtype=np.float64)
    bands = np.stack([starts * w, (starts + W) * w], axis=1) if starts.size \
        else np.zeros((0, 2), dtype=np.float64)
    return {"n": int(starts.size), "window_s": W * w, "bands": bands}


def _grid_block(recording):
    """(grid_width, index_base, pitch_um) of the recording: its grid's, or for
    a recording with positions only grid()'s columns, index base 0 and pitch
    (the extractor's place of such a recording, layout.as_grid, has index
    base 0)."""
    if recording.grid is not None:
        width, base, pitch = recording.grid
        return int(width), int(base), None if pitch is None else float(pitch)
    g = grid(recording)
    return g["cols"], 0, g["pitch_um"]


def configuration(recording, settings):
    """The extraction block the settings produce for this recording:
    electrodes_per_subset, n_subsets, mfr_threshold_hz, w_size_s,
    gaussian_window_s from settings["extraction"]; grid_width, index_base,
    pitch_um from the recording's grid (_grid_block); fs_raw_hz the
    recording's; detection settings["detection"] when the recording has a
    `signal` (raw voltage), None otherwise; mfr_max_hz when not None;
    preprocessing when not None and the recording is raw voltage. Valid by
    schema.validate_extraction, else PanelsError with its problems."""
    from sbitool import schema
    if not isinstance(settings, dict) or not isinstance(settings.get("extraction"), dict):
        raise PanelsError("settings must be a dict with an \"extraction\" dict, got %r"
                          % (settings,))
    se = settings["extraction"]
    keys = ("electrodes_per_subset", "n_subsets", "mfr_threshold_hz", "w_size_s",
            "gaussian_window_s")
    missing = [k for k in keys if k not in se]
    raw = recording.signal is not None
    if raw and "detection" not in settings:
        missing.append("detection")
    if missing:
        raise PanelsError("the settings lack %s" % ", ".join(missing))
    width, base, pitch = _grid_block(recording)
    ext = {k: copy.deepcopy(se[k]) for k in keys}
    ext.update(grid_width=width, index_base=base, pitch_um=pitch,
               fs_raw_hz=float(recording.fs_raw_hz),
               detection=copy.deepcopy(settings["detection"]) if raw else None)
    if se.get("mfr_max_hz") is not None:
        ext["mfr_max_hz"] = se["mfr_max_hz"]
    if raw and se.get("preprocessing") is not None:
        ext["preprocessing"] = copy.deepcopy(se["preprocessing"])
    probs = schema.validate_extraction(ext)
    if probs:
        raise PanelsError("the settings give an extraction that is not valid: %s"
                          % "; ".join(probs))
    return ext


def compliance(extraction, W, sidecar, active=True):
    """The compliance mark (D-207): {"state": "off"} when not `active` (the
    workflow has no inference); {"state": "none"} when sidecar is None (no
    simulated data given: nothing is checked); else {"state": "known", "ok":
    no problem, "problems": [...], "rows": [{"name", "mine", "bank",
    "outcome"}]} from export.compare_with_bank, in its names' order."""
    if not active:
        return {"state": "off"}
    if sidecar is None:
        return {"state": "none"}
    from sbitool import export
    res = export.compare_with_bank(extraction, sidecar, W=W)
    rows = [{"name": k, "mine": res["values"][k][0], "bank": res["values"][k][1],
             "outcome": o} for k, o in res["outcomes"].items()]
    return {"state": "known", "ok": not res["problems"], "problems": list(res["problems"]),
            "rows": rows}
