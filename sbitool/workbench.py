"""Block 68: the workbench engine (specs/SPEC.md block 68; D-218, D-221,
D-223).

What the two working layouts need from a folder of recordings without a
bundle: the recordings (block 58's listing), one current and others open
beside it for comparison; the settings being prepared (the extraction of a
future model); raw voltage for the view; detection on a span or on the whole
recording; every panel's numbers; results kept in the store (block 58).
Plain data in and out, no network: block 50 serves it.

The engine holds state and files only; it computes no statistic itself:
every number comes from block 70 (sbitool.panels), block 67
(sbitool.analysis), block 59 (si.preprocess), block 60 (si.from_recording's
signal) and block 69 (sbitool.recmeta), called with the engine's settings.

SpikeInterface 0.106.0 (verified by running): `BaseRecording.get_traces`
returns microvolts with the argument `return_in_uV=True` (the older name
`return_scaled` is gone); `frame_slice(start_frame, end_frame)` cuts a
recording lazily; a band-passed recording serves a span by reading its
parent with a margin of int(5 / f_lo * fs) samples on each side
(`get_chunk_with_margin`), so a span read through the processed recording
is filtered with its neighbours, while a recording cut first and then
filtered (a preview's detection) starts its filter at the cut.

Pure ASCII, LF only.
"""

import copy
import dataclasses
import datetime
import json
import math
import numbers
import os

import numpy as np

from sbitool import analysis, bursts as BU, panels, progress as PG, recmeta, schema
from sbitool import cache as CA
from sbitool.recordings import RecordingError
from sbitool.recordings import listing as LI

MAX_VIEW_VALUES = 16000000
ENVELOPE_COLS = 8192
ENVELOPE_CHUNK_S = 1.0      # the envelope is computed over chunks of this much signal [s]

SETTINGS_DEFAULT = {
    "preprocessing": None,
    "detection": dict(schema.DETECTION_DEFAULT),
    "bursts": dict(BU.DEFAULTS),
    "excluded": [],
    # the extractor's own defaults (SPEC block 68)
    "extraction": {"electrodes_per_subset": 9, "n_subsets": 9, "mfr_threshold_hz": 0.1,
                   "mfr_max_hz": None, "w_size_s": 0.02, "gaussian_window_s": 0.04},
    "W": None,
}
STALE_NAMES = ("spikes", "statistics", "regions", "trace", "windows")
# what a change of each setting makes stale (the engine's reading of what each panel uses):
# the spikes feed everything; the burst parameters only the statistics; the exclusion the
# statistics' comparisons (maps, densities, boxes), the regions and their traces; the
# extraction's rate thresholds the statistics (block 74: they decide which electrodes the map,
# the whole well, the box plots and the summary count) and the regions and traces, its subset
# sizes the regions and traces, its bin width the traces and the windows, its smoothing the
# traces; W the windows.
_STALE_OF = {
    "preprocessing": ("spikes", "statistics", "regions", "trace", "windows"),
    "detection": ("spikes", "statistics", "regions", "trace", "windows"),
    "bursts": ("statistics",),
    "excluded": ("statistics", "regions", "trace"),
    "W": ("windows",),
}
_STALE_OF_EXTRACTION = {
    "electrodes_per_subset": ("regions", "trace"),
    "n_subsets": ("regions", "trace"),
    "mfr_threshold_hz": ("statistics", "regions", "trace"),     # block 74: "statistics" too
    "mfr_max_hz": ("statistics", "regions", "trace"),           # block 74: "statistics" too
    "w_size_s": ("trace", "windows"),
    "gaussian_window_s": ("trace",),
}
_ENGINE_OPTIONS = ("detection", "preprocessing", "name")   # the engine's, never an adapter option
# raw_view's stages (block 86): each the settings' steps up to and including the named one
STAGE_STEPS = {"raw": None, "filtered": "bandpass_filter", "referenced": "common_reference"}
STEP_NAMES = ("detection", "exclusion", "regions", "trace", "windows")


class WorkbenchError(ValueError):
    """Anything the workbench refuses, in one line."""


def _one_line(exc):
    return " ".join(str(exc).split())


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _refusals():
    """The refusals of the blocks the engine calls, turned into WorkbenchError."""
    from sbitool.recordings.listing import ListingError
    return (panels.PanelsError, analysis.AnalysisError, RecordingError, recmeta.RecMetaError,
            CA.CacheError, ListingError, BU.BurstError, PG.ProgressError)


def _guard(fn):
    """A public method whose blocks' refusals become one-line WorkbenchErrors."""
    import functools

    @functools.wraps(fn)
    def wrapped(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except WorkbenchError:
            raise
        except _refusals() as exc:
            raise WorkbenchError(_one_line(exc)) from exc
    return wrapped


def _read_sidecar(path):
    """The JSON object in the file at path; WorkbenchError when the path is
    not a path, the file cannot be read or decoded, or it holds no object."""
    if isinstance(path, (bool, np.bool_)) or not isinstance(path, (str, os.PathLike)):
        raise WorkbenchError("sidecar_path must be a path, got %r" % (path,))
    try:
        with open(path, "r", encoding="utf-8") as fh:
            obj = json.load(fh)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise WorkbenchError("the sidecar %r cannot be read: %s" % (str(path), _one_line(exc)))
    if not isinstance(obj, dict):
        raise WorkbenchError("the sidecar %r holds a JSON %s, not an object"
                             % (str(path), type(obj).__name__))
    return obj


def threshold_line(noise_level, detection):
    """The line the peaks were detected against, in noise_level's unit:
    -detect_threshold sigma for peak_sign "neg", +detect_threshold sigma for
    "pos", sigma = noise_level (a float or an array of the electrodes');
    WorkbenchError for another sign (no single line)."""
    sign = {"neg": -1.0, "pos": 1.0}.get(detection["peak_sign"])
    if sign is None:
        raise WorkbenchError("peak_sign %r has no single threshold line"
                             % (detection["peak_sign"],))
    return sign * float(detection["detect_threshold"]) * noise_level


def _is_num(v):
    return (not isinstance(v, (bool, np.bool_)) and isinstance(v, numbers.Real)
            and math.isfinite(float(v)))


def _is_int(v):
    return not isinstance(v, (bool, np.bool_)) and isinstance(v, numbers.Integral)


def _reporter(operation, stages, callback):
    """block 71's record through a Reporter; progress.null() without a callback."""
    if callback is None:
        return PG.null()
    if not callable(callback):
        raise WorkbenchError("progress must be a callable or None, got %r" % (callback,))
    return PG.Reporter(operation, stages, callback=callback)


def _first_frame_at_or_after(t, fs):
    """The smallest sample k with k / fs >= t (in float64, the test block 70
    applies to a spike time), so that the frames [k(t0), k(t1)) are exactly
    the samples whose times lie in [t0, t1)."""
    # Custom: a conversion of a time to a frame index consistent with panels' span test;
    # nothing numerical. Checked: no library function states this rounding.
    k = int(math.ceil(t * fs))
    while k > 0 and (k - 1) / fs >= t:
        k -= 1
    while k / fs < t:
        k += 1
    return k


class _Open:
    """One open recording's state."""

    def __init__(self, entry, kind):
        self.entry = entry
        self.name = entry["name"]
        self.kind = kind                  # "raw" or "spikes"
        self.raw = None                   # the SpikeInterface recording (kind raw)
        self.trains = None                # the Recording of the file (kind spikes)
        self.whole = None                 # the whole recording's detection (kind raw)
        self.whole_when = None
        self.whole_saved = False
        self.preview = None               # a span's detection (kind raw)
        self.preview_span = None
        self.preview_when = None
        self.env = {}                     # in-memory envelopes, by the store's key
        self.steps = {}                   # "regions", "trace", "windows" -> {"scope", "when_utc"}
        self.ids = None                   # electrode ids (sorted)
        self.cid_of = None                # electrode id -> the library's channel id (kind raw)


class Workbench:
    """A folder of recordings without a bundle (block 68).

    project, label (block 86; both or neither): a project and the label of
    this folder in it: the store is then the project's,
    <project>/processed/<label>/<recording> (cache.default_root), and nothing
    is written into the recordings' folder."""

    def __init__(self, folder, adapter, pattern=None, options=None, use_store=True, project=None,
                 label=None):
        if (project is None) != (label is None):
            raise WorkbenchError("project and label go together: the store of a project is by "
                                 "its sources' labels (got the %s only)"
                                 % ("label" if project is None else "project"))
        options = {} if options is None else options
        if not isinstance(options, dict):
            raise WorkbenchError("options must be a dict of the adapter's options, got %r"
                                 % (options,))
        own = [k for k in _ENGINE_OPTIONS if k in options]
        if own:
            raise WorkbenchError("the option(s) %s are the workbench's settings, not the "
                                 "adapter's: set them with set_settings" % ", ".join(own))
        self.folder = folder
        self.adapter = adapter
        self.pattern = pattern
        self.options = dict(options)
        self.use_store = bool(use_store)
        self.project = project
        self.label = label
        self._settings = copy.deepcopy(SETTINGS_DEFAULT)
        self._open = {}
        self._current = None
        self._excluded_when = None
        self._list()                       # refuses a folder, adapter or pattern at once

    # ------------------------------------------------------------ the folder

    def _list(self):
        try:
            return LI.list_recordings(self.folder, self.adapter, self.pattern, **self.options)
        except LI.ListingError as exc:
            raise WorkbenchError(_one_line(exc)) from exc

    @_guard
    def recordings(self):
        """Block 58's listing, each entry with "open": bool."""
        out = []
        for e in self._list():
            e = dict(e)
            e["open"] = e["name"] in self._open
            out.append(e)
        return out

    def _kind_of(self):
        """"raw" when the adapter gives a SpikeInterface recording, "spikes"
        when it gives spike trains. ptrain: spikes. spikeinterface: raw when
        the reader is one of the library's recording extractors (a name in
        both lists is read as raw voltage, as si.read reads it when a
        detection is declared: the workbench always has one), else spikes."""
        if self.adapter != "spikeinterface":
            return "spikes"
        from spikeinterface.extractors import recording_extractor_full_dict
        return "raw" if self.options.get("reader") in recording_extractor_full_dict else "spikes"

    @_guard
    def open(self, name):
        """Makes the recording `name` current and returns describe(). Kind
        "raw": opened lazily with si.open_raw (nothing is read), and the
        whole recording's detection for the present settings read from the
        store when it holds one; kind "spikes": read at once. Recordings
        opened before stay open."""
        if name in self._open:
            self._current = name
            return self.describe()
        entries = {e["name"]: e for e in self._list()}
        if name not in entries:
            raise WorkbenchError("no recording %r in the folder; the recordings are %s"
                                 % (name, sorted(entries)))
        entry = entries[name]
        o = _Open(entry, self._kind_of())
        if o.kind == "raw":
            from sbitool.recordings import si
            opts = {k: v for k, v in entry["options"].items() if k != "reader"}
            o.raw = si.open_raw(entry["path"], entry["options"].get("reader"), **opts)
            ids = [si._as_int(c) for c in o.raw.get_channel_ids()]
            o.cid_of = dict(zip(ids, o.raw.get_channel_ids()))
            o.ids = sorted(ids)
        else:
            from sbitool import recordings as RE
            rec = RE.read(entry["path"], entry["adapter"], **entry["options"])
            o.trains = dataclasses.replace(rec, name=name)
            o.ids = sorted(int(e) for e in o.trains.spikes)
        self._open[name] = o
        self._current = name
        if o.kind == "raw":
            self._whole_from_store(o)
        return self.describe()

    def _cur(self):
        if self._current is None:
            raise WorkbenchError("no recording is open: call open")
        return self._open[self._current]

    def _named(self, name):
        if name is None:
            return self._cur()
        if name not in self._open:
            raise WorkbenchError("the recording %r is not open (open: %s)"
                                 % (name, sorted(self._open)))
        return self._open[name]

    # ------------------------------------------------------------ the object

    def _fs(self, o):
        if o.kind == "raw":
            return float(o.raw.get_sampling_frequency())
        return float(o.trains.fs_raw_hz)

    def _n_samples(self, o):
        if o.kind == "raw":
            return int(o.raw.get_num_samples(segment_index=0))
        return int(o.trains.n_samples)

    def _duration(self, o):
        return self._n_samples(o) / self._fs(o)          # Recording.duration_s's definition

    def _unit(self, o):
        if o.kind == "raw":
            return "uV" if o.raw.has_scaleable_traces() else "raw"
        return None

    def _positions(self, o):
        if o.kind == "raw":
            from sbitool.recordings import si
            return si._positions_of(o.raw)
        return o.trains.positions_um

    def _skeleton(self, o, raw_like=False):
        """A Recording of o's device and rate without spikes (kind raw), or the
        file's trains (kind spikes); with raw_like a `signal` of zeros is added
        so that panels.configuration sees raw voltage (for validation only)."""
        from sbitool.interfaces import Recording
        if o.kind == "spikes":
            rec = o.trains
        else:
            rec = Recording(name=o.name, spikes={e: np.zeros(0, dtype=np.int64) for e in o.ids},
                            fs_raw_hz=self._fs(o), n_samples=self._n_samples(o),
                            positions_um=self._positions(o), grid=None, source={})
        if raw_like and rec.signal is None:
            rec = dataclasses.replace(rec, signal={
                "unit": "raw", "noise_level": {e: 0.0 for e in rec.spikes},
                "amplitude": {e: np.zeros(len(rec.spikes[e]), dtype=np.float32)
                              for e in rec.spikes}})
        return rec

    def _detected(self, o):
        if o.kind == "spikes":
            return {"scope": "whole", "span": None}
        if o.whole is not None:
            return {"scope": "whole", "span": None}
        if o.preview is not None:
            return {"scope": "span", "span": list(o.preview_span)}
        return {"scope": None, "span": None}

    @_guard
    def describe(self):
        """{"name", "kind", "fs_hz", "n_samples", "duration_s", "electrodes",
        "positions_um" ({e: [x, y]} [um] or None), "grid" (panels.grid of
        the recording, None when it has no grid and its positions are no
        lattice), "signal_unit" ("uV", "raw"; None for spike trains),
        "detected" {"scope": "whole" | "span" | None, "span": [t0, t1] |
        None} (a spike-train file is detected over the whole), "settings"}."""
        o = self._cur()
        pos = self._positions(o)
        try:
            grid = panels.grid(self._skeleton(o))
        except panels.PanelsError:
            grid = None
        return {"name": o.name, "kind": o.kind, "fs_hz": self._fs(o),
                "n_samples": self._n_samples(o), "duration_s": self._duration(o),
                "electrodes": list(o.ids),
                "positions_um": None if pos is None else {e: [float(x), float(y)]
                                                          for e, (x, y) in pos.items()},
                "grid": grid, "signal_unit": self._unit(o), "detected": self._detected(o),
                "settings": self.settings()}

    @_guard
    def metadata(self):
        """Block 69 on the current object: the SpikeInterface recording as
        opened (kind raw), the Recording of the file (kind spikes)."""
        o = self._cur()
        return recmeta.metadata(o.raw if o.kind == "raw" else o.trains)

    def _processed(self, o):
        from sbitool.recordings import si
        return si.preprocess(o.raw, self._settings["preprocessing"])

    @_guard
    def chain(self):
        """Block 69's chain of the current object WITH the settings'
        preprocessing applied; [] for spike trains (no SpikeInterface
        recording)."""
        o = self._cur()
        if o.kind != "raw":
            return []
        return recmeta.chain(self._processed(o))

    # ------------------------------------------------------------ settings

    def settings(self):
        """A copy of the settings (shared by every open recording)."""
        return copy.deepcopy(self._settings)

    def _panel_settings(self, s=None):
        """The settings in the form panels.configuration reads them: the
        preprocessing inside the extraction block."""
        s = self._settings if s is None else s
        ext = dict(s["extraction"])
        ext["preprocessing"] = copy.deepcopy(s["preprocessing"])
        return {"detection": copy.deepcopy(s["detection"]), "extraction": ext}

    @_guard
    def set_settings(self, changes):
        """Applies `changes` (a dict of some of the keys of SETTINGS_DEFAULT;
        for "extraction", some of its keys) when the whole is valid, and
        returns the names of what it made stale, in the order of
        STALE_NAMES. Validated: the preprocessing (schema.validate_preprocessing,
        and si.preprocess on every open raw recording: the Nyquist frequency,
        the probe's rows), the detection and the extraction (the extraction
        block panels.configuration builds for every open recording, which
        schema.validate_extraction checks), the burst parameters
        (bursts.validate), `excluded` (ids of the current recording), W
        (None or an integer >= 1). A refusal leaves the settings unchanged.
        A change of the preprocessing or the detection drops every
        detection in force (the store is asked again for the new settings)."""
        if not isinstance(changes, dict):
            raise WorkbenchError("changes must be a dict of settings, got %r" % (changes,))
        unknown = sorted(set(changes) - set(SETTINGS_DEFAULT), key=repr)
        if unknown:
            raise WorkbenchError("unknown setting(s) %s; they are %s"
                                 % (unknown, ", ".join(SETTINGS_DEFAULT)))
        if not self._open:
            raise WorkbenchError("open a recording first: the settings are validated against "
                                 "its device and rate")
        new = copy.deepcopy(self._settings)
        for k, v in changes.items():
            if k == "extraction":
                if not isinstance(v, dict):
                    raise WorkbenchError("extraction must be a dict of some of %s, got %r"
                                         % (", ".join(SETTINGS_DEFAULT["extraction"]), v))
                bad = sorted(set(v) - set(SETTINGS_DEFAULT["extraction"]), key=repr)
                if bad:
                    raise WorkbenchError("unknown extraction key(s) %s; they are %s"
                                         % (bad, ", ".join(SETTINGS_DEFAULT["extraction"])))
                new["extraction"].update(copy.deepcopy(v))
            else:
                new[k] = copy.deepcopy(v)
        probs = schema.validate_preprocessing(new["preprocessing"])
        probs += BU.validate(new["bursts"])
        W = new["W"]
        if W is not None and (not _is_int(W) or int(W) < 1):
            probs.append("W must be None or an integer >= 1 [bins], got %r" % (W,))
        exc = new["excluded"]
        cur = self._cur()
        if isinstance(exc, (str, bytes)) or not isinstance(exc, (list, tuple)):
            probs.append("excluded must be a list of electrode ids, got %r" % (exc,))
        else:
            bad = [e for e in exc if not _is_int(e) or int(e) not in cur.ids]
            if bad:
                probs.append("excluded: the recording %r has no electrode(s) %s"
                             % (cur.name, bad[:10]))
        if probs:
            raise WorkbenchError("settings refused: %s" % "; ".join(probs))
        new["excluded"] = sorted(set(int(e) for e in exc))
        ps = self._panel_settings(new)
        for o in self._open.values():
            try:
                panels.configuration(self._skeleton(o, raw_like=True), ps)
            except panels.PanelsError as err:
                raise WorkbenchError("settings refused for %r: %s" % (o.name, _one_line(err)))
            if o.kind == "raw" and new["preprocessing"]:
                from sbitool.recordings import si
                try:
                    si.preprocess(o.raw, new["preprocessing"])
                except RecordingError as err:
                    raise WorkbenchError("settings refused for %r: %s"
                                         % (o.name, _one_line(err)))
        # valid: what changed, and so what is stale
        old = self._settings
        stale = set()
        for k in ("preprocessing", "detection", "bursts", "excluded", "W"):
            if new[k] != old[k]:
                stale.update(_STALE_OF[k])
        for k, names in _STALE_OF_EXTRACTION.items():
            if new["extraction"][k] != old["extraction"][k]:
                stale.update(names)
        if new["excluded"] != old["excluded"]:
            self._excluded_when = _now() if new["excluded"] else None
        self._settings = new
        for o in self._open.values():
            for s in ("regions", "trace", "windows"):
                if s in stale:
                    o.steps.pop(s, None)
            if "spikes" in stale and o.kind == "raw":
                o.whole = o.whole_when = o.preview = o.preview_span = o.preview_when = None
                o.whole_saved = False
                self._whole_from_store(o)
        return [s for s in STALE_NAMES if s in stale]

    # ------------------------------------------------------------ the store

    def _store(self, o):
        return CA.Cache(CA.default_root(self.folder, o.name, project=self.project,
                                        label=self.label))

    def _spike_params(self):
        return {"preprocessing": copy.deepcopy(self._settings["preprocessing"]),
                "detection": copy.deepcopy(self._settings["detection"])}

    def _source(self, o):
        """The source si.read gives a Recording of this file."""
        import os
        import spikeinterface
        opts = {k: v for k, v in o.entry["options"].items() if k != "reader"}
        return {"path": os.path.abspath(str(o.entry["path"])),
                "reader": o.entry["options"].get("reader"), "reader_options": opts,
                "spikeinterface": spikeinterface.__version__}

    @staticmethod
    def _arrays_of(rec):
        """(arrays, meta) of a detected Recording (E_0 electrodes, N_e spikes of
        electrode e): "electrodes" (E_0,) int64, increasing; "counts" (E_0,)
        int64, the N_e; "samples" (sum N_e,) int64, the sample indices,
        electrode after electrode; with a `signal` also "amplitude" (sum N_e,)
        float32 and "noise_level" (E_0,) float64, in the unit meta["unit"]
        (None without a signal); meta["source"] the Recording's source."""
        ids = sorted(rec.spikes)
        counts = np.array([rec.spikes[e].size for e in ids], dtype=np.int64)
        samples = (np.concatenate([rec.spikes[e] for e in ids]).astype(np.int64)
                   if ids else np.zeros(0, dtype=np.int64))
        out = {"electrodes": np.array(ids, dtype=np.int64), "counts": counts, "samples": samples}
        meta = {"unit": None, "source": copy.deepcopy(rec.source)}
        if rec.signal is not None:
            out["amplitude"] = np.concatenate([rec.signal["amplitude"][e]
                                               for e in ids]).astype(np.float32)
            out["noise_level"] = np.array([rec.signal["noise_level"][e] for e in ids],
                                          dtype=np.float64)
            meta["unit"] = rec.signal["unit"]
        return out, meta

    def _save_whole(self, o, rec):
        arrays, meta = self._arrays_of(rec)
        try:
            self._store(o).save("spikes", self._spike_params(), o.entry["path"], arrays,
                                meta=meta)
            return True
        except CA.CacheError:   # a source the store cannot hold as plain JSON: kept in memory
            return False

    def _whole_from_store(self, o):
        """Reads the whole recording's detection for the present settings
        from the store into o (kind raw), when the store holds one."""
        if not self.use_store or o.kind != "raw":
            return False
        params = self._spike_params()
        st = self._store(o)
        arr = st.load("spikes", params, o.entry["path"])
        if arr is None:
            return False
        k = CA.key("spikes", params)
        man = next((m for m in st.entries() if m.get("key") == k and m.get("kind") == "spikes"),
                   None)
        if man is None or not isinstance(man.get("meta"), dict):
            return False
        rec = self._recording_of(o, arr, man["meta"])
        if rec is None:
            return False
        o.whole, o.whole_when, o.whole_saved = rec, man.get("created_utc"), True
        return True

    def _recording_of(self, o, arr, meta):
        """The detected Recording of o (kind raw) that (arr, meta), in
        _arrays_of's form, describe; None when their electrodes are not o's or
        the Recording is not valid."""
        ids = [int(e) for e in arr["electrodes"]]
        if ids != o.ids:
            return None
        bounds = np.concatenate([[0], np.cumsum(arr["counts"])])
        spikes, amp, noise = {}, {}, {}
        for i, e in enumerate(ids):
            spikes[e] = np.ascontiguousarray(arr["samples"][bounds[i]:bounds[i + 1]],
                                             dtype=np.int64)
            amp[e] = np.ascontiguousarray(arr["amplitude"][bounds[i]:bounds[i + 1]],
                                          dtype=np.float32)
            noise[e] = float(arr["noise_level"][i])
        from sbitool.interfaces import Recording
        rec = Recording(name=o.name, spikes=spikes, fs_raw_hz=self._fs(o),
                        n_samples=self._n_samples(o), positions_um=self._positions(o), grid=None,
                        source=copy.deepcopy(meta["source"]),
                        signal={"unit": meta["unit"], "noise_level": noise, "amplitude": amp})
        return None if rec.check() else rec

    @_guard
    def detection(self, name=None):
        """(arrays, meta) of the whole recording's detection in force
        (_arrays_of; block 86), the form adopt_detection takes back; of a
        spike-train recording its file's trains (no amplitude, no noise level,
        unit None). `name`: another open recording. WorkbenchError when the
        whole recording is not detected."""
        o = self._named(name)
        rec = o.trains if o.kind == "spikes" else o.whole
        if rec is None:
            raise WorkbenchError("the recording %r is not detected as a whole: call detect"
                                 % (o.name,))
        return self._arrays_of(rec)

    @_guard
    def adopt_detection(self, name, arrays, meta):
        """Takes a whole-recording detection computed elsewhere, made with the
        settings in force, as the open raw recording `name`'s (block 86):
        kept in the store as detect keeps its own, and in force from now on.
        arrays, meta: exactly as detection() gives them for a raw recording.
        False, nothing changed, when the electrodes are not the recording's or
        the arrays do not make a valid Recording. The settings are the
        caller's word: nothing here can check them."""
        o = self._named(name)
        if o.kind != "raw":
            raise WorkbenchError("the recording %r is spike trains: there is no detection to "
                                 "adopt" % (o.name,))
        need = ("electrodes", "counts", "samples", "amplitude", "noise_level")
        if not isinstance(arrays, dict) or set(arrays) != set(need) \
                or not isinstance(meta, dict) or set(meta) != {"unit", "source"}:
            raise WorkbenchError("a detection to adopt is the arrays %s and the meta unit, source"
                                 % ", ".join(need))
        rec = self._recording_of(o, arrays, meta)
        if rec is None:
            return False
        o.whole, o.whole_when = rec, _now()
        o.whole_saved = self._save_whole(o, rec) if self.use_store else False
        o.preview = o.preview_span = o.preview_when = None
        for k in ("regions", "trace"):
            o.steps.pop(k, None)
        return True

    # ------------------------------------------------------------ detection

    def _span_args(self, o, t0, t1):
        T = self._duration(o)
        t0 = 0.0 if t0 is None else t0
        t1 = T if t1 is None else t1
        if not (_is_num(t0) and _is_num(t1)):
            raise WorkbenchError("t0 and t1 must be finite numbers [s], got %r, %r" % (t0, t1))
        t0, t1 = float(t0), float(t1)
        if not 0.0 <= t0 < t1 <= T:
            raise WorkbenchError("the span [%r, %r) s is not inside [0, %r] s with t0 < t1"
                                 % (t0, t1, T))
        return t0, t1

    @_guard
    def detect(self, t0=None, t1=None, name=None, progress=None):
        """Detects spikes (kind raw only) with the settings' detection on the
        signal with the settings' preprocessing (si.from_recording). Both
        None: the whole recording; kept in the store (kind "spikes",
        parameters the preprocessing and the detection). Else the span [t0,
        t1) (a preview; t0 None = 0, t1 None = the end): the span is cut from
        the recording first (frame_slice, the frames whose times lie in [t0,
        t1)) and detected on alone, so a preview's noise levels are the
        span's own and its band-pass starts at the span's edge (no margin
        from outside the span); its spike samples are given in the
        recording's own sample index; not stored. `name`: another open
        recording. Returns describe()["detected"] of that recording and
        "n_spikes" {e: count}."""
        o = self._named(name)
        if o.kind != "raw":
            raise WorkbenchError("the recording %r is spike trains: there is nothing to detect"
                                 % (o.name,))
        from sbitool.recordings import si
        from sbitool.interfaces import Recording
        s = self._settings
        rep = _reporter("detect", ("detect",), progress)
        rep.start("detect", total=1)
        src = self._source(o)
        if t0 is None and t1 is None:
            rec = si.from_recording(o.raw, s["detection"], name=o.name, source=src,
                                    preprocessing=s["preprocessing"])
            o.whole, o.whole_when = rec, _now()
            o.whole_saved = self._save_whole(o, rec) if self.use_store else False
            o.preview = o.preview_span = o.preview_when = None
        else:
            t0, t1 = self._span_args(o, t0, t1)
            fs = self._fs(o)
            f0 = _first_frame_at_or_after(t0, fs)
            f1 = min(_first_frame_at_or_after(t1, fs), self._n_samples(o))
            if f1 <= f0:
                raise WorkbenchError("the span [%r, %r) s holds no sample" % (t0, t1))
            cut = o.raw.frame_slice(start_frame=f0, end_frame=f1)
            src = dict(src, span=[t0, t1], frames=[f0, f1])
            r = si.from_recording(cut, s["detection"], name=o.name, source=src,
                                  preprocessing=s["preprocessing"])
            rec = Recording(name=o.name, spikes={e: (v + f0).astype(np.int64)
                                                 for e, v in r.spikes.items()},
                            fs_raw_hz=fs, n_samples=self._n_samples(o),
                            positions_um=r.positions_um, grid=None, source=r.source,
                            signal=r.signal)
            probs = rec.check()
            if probs:
                raise WorkbenchError("the preview is not valid: %s" % "; ".join(probs))
            o.preview, o.preview_span, o.preview_when = rec, [t0, t1], _now()
        for k in ("regions", "trace"):
            o.steps.pop(k, None)
        rep.finish()
        out = self._detected(o)
        out["n_spikes"] = {e: int(v.size) for e, v in sorted(rec.spikes.items())}
        return out

    def _in_force(self, o, t0=None, t1=None):
        """(Recording, t0, t1): the detection in force and the span asked.
        Spike trains: the file's. Raw: the whole's when it exists; else the
        preview's, every span asked lying inside its span (None means the
        preview's own ends); else refused."""
        if o.kind == "spikes":
            return o.trains, t0, t1
        if o.whole is not None:
            return o.whole, t0, t1
        if o.preview is not None:
            p0, p1 = o.preview_span
            a = p0 if t0 is None else t0
            b = p1 if t1 is None else t1
            if not (_is_num(a) and _is_num(b) and p0 <= float(a) and float(b) <= p1):
                raise WorkbenchError("the span [%r, %r) s is not inside the preview's [%r, %r) "
                                     "s of %r: detect the whole recording or a preview that "
                                     "holds it" % (a, b, p0, p1, o.name))
            return o.preview, a, b
        raise WorkbenchError("the recording %r is not detected: call detect" % (o.name,))

    def _whole_in_force(self, o):
        """The detection in force over the whole recording (regions, traces)."""
        rec, _a, _b = self._in_force(o, 0.0, self._duration(o))
        return rec

    def _excluded(self, rec):
        return [e for e in self._settings["excluded"] if e in rec.spikes]

    def _status(self, o):
        """panels.status of the open recording o with the settings (the
        hand-excluded ids it holds, the extraction's two rate thresholds):
        over the whole recording when the whole detection is in force (or
        the file's trains), over the preview's span when only a preview is;
        refused when nothing is detected."""
        if o.kind == "spikes" or o.whole is not None:
            rec = o.trains if o.kind == "spikes" else o.whole
            return panels.status(rec, self._settings["extraction"],
                                 excluded=self._excluded(rec))
        if o.preview is not None:
            p0, p1 = o.preview_span
            return panels.status(o.preview, self._settings["extraction"],
                                 excluded=self._excluded(o.preview), t0=p0, t1=p1)
        raise WorkbenchError("the recording %r is not detected: call detect" % (o.name,))

    @staticmethod
    def _not_ok(st):
        """The electrodes whose status is not "ok" (sorted)."""
        return sorted(e for e, v in st["status"].items() if v != "ok")

    @_guard
    def status(self):
        """panels.status of the current recording with the settings (block
        74; D-224 (b), (c)): scope "whole" when the whole detection is in
        force (or the recording is spike trains), scope "span" over the
        preview's span when only a preview is."""
        return self._status(self._cur())

    # ------------------------------------------------------------ raw voltage

    @_guard
    def raw_view(self, t0, t1, n_px, electrodes=None, processed=True, progress=None,
                 stage=None):
        """The view of the raw voltage over [t0, t1) [s] in n_px pixel
        columns (kind raw only): {"electrodes", "min", "max" ((n_e, n_px)
        float32), "unit", "exact", "noise_level": {e: float} | None,
        "threshold": {e: float} | None}. The signal is the recording with the
        settings' preprocessing (si.preprocess) when `processed`, as given
        otherwise; in microvolts when the recording has gains (get_traces(...,
        return_in_uV=True), SpikeInterface 0.106.0's name of the argument),
        else in the file's unit ("raw"). At most MAX_VIEW_VALUES samples x
        electrodes: the samples are read and analysis.view_from_samples gives
        the view (exact). Beyond: analysis.view_from_envelope of the envelope
        of the whole recording (analysis.envelope's columns, ENVELOPE_COLS of
        them, computed once in chunks of ENVELOPE_CHUNK_S of signal, progress
        "envelope" per chunk, kept in memory and in the store as kind
        "envelope" with the preprocessing and the column count), which
        contains the exact view. noise_level and threshold (=
        detect_threshold x noise level, negative for peak_sign "neg") from
        the detection in force; None when there is none, or when only a
        preview is in force and the span is not inside it.
        stage (block 86; None: as above; else `processed` is not read): "raw"
        the signal as given, "filtered" after the settings' steps up to and
        including bandpass_filter, "referenced" up to and including
        common_reference; WorkbenchError for a stage whose step the settings
        have not. noise_level and threshold are then None unless the stage is
        the whole chain (they belong to the signal detected on)."""
        o = self._cur()
        if o.kind != "raw":
            raise WorkbenchError("the recording %r is spike trains: it has no raw voltage"
                                 % (o.name,))
        t0, t1 = self._span_args(o, t0, t1)
        if not _is_int(n_px) or int(n_px) < 1:
            raise WorkbenchError("n_px must be an integer >= 1, got %r" % (n_px,))
        n_px = int(n_px)
        if not isinstance(processed, (bool, np.bool_)):
            raise WorkbenchError("processed must be true or false, got %r" % (processed,))
        steps, whole_chain = self._view_steps(processed, stage)
        if electrodes is None:
            ids = list(o.ids)
        else:
            if isinstance(electrodes, (str, bytes)) or not hasattr(electrodes, "__iter__"):
                raise WorkbenchError("electrodes must be a list of ids, got %r" % (electrodes,))
            bad = [e for e in electrodes if not _is_int(e) or int(e) not in o.cid_of]
            if bad:
                raise WorkbenchError("the recording %r has no electrode(s) %s"
                                     % (o.name, bad[:10]))
            ids = sorted(set(int(e) for e in electrodes))
            if not ids:
                raise WorkbenchError("electrodes is empty")
        from sbitool.recordings import si
        sig = si.preprocess(o.raw, steps)
        uv = bool(o.raw.has_scaleable_traces())
        n, fs = self._n_samples(o), self._fs(o)
        cols = analysis.view_columns(n, fs, t0, t1, n_px)
        k0, k1 = int(cols[:, 0].min()), int(cols[:, 1].max())
        if (k1 - k0) * len(ids) <= MAX_VIEW_VALUES:
            tr = sig.get_traces(segment_index=0, start_frame=k0, end_frame=k1,
                                channel_ids=[o.cid_of[e] for e in ids], return_in_uV=uv)
            view = analysis.view_from_samples(tr, k0, n, fs, t0, t1, n_px)
            exact = True
        else:
            env = self._envelope(o, sig, steps, uv, progress)
            rows = [o.ids.index(e) for e in ids]
            view = analysis.view_from_envelope(env[rows], n, fs, t0, t1, n_px)
            exact = False
        noise = thr = None
        rec = None
        if not whole_chain:
            pass
        elif o.whole is not None:
            rec = o.whole
        elif o.preview is not None and o.preview_span[0] <= t0 and t1 <= o.preview_span[1]:
            rec = o.preview
        if rec is not None:
            det = rec.source.get("detection", self._settings["detection"])
            noise = {e: float(rec.signal["noise_level"][e]) for e in ids}
            thr = {e: threshold_line(noise[e], det) for e in ids}
        return {"electrodes": ids, "min": np.ascontiguousarray(view[:, :, 0]),
                "max": np.ascontiguousarray(view[:, :, 1]), "unit": "uV" if uv else "raw",
                "exact": exact, "noise_level": noise, "threshold": thr}

    def _view_steps(self, processed, stage):
        """(steps, whole_chain): the preprocessing steps (None or a list) a view
        applies, and whether its noise levels and thresholds are shown: always
        with stage None (block 68), else when the steps are all the settings'."""
        chain = copy.deepcopy(self._settings["preprocessing"])
        if stage is None:
            return (chain if processed else None), True
        if not isinstance(stage, str) or stage not in STAGE_STEPS:
            raise WorkbenchError("unknown stage %r; they are %s" % (stage, ", ".join(STAGE_STEPS)))
        name, names = STAGE_STEPS[stage], [s["name"] for s in chain or []]
        if name is None:
            return None, not names
        if name not in names:
            raise WorkbenchError("stage %r: the settings have no %s" % (stage, name))
        k = names.index(name) + 1
        return chain[:k], k == len(names)

    def _envelope(self, o, sig, steps, uv, callback):
        """(n_channels in o.ids' order, n_cols, 2) float32: analysis.envelope's
        columns (column_bounds(n_samples, n_cols)) of the whole signal `sig`,
        o's with the preprocessing `steps` (None or a list: they are part of
        the result's key in the store), computed in chunks of
        ENVELOPE_CHUNK_S: each column's part inside a chunk is reduced by
        analysis.envelope(part, 1) and the parts of a column combined by the
        minimum of their minima and the maximum of their maxima (exact: a
        column's extremes are the extremes of its parts)."""
        n, fs = self._n_samples(o), self._fs(o)
        n_cols = min(ENVELOPE_COLS, n)
        params = {"preprocessing": steps, "n_cols": int(n_cols)}
        k = CA.key("envelope", params)
        if k in o.env:
            return o.env[k]
        if self.use_store:
            got = self._store(o).load("envelope", params, o.entry["path"])
            if got is not None and [int(e) for e in got["electrodes"]] == o.ids:
                o.env[k] = got["env"]
                return o.env[k]
        bnd = analysis.column_bounds(n, n_cols)
        chunk = max(1, int(round(ENVELOPE_CHUNK_S * fs)))
        n_chunks = -(-n // chunk)
        cids = [o.cid_of[e] for e in o.ids]
        env = np.empty((len(cids), n_cols, 2), dtype=np.float32)
        env[:, :, 0] = np.inf
        env[:, :, 1] = -np.inf
        rep = _reporter("envelope", ("envelope",), callback)
        rep.start("envelope", total=n_chunks)
        for i in range(n_chunks):
            a, b = i * chunk, min(n, (i + 1) * chunk)
            tr = sig.get_traces(segment_index=0, start_frame=a, end_frame=b, channel_ids=cids,
                                return_in_uV=uv)
            j0 = int(np.searchsorted(bnd, a, side="right")) - 1
            j1 = int(np.searchsorted(bnd, b, side="left"))      # columns j0 .. j1 - 1 overlap
            for j in range(j0, j1):
                lo, hi = max(a, int(bnd[j])), min(b, int(bnd[j + 1]))
                part = analysis.envelope(tr[lo - a:hi - a], 1)[:, 0, :]
                env[:, j, 0] = np.minimum(env[:, j, 0], part[:, 0])
                env[:, j, 1] = np.maximum(env[:, j, 1], part[:, 1])
            rep.update(advance=1)
        rep.finish()
        o.env[k] = env
        if self.use_store:
            try:
                self._store(o).save("envelope", params, o.entry["path"],
                                    {"env": env, "electrodes": np.array(o.ids, dtype=np.int64)})
            except CA.CacheError:
                pass
        return env

    # ------------------------------------------------------------ the panels

    @_guard
    def spikes(self, t0=None, t1=None, electrodes=None):
        """panels.spike_times on the detection in force."""
        rec, t0, t1 = self._in_force(self._cur(), t0, t1)
        return panels.spike_times(rec, t0, t1, electrodes=electrodes)

    @_guard
    def statistics(self, t0=None, t1=None, electrodes=None):
        """panels.statistics on the detection in force, with the settings'
        burst parameters."""
        rec, t0, t1 = self._in_force(self._cur(), t0, t1)
        return panels.statistics(rec, t0, t1, bursts=self._settings["bursts"],
                                 electrodes=electrodes)

    @_guard
    def bursts(self, t0=None, t1=None, electrodes=None):
        """panels.bursts on the detection in force, with the settings' burst
        parameters."""
        rec, t0, t1 = self._in_force(self._cur(), t0, t1)
        return panels.bursts(rec, t0, t1, bursts=self._settings["bursts"],
                             electrodes=electrodes)

    @_guard
    def burst_sizes(self, t0=None, t1=None, electrodes=None):
        """panels.burst_sizes on the detection in force, with the settings'
        burst parameters (block 74)."""
        rec, t0, t1 = self._in_force(self._cur(), t0, t1)
        return panels.burst_sizes(rec, t0, t1, bursts=self._settings["bursts"],
                                  electrodes=electrodes)

    @_guard
    def isi(self, electrodes, t0=None, t1=None, window_ms=100.0, bin_ms=1.0):
        """panels.isi on the detection in force."""
        rec, t0, t1 = self._in_force(self._cur(), t0, t1)
        return panels.isi(rec, electrodes, t0, t1, window_ms=window_ms, bin_ms=bin_ms)

    def _stat_values(self, rec, stat, t0, t1):
        if stat not in panels.STAT_KEYS:
            raise WorkbenchError("unknown statistic %r; they are %s"
                                 % (stat, ", ".join(panels.STAT_KEYS)))
        st = panels.statistics(rec, t0, t1, bursts=self._settings["bursts"])
        return {e: v[stat] for e, v in st.items()}

    @staticmethod
    def _scoped(out, st):
        """`out` with "status_scope" (the scope of the status that chose its
        electrodes) added; None stays None (nothing to describe)."""
        if out is not None:
            out["status_scope"] = st["scope"]
        return out

    @_guard
    def kde(self, stat, t0=None, t1=None, c=1.0):
        """analysis.kde of the statistic over the electrodes whose status()
        is "ok" (block 74: neither excluded by hand nor outside the rate
        thresholds), with "status_scope"; None as analysis.kde."""
        o = self._cur()
        rec, t0, t1 = self._in_force(o, t0, t1)
        vals = self._stat_values(rec, stat, t0, t1)
        st = self._status(o)
        left_out = set(self._not_ok(st))
        return self._scoped(analysis.kde([v for e, v in sorted(vals.items())
                                          if e not in left_out], c=c), st)

    @_guard
    def histogram(self, stat, t0=None, t1=None, bins=20):
        """analysis.histogram of the statistic over the electrodes whose
        status() is "ok" (the values kde takes), with "status_scope"; None
        as analysis.histogram."""
        o = self._cur()
        rec, t0, t1 = self._in_force(o, t0, t1)
        vals = self._stat_values(rec, stat, t0, t1)
        st = self._status(o)
        left_out = set(self._not_ok(st))
        return self._scoped(analysis.histogram([v for e, v in sorted(vals.items())
                                                if e not in left_out], bins=bins), st)

    @_guard
    def map(self, stat, t0=None, t1=None, px_per_pitch=8, smooth_um=0.0):
        """panels.map of the statistic on the device, every electrode whose
        status() is not "ok" left out (M = 0 there; block 74, D-224 (c)),
        with "status_scope"; None as panels.map."""
        o = self._cur()
        rec, t0, t1 = self._in_force(o, t0, t1)
        vals = self._stat_values(rec, stat, t0, t1)
        st = self._status(o)
        return self._scoped(panels.map(rec, vals, excluded=self._not_ok(st),
                                       px_per_pitch=px_per_pitch, smooth_um=smooth_um), st)

    @_guard
    def boxes(self, stats, names=None, t0=None, t1=None, electrodes=None):
        """panels.boxes over the open recordings named (default: the current
        one; the current one first when named), each with its own detection
        in force over [t0, min(t1, T_r)) (t0 None = 0, t1 None = the first
        recording's duration); a recording with T_r <= t0 is left out by
        panels.boxes and needs no detection. Each recording's electrodes
        whose own status() is not "ok" are left out of its values (block
        74). electrodes (block 74): a list of ids; each row then holds only
        those of its analysed electrodes; an id a recording does not hold is
        ignored for it, an id that no named recording holds is refused."""
        cur = self._cur()
        if names is None:
            names = [cur.name]
        if isinstance(names, (str, bytes)) or not isinstance(names, (list, tuple)) or not names:
            raise WorkbenchError("names must be a non-empty list of open recordings, got %r"
                                 % (names,))
        names = list(dict.fromkeys(names))
        if cur.name in names:
            names = [cur.name] + [n for n in names if n != cur.name]
        opens = [self._named(n) for n in names]
        t0 = 0.0 if t0 is None else t0
        t1 = self._duration(opens[0]) if t1 is None else t1
        if not (_is_num(t0) and _is_num(t1)):
            raise WorkbenchError("t0 and t1 must be finite numbers [s], got %r, %r" % (t0, t1))
        t0, t1 = float(t0), float(t1)
        sel = None
        if electrodes is not None:
            if isinstance(electrodes, (str, bytes, dict)) \
                    or not isinstance(electrodes, (list, tuple)):
                raise WorkbenchError("electrodes must be a list of electrode ids, got %r"
                                     % (electrodes,))
            bad = [e for e in electrodes if isinstance(e, (bool, np.bool_))
                   or not isinstance(e, numbers.Integral)]
            if bad:
                raise WorkbenchError("electrodes must be integer ids, got %r" % (bad[:10],))
            sel = set(int(e) for e in electrodes)
            held = set()
            for o in opens:
                held.update(int(e) for e in o.ids)
            stray = sorted(sel - held)
            if stray:
                raise WorkbenchError("no recording named (%s) has electrode(s) %s"
                                     % (", ".join(names), stray[:10]))
        recs, excl = [], {}
        for o in opens:
            T = self._duration(o)
            if T <= t0:
                rec = self._skeleton(o)
                left = set(self._excluded(rec))
            else:
                rec, _a, _b = self._in_force(o, t0, min(t1, T))
                left = set(self._not_ok(self._status(o)))
            if sel is not None:
                left.update(int(e) for e in rec.spikes if int(e) not in sel)
            recs.append(rec)
            excl[o.name] = sorted(left)
        return panels.boxes(recs, t0, t1, stats, bursts=self._settings["bursts"], excluded=excl)

    def _extraction(self, rec):
        return panels.configuration(rec, self._panel_settings())

    def _step_done(self, o, name):
        o.steps[name] = {"scope": "whole", "when_utc": _now()}

    @_guard
    def regions(self):
        """panels.regions of the whole recording's detection in force under
        the settings' extraction, the excluded left out."""
        o = self._cur()
        rec = self._whole_in_force(o)
        out = panels.regions(rec, self._extraction(rec), excluded=self._excluded(rec))
        self._step_done(o, "regions")
        return out

    @_guard
    def trace(self):
        """panels.trace of the whole recording's detection in force under the
        settings' extraction, the excluded left out."""
        o = self._cur()
        rec = self._whole_in_force(o)
        out = panels.trace(rec, self._extraction(rec), excluded=self._excluded(rec))
        self._step_done(o, "trace")
        return out

    @_guard
    def window_bands(self):
        """panels.window_bands of the current recording's duration with the
        settings' w_size_s and W (W must be set: the windows need it)."""
        o = self._cur()
        W = self._settings["W"]
        if W is None:
            raise WorkbenchError("W is not set: the windows need it (set_settings({\"W\": ...}))")
        out = panels.window_bands(self._duration(o), self._settings["extraction"]["w_size_s"], W)
        self._step_done(o, "windows")
        return out

    def _any_in_force(self, o):
        if o.kind == "raw" and o.whole is None and o.preview is None:
            raise WorkbenchError("the recording %r is not detected: call detect" % (o.name,))
        return o.trains if o.kind == "spikes" else (o.whole or o.preview)

    @_guard
    def configuration(self, need_detection=True):
        """panels.configuration of the detection in force (whole or preview:
        it reads the device and the rate only) with the settings.
        need_detection False (block 86): of the open recording before any
        detection too, the same block."""
        o = self._cur()
        if not need_detection:
            return self._extraction(self._skeleton(o, raw_like=o.kind == "raw"))
        return self._extraction(self._any_in_force(o))

    @_guard
    def compliance(self, sidecar=None, active=True, sidecar_path=None, need_detection=True):
        """panels.compliance of configuration() and the settings' W. With
        sidecar_path, the JSON file at that path is read as the sidecar (a
        shard_*.json beside a bank's shard, or any file holding one sidecar
        object); both sidecar and sidecar_path given, or a path that cannot
        be read or does not hold a JSON object: WorkbenchError.
        need_detection: as configuration's."""
        if sidecar_path is not None:
            if sidecar is not None:
                raise WorkbenchError("give the sidecar or its path (sidecar_path), not both")
            sidecar = _read_sidecar(sidecar_path)
        if not active:
            return panels.compliance(None, self._settings["W"], sidecar, active=False)
        return panels.compliance(self.configuration(need_detection), self._settings["W"],
                                 sidecar, active=True)

    # ------------------------------------------------------------ the state

    @_guard
    def state(self):
        """{"object_chain": chain(), "steps": [{"name", "scope", "when_utc",
        "saved"}]} for the current recording's steps "detection" (scope
        "whole" or "span"; saved when the store holds the whole's),
        "exclusion" (scope "whole" while electrodes are excluded), "regions",
        "trace", "windows" (scope "whole" once computed since the last change
        that made them stale; never saved); scope None for a step not done."""
        o = self._cur()
        det = self._detected(o)
        if o.kind == "spikes":
            d = {"name": "detection", "scope": "whole", "when_utc": None, "saved": False}
        elif o.whole is not None:
            d = {"name": "detection", "scope": "whole", "when_utc": o.whole_when,
                 "saved": bool(o.whole_saved)}
        elif o.preview is not None:
            d = {"name": "detection", "scope": "span", "when_utc": o.preview_when,
                 "saved": False}
        else:
            d = {"name": "detection", "scope": det["scope"], "when_utc": None, "saved": False}
        steps = [d, {"name": "exclusion",
                     "scope": "whole" if self._settings["excluded"] else None,
                     "when_utc": self._excluded_when if self._settings["excluded"] else None,
                     "saved": False}]
        for s in ("regions", "trace", "windows"):
            r = o.steps.get(s)
            steps.append({"name": s, "scope": r["scope"] if r else None,
                          "when_utc": r["when_utc"] if r else None, "saved": False})
        return {"object_chain": self.chain(), "steps": steps}
