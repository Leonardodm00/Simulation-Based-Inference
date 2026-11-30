"""Block 43: the files SpikeInterface reads as a Recording (specs/SPEC.md
block 43; D-173, D-176). spikeinterface and probeinterface are imported
inside the functions only.

CONTRACT (wave A): the signatures are fixed.

Pure ASCII, LF only.
"""

import copy
import math
import os

import numpy as np

from sbitool.interfaces import Recording
from sbitool.recordings import RecordingError, _checked
from sbitool.schema import DETECTION_KEYS, validate_preprocessing

# The seed of the random chunks on which spikeinterface's get_noise_levels
# estimates each channel's MAD-based noise level (detect_peaks' default
# estimate; without a seed the chunks, and so the threshold, change from run
# to run). It fixes how the noise is sampled, not what the threshold means.
NOISE_SEED = 0
# spikeinterface's job_kwargs: one process, no progress bar (a laptop's run;
# the detection does not depend on them).
JOB_KWARGS = {"n_jobs": 1, "progress_bar": False}
# the options si.read takes for a sorting itself (from_sorting's arguments),
# never passed to the reader
_SORTING_OPTIONS = ("n_samples", "positions_um", "grid")


def _as_int(v):
    """v as an int when it is an integer (or a string of decimal digits); None
    otherwise."""
    if isinstance(v, (bool, np.bool_)):
        return None
    if isinstance(v, (int, np.integer)):
        return int(v)
    if isinstance(v, str) and v.isascii() and v.isdecimal():
        return int(v)
    return None


def _key_of(k):
    """k as an int when it is an integer (not a bool) or an integer's text
    (ASCII decimal digits, an optional leading minus); None otherwise."""
    if isinstance(k, (bool, np.bool_)):
        return None
    if isinstance(k, (int, np.integer)):
        return int(k)
    if isinstance(k, str) and k.isascii():
        digits = k[1:] if k.startswith("-") else k
        if digits.isdecimal():
            return int(k)
    return None


def _is_finite_number(v):
    """v is an int or a float (not a bool) whose float is finite; an int
    beyond the float range is not."""
    if isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, float, np.integer, np.floating)):
        return False
    try:
        return math.isfinite(float(v))
    except OverflowError:
        return False


def _positions_option(positions_um):
    """positions_um as a Recording holds it, {int: (x, y) floats} [um]
    (block 43, fix round of 2026-11-28, the tester's F6): the option may
    arrive as a JSON object, whose keys are strings and whose pairs are
    lists; each key must be an integer or an integer's text and each value
    two finite numbers, or the option is refused naming the key. None stays
    None. Nothing is rescaled: the numbers are taken as um."""
    if positions_um is None:
        return None
    if not isinstance(positions_um, dict):
        raise RecordingError("spikeinterface: positions_um must be an object {electrode id: "
                             "[x, y]} [um], got a %s" % type(positions_um).__name__)
    out = {}
    for k, v in positions_um.items():
        e = _key_of(k)
        if e is None:
            raise RecordingError("spikeinterface: positions_um has the key %r, which is not an "
                                 "integer's text (an electrode id)" % (k,))
        if e in out:
            raise RecordingError("spikeinterface: positions_um names electrode %d twice (the key "
                                 "%r)" % (e, k))
        if (not isinstance(v, (list, tuple)) or len(v) != 2
                or not all(_is_finite_number(u) for u in v)):
            raise RecordingError("spikeinterface: positions_um[%r] is %r, not two finite numbers "
                                 "(x, y) [um]" % (k, v))
        out[e] = (float(v[0]), float(v[1]))
    return out


def from_sorting(sorting, n_samples, positions_um=None, grid=None, name=None, source=None):
    """A SpikeInterface sorting (spike trains) as a Recording: one unit per
    electrode required (the unit's id, or its channel property, an int);
    two units on one electrode are refused. `positions_um` may be a JSON
    object (string keys, list pairs; _positions_option), turned into
    {int: (x, y)} [um] before Recording.check."""
    positions_um = _positions_option(positions_um)
    if n_samples is None:
        raise RecordingError("spikeinterface: n_samples not given; a sorting does not hold the "
                             "recording's length, so it is an argument")
    if sorting.get_num_segments() != 1:
        raise RecordingError("spikeinterface: the sorting has %d segments; a Recording is one "
                             "segment" % sorting.get_num_segments())
    unit_ids = list(sorting.get_unit_ids())
    if not unit_ids:
        raise RecordingError("spikeinterface: the sorting has no unit")
    channel = sorting.get_property("channel")   # None when the sorting has no such property
    spikes, owner = {}, {}
    for i, u in enumerate(unit_ids):
        label = channel[i] if channel is not None else u
        e = _as_int(label)
        if e is None:
            raise RecordingError("spikeinterface: unit %r has the electrode %r (its %s), not an "
                                 "integer" % (u, label,
                                              "channel property" if channel is not None else "id"))
        if e in spikes:
            raise RecordingError("spikeinterface: units %r and %r are on electrode %d; one unit "
                                 "per electrode is required" % (owner[e], u, e))
        train = np.asarray(sorting.get_unit_spike_train(unit_id=u, segment_index=0))
        if not np.issubdtype(train.dtype, np.integer):
            raise RecordingError("spikeinterface: unit %r's spike train is of dtype %s, not "
                                 "integer sample indices" % (u, train.dtype))
        spikes[e] = train.astype(np.int64)
        owner[e] = u
    if name is None:
        name = "sorting"
    src = {"adapter": "spikeinterface", "kind": "sorting", "unit_of_electrode":
           {int(e): repr(u) for e, u in owner.items()}}
    src.update(source or {})
    rec = Recording(name=name, spikes=spikes, fs_raw_hz=float(sorting.get_sampling_frequency()),
                    n_samples=n_samples, positions_um=positions_um, grid=grid, source=src)
    return _checked(rec)


def _positions_of(recording):
    """{electrode id: (x, y)} [um] of the recording's probe, or None when it
    has none."""
    if not recording.has_probe():
        return None
    probe = recording.get_probe()
    scale = {"um": 1.0, "mm": 1000.0}.get(getattr(probe, "si_units", None))
    if scale is None:
        raise RecordingError("spikeinterface: the probe's unit %r is neither um nor mm"
                             % (getattr(probe, "si_units", None),))
    loc = np.asarray(recording.get_channel_locations(), dtype=np.float64)
    if loc.ndim != 2 or loc.shape[1] != 2:
        raise RecordingError("spikeinterface: the probe's positions have shape %r; a Recording "
                             "takes (x, y)" % (loc.shape,))
    out = {}
    for cid, (x, y) in zip(recording.get_channel_ids(), loc):
        out[_as_int(cid)] = (float(x * scale), float(y * scale))
    return out


def _row_groups(recording):
    """The recording's channel ids grouped by equal y position of its probe
    (the rows of the device, D-212), the rows in increasing y, each row's
    channels in the recording's order. RecordingError without positions or
    with a row of one channel."""
    # Custom: a grouping of channel ids by an exact coordinate (a dict of
    # lists); nothing numerical. Checked: common_reference takes `groups` but
    # builds none from positions; its "local" reference is an annulus, not a row.
    if not recording.has_probe():   # spikeinterface keeps the positions with the probe
        raise RecordingError("spikeinterface: the reference by probe_row needs the channels' "
                             "positions, and the recording has none (no probe)")
    loc = np.asarray(recording.get_channel_locations(), dtype=np.float64)
    if loc.ndim != 2 or loc.shape[1] < 2:
        raise RecordingError("spikeinterface: the probe's positions have shape %r; the "
                             "reference by probe_row needs a y position" % (loc.shape,))
    rows = {}
    for cid, y in zip(recording.get_channel_ids(), loc[:, 1]):
        rows.setdefault(float(y), []).append(cid)
    single = [(y, r[0]) for y, r in sorted(rows.items()) if len(r) == 1]
    if single:
        raise RecordingError("spikeinterface: the reference by probe_row leaves a row of one "
                             "channel (y = %g: channel %s); its reference would be itself, "
                             "leaving zeros" % single[0])
    return [list(rows[y]) for y in sorted(rows)]


def _library_steps(recording, steps):
    """The list of steps {name, params} that spikeinterface's
    apply_preprocessing_pipeline takes, built from the tool's steps (the
    tool's `by` becomes the library's `reference` and `groups`)."""
    fs = float(recording.get_sampling_frequency())
    out = []
    for step in steps:
        par = step["params"]
        if step["name"] == "bandpass_filter":
            if not float(par["freq_max"]) < fs / 2.0:
                raise RecordingError("spikeinterface: the band-pass's freq_max %g Hz is not "
                                     "below the Nyquist frequency %g Hz of the recording "
                                     "(sampled at %g Hz)"
                                     % (float(par["freq_max"]), fs / 2.0, fs))
            out.append({"name": "bandpass_filter",
                        "params": {"freq_min": float(par["freq_min"]),
                                   "freq_max": float(par["freq_max"]),
                                   "filter_order": int(par["filter_order"])}})
        else:
            params = {"reference": "global", "operator": par["operator"]}
            if par["by"] == "probe_row":
                params["groups"] = _row_groups(recording)
            out.append({"name": "common_reference", "params": params})
    return out


def preprocess(recording, steps):
    """The SpikeInterface recording with the steps applied, in the order
    written (specs/SPEC.md block 59): a band-pass (Butterworth, second-order
    sections, forward-backward, as spikeinterface's bandpass_filter applies
    it) and/or a common median or average reference over all channels or
    over each row of the probe; through apply_preprocessing_pipeline. The
    same object when `steps` is None or empty. RecordingError for steps that
    schema.validate_preprocessing refuses, a freq_max at or above the
    Nyquist frequency, a reference by row without positions or with a row
    of one channel, and any argument spikeinterface itself refuses."""
    if steps is None:
        return recording
    probs = validate_preprocessing(steps)
    if probs:
        raise RecordingError("spikeinterface: the preprocessing is refused: %s"
                             % "; ".join(probs))
    if not steps:
        return recording
    from spikeinterface.preprocessing import apply_preprocessing_pipeline
    lib = _library_steps(recording, steps)
    try:
        return apply_preprocessing_pipeline(recording, lib)
    except (ValueError, AssertionError) as exc:   # spikeinterface's (and scipy's) refusals
        raise RecordingError("spikeinterface: the preprocessing %r is refused by the library: "
                             "%s" % (steps, exc)) from exc


def from_recording(recording, detection, name=None, source=None, preprocessing=None):
    """A SpikeInterface raw recording as a Recording: the peaks detected per
    channel by spikeinterface's detect_peaks with exactly the arguments of
    `detection` (schema.DETECTION_KEYS; None is refused: raw voltage needs
    a declared detection), on preprocess(recording, preprocessing) (block
    59; None or [] = the recording as given); the positions are the
    probe's [um]. The source holds the steps as given (a copy) and the
    processed recording's is_filtered annotation; `signal` the noise
    level and the peaks' amplitudes per electrode (block 60, _signal)."""
    if detection is None:
        raise RecordingError("spikeinterface: a raw recording needs `detection` (the keys %s); "
                             "none was given" % ", ".join(DETECTION_KEYS))
    if not isinstance(detection, dict) or set(detection) != set(DETECTION_KEYS):
        raise RecordingError("spikeinterface: detection must have exactly the keys %s, got %r"
                             % (", ".join(DETECTION_KEYS), detection))
    if detection["method"] != "by_channel":
        raise RecordingError("spikeinterface: detection method %r; sec. 2.7 declares "
                             "\"by_channel\"" % (detection["method"],))
    if recording.get_num_segments() != 1:
        raise RecordingError("spikeinterface: the recording has %d segments; a Recording is one "
                             "segment" % recording.get_num_segments())
    chans = list(recording.get_channel_ids())
    ids = [_as_int(c) for c in chans]
    if any(e is None for e in ids):
        raise RecordingError("spikeinterface: channel ids %r are not all integers"
                             % ([c for c, e in zip(chans, ids) if e is None],))
    if len(set(ids)) != len(ids):
        raise RecordingError("spikeinterface: two channels have one electrode id: %r" % (chans,))
    processed = preprocess(recording, preprocessing)
    from spikeinterface.sortingcomponents.peak_detection import detect_peaks
    method_kwargs = {"peak_sign": detection["peak_sign"],
                     "detect_threshold": detection["detect_threshold"],
                     "exclude_sweep_ms": detection["exclude_sweep_ms"],
                     "random_slices_kwargs": {"seed": NOISE_SEED}}
    try:
        peaks = detect_peaks(processed, method=detection["method"], method_kwargs=method_kwargs,
                             job_kwargs=dict(JOB_KWARGS))
    except AssertionError as exc:   # spikeinterface asserts on its arguments
        raise RecordingError("spikeinterface: detect_peaks refuses the detection %r: %s"
                             % (detection, exc)) from exc
    spikes = {}
    amplitude = {}
    for i, e in enumerate(ids):
        mine = peaks[peaks["channel_index"] == i]
        order = np.argsort(mine["sample_index"], kind="stable")
        spikes[e] = mine["sample_index"][order].astype(np.int64)
        amplitude[e] = mine["amplitude"][order]
    signal = _signal(processed, ids, amplitude)
    if name is None:
        name = "recording"
    src = {"adapter": "spikeinterface", "kind": "recording", "detection": dict(detection),
           "noise": "spikeinterface get_noise_levels, method mad, random chunks seed %d"
                    % NOISE_SEED,
           "preprocessing": copy.deepcopy(preprocessing),
           "is_filtered": bool(processed.is_filtered())}
    src.update(source or {})
    rec = Recording(name=name, spikes=spikes, fs_raw_hz=float(recording.get_sampling_frequency()),
                    n_samples=int(recording.get_num_samples(segment_index=0)),
                    positions_um=_positions_of(recording), grid=None, source=src,
                    signal=signal)
    return _checked(rec)


def _signal(processed, ids, amplitude):
    """Recording.signal of block 60 for the recording the detection saw:
    the detector's noise level of each channel (spikeinterface's
    get_noise_levels, method "mad", on the raw values, with the random
    chunks of seed NOISE_SEED: the value detect_peaks computed and cached
    on `processed`) and the peaks' amplitudes (detect_peaks' field, the
    trace's raw value at the peak), both multiplied by the channel's gain
    when the recording has gains (unit "uV"; the offset is not applied:
    both are differences from the detector's baseline), else as read (unit
    "raw"). ids: the electrode id of each channel index; amplitude: {e:
    the raw amplitudes of spikes[e], in its order}."""
    from spikeinterface.core import get_noise_levels
    noise = np.asarray(get_noise_levels(processed, return_in_uV=False, method="mad",
                                        random_slices_kwargs={"seed": NOISE_SEED},
                                        **JOB_KWARGS), dtype=np.float64)
    if processed.has_scaleable_traces():
        unit = "uV"
        gains = np.asarray(processed.get_channel_gains(), dtype=np.float64)
    else:
        unit = "raw"
        gains = np.ones(len(ids), dtype=np.float64)
    return {"unit": unit,
            "noise_level": {e: float(noise[i] * gains[i]) for i, e in enumerate(ids)},
            "amplitude": {e: (np.asarray(amplitude[e], dtype=np.float64) * gains[i])
                          .astype(np.float32) for i, e in enumerate(ids)}}


def _construct(cls, reader, path, reader_options):
    """cls(path, **reader_options), any reader's failure as RecordingError."""
    try:
        return cls(path, **reader_options)
    except Exception as exc:   # any reader's failure, named and passed on
        raise RecordingError("spikeinterface: reader %r cannot read %r: %s: %s"
                             % (reader, path, type(exc).__name__, exc)) from exc


def open_raw(path, reader=None, **reader_options):
    """The SpikeInterface raw recording (a BaseRecording) of the file at
    `path`, opened by the recording extractor named `reader`, as
    from_recording requires it: one segment, integer channel ids, each
    once (specs/SPEC.md block 68). Opening is lazy: the library reads the
    header, not the traces. RecordingError for a missing or unknown reader,
    a reader that is a sorting's only, an object that is not a recording
    (a sorting), several segments, channel ids that are not distinct
    integers, and any failure of the reader."""
    from spikeinterface.core import BaseRecording
    from spikeinterface.extractors import (recording_extractor_full_dict,
                                           sorting_extractor_full_dict)
    if reader is None:
        raise RecordingError("spikeinterface: `reader` not given; the format is never guessed: "
                             "name a SpikeInterface extractor")
    if reader not in recording_extractor_full_dict:
        if reader in sorting_extractor_full_dict:
            raise RecordingError("spikeinterface: reader %r reads spike trains (a sorting), not "
                                 "raw voltage" % (reader,))
        raise RecordingError("spikeinterface: unknown reader %r; the readers are the keys of "
                             "spikeinterface.extractors' recording_extractor_full_dict and "
                             "sorting_extractor_full_dict" % (reader,))
    obj = _construct(recording_extractor_full_dict[reader], reader, path, reader_options)
    if not isinstance(obj, BaseRecording):
        raise RecordingError("spikeinterface: reader %r gave a %s, not a raw recording"
                             % (reader, type(obj).__name__))
    _check_raw(obj)
    return obj


def _check_raw(recording):
    """RecordingError unless the recording has one segment and distinct
    integer channel ids (what from_recording requires); returns the ids."""
    if recording.get_num_segments() != 1:
        raise RecordingError("spikeinterface: the recording has %d segments; a Recording is one "
                             "segment" % recording.get_num_segments())
    chans = list(recording.get_channel_ids())
    ids = [_as_int(c) for c in chans]
    if any(e is None for e in ids):
        raise RecordingError("spikeinterface: channel ids %r are not all integers"
                             % ([c for c, e in zip(chans, ids) if e is None],))
    if len(set(ids)) != len(ids):
        raise RecordingError("spikeinterface: two channels have one electrode id: %r" % (chans,))
    return ids


def read(path, reader=None, detection=None, name=None, preprocessing=None, **reader_options):
    """The Recording of the file at `path`, read by the SpikeInterface
    extractor named `reader` (a key of its recording or sorting extractor
    lists; required). A sorting goes through from_sorting, a raw recording
    through from_recording with `preprocessing` (block 59); preprocessing
    other than None is refused for a sorting."""
    import spikeinterface
    from spikeinterface.core import BaseRecording, BaseSorting
    from spikeinterface.extractors import (recording_extractor_full_dict,
                                           sorting_extractor_full_dict)
    if reader is None:
        raise RecordingError("spikeinterface: `reader` not given; the format is never guessed: "
                             "name a SpikeInterface extractor")
    in_rec = reader in recording_extractor_full_dict
    in_sort = reader in sorting_extractor_full_dict
    if not (in_rec or in_sort):
        raise RecordingError("spikeinterface: unknown reader %r; the readers are the keys of "
                             "spikeinterface.extractors' recording_extractor_full_dict and "
                             "sorting_extractor_full_dict" % (reader,))
    # a name in both lists: a declared detection says the file is raw voltage
    kind = "recording" if (in_rec and (not in_sort or detection is not None)) else "sorting"
    cls = (recording_extractor_full_dict if kind == "recording"
           else sorting_extractor_full_dict)[reader]
    own = {k: reader_options.pop(k) for k in _SORTING_OPTIONS if k in reader_options}
    if kind == "recording" and own:
        raise RecordingError("spikeinterface: %s given for a raw recording, which holds them"
                             % ", ".join(sorted(own)))
    if kind == "sorting" and detection is not None:
        raise RecordingError("spikeinterface: detection given for a sorting (reader %r); a "
                             "detection applies to raw voltage only" % (reader,))
    if kind == "sorting" and preprocessing is not None:
        raise RecordingError("spikeinterface: preprocessing given for a sorting (reader %r); a "
                             "band-pass or a reference applies to raw voltage only" % (reader,))
    if kind == "recording":
        # the reading part for raw voltage (block 68): one segment and integer channel ids
        # are checked here, before the detection's own checks in from_recording
        obj = open_raw(path, reader, **reader_options)
    else:
        obj = _construct(cls, reader, path, reader_options)
    if name is None:
        name = os.path.basename(os.path.normpath(str(path)))
    source = {"path": os.path.abspath(str(path)), "reader": reader,
              "reader_options": dict(reader_options), "spikeinterface": spikeinterface.__version__}
    if isinstance(obj, BaseSorting):
        n_samples = own.get("n_samples")
        if n_samples is None and obj.has_recording():
            n_samples = int(obj._recording.get_num_samples(segment_index=0))
        return from_sorting(obj, n_samples, positions_um=own.get("positions_um"),
                            grid=own.get("grid"), name=name, source=source)
    if isinstance(obj, BaseRecording):
        return from_recording(obj, detection, name=name, source=source,
                              preprocessing=preprocessing)
    raise RecordingError("spikeinterface: reader %r gave a %s, neither a recording nor a sorting"
                         % (reader, type(obj).__name__))
