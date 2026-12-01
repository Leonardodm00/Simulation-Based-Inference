"""Block 69: what a recording object records about itself (specs/SPEC.md
block 69; D-218).

The workbench's Metadata page and the first part of its State page, as plain
data read from the object through the library's public API: what the library
returns, not what the tool believes. Nothing about the signal is computed.

    metadata(obj)        every group the object holds (a SpikeInterface
                         BaseRecording or an interfaces.Recording)
    chain(recording)     the preprocessing steps it was built through,
                         innermost first, read from its own to_dict()
    is_filtered(rec)     the object's own "is_filtered" annotation

Every value returned is JSON-serialisable with json.dumps(..., allow_nan=False)
by the rule of `_plain`.

CONTRACT (wave V1): the names and signatures below are fixed; the bodies are
the implementer's.

Read in the library (SpikeInterface 0.106.0, probeinterface 0.5.0):
- `BaseExtractor.to_dict(recursive=True)` turns the recordings among the
  kwargs into nested dicts; with the default recursive=False they stay
  objects. Its dict holds class (the full import path), module, version,
  kwargs, annotations (the main ones), properties (the main ones),
  relative_paths and, as extra metadata, probegroup.
- every preprocessing class and ChannelSliceRecording keeps its parent under
  the kwarg "recording" (the library's own pipeline reader also accepts
  "parent_recording", which no class of this version uses as far as read);
- `pipeline.preprocessor_dict` maps a class's name to its function and
  `pipeline.pp_names_to_functions` the function's name to the function;
- the times' origin: `get_time_info(segment_index)` gives t_start and
  time_vector, each None when the segment holds none; `get_start_time` then
  returns 0.0.

Pure ASCII, LF only.
"""

import math

import numpy as np

MAX_ITEMS = 4096
FIRST_ITEMS = 16      # the elements of a summarised array that are kept


class RecMetaError(ValueError):
    """An object that is neither a SpikeInterface recording nor a Recording."""


# ------------------------------------------------------------ serialisation

def _plain(value):
    """`value` as JSON-serialisable data (specs/SPEC.md block 69): numpy
    scalars become Python numbers, a NaN or an infinity None, an array a list
    when it has at most MAX_ITEMS elements and otherwise {"shape", "dtype",
    "first": the first FIRST_ITEMS elements, flattened}; dicts, lists and
    tuples are converted element by element (a key that is not a str becomes
    str(key)); any other type becomes repr(value)."""
    if value is None or isinstance(value, str):
        return str(value) if isinstance(value, np.str_) else value
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        v = float(value)
        return v if math.isfinite(v) else None
    if isinstance(value, np.ndarray):
        if value.size <= MAX_ITEMS:
            if value.ndim == 0:
                return _plain(value[()])
            return [_plain(v) for v in value.tolist()] if value.dtype != object \
                else [_plain(v) for v in value]
        flat = value.reshape(-1)[:FIRST_ITEMS]
        return {"shape": [int(s) for s in value.shape], "dtype": str(value.dtype),
                "first": [_plain(v) for v in (flat.tolist() if value.dtype != object else flat)]}
    if isinstance(value, dict):
        return {(k if isinstance(k, str) else str(k)): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return repr(value)


# ------------------------------------------------------------ kinds of object

def _base_recording_class():
    """SpikeInterface's BaseRecording, or None when the library is not
    installed (then no object can be one)."""
    try:
        from spikeinterface.core import BaseRecording
    except ImportError:
        return None
    return BaseRecording


def _is_si(obj):
    base = _base_recording_class()
    return base is not None and isinstance(obj, base)


def _require_si(recording, what):
    if not _is_si(recording):
        raise RecMetaError("recmeta.%s: %r is not a SpikeInterface recording (BaseRecording)"
                           % (what, type(recording).__name__))


# ------------------------------------------------------------ metadata

class _Calls:
    """The record of block 74 kept beside the metadata: calls {dotted key:
    the library call the value was read with} and reprs {dotted key:
    repr(the value as the library returned it)} for the scalar values.
    A dotted key is the path to the value in the metadata: dict keys and,
    in a list, the element's index in decimal, joined by "."."""

    def __init__(self):
        self.calls = {}
        self.reprs = {}

    def note(self, key, call, raw=None, scalar=False):
        self.calls[key] = call
        if scalar:
            self.reprs[key] = repr(raw)
        return raw


def _is_scalar(raw):
    """A value the library returned that is not a container: not a dict,
    list, tuple or set, nor an array of one dimension or more."""
    if isinstance(raw, (dict, list, tuple, set, frozenset)):
        return False
    if isinstance(raw, np.ndarray):
        return raw.ndim == 0
    return True


def _si_recording_group(rec, rc=None):
    rc = _Calls() if rc is None else rc
    g = "recording."

    def read(key, call, raw):
        return rc.note(g + key, call, raw, scalar=_is_scalar(raw))

    cls = read("class", "type(recording).__name__", type(rec).__name__)
    n_seg = read("n_segments", "get_num_segments()", rec.get_num_segments())
    out = {"class": cls,
           "n_channels": int(read("n_channels", "get_num_channels()", rec.get_num_channels())),
           "n_segments": int(n_seg),
           "n_samples": int(read("n_samples", "get_num_samples()",
                                 rec.get_num_samples(segment_index=0)))}
    if n_seg > 1:
        out["samples_per_segment"] = [int(rec.get_num_samples(segment_index=s))
                                      for s in range(n_seg)]
        rc.note(g + "samples_per_segment",
                "[get_num_samples(segment_index=s) for s in range(get_num_segments())]")
    out["sampling_frequency_hz"] = _plain(read("sampling_frequency_hz", "get_sampling_frequency()",
                                               rec.get_sampling_frequency()))
    out["duration_s"] = _plain(read("duration_s", "get_duration()",
                                    rec.get_duration(segment_index=0)))
    out["dtype"] = str(read("dtype", "get_dtype()", rec.get_dtype()))
    out["memory_bytes"] = int(read("memory_bytes", "get_total_memory_size()",
                                   rec.get_total_memory_size()))
    out["scaleable_to_uV"] = bool(read("scaleable_to_uV", "has_scaleable_traces()",
                                       rec.has_scaleable_traces()))
    info = rec.get_time_info(segment_index=0)
    if info.get("t_start") is not None or info.get("time_vector") is not None:
        out["t_start_s"] = _plain(read("t_start_s", "get_start_time()",
                                       rec.get_start_time(segment_index=0)))
    return out


def _distinct(values):
    """The distinct values in order of first appearance (equality, not
    hashing: the shape parameters are dicts)."""
    out = []
    for v in values:
        if not any(v == u for u in out):
            out.append(v)
    return out


def _probe_entry(probe, rc=None, prefix="probe.0.", via="get_probe()"):
    """One probe's entry; `rc` records each value's call as `via` followed
    by the attribute or method read (via: "get_probe()" for the recording's
    one probe, "get_probegroup().probes[i]" when it has several)."""
    rc = _Calls() if rc is None else rc

    def read(key, attr, raw, scalar=True):
        return rc.note(prefix + key, via + "." + attr, raw, scalar=scalar and _is_scalar(raw))

    out = {}
    if probe.manufacturer is not None:
        out["manufacturer"] = _plain(read("manufacturer", "manufacturer", probe.manufacturer))
    if probe.model_name is not None:
        out["model_name"] = _plain(read("model_name", "model_name", probe.model_name))
    out["si_units"] = _plain(read("si_units", "si_units", probe.si_units))
    out["ndim"] = int(read("ndim", "ndim", probe.ndim))
    out["n_contacts"] = int(read("n_contacts", "get_contact_count()", probe.get_contact_count()))
    if probe.contact_shapes is not None:
        out["contact_shapes"] = _plain(_distinct([str(s) for s in read(
            "contact_shapes", "contact_shapes (distinct)", probe.contact_shapes, False)]))
    if probe.contact_shape_params is not None:
        out["contact_shape_params"] = _plain(_distinct(list(read(
            "contact_shape_params", "contact_shape_params (distinct)",
            probe.contact_shape_params, False))))
    if probe.probe_planar_contour is not None:
        out["planar_contour"] = _plain(read("planar_contour", "probe_planar_contour",
                                            probe.probe_planar_contour))
    if probe.device_channel_indices is not None:
        out["device_channel_indices"] = _plain(read("device_channel_indices",
                                                    "device_channel_indices",
                                                    probe.device_channel_indices))
    out["annotations"] = _plain(read("annotations", "annotations", probe.annotations))
    return out


def _si_metadata(rec):
    rc = _Calls()
    out = {"spikeinterface": True, "recording": _si_recording_group(rec, rc)}
    props = {}
    for k in rec.get_property_keys():
        call = "get_property(%r)" % (k,)
        raw = rec.get_property(k)
        rc.note("channels.properties." + k, call, raw, scalar=_is_scalar(raw))
        props[k] = _plain(raw)
    out["channels"] = {"ids": _plain(rc.note("channels.ids", "get_channel_ids()",
                                             rec.get_channel_ids())),
                       "properties": props}
    ann = {}
    for k in rec.get_annotation_keys():
        raw = rec.get_annotation(k)
        rc.note("annotations." + k, "get_annotation(%r)" % (k,), raw, scalar=_is_scalar(raw))
        ann[k] = _plain(raw)
    out["annotations"] = ann
    if rec.has_probe():
        probes = rec.get_probegroup().probes
        out["probe"] = [_probe_entry(p, rc, "probe.%d." % i,
                                     "get_probe()" if len(probes) == 1
                                     else "get_probegroup().probes[%d]" % i)
                        for i, p in enumerate(probes)]
    out["provenance"] = _plain(rc.note("provenance", "to_dict(recursive=True)",
                                       rec.to_dict(recursive=True)))
    # block 74: the call of each value (spelled as meta_labels.json's "items" keys where that
    # table has the call) and Python's printing of each scalar value as the library returned it
    out["calls"] = rc.calls
    out["reprs"] = rc.reprs
    return out


def _tool_metadata(rec):
    signal = getattr(rec, "signal", None)    # the field of block 60; None when absent
    return {"spikeinterface": False,
            "recording": {"name": _plain(rec.name),
                          "fs_raw_hz": _plain(rec.fs_raw_hz),
                          "n_samples": _plain(rec.n_samples),
                          "duration_s": _plain(rec.duration_s),
                          "n_electrodes": len(rec.spikes),
                          "grid": _plain(rec.grid),
                          "has_positions": rec.positions_um is not None,
                          "signal_unit": None if signal is None else _plain(signal.get("unit"))},
            "source": _plain(rec.source)}


def metadata(obj):
    """Everything `obj` records about itself, as plain data (specs/SPEC.md
    block 69). A SpikeInterface BaseRecording gives the groups
    "spikeinterface" (True), "recording", "channels", "annotations", "probe"
    (only when it has one) and "provenance", and (block 74) "calls" {dotted
    key: the library call the value was read with, spelled as the "items"
    keys of web/shared/meta_labels.json where that table has the call} and
    "reprs" {dotted key: repr of the value as the library returned it, for
    the scalar values}; a dotted key is the value's path in the metadata
    (dict keys, and a list element's index in decimal, joined by ".");
    an interfaces.Recording gives
    "spikeinterface" (False), "recording" and "source". RecMetaError for any
    other object."""
    from sbitool.interfaces import Recording
    if isinstance(obj, Recording):
        return _tool_metadata(obj)
    if _is_si(obj):
        return _si_metadata(obj)
    raise RecMetaError("recmeta.metadata: %r is neither a SpikeInterface recording nor an "
                       "interfaces.Recording" % (type(obj).__name__,))


# ------------------------------------------------------------ the chain

PARENT_KEY = "recording"     # the kwarg under which a derived recording keeps its parent


def _is_extractor_dict(d):
    return isinstance(d, dict) and "class" in d and "kwargs" in d


def chain(recording):
    """The preprocessing steps `recording` was built through, innermost first,
    each {"class": the class's name, "name": the library's function name for
    the class (pipeline.preprocessor_dict) or else the class's name,
    "params": the step's arguments without the parent recording}; read from
    the object's own to_dict(), following the parent under each step's
    "recording" argument. [] for a recording that is not derived from
    another. RecMetaError when `recording` is not a SpikeInterface
    recording."""
    _require_si(recording, "chain")
    from spikeinterface.preprocessing.pipeline import preprocessor_dict
    steps = []
    node = recording.to_dict(recursive=True)
    while _is_extractor_dict(node) and _is_extractor_dict(node["kwargs"].get(PARENT_KEY)):
        cls = str(node["class"]).split(".")[-1]
        fn = preprocessor_dict.get(cls)
        steps.append({"class": cls,
                      "name": fn.__name__ if fn is not None else cls,
                      "params": _plain({k: v for k, v in node["kwargs"].items() if k != PARENT_KEY})})
        node = node["kwargs"][PARENT_KEY]
    steps.reverse()
    return steps


def is_filtered(recording):
    """The recording's own "is_filtered" annotation (False when it holds
    none, as the library's is_filtered() reads it). RecMetaError when
    `recording` is not a SpikeInterface recording."""
    _require_si(recording, "is_filtered")
    return bool(recording.is_filtered())
