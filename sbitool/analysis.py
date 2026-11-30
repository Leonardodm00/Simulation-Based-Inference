"""Block 67: the computations of the working layouts (specs/SPEC.md block 67;
D-224).

CONTRACT (wave V1): the names and signatures below are fixed; the bodies are
the implementer's.

Pure ASCII, LF only.
"""


class AnalysisError(ValueError):
    """Arguments a computation refuses."""


def mean_isi(times_s):
    raise NotImplementedError


def isi_histogram(spike_samples, fs_hz, window_ms=100.0, bin_ms=1.0):
    raise NotImplementedError


def kde(values, c=1.0, n_points=31):
    raise NotImplementedError


def box(values, whis=1.5):
    raise NotImplementedError


def harmonic_fill(V, M):
    raise NotImplementedError


def map_fields(V, M, pitch_um, px_per_pitch, smooth_um=0.0):
    raise NotImplementedError


def column_bounds(n_samples, n_cols):
    raise NotImplementedError


def envelope(traces, n_cols):
    raise NotImplementedError


def view_columns(n_samples, fs_hz, v0, v1, n_px):
    raise NotImplementedError


def view_from_samples(traces, k0, n_samples, fs_hz, v0, v1, n_px):
    raise NotImplementedError


def view_from_envelope(env, n_samples, fs_hz, v0, v1, n_px):
    raise NotImplementedError


def mid_range(view):
    raise NotImplementedError


def voltage_scale(noise_levels, detect_threshold):
    raise NotImplementedError


def line_amplitude(view):
    raise NotImplementedError
