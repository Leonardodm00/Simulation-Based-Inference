"""Block 70: the panels' numbers from a recording (specs/SPEC.md block 70).

CONTRACT (wave V2): the names and signatures below are fixed; the bodies are
the implementer's.

Pure ASCII, LF only.
"""


class PanelsError(ValueError):
    """A span, an electrode, a grid or a setting a panel's function refuses."""


def statistics(recording, t0=None, t1=None, bursts=None, electrodes=None):
    raise NotImplementedError


def spike_times(recording, t0=None, t1=None, electrodes=None):
    raise NotImplementedError


def bursts(recording, t0=None, t1=None, bursts=None, electrodes=None):
    raise NotImplementedError


def isi(recording, electrodes, t0=None, t1=None, window_ms=100.0, bin_ms=1.0):
    raise NotImplementedError


def grid(recording):
    raise NotImplementedError


def map(recording, values, excluded=(), px_per_pitch=8, smooth_um=0.0):
    raise NotImplementedError


def boxes(recordings, t0, t1, stats, bursts=None, excluded=None):
    raise NotImplementedError


def regions(recording, extraction, excluded=()):
    raise NotImplementedError


def trace(recording, extraction, excluded=()):
    raise NotImplementedError


def window_bands(duration_s, w_size_s, W):
    raise NotImplementedError


def configuration(recording, settings):
    raise NotImplementedError


def compliance(extraction, W, sidecar, active=True):
    raise NotImplementedError
