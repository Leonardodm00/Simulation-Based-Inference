"""Block 64: the burst statistic (specs/SPEC.md block 64; sec. 2.8, "The burst
statistic"; D-217).

The MaxInterval burst detector (Cotterill et al. 2016, J Neurophysiol
116:306, Table 1 for the defaults) in the three phases of sec. 2.8:
detection, merging, quality control. Plain arrays in and out; no file, no
plotting, no global state.

CONTRACT (wave G): the names and signatures below are fixed; the bodies are
the implementer's.

Pure ASCII, LF only.
"""

import numbers

import numpy as np

DEFAULTS = {"max_begin_isi_s": 0.17, "max_end_isi_s": 0.3, "min_ibi_s": 0.2,
            "min_duration_s": 0.01, "min_spikes": 3}

_TIME_KEYS = ("max_begin_isi_s", "max_end_isi_s", "min_ibi_s", "min_duration_s")


class BurstError(ValueError):
    """Spike times or parameters that are not valid."""


def validate(params):
    """Every problem of a burst-parameter dict, as a list of strings: exactly
    the keys of DEFAULTS; the four times finite [s], with the bounds of sec.
    2.8: max_begin_isi_s > 0, max_end_isi_s >= max_begin_isi_s, min_ibi_s >= 0,
    min_duration_s >= 0; min_spikes an integer >= 2."""
    if not isinstance(params, dict):
        return ["the burst parameters must be a dict, got %r" % (type(params).__name__,)]
    problems = []
    missing = sorted(set(DEFAULTS) - set(params))
    extra = sorted(set(params) - set(DEFAULTS), key=repr)
    if missing:
        problems.append("missing burst parameter(s): %s" % ", ".join(missing))
    if extra:
        problems.append("unknown burst parameter(s): %s" % ", ".join(repr(k) for k in extra))
    ok = {}
    for k in _TIME_KEYS:
        if k not in params:
            continue
        v = params[k]
        if isinstance(v, (bool, np.bool_)) or not isinstance(v, numbers.Real):
            problems.append("%s must be a number [s], got %r" % (k, v))
        elif not np.isfinite(float(v)):
            problems.append("%s must be finite [s], got %r" % (k, v))
        elif k == "max_begin_isi_s" and not float(v) > 0.0:
            problems.append("max_begin_isi_s must be > 0 [s], got %r" % (v,))
        elif k in ("min_ibi_s", "min_duration_s") and not float(v) >= 0.0:
            problems.append("%s must be >= 0 [s], got %r" % (k, v))
        else:
            ok[k] = float(v)
    if "max_begin_isi_s" in ok and "max_end_isi_s" in ok \
            and not ok["max_end_isi_s"] >= ok["max_begin_isi_s"]:
        problems.append("max_end_isi_s (%r) must be >= max_begin_isi_s (%r) [s]"
                        % (params["max_end_isi_s"], params["max_begin_isi_s"]))
    if "min_spikes" in params:
        v = params["min_spikes"]
        if isinstance(v, (bool, np.bool_)) or not isinstance(v, numbers.Integral):
            problems.append("min_spikes must be an integer, got %r" % (v,))
        elif int(v) < 2:
            problems.append("min_spikes must be >= 2, got %r" % (v,))
    return problems


def _times(spike_times_s):
    try:
        s = np.asarray(spike_times_s, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise BurstError("the spike times must be numbers [s]: %s" % exc)
    if s.ndim != 1:
        raise BurstError("the spike times must be 1-D, got shape %r" % (s.shape,))
    if not np.all(np.isfinite(s)):
        raise BurstError("the spike times must be finite")
    if s.size > 1 and np.any(np.diff(s) < 0.0):
        raise BurstError("the spike times must be non-decreasing")
    return s


# Custom: the MaxInterval detector's three phases (sec. 2.8, D-217). Checked:
# no Python library has the method (numpy, scipy, elephant; autoMEA 0.0.19
# inspected per D-217); the reference is R (sjemea mi.find.bursts, meaRtools).
def detect(spike_times_s, params=None):
    """(K, 2) int64: for each burst, in time order, the indices (p, q) of its
    first and last spike in `spike_times_s` (0-based, both inclusive).
    spike_times_s: 1-D float, seconds, non-decreasing. params: None = DEFAULTS."""
    params = dict(DEFAULTS) if params is None else params
    problems = validate(params)
    if problems:
        raise BurstError("; ".join(problems))
    a = float(params["max_begin_isi_s"])
    b = float(params["max_end_isi_s"])
    g = float(params["min_ibi_s"])
    dmin = float(params["min_duration_s"])
    m = int(params["min_spikes"])
    s = _times(spike_times_s)
    n = s.size
    empty = np.zeros((0, 2), dtype=np.int64)
    if n < 2:
        return empty
    d = np.diff(s)                               # d[i] = s[i+1] - s[i], i = 0..n-2
    # Phase 1, detection: pieces [u, v] cut at every d_i > b (strict); in each
    # piece with v > u the candidate starts at the first i in [u, v-1] with
    # d_i < a (strict) and ends at v.
    cuts = np.flatnonzero(d > b)
    first = np.concatenate(([0], cuts + 1))
    last = np.concatenate((cuts, [n - 1]))
    starts = d < a                               # candidate start flags, per interval
    # the first start index at or after each interval: next_start[i] = min{j >= i : d_j < a}
    idx = np.where(starts, np.arange(n - 1), n - 1)
    next_start = np.minimum.accumulate(idx[::-1])[::-1]
    cand = []
    for u, v in zip(first.tolist(), last.tolist()):
        if v == u:
            continue
        p = int(next_start[u])
        if p <= v - 1:
            cand.append([p, v])
    # Phase 2, merging: candidate k joins its predecessor iff
    # s[p_k] - s[q_{k-1}] < g (strict); chains merge into one.
    merged = []
    prev_q = None
    for p, q in cand:
        if merged and (s[p] - s[prev_q]) < g:
            merged[-1][1] = q
        else:
            merged.append([p, q])
        prev_q = q
    # Phase 3, quality: kept iff q - p + 1 >= m and s[q] - s[p] >= D_min
    # (rejected when < m or < D_min, strict).
    kept = [(p, q) for p, q in merged if (q - p + 1) >= m and (s[q] - s[p]) >= dmin]
    if not kept:
        return empty
    return np.asarray(kept, dtype=np.int64).reshape(-1, 2)


def summary(n_spikes, bursts, t0, t1):
    """{"burst_count", "burst_rate_per_min" [bursts per minute],
    "burst_spike_fraction" (None when n_spikes is 0)} for the (K, 2) index
    array `bursts` of a train of n_spikes spikes over [t0, t1) [s]."""
    if isinstance(n_spikes, (bool, np.bool_)) or not isinstance(n_spikes, numbers.Integral) \
            or int(n_spikes) < 0:
        raise BurstError("n_spikes must be an integer >= 0, got %r" % (n_spikes,))
    for name, v in (("t0", t0), ("t1", t1)):
        if isinstance(v, (bool, np.bool_)) or not isinstance(v, numbers.Real) \
                or not np.isfinite(float(v)):
            raise BurstError("%s must be a finite number [s], got %r" % (name, v))
    t0, t1 = float(t0), float(t1)
    if not t1 > t0:
        raise BurstError("the span [%r, %r) s needs t1 > t0" % (t0, t1))
    bb = np.asarray(bursts)
    if bb.size == 0:
        bb = np.zeros((0, 2), dtype=np.int64)
    if bb.ndim != 2 or bb.shape[1] != 2 or not np.issubdtype(bb.dtype, np.integer):
        raise BurstError("bursts must be a (K, 2) integer array, got shape %r dtype %s"
                         % (bb.shape, bb.dtype))
    n_spikes = int(n_spikes)
    k = int(bb.shape[0])
    if k and (np.any(bb[:, 1] < bb[:, 0]) or np.any(bb < 0) or np.any(bb >= n_spikes)):
        raise BurstError("bursts hold index pairs outside [0, %d) or with q < p" % n_spikes)
    in_bursts = int(np.sum(bb[:, 1] - bb[:, 0] + 1)) if k else 0
    frac = None if n_spikes == 0 else in_bursts / n_spikes
    return {"burst_count": k, "burst_rate_per_min": k / ((t1 - t0) / 60.0),
            "burst_spike_fraction": frac}
