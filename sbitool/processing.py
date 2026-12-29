"""Block 86: the Processing engine (specs/SPEC.md, "Block 86"; D-242, D-206 as
amended by D-242, D-280 answers 13, 14, 20).

The eight steps of the Processing layout over a project's recordings, each a
result record (block 82) at analysis/<label>/<name>/processing/, and what the
page asks for without a step: the raw view, the problems, the compliance with
the simulated data, the metadata. Every number comes from the workbench (block
68; blocks 70 and 67 behind it) called with the project's configuration (block
81); the engine computes no statistic itself. The sequence of a run is block
86a's (sbitool.stepping): LAYOUT describes the engine to it.

Notation
    e            an electrode; E_0 their number, always in increasing id
    fs           the raw sampling rate [Hz]; T_rec = n_samples / fs [s]
    N_e          the number of e's spikes over [0, T_rec]
    MFR_e        N_e / T_rec [Hz]; theta_lo = mfr_threshold_hz, theta_hi =
                 mfr_max_hz or none: e is "ok" when it is not excluded by hand
                 and theta_lo <= MFR_e <= theta_hi; E_ok their number
    dt           w_size_s, the bin [s]; K the number of bins of a trace
    W            window_bins [bins]; window j = the bins [jW, (j + 1)W), j =
                 0 .. n_w - 1
    E_r, D_r     what the recording r leaves out (toolconfig.exclusions): the
                 electrodes excluded by hand, before the partition, and the
                 centres of the subregions discarded after it
    S_1 .. S_C   the subregions, each of n_e = electrodes_per_subset electrodes:
                 the partition's n_subsets without those whose centre is in D_r
                 (C = n_subsets when D_r is empty)
    x_c[k]       the trace of S_c [spikes per bin per electrode], k = 0 .. K-1
    a, b         max_begin_isi_s, max_end_isi_s of the burst detector [s]

The records ("det" and "win" hold what the later steps, and the Neuronal
dynamics engine, read). A float array's NaN is "not defined for this
electrode"; a summary's None the same. JSON has no integer key: the
summaries' maps by electrode have the id as a string.

    filt    summary: rec, kind, given, band ([lo, hi] [Hz] or None),
            filter_order (None without a band)
    ref     summary: rec, given, operator, by (None without a reference),
            chain (Workbench.chain)
    det     electrodes (E_0,) int64; counts (E_0,) int64, the N_e; samples
            (sum N_e,) int64 [sample index], electrode after electrode; raw
            voltage only: amplitude (sum N_e,) float32, noise_level (E_0,)
            float64, threshold (E_0,) float64 (signed, the line the peaks were
            detected against), in the summary's `unit`
            summary: rec, given, kind, unit, fs_hz, n_samples, T_rec_s,
            n_spikes, sweep_samples (None when given), positions_um ({e: [x,
            y]} [um] or None), grid (panels.grid or None), source
    win     electrodes (E_0,) int64; status (E_0,) int8, the index in
            panels.STATUSES; rate_hz (E_0,) float64, MFR_e; sub_center (C,)
            int64; sub_members (C, n_e) int64; traces (C, K) float32, x_c[k];
            window_start (n_w,) int64 [bins]; window_bands (n_w, 2) float64 [s]
            summary: rec, counts ({status: electrodes}), C, n_none (electrodes
            in none of the C subregions), K, dt_s, W, n_windows, window_s,
            extraction (Workbench.configuration), excluded_absent (ids of the
            project's exclusion list this recording does not hold), dropped
            (the centres of the subregions removed), drop_absent (ids of D_r
            that are the centre of no subregion of the partition)
    rates   electrodes (E_0,) int64; n, rate_hz [Hz], isi_cv, mean_isi_s [s]
            (E_0,) float64
            summary: rec
    bursts  electrodes (E_0,) int64; burst_counts (E_0,) int64; burst_times (B,
            2) float64 [s], first and last spike, electrode after electrode;
            burst_sizes (B,) int64 [spikes]; burst_rate_per_min,
            burst_spike_fraction (E_0,) float64
            summary: rec, total (B)
    stats   ok_electrodes (E_ok,) int64; values (7, E_ok) float64, the rows
            in STATS' order
            summary: rec, box ({stat: {n, q1, med, q3, whislo, whishi, min,
            max, n_fliers} or None})
    hist    for a statistic s with a defined value: counts_<s> (nb,) int64,
            edges_<s> (nb + 1,) float64; with a curve kde_x_<s>, kde_y_<s>
            (KDE_POINTS,) float64 [electrodes per bin]
            summary: rec, rule, per ({stat: {n, w, med, kde_h}}, w the bin
            width, kde_h the kernel's standard deviation, None without one)

`given`: the recording is spike trains; nothing was filtered, referenced or
detected here.

A detection is one call of SpikeInterface: a cancel acts before and after it,
not inside (the page says so). The engine is not thread-safe (the server
takes one lock around its engines).

Pure ASCII, LF only.
"""

import copy
import functools
import glob
import os
from collections import namedtuple
from contextlib import contextmanager

import numpy as np

from sbitool import analysis, bursts as BU, panels, results, stepping, toolconfig
from sbitool import windows as WIN
from sbitool import workbench as WB
from sbitool._sources import SourceError
from sbitool.problems import CANCELLED_WHAT, Refusal, problem
from sbitool.schema import VS_BANK_DIFFERS, sweep_samples

LAYOUT_ID, LAYOUT_NAME = "processing", "Processing"
STATS = ("n", "rate_hz", "isi_cv", "mean_isi_s", "burst_rate_per_min", "burst_spike_fraction",
         "burst_count")                 # the frame's seven, in panels.STAT_KEYS names
RATE_STATS = ("n", "rate_hz", "isi_cv", "mean_isi_s")
KDE_POINTS = 121                        # the points of the histograms' curve
SIDECAR_GLOB = "shard_*.json"           # a simulated bank's sidecars; the first, sorted, is read

_P = "processing."
_X = _P + "extraction."
_PRE = _X + "preprocessing."
KEY_BAND = _PRE + "bandpass_filter"
KEY_OPERATOR = _PRE + "common_reference.operator"
KEY_SWEEP = _X + "detection.exclude_sweep_ms"
KEY_N_SUBSETS = _X + "n_subsets"
KEY_W = _P + "windows.window_bins"
KEY_RULE = _P + "histograms.bins"
KEY_KDE = _P + "histograms.kde_factor"
KEY_BEGIN_ISI = _P + "bursts.max_begin_isi_s"
KEY_END_ISI = _P + "bursts.max_end_isi_s"
BURST_KEYS = tuple(_P + "bursts." + k for k in BU.DEFAULTS)
KEY_DROPPED = toolconfig.DROPPED_HERE
WIN_KEYS = tuple(_X + k for k in ("mfr_threshold_hz", "mfr_max_hz", "n_subsets",
                                  "electrodes_per_subset")) + (
    toolconfig.EXCLUDED, toolconfig.EXCLUDED_HERE, KEY_DROPPED, _X + "w_size_s",
    _X + "gaussian_window_s", KEY_W)
_DETECTED = ("electrodes", "counts", "samples", "amplitude", "noise_level")   # adopt_detection's
EARLY = ("raw", "filt", "ref", "det")   # what comes before the partition: no exclusion acts on it
_NOT_RECORDED = CANCELLED_WHAT      # the same sentence for a refused step
_NOT_SHOWN = "There is nothing to show for this recording."


class ProcessingRefused(Refusal):
    """The Processing engine refuses to go on."""


# ------------------------------------------------------------------ helpers
def _first_line(exc):
    return (str(exc).splitlines() or [""])[0] or type(exc).__name__


@contextmanager
def _named(name, what=_NOT_RECORDED):
    """The refusals of the blocks called inside, as ProcessingRefused with
    their first line and `name` (the step's, or the panel's)."""
    try:
        yield
    except (WB.WorkbenchError, analysis.AnalysisError, SourceError) as exc:
        raise ProcessingRefused(name, _first_line(exc), what) from exc


def _find(project, subject):
    """(source, entry) of a recording: its source as the project file holds it
    and its entry in the source's listing; "Unknown recording" otherwise."""
    for src in project.describe(list_sources=False)["sources"]["recordings"]:
        if isinstance(subject, str) and subject.startswith(src["label"] + "/"):
            for e in project.recordings(src["label"]):
                if e["subject"] == subject:
                    return src, e
    raise ProcessingRefused("Unknown recording",
                            "%s is not in the project's sources" % (subject,),
                            "A recording is named by its source's label and its own name, as the "
                            "project lists them; a source whose folder is gone lists none.")


def _inputs(project, subject):
    return {"source": results.digest_source(project, _find(project, subject)[1]["path"])}


def _step_of(settings, name):
    """The params of the preprocessing step `name` of the settings, or None."""
    return next((s["params"] for s in settings["preprocessing"] or [] if s["name"] == name), None)


def _settings_of(cfg, step):
    """The workbench's settings for `step`: those of its own keys and of the
    steps before it, the workbench's defaults for the rest, so that a step is
    refused only for what it depends on. "win" and after: all; "raw", the raw
    view's first stage: none."""
    s = toolconfig.processing_settings(cfg)
    if step not in EARLY:
        return s
    out = copy.deepcopy(WB.SETTINGS_DEFAULT)
    out["preprocessing"] = None if step == "raw" else s["preprocessing"]
    if step == "filt":
        out["preprocessing"] = [p for p in s["preprocessing"] or []
                                if p["name"] == "bandpass_filter"] or None
    if step == "det":
        out["detection"] = s["detection"]
    return out


def _per_electrode(d, ids, key=None):
    """(len(ids),) float64 of d[e], or d[e][key]; None becomes NaN."""
    v = [d[e] if key is None else d[e][key] for e in ids]
    return np.array([np.nan if x is None else x for x in v], dtype=np.float64)


def _not_enough_electrodes(exc):
    """The refusal `exc` comes from the extractor's partition finding fewer
    than C disjoint subregions."""
    while exc is not None:
        if isinstance(exc, WIN._cse().InsufficientElectrodesError):
            return True
        exc = exc.__cause__
    return False


def _regions(wb):
    """Workbench.regions, "The subregions cannot be formed" when the partition
    gives fewer than C: `made`, the largest C' < C it succeeds for (0: none)."""
    try:
        return wb.regions()
    except WB.WorkbenchError as exc:
        if not _not_enough_electrodes(exc):
            raise
        why = _first_line(exc)
    ext = wb.settings()["extraction"]
    C, n_e, made = ext["n_subsets"], ext["electrodes_per_subset"], 0
    try:
        for c in range(C - 1, 0, -1):
            wb.set_settings({"extraction": {"n_subsets": c}})
            try:
                wb.regions()
            except WB.WorkbenchError:
                continue
            made = c
            break
    finally:
        wb.set_settings({"extraction": {"n_subsets": C}})
    raise ProcessingRefused("The subregions cannot be formed",
                            "%d of %d subregions of %d electrodes" % (made, C, n_e),
                            "Every subregion needs its electrodes above the rate threshold and "
                            "not excluded; %s." % why.rstrip("."), key=KEY_N_SUBSETS,
                            values={"made": made, "wanted": C, "electrodes": n_e})


def _kept(subs, drop):
    """(kept, drop_absent) of windows.kept_subregions for the partition `subs`
    (Workbench.regions) and D_r = `drop`; "No subregion is left" when every one
    is discarded."""
    try:
        return WIN.kept_subregions([s["center"] for s in subs], drop)
    except WIN.NoSubregion as exc:
        raise ProcessingRefused("No subregion is left",
                                "all %d subregions are discarded" % len(subs),
                                "No other subregion is formed in the place of a discarded one, so "
                                "this recording has no window: keep at least one.",
                                key=KEY_DROPPED, values={"subregions": len(subs)}) from exc


def _dead_time(ms, fs_hz):
    """The refusal of a dead time of ms [ms] that is no sample at fs_hz [Hz]:
    the detection would test no sample (schema.validate_extraction, D-216)."""
    return ProcessingRefused("The dead time is under one sample",
                             "%g ms at %g Hz, where one sample is %g ms"
                             % (ms, fs_hz, 1000.0 / fs_hz),
                             "With a dead time of no sample the detection would test none and "
                             "find no spike; it must span at least one.", key=KEY_SWEEP,
                             values={"ms": ms, "fs_hz": fs_hz, "sample_ms": 1000.0 / fs_hz})


def _no_window(W, K):
    return ProcessingRefused("No window fits the recording",
                             "W = %d bins, the recording has %d" % (W, K),
                             "A window of W bins does not fit once in the recording's K bins.",
                             key=KEY_W, values={"W": W, "K": K})


def _burst_order(a, b):
    return problem("Burst thresholds out of order", "a > b",
                   "The interval that starts a burst (a = %g s) is longer than the largest "
                   "interval allowed in one (b = %g s); the definition requires 0 < a <= b."
                   % (a, b), key=KEY_BEGIN_ISI, values={"a": a, "b": b})


def _config_problems(project, params, exc):
    """(problems, a > b): the problems of the ConfigRefused `exc` that
    stepping.config(project, params) raised, the burst detector's own check of
    a <= b replaced by "Burst thresholds out of order"."""
    probs = exc.problems or [exc.as_problem()]
    try:
        cfg = toolconfig.read(project)
        cfg.update((k, toolconfig.normalise(k, v)) for k, v in (params or {}).items())
    except toolconfig.ConfigRefused:        # the file itself, or a value that is no number
        return probs, False
    a, b = cfg[KEY_BEGIN_ISI], cfg[KEY_END_ISI]
    if not a > b:
        return probs, False
    told = BU.validate({k: cfg[_P + "bursts." + k] for k in BU.DEFAULTS})
    out = [_burst_order(a, b) if any(p["line"].endswith(": " + t) for t in told) else p
           for p in probs]
    return out, any(p["line"] == "a > b" for p in out)


# ------------------------------------------------------------------ the steps
# Each: fn(engine, ctx) -> (arrays, summary, files), ctx stepping.Context.

def _filt(engine, ctx):
    _wb, d, _out = engine._prepared(ctx.subject, ctx.cfg, "filt")
    given = d["kind"] == "spikes"
    band = None if given else _step_of(d["settings"], "bandpass_filter")
    return {}, {"rec": ctx.subject, "kind": d["kind"], "given": given,
                "band": None if band is None else [band["freq_min"], band["freq_max"]],
                "filter_order": None if band is None else band["filter_order"]}, ()


def _ref(engine, ctx):
    wb, d, _out = engine._prepared(ctx.subject, ctx.cfg, "ref")
    given = d["kind"] == "spikes"
    ref = None if given else _step_of(d["settings"], "common_reference")
    return {}, {"rec": ctx.subject, "given": given,
                "operator": None if ref is None else ref["operator"],
                "by": None if ref is None else ref["by"],
                "chain": WIN._jsonable(wb.chain())}, ()


def _det(engine, ctx):
    wb, d, _out = engine._prepared(ctx.subject, ctx.cfg, "det")
    given = d["kind"] == "spikes"
    detection = d["settings"]["detection"]
    if not given:
        wb.detect(progress=ctx.progress)
    arrays, meta = wb.detection()
    if not given:
        arrays["threshold"] = WB.threshold_line(arrays["noise_level"], detection)
    return arrays, {
        "rec": ctx.subject, "given": given, "kind": d["kind"], "unit": meta["unit"],
        "fs_hz": d["fs_hz"], "n_samples": d["n_samples"], "T_rec_s": d["duration_s"],
        "n_spikes": int(arrays["samples"].size),
        "sweep_samples": None if given else sweep_samples(detection["exclude_sweep_ms"],
                                                          d["fs_hz"]),
        "positions_um": WIN._jsonable(d["positions_um"]), "grid": WIN._jsonable(d["grid"]),
        "source": WIN._jsonable(meta["source"])}, ()


def _win(engine, ctx):
    wb, d, out = engine._detected(ctx)
    st = wb.status()
    ids = d["electrodes"]
    formed = _regions(wb)
    kept, drop_absent = _kept(formed, out["dropped"])       # before the traces are computed
    subs = [formed[j] for j in kept]
    ctx.check()
    tr = wb.trace()
    ctx.check()
    K, W = int(tr["x"].shape[1]), d["settings"]["W"]
    bands = wb.window_bands()
    if bands["n"] == 0:
        raise _no_window(W, K)
    members = np.array([s["members"] for s in subs], dtype=np.int64)
    arrays = {
        "electrodes": np.array(ids, dtype=np.int64),
        "status": np.array([panels.STATUSES.index(st["status"][e]) for e in ids], dtype=np.int8),
        "rate_hz": _per_electrode(st["rate_hz"], ids),
        "sub_center": np.array([s["center"] for s in subs], dtype=np.int64),
        "sub_members": members,
        # the traces are one row per subregion of the partition, each from its own electrodes
        "traces": tr["x"][kept],
        "window_start": np.asarray(WIN._windows_of()(K, W), dtype=np.int64),
        "window_bands": bands["bands"]}
    return arrays, {
        "rec": ctx.subject, "counts": st["counts"], "C": len(subs),
        "n_none": len(ids) - int(np.unique(members).size), "K": K,
        "dt_s": d["settings"]["extraction"]["w_size_s"], "W": W, "n_windows": bands["n"],
        "window_s": bands["window_s"], "extraction": WIN._jsonable(wb.configuration()),
        "excluded_absent": out["excluded_absent"],
        "dropped": sorted({s["center"] for s in formed} - {s["center"] for s in subs}),
        "drop_absent": drop_absent}, ()


def _rates(engine, ctx):
    wb, d, _out = engine._detected(ctx)
    st, ids = wb.statistics(), d["electrodes"]
    arrays = {"electrodes": np.array(ids, dtype=np.int64)}
    arrays.update((s, _per_electrode(st, ids, s)) for s in RATE_STATS)
    return arrays, {"rec": ctx.subject}, ()


def _bursts(engine, ctx):
    wb, d, _out = engine._detected(ctx)
    ids = d["electrodes"]
    times = wb.bursts()
    ctx.check()
    sizes = wb.burst_sizes()
    ctx.check()
    st = wb.statistics()
    arrays = {
        "electrodes": np.array(ids, dtype=np.int64),
        "burst_counts": np.array([len(times[e]) for e in ids], dtype=np.int64),
        "burst_times": np.concatenate([times[e] for e in ids]),
        "burst_sizes": np.concatenate([sizes[e] for e in ids]),
        "burst_rate_per_min": _per_electrode(st, ids, "burst_rate_per_min"),
        "burst_spike_fraction": _per_electrode(st, ids, "burst_spike_fraction")}
    return arrays, {"rec": ctx.subject, "total": int(arrays["burst_sizes"].size)}, ()


def _stats(engine, ctx):
    wb, _d, _out = engine._detected(ctx)
    out = wb.boxes(STATS)["stats"]
    ids = sorted(out[STATS[0]]["rows"][0]["values"])
    box = {}
    for s in STATS:
        b = out[s]["rows"][0]["box"]
        box[s] = None if b is None else dict(
            {k: b[k] for k in ("n", "q1", "med", "q3", "whislo", "whishi")},
            min=out[s]["lo"], max=out[s]["hi"], n_fliers=int(b["fliers"].size))
    return {"ok_electrodes": np.array(ids, dtype=np.int64),
            "values": np.stack([_per_electrode(out[s]["rows"][0]["values"], ids)
                                for s in STATS])}, {"rec": ctx.subject, "box": box}, ()


def _hist(engine, ctx):
    wb, _d, _out = engine._detected(ctx)
    out = wb.boxes(STATS)["stats"]
    rule, c = ctx.params[KEY_RULE], ctx.params[KEY_KDE]
    arrays, per = {}, {}
    for s in STATS:
        ctx.check()
        row = out[s]["rows"][0]
        v = list(row["values"].values())
        h = analysis.histogram(v, bins=rule)
        if h is None:
            per[s] = {"n": 0, "w": None, "med": None, "kde_h": None}
            continue
        w = float(h["edges"][1] - h["edges"][0])
        arrays["counts_" + s], arrays["edges_" + s] = h["counts"], h["edges"]
        kd = analysis.kde(v, c, KDE_POINTS) if c > 0 else None
        if kd is not None:      # the density f on the histogram's scale, f n w
            arrays["kde_x_" + s], arrays["kde_y_" + s] = kd["xs"], kd["f"] * h["n"] * w
        per[s] = {"n": h["n"], "w": w, "med": row["box"]["med"],
                  "kde_h": None if kd is None else kd["h"]}
    return arrays, {"rec": ctx.subject, "rule": rule, "per": per}, ()


def _need(step):
    return ((LAYOUT_ID, step),)


STEPS = (
    stepping.Step("filt", "Filtering", (), (KEY_BAND, KEY_BAND + ".filter_order")),
    stepping.Step("ref", "Referencing", _need("filt"),
                  (KEY_OPERATOR, _PRE + "common_reference.by")),
    stepping.Step("det", "Detection", _need("ref"),
                  (_X + "detection.detect_threshold", KEY_SWEEP)),
    stepping.Step("win", "Subregions and windows", _need("det"), WIN_KEYS),
    stepping.Step("rates", "Map", _need("win"), ()),
    stepping.Step("bursts", "Bursts", _need("win"), BURST_KEYS),
    stepping.Step("stats", "Statistics", _need("win"), BURST_KEYS),
    stepping.Step("hist", "Histograms", _need("win"), (KEY_RULE, KEY_KDE) + BURST_KEYS))
_STEP_NAME = {s.id: s.name for s in STEPS}
_COMPUTE = {"filt": _filt, "ref": _ref, "det": _det, "win": _win, "rates": _rates,
            "bursts": _bursts, "stats": _stats, "hist": _hist}


def _computed(fn, engine, ctx):
    """One step's compute; engine None: a temporary one."""
    with _named(ctx.step_name):
        return fn(Processing(ctx.project) if engine is None else engine, ctx)


def _layout(engine=None):
    return stepping.Layout(LAYOUT_ID, LAYOUT_NAME, STEPS, _inputs,
                           {k: functools.partial(_computed, fn, engine)
                            for k, fn in _COMPUTE.items()}, None)


LAYOUT = _layout()

# a kept Workbench: the source it was built for, and {recording: (path, size, mtime) when opened}
_Kept = namedtuple("_Kept", "wb source opened")


# ------------------------------------------------------------------ the engine
class Processing(object):
    """The engine on one project (a project.Project). It keeps one Workbench
    per recordings source, so that a server does not open its recordings
    again; the module's functions build a temporary engine."""

    def __init__(self, project):
        self.project = project
        self.layout = _layout(self)
        self._kept = {}                     # label -> _Kept

    # -------------------------------------------------------- the workbench
    def _open(self, subject, fresh=False):
        """The Workbench of the subject's source with the recording open and
        current. A new one when the source's entry in the project changed, when
        the recording's file changed since it was opened (spike trains are read
        at once), or when `fresh`."""
        src, e = _find(self.project, subject)
        sig = (e["path"], e["size_bytes"], e["mtime_ns"])
        kept = self._kept.get(src["label"])
        if fresh or kept is None or kept.source != src \
                or kept.opened.get(e["name"], sig) != sig:
            kept = _Kept(WB.Workbench(src["path"], src["adapter"], pattern=src["pattern"],
                                      options=src["options"], project=self.project,
                                      label=src["label"]), src, {})
            self._kept[src["label"]] = kept
        kept.wb.open(e["name"])
        kept.opened[e["name"]] = sig
        return kept.wb

    def _prepared(self, subject, cfg, step="win"):
        """(wb, wb.describe(), out): the recording open with the
        configuration's settings for `step` (_settings_of); `out`:
        toolconfig.exclusions, what this recording leaves out. From "win" on the
        workbench is given E_r; D_r is applied by _kept, on the partition (a
        step before the partition is refused for neither)."""
        s = _settings_of(cfg, step)
        wb = self._open(subject)
        d = wb.describe()
        if d["kind"] == "spikes":           # nothing is detected here: the detection is not used
            s["detection"] = copy.deepcopy(WB.SETTINGS_DEFAULT["detection"])
        elif sweep_samples(s["detection"]["exclude_sweep_ms"], d["fs_hz"]) < 1:
            raise _dead_time(s["detection"]["exclude_sweep_ms"], d["fs_hz"])
        out = toolconfig.exclusions(cfg, subject, d["electrodes"])
        if step not in EARLY:
            s["excluded"] = out["excluded"]
        try:
            wb.set_settings(s)
        except WB.WorkbenchError:
            # a workbench holds every open recording to its settings: the refusal can be
            # another recording's of the source; asked again with this one alone
            if len(self._kept[subject.split("/")[0]].opened) < 2:
                raise
            wb = self._open(subject, fresh=True)
            wb.set_settings(s)
        return wb, wb.describe(), out

    def _adopt(self, wb, d, det):
        """Puts the record `det` (results.read) in force in the workbench: the
        steps after Detection never detect."""
        if d["kind"] == "spikes":
            return                          # the file's own trains
        a, s = det["arrays"], det["summary"]
        if not wb.adopt_detection(d["name"], {k: a[k] for k in _DETECTED},
                                  {"unit": s["unit"], "source": s["source"]}):
            raise ProcessingRefused(_STEP_NAME["det"], "its electrodes are not the recording's",
                                    "Run Detection again on this recording.")

    def _detected(self, ctx):
        """_prepared, with the record of Detection in force."""
        out = self._prepared(ctx.subject, ctx.cfg)
        self._adopt(out[0], out[1], ctx.need(LAYOUT_ID, "det"))
        return out

    # -------------------------------------------------------- the steps
    def run(self, subject, step, params=None, progress=None, cancel=None, route="local"):
        """stepping.run of one step: its record (results.read_record, without
        arrays). params: {key: value} laid over the project's configuration;
        progress, cancel, route as stepping.run. ProcessingRefused,
        stepping.StepRefused, toolconfig.ConfigRefused or problems.Cancelled
        otherwise, nothing recorded."""
        try:
            return stepping.run(self.layout, self.project, subject, step, params=params,
                                progress=progress, cancel=cancel, route=route)
        except toolconfig.ConfigRefused as exc:
            probs, order = _config_problems(self.project, params, exc)
            if not order:
                raise
            p = next(p for p in probs if p["line"] == "a > b")
            raise ProcessingRefused(p["name"], p["line"], p["what"], key=p["key"],
                                    values=p.get("values"),
                                    problems=probs) from exc

    def states(self, subject):
        """{step id: {"state", "reasons"}} (stepping.states)."""
        return stepping.states(self.layout, self.project, subject)

    def read(self, subject, step):
        """results.read of a step's record (arrays included), or None."""
        return results.read(self.project, LAYOUT_ID, subject, step)

    # -------------------------------------------------------- without a step
    def problems(self, subject, params=None):
        """[problems.problem] of the configuration (with `params` laid over it)
        for this recording, without running a step: what a run would refuse
        ("refuse"; the partition only when Detection is done) and advice
        ("advise"). [] when there is nothing to say."""
        try:
            cfg, out, order = stepping.config(self.project, params), [], False
        except toolconfig.ConfigRefused as exc:
            out, order = _config_problems(self.project, params, exc)
            if not order or len(out) > 1:
                return out
            # everything else can still be judged: with the file's burst parameters
            cfg = stepping.config(self.project, {k: v for k, v in params.items()
                                                 if k not in BURST_KEYS})
        found, advice = [], []
        try:
            with _named(_STEP_NAME["filt"]):
                self._prepared(subject, cfg, "filt")
            for step in ("ref", "det", "win"):
                with _named(_STEP_NAME[step]):
                    wb, d, left_out = self._prepared(subject, cfg, step)
            with _named(_STEP_NAME["win"]):
                self._window_problems(wb, d, subject, cfg, left_out["dropped"], found, advice)
            self._bank_advice(wb, advice)
        except Refusal as exc:
            found.append(exc.as_problem())
        return found + out + advice

    def _window_problems(self, wb, d, subject, cfg, drop, found, advice):
        """Appends the refusals `win` would raise on this configuration to
        `found`, and to `advice` the ids of D_r = `drop` that no longer name a
        subregion (the partition is known when Detection is done)."""
        if stepping.states(self.layout, self.project, subject, cfg)["det"]["state"] == "done":
            self._adopt(wb, d, self.read(subject, "det"))
            try:
                _made, absent = _kept(_regions(wb), drop)
                if absent:
                    advice.append(toolconfig.drop_absent_problem(absent))
            except ProcessingRefused as exc:
                found.append(exc.as_problem())
        W = d["settings"]["W"]
        K = panels._n_bins(d["duration_s"], d["settings"]["extraction"]["w_size_s"])
        if W > K:
            found.append(_no_window(W, K).as_problem())

    def _bank_advice(self, wb, advice):
        """"The windows differ from the simulated data"."""
        try:
            label, c = self._compliance(wb, None)
        except WB.WorkbenchError as exc:        # a sidecar that cannot be read stops no step
            advice.append(problem("Compliance", _first_line(exc),
                                  "The windows cannot be compared with the simulated data.",
                                  severity="advise"))
            return
        if c["state"] == "known" and not c["ok"]:
            differs = [r["name"] for r in c["rows"] if r["outcome"] == VS_BANK_DIFFERS]
            advice.append(problem(
                "The windows differ from the simulated data", "compared with %s" % label,
                "; ".join(c["problems"]) + ".",
                key=None if not differs else KEY_W if differs[0] == "W" else _X + differs[0],
                severity="advise"))

    def view(self, subject, t0, t1, n_px, electrodes=None, stage="raw", progress=None):
        """Workbench.raw_view of [t0, t1) [s] in n_px columns at a stage ("raw",
        "filtered", "referenced"; None: the whole chain) of the project's
        configuration. A stage is given the settings of the steps up to it and
        no others ("raw": none, so it is there when the chain cannot apply to
        the recording); a step that cannot apply is refused under its name.
        Noise levels and thresholds are the detection's when it is done and
        the stage is the whole chain, else None."""
        cfg = stepping.config(self.project)
        chain = toolconfig.processing_settings(cfg)["preprocessing"]
        steps = {"filtered": ("filt",), "referenced": ("filt", "ref"),
                 None: ("filt", "ref")}.get(stage, ())
        with _named("Raw view", _NOT_SHOWN):
            wb, d, _out = self._prepared(subject, cfg, "raw")
        for step in steps:
            with _named(_STEP_NAME[step], _NOT_SHOWN):
                wb, d, _out = self._prepared(subject, cfg, step)
        detected = (d["kind"] == "raw" and d["settings"]["preprocessing"] == chain
                    and self.states(subject)["det"]["state"] == "done")
        if detected:
            with _named(_STEP_NAME["det"], _NOT_SHOWN):
                wb, d, _out = self._prepared(subject, cfg, "det")
                if d["detected"]["scope"] is None:
                    self._adopt(wb, d, self.read(subject, "det"))
        absent = stage in WB.STAGE_STEPS and WB.STAGE_STEPS[stage] is not None \
            and _step_of({"preprocessing": chain}, WB.STAGE_STEPS[stage]) is None
        with _named(_STEP_NAME[steps[-1]] if absent else "Raw view", _NOT_SHOWN):
            v = wb.raw_view(t0, t1, n_px, electrodes=electrodes, progress=progress, stage=stage)
        if not detected:        # the stage alone may equal a chain detected on before
            v["noise_level"] = v["threshold"] = None
        return v

    def _compliance(self, wb, simulations):
        """(label of the source compared with or None, panels.compliance)."""
        for s in self.project.describe(list_sources=False)["sources"]["simulations"]:
            if simulations in (None, s["label"]):
                files = sorted(glob.glob(os.path.join(glob.escape(s["path"]), SIDECAR_GLOB)))
                if files:
                    return s["label"], wb.compliance(sidecar_path=files[0], need_detection=False)
                break
        return None, wb.compliance(need_detection=False)

    def compliance(self, subject, simulations=None):
        """{"source": label, and panels.compliance's keys} of the extraction the
        configuration gives this recording, against the first SIDECAR_GLOB file (sorted) of the
        simulations source labelled `simulations` (None: the project's first);
        {"source": None, "state": "none"} without such a source or file."""
        with _named("Compliance", _NOT_SHOWN):
            wb, _d, _out = self._prepared(subject, stepping.config(self.project))
            label, c = self._compliance(wb, simulations)
            return dict(c, source=label)

    def metadata(self, subject):
        """Workbench.metadata of the recording (block 69)."""
        with _named("Metadata", _NOT_SHOWN):
            return self._open(subject).metadata()


# ------------------------------------------------------------------ the module's functions
def run(project, subject, step, params=None, progress=None, cancel=None, route="local"):
    """Processing(project).run."""
    return Processing(project).run(subject, step, params=params, progress=progress,
                                   cancel=cancel, route=route)


def states(project, subject):
    """Processing(project).states."""
    return Processing(project).states(subject)


def read(project, subject, step):
    """Processing(project).read."""
    return Processing(project).read(subject, step)


def problems(project, subject, params=None):
    """Processing(project).problems."""
    return Processing(project).problems(subject, params=params)


def view(project, subject, t0, t1, n_px, electrodes=None, stage="raw", progress=None):
    """Processing(project).view."""
    return Processing(project).view(subject, t0, t1, n_px, electrodes=electrodes, stage=stage,
                                    progress=progress)


def compliance(project, subject, simulations=None):
    """Processing(project).compliance."""
    return Processing(project).compliance(subject, simulations=simulations)


def metadata(project, subject):
    """Processing(project).metadata."""
    return Processing(project).metadata(subject)
