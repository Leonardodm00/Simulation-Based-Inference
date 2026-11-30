"""Block 64: the burst statistic (specs/SPEC.md block 64; sec. 2.8, "The burst
statistic"; D-217).

CONTRACT (wave G): the names and signatures below are fixed; the bodies are
the implementer's.

Pure ASCII, LF only.
"""

DEFAULTS = {"max_begin_isi_s": 0.17, "max_end_isi_s": 0.3, "min_ibi_s": 0.2,
            "min_duration_s": 0.01, "min_spikes": 3}


class BurstError(ValueError):
    """Spike times or parameters that are not valid."""


def validate(params):
    """Every problem of a burst-parameter dict (exactly the keys of DEFAULTS;
    the four times finite and > 0 [s]; min_spikes an integer >= 2), as a list
    of strings."""
    raise NotImplementedError


def detect(spike_times_s, params=None):
    """(K, 2) int64: for each burst, in time order, the indices (p, q) of its
    first and last spike in `spike_times_s` (0-based, both inclusive).
    spike_times_s: 1-D float, seconds, non-decreasing. params: None = DEFAULTS."""
    raise NotImplementedError


def summary(n_spikes, bursts, t0, t1):
    """{"burst_count", "burst_rate_per_min" [bursts per minute],
    "burst_spike_fraction" (None when n_spikes is 0)} for the (K, 2) index
    array `bursts` of a train of n_spikes spikes over [t0, t1) [s]."""
    raise NotImplementedError
