"""Block 68: the workbench engine (specs/SPEC.md block 68; D-218, D-221,
D-223).

CONTRACT (wave V3): the names and signatures below are fixed; the bodies are
the implementer's.

Pure ASCII, LF only.
"""

MAX_VIEW_VALUES = 16000000
ENVELOPE_COLS = 8192


class WorkbenchError(ValueError):
    """Anything the workbench refuses, in one line."""


class Workbench:
    """A folder of recordings without a bundle (block 68)."""

    def __init__(self, folder, adapter, pattern=None, options=None, use_store=True):
        raise NotImplementedError

    def recordings(self):
        raise NotImplementedError

    def open(self, name):
        raise NotImplementedError

    def describe(self):
        raise NotImplementedError

    def metadata(self):
        raise NotImplementedError

    def chain(self):
        raise NotImplementedError

    def settings(self):
        raise NotImplementedError

    def set_settings(self, changes):
        raise NotImplementedError

    def raw_view(self, t0, t1, n_px, electrodes=None, processed=True, progress=None):
        raise NotImplementedError

    def detect(self, t0=None, t1=None, name=None, progress=None):
        raise NotImplementedError

    def spikes(self, t0=None, t1=None, electrodes=None):
        raise NotImplementedError

    def statistics(self, t0=None, t1=None, electrodes=None):
        raise NotImplementedError

    def bursts(self, t0=None, t1=None, electrodes=None):
        raise NotImplementedError

    def isi(self, electrodes, t0=None, t1=None, window_ms=100.0, bin_ms=1.0):
        raise NotImplementedError

    def kde(self, stat, t0=None, t1=None, c=1.0):
        raise NotImplementedError

    def map(self, stat, t0=None, t1=None, px_per_pitch=8, smooth_um=0.0):
        raise NotImplementedError

    def boxes(self, stats, names=None, t0=None, t1=None):
        raise NotImplementedError

    def regions(self):
        raise NotImplementedError

    def trace(self):
        raise NotImplementedError

    def window_bands(self):
        raise NotImplementedError

    def configuration(self):
        raise NotImplementedError

    def compliance(self, sidecar=None, active=True):
        raise NotImplementedError

    def state(self):
        raise NotImplementedError
