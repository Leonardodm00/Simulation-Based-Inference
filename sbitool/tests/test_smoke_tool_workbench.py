#!/usr/bin/env python3
"""Smoke test of block 68: the workbench engine (specs/SPEC.md block 68, "Test
oracles", checks T68*).

Fixture: a temporary folder with two raw recordings saved by SpikeInterface as
binary folders ("rec_A": 4 s, gains 0.5; "rec_B": 2.5 s, the shorter, no gains)
on a probe of two rows of four channels (pitch 60 um), noise plus planted
negative spikes (isolated and in bursts) plus a common sine per row, and one
spike-train recording ("trains_C.npz", a sorting the library writes).
Settings: a band-pass 300-3000 Hz of order 2 and an average reference by
probe row; subsets of 4 electrodes.

Checks
    test_t68a_listing_open   the listing with "open"; open of a raw recording reads
                             nothing (no detection, lazy object) and describes it; the
                             unit "uV" with gains and "raw" without; a second engine on
                             the trains opens kind "spikes"; refusals of the folder,
                             an unknown name, an engine option
    test_t68b_raw_view       exact view against get_traces of the processed recording
                             (si.preprocess) reduced by plain loops, processed and not,
                             in uV and raw; with MAX_VIEW_VALUES patched small, the
                             envelope's view contains the exact view; progress records
                             of operation "envelope" one per chunk; the envelope kept in
                             memory and in the store
    test_t68c_detect         detect whole equal to si.read(path, detection,
                             preprocessing)'s spikes and signal; a preview's spikes
                             inside its span, in the recording's sample index, equal to
                             from_recording on the cut shifted; a span outside the
                             preview refused; noise level and threshold of the view
    test_t68d_store          a second engine reads the whole detection from the store
                             without detecting (from_recording patched to raise), and
                             detects again after a change of the detection
    test_t68e_settings       set_settings: refusals leave the settings unchanged; the
                             stale list of every key as written in the engine
    test_t68f_panels         statistics, bursts, isi, kde, map, boxes (two recordings,
                             the shorter clipped), regions, trace, window bands,
                             configuration and compliance equal to block 70 (block 67
                             for kde) called directly on the same Recording
    test_t68g_spike_trains   a spike-train recording refuses raw_view and detect and
                             serves the panels, equal to block 70 on recordings.read
    test_t68h_state          state before and after detection, exclusion, regions,
                             trace, windows; after a stale change
    test_t73b_histogram_sidecar  block 73: histogram equal to block 67's on the
                             values kde takes (the excluded left out); compliance
                             with sidecar_path equal to sidecar= for the same object
                             (a shard_*.json and another file), and its refusals
    test_t74c_status         block 74: status() equal to block 70's status with the
                             settings (whole; over the preview's span when only a preview
                             is in force); with thresholds that put electrodes below and
                             above, the map's M is 0 exactly at the electrodes not "ok",
                             and the map, kde, histogram and boxes (each recording by its
                             own status) equal block 70 / 67 called with that set,
                             "status_scope" present; burst_sizes equal to block 70's;
                             boxes with a selection equal to block 70 on that selection
                             (an id a recording lacks ignored), its refusals
    test_t86c_stages         block 86: raw_view(stage=...) equal to get_traces of
                             si.preprocess(rec, steps[:k]) by plain loops, k = 0, 1, 2, exact
                             and by the envelope (whose store keys are the lists of steps);
                             noise level and threshold only where the stage is the whole
                             chain; its refusals
    test_t86e_project_store  block 86: with project and label the store is processed/<label>/
                             <name>; one without the other refused; detection() and
                             adopt_detection: another engine adopts it without detecting and
                             stores it; False for other electrodes; configuration and
                             compliance before a detection
    [block 74 corrects block 68: in T68f, T68g and T73b the map, kde, histogram and boxes are
    compared with block 70 / 67 called with the electrodes not "ok" (panels.status) instead
    of the hand-excluded ones, and "status_scope" is checked and set aside]

Run
    PYTHONDONTWRITEBYTECODE=1 SBIX_CLONE=/path/to/Sbi-extractor \
        python3 sbitool/tests/test_smoke_tool_workbench.py [check ...]
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full
        message of every failure. Exit 1 if any check failed, errored or
        is still TODO.

Pure ASCII, LF only.
"""

import copy
import json
import os
import shutil
import sys
import tempfile
import time
import traceback
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np

SEED = 20261201  # every random number of this file derives from it
_TMP = []

FS = 10000.0
NC = 8
POS = np.array([[60.0 * (c % 4), 60.0 * (c // 4)] for c in range(NC)])
ROWS = [list(range(0, 4)), list(range(4, 8))]
DUR = {"rec_A": 4.0, "rec_B": 2.5}
GAIN = {"rec_A": 0.5, "rec_B": None}
SIGMA = 1.0
AMP = 12.0                         # the trough's depth in SIGMA
SHAPE = np.array([-0.1, -0.5, -1.0, -0.5, -0.1])
N_TRAINS = 30000                    # the spike-train recording's length [samples]
BAND = {"name": "bandpass_filter",
        "params": {"freq_min": 300.0, "freq_max": 3000.0, "filter_order": 2}}
CAR_ROW = {"name": "common_reference", "params": {"operator": "average", "by": "probe_row"}}
STEPS = [BAND, CAR_ROW]
EXTRACTION = {"electrodes_per_subset": 3, "n_subsets": 2, "mfr_threshold_hz": 0.1}

_FIX = {}


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)
    del _TMP[:]


def _need():
    try:
        import spikeinterface  # noqa: F401
        import probeinterface  # noqa: F401
    except ImportError:
        raise unittest.SkipTest("spikeinterface / probeinterface not installed")
    if not os.environ.get("SBIX_CLONE"):
        raise unittest.SkipTest("SBIX_CLONE not set (the extractor's checkout: regions, traces)")


def _probe():
    import probeinterface
    probe = probeinterface.Probe(ndim=2, si_units="um")
    probe.set_contacts(positions=POS, shapes="circle", shape_params={"radius": 5})
    probe.set_device_channel_indices(np.arange(NC))
    return probe


def _signal(rng, n):
    """x (n, NC) float32: noise, planted spikes (isolated, and bursts of five
    at 20 ms), a sine common to each row; no two channels spike at one slot."""
    t = np.arange(n) / FS
    x = rng.normal(0.0, SIGMA, size=(n, NC))
    slot = 200                                       # 20 ms
    n_slots = (n - 2000) // slot
    order = rng.permutation(n_slots)
    per = n_slots // NC
    for c in range(NC):
        mine = np.sort(order[c * per:(c + 1) * per])
        k = 1000 + mine * slot + rng.integers(0, 20, size=mine.size)
        for s in k[: max(4, mine.size // 3)]:
            x[s - 2:s + 3, c] += AMP * SIGMA * SHAPE
    for c in range(NC):                              # one burst per channel
        start = 1500 + c * 2200
        for j in range(5):
            s = start + j * 200
            if s + 3 < n:
                x[s - 2:s + 3, c] += AMP * SIGMA * SHAPE
    for r, chans in enumerate(ROWS):
        x[:, chans] += 20.0 * np.sin(2 * np.pi * (500.0 + 200 * r) * t)[:, None]
    return x.astype(np.float32)


def _fixture():
    if _FIX:
        return _FIX
    from spikeinterface.core import NumpyRecording, NumpySorting, NpzSortingExtractor
    rng = np.random.default_rng(SEED)
    folder = _tmpdir("wb")
    for name in ("rec_A", "rec_B"):
        n = int(DUR[name] * FS)
        rec = NumpyRecording([_signal(rng, n)], sampling_frequency=FS,
                             channel_ids=np.arange(NC))
        if GAIN[name] is not None:
            rec.set_channel_gains(GAIN[name])
            rec.set_channel_offsets(0.0)
        rec.set_probe(_probe())
        rec.save(folder=os.path.join(folder, name), n_jobs=1, progress_bar=False,
                 verbose=False)
    trains = {e: np.sort(rng.choice(np.arange(100, N_TRAINS - 100), size=40 + 5 * e,
                                    replace=False)).astype(np.int64) for e in range(NC)}
    srt = NumpySorting.from_unit_dict([trains], sampling_frequency=FS)
    NpzSortingExtractor.write_sorting(srt, os.path.join(folder, "trains_C.npz"))
    _FIX.update(folder=folder, trains=trains,
                raw_opt={"reader": "binaryfolder"},
                srt_opt={"reader": "npz", "n_samples": N_TRAINS,
                         "positions_um": {str(e): [float(POS[e][0]), float(POS[e][1])]
                                          for e in range(NC)}})
    return _FIX


def _engine(use_store=True):
    from sbitool import workbench as WB
    f = _fixture()
    return WB.Workbench(f["folder"], "spikeinterface", pattern="rec_*",
                        options=dict(f["raw_opt"]), use_store=use_store)


def _trains_engine():
    from sbitool import workbench as WB
    f = _fixture()
    return WB.Workbench(f["folder"], "spikeinterface", pattern="trains_*.npz",
                        options=copy.deepcopy(f["srt_opt"]))


def _clear_store():
    shutil.rmtree(os.path.join(_fixture()["folder"], "sbitool_cache"), ignore_errors=True)


def _settings_on(wb):
    wb.set_settings({"preprocessing": copy.deepcopy(STEPS), "extraction": dict(EXTRACTION),
                     "W": 25})


def _refused(fn, *words):
    from sbitool.workbench import WorkbenchError
    try:
        fn()
    except WorkbenchError as exc:
        msg = str(exc)
        assert "\n" not in msg, "a refusal of more than one line: %r" % msg
        for w in words:
            assert w in msg, "the refusal does not name %r: %s" % (w, msg)
        return msg
    raise AssertionError("not refused (expected a WorkbenchError naming %s)" % (words,))


def _same(a, b, where="value"):
    """a and b equal: dicts key by key (same key order is not required), lists
    in order, arrays bit for bit with dtype, floats exactly (NaN equal)."""
    if isinstance(a, dict):
        assert isinstance(b, dict) and set(a) == set(b), "%s: keys %s vs %s" % (
            where, sorted(a, key=repr), sorted(b, key=repr) if isinstance(b, dict) else b)
        for k in a:
            _same(a[k], b[k], "%s[%r]" % (where, k))
    elif isinstance(a, (list, tuple)):
        assert isinstance(b, (list, tuple)) and len(a) == len(b), "%s: %r vs %r" % (where, a, b)
        for i, (x, y) in enumerate(zip(a, b)):
            _same(x, y, "%s[%d]" % (where, i))
    elif isinstance(a, np.ndarray):
        assert isinstance(b, np.ndarray) and a.dtype == b.dtype and a.shape == b.shape, \
            "%s: array %s %s vs %r" % (where, a.dtype, a.shape, b)
        assert np.array_equal(a, b, equal_nan=a.dtype.kind == "f"), "%s: arrays differ" % where
    elif isinstance(a, float) and isinstance(b, float) and np.isnan(a) and np.isnan(b):
        pass
    else:
        assert a == b and type(a) is type(b) or (a == b and isinstance(a, (int, float))
                                                  and isinstance(b, (int, float))), \
            "%s: %r vs %r" % (where, a, b)


def _scoped(d, scope):
    """d without its "status_scope" (block 74), which must be `scope`; None
    stays None."""
    if d is None:
        return None
    assert d.get("status_scope") == scope, (d.get("status_scope"), scope)
    d = dict(d)
    del d["status_scope"]
    return d


def _not_ok(rec, extraction, hand, t0=None, t1=None):
    """The electrodes whose block 74 status is not "ok" (panels.status)."""
    from sbitool import panels
    st = panels.status(rec, extraction, excluded=hand, t0=t0, t1=t1)
    return sorted(e for e, v in st["status"].items() if v != "ok")


def _view_loops(tr, k0, cols):
    """The pixel view by plain loops: min and max of samples [sa, sb) per column."""
    n_e = tr.shape[1]
    mn = np.empty((n_e, len(cols)), dtype=np.float32)
    mx = np.empty((n_e, len(cols)), dtype=np.float32)
    for j, (sa, sb) in enumerate(cols):
        for c in range(n_e):
            v = [float(tr[k - k0, c]) for k in range(int(sa), int(sb))]
            mn[c, j], mx[c, j] = min(v), max(v)
    return mn, mx


# ------------------------------------------------------------ checks

def test_t68a_listing_open():
    _need()
    from sbitool import workbench as WB
    _clear_store()
    wb = _engine()
    ls = wb.recordings()
    assert [e["name"] for e in ls] == ["rec_A", "rec_B"], ls
    assert not any(e["open"] for e in ls)
    d = wb.open("rec_A")
    assert d["kind"] == "raw" and d["fs_hz"] == FS and d["n_samples"] == int(4.0 * FS), d
    assert d["detected"] == {"scope": None, "span": None}, d["detected"]
    assert d["signal_unit"] == "uV" and d["electrodes"] == list(range(NC))
    assert d["positions_um"][5] == [60.0, 60.0], d["positions_um"]
    assert d["grid"]["rows"] == 2 and d["grid"]["cols"] == 4 and d["grid"]["pitch_um"] == 60.0
    assert d["settings"] == WB.SETTINGS_DEFAULT
    assert wb._open["rec_A"].whole is None
    ls = wb.recordings()
    assert [e["open"] for e in ls] == [True, False]
    dB = wb.open("rec_B")
    assert dB["signal_unit"] == "raw" and abs(dB["duration_s"] - 2.5) < 1e-12
    assert [e["open"] for e in wb.recordings()] == [True, True]
    assert wb.describe()["name"] == "rec_B"
    meta = wb.metadata()
    assert meta["spikeinterface"] is True and meta["recording"]["n_channels"] == NC
    assert wb.chain() == []
    ts = _trains_engine()
    assert [e["name"] for e in ts.recordings()] == ["trains_C"]
    dc = ts.open("trains_C")
    assert dc["kind"] == "spikes" and dc["signal_unit"] is None
    assert dc["detected"]["scope"] == "whole"
    _refused(lambda: wb.open("nope"), "nope")
    _refused(lambda: WB.Workbench("/nonexistent/x", "spikeinterface", pattern="*",
                                  options={"reader": "binaryfolder"}), "does not exist")
    _refused(lambda: WB.Workbench(_fixture()["folder"], "spikeinterface", pattern="rec_*",
                                  options={"reader": "binaryfolder", "detection": {}}),
             "detection")
    _refused(lambda: WB.Workbench(_fixture()["folder"], "spikeinterface"), "pattern")
    print("[T68a] listing of 2 raw recordings with open flags; rec_A uV (gains 0.5), rec_B raw "
          "(no gains), 2 x 4 grid at 60 um; trains_C kind spikes; 4 refusals")


def test_t68b_raw_view():
    _need()
    from sbitool import workbench as WB
    from sbitool import analysis
    from sbitool.recordings import si
    _clear_store()
    wb = _engine()
    wb.open("rec_A")
    _settings_on(wb)
    o = wb._open["rec_A"]
    proc = si.preprocess(o.raw, STEPS)
    n_cases = 0
    for (t0, t1, n_px, el, processed) in ((0.3, 1.7, 97, None, True), (0.0, 4.0, 50, [1, 6], True),
                                          (3.9, 4.0, 300, [0], False), (1.0, 1.01, 7, None, False)):
        v = wb.raw_view(t0, t1, n_px, electrodes=el, processed=processed)
        assert v["exact"] is True and v["unit"] == "uV"
        ids = list(range(NC)) if el is None else el
        assert v["electrodes"] == ids
        cols = analysis.view_columns(int(4.0 * FS), FS, t0, t1, n_px)
        k0, k1 = int(cols[:, 0].min()), int(cols[:, 1].max())
        sig = proc if processed else o.raw
        tr = sig.get_traces(segment_index=0, start_frame=k0, end_frame=k1, channel_ids=ids,
                            return_in_uV=True)
        mn, mx = _view_loops(tr, k0, cols)
        assert v["min"].dtype == np.float32 and np.array_equal(v["min"], mn), "min differs"
        assert np.array_equal(v["max"], mx), "max differs"
        assert v["noise_level"] is None and v["threshold"] is None
        n_cases += 1
    # without gains: the file's unit; equal to the raw values
    wb.open("rec_B")
    vb = wb.raw_view(0.5, 0.6, 10, processed=False)
    trb = wb._open["rec_B"].raw.get_traces(segment_index=0, start_frame=5000, end_frame=6000)
    assert vb["unit"] == "raw" and np.array_equal(vb["max"][:, 0],
                                                    trb[0:100].max(axis=0).astype(np.float32))
    # the envelope: MAX_VIEW_VALUES patched small
    wb.open("rec_A")
    recs = []
    old = WB.MAX_VIEW_VALUES
    old_chunk = WB.ENVELOPE_CHUNK_S
    # chunks of 1 s fall on envelope column bounds here (40,000 samples, 8192 columns: b_2048
    # = 10,000); chunks of 0.3337 s do not, so that columns straddle chunks
    WB.ENVELOPE_CHUNK_S = 0.3337
    WB.MAX_VIEW_VALUES = 10
    worst = 0.0
    try:
        n_env = 0
        for (t0, t1, n_px, processed) in ((0.0, 4.0, 200, True), (0.37, 2.91, 33, True),
                                          (1.0, 1.5, 400, False), (0.0, 4.0, 1000, False)):
            WB.MAX_VIEW_VALUES = 10
            ve = wb.raw_view(t0, t1, n_px, processed=processed, progress=recs.append)
            WB.MAX_VIEW_VALUES = old
            vx = wb.raw_view(t0, t1, n_px, processed=processed)
            assert ve["exact"] is False and vx["exact"] is True
            # containment; with the band-pass the envelope's chunks of 1 s are filtered with
            # the library's margin while the exact read is one span: the two differ by the
            # truncated transient (block 59 measured < 4e-8 relative of the signal's scale);
            # the tolerance is 1e-5 of the largest |value|, far above it and far below a sample
            scale = float(np.max(np.abs(vx["max"])))
            tol = 1e-5 * scale if processed else 0.0
            d1 = float(np.max(ve["min"] - vx["min"]))
            d2 = float(np.max(vx["max"] - ve["max"]))
            worst = max(worst, d1 / scale, d2 / scale)
            assert d1 <= tol and d2 <= tol, "the envelope's view does not contain the exact " \
                "view: %g %g (tol %g)" % (d1, d2, tol)
            n_env += 1
    finally:
        WB.MAX_VIEW_VALUES = old
        WB.ENVELOPE_CHUNK_S = old_chunk
    ops = [r["operation"] for r in recs]
    assert set(ops) == {"envelope"}, ops
    # two envelopes computed (processed, not), 12 chunks each (40,000 / 3,337 samples): start,
    # the updates (rate-limited) and finish; at least start and finish of each
    finals = [r for r in recs if r["done"] == r["total"] and r["total"] == 12]
    assert len([r for r in recs if r["done"] == 0]) == 2 and len(finals) >= 2, recs
    # the envelope itself against analysis.envelope of the whole signal read at once: bit for
    # bit unprocessed; processed within the chunks' filter transient (tolerance as above)
    from sbitool import cache as CA
    oA = wb._open["rec_A"]
    env_d = {}
    for steps, sig in ((None, oA.raw), (STEPS, proc)):
        k = CA.key("envelope", {"preprocessing": steps, "n_cols": 8192})
        whole = analysis.envelope(sig.get_traces(segment_index=0, return_in_uV=True), 8192)
        env_d[steps is None] = float(np.max(np.abs(oA.env[k] - whole)))
        if steps is None:
            assert np.array_equal(oA.env[k], whole), "the unprocessed envelope differs"
        else:
            assert env_d[False] <= 1e-5 * float(np.max(np.abs(whole))), env_d
    entries = wb._store(wb._open["rec_A"]).entries()
    kinds = sorted(m["kind"] for m in entries)
    assert kinds == ["envelope", "envelope"], kinds
    assert sorted(json.dumps(m["params"], sort_keys=True) for m in entries) == sorted([
        json.dumps({"n_cols": 8192, "preprocessing": STEPS}, sort_keys=True),
        json.dumps({"n_cols": 8192, "preprocessing": None}, sort_keys=True)])
    # a new engine reads the envelope from the store (no progress record)
    wb2 = _engine()
    wb2.open("rec_A")
    _settings_on(wb2)
    recs2 = []
    WB.MAX_VIEW_VALUES = 10
    try:
        ve2 = wb2.raw_view(0.0, 4.0, 200, progress=recs2.append)
    finally:
        WB.MAX_VIEW_VALUES = old
    assert recs2 == [] and ve2["exact"] is False
    print("[T68b] %d exact views equal to plain loops on get_traces (uV); raw unit without "
          "gains; %d envelope views contain the exact view (largest excess %.2e of the "
          "scale); envelopes vs one read of the whole signal: unprocessed equal bit for bit, "
          "band-passed largest difference %.3g uV; %d progress records 'envelope'; 2 "
          "envelopes stored and read back" % (n_cases, n_env, worst, env_d[False], len(recs)))


def test_t68c_detect():
    _need()
    from sbitool import recordings
    from sbitool.recordings import si
    from sbitool.schema import DETECTION_DEFAULT
    _clear_store()
    f = _fixture()
    wb = _engine()
    wb.open("rec_A")
    _settings_on(wb)
    _refused(lambda: wb.statistics(), "not detected")
    recs = []
    out = wb.detect(progress=recs.append)
    assert out["scope"] == "whole" and set(out["n_spikes"]) == set(range(NC))
    assert [r["operation"] for r in recs] == ["detect", "detect"], recs
    ref = recordings.read(os.path.join(f["folder"], "rec_A"), "spikeinterface",
                          reader="binaryfolder", detection=dict(DETECTION_DEFAULT),
                          preprocessing=copy.deepcopy(STEPS))
    mine = wb._open["rec_A"].whole
    _same(mine.spikes, ref.spikes, "spikes")
    _same(mine.signal, ref.signal, "signal")
    assert mine.n_samples == ref.n_samples and mine.positions_um == ref.positions_um
    n_whole = sum(v.size for v in mine.spikes.values())
    # the view's noise level and threshold from the detection
    v = wb.raw_view(1.0, 1.2, 20)
    for e in range(NC):
        assert v["noise_level"][e] == ref.signal["noise_level"][e]
        assert v["threshold"][e] == -5.0 * ref.signal["noise_level"][e]
    # a preview on rec_B (another open recording, by name)
    wb.open("rec_B")
    wb.open("rec_A")
    t0, t1 = 0.83, 1.91
    p = wb.detect(t0, t1, name="rec_B")
    assert p["scope"] == "span" and p["span"] == [t0, t1]
    o = wb._open["rec_B"]
    f0, f1 = int(np.ceil(t0 * FS)), int(np.ceil(t1 * FS))
    cut = o.raw.frame_slice(start_frame=f0, end_frame=f1)
    direct = si.from_recording(cut, dict(DETECTION_DEFAULT), preprocessing=copy.deepcopy(STEPS))
    n_prev = 0
    for e in range(NC):
        s = o.preview.spikes[e]
        assert np.array_equal(s, direct.spikes[e] + f0), "preview spikes differ on %d" % e
        assert s.size == 0 or (s.min() / FS >= t0 and s.max() / FS < t1)
        n_prev += s.size
        assert o.preview.signal["noise_level"][e] == direct.signal["noise_level"][e]
    assert o.preview.n_samples == int(2.5 * FS)
    wb.open("rec_B")
    st = wb.statistics()                              # defaults: the preview's span
    assert abs(st[0]["rate_hz"] - st[0]["n"] / (t1 - t0)) < 1e-12
    wb.statistics(1.0, 1.5)
    _refused(lambda: wb.statistics(0.5, 1.5), "preview", "rec_B")
    _refused(lambda: wb.regions(), "preview")
    vin = wb.raw_view(1.0, 1.5, 10)
    vout = wb.raw_view(0.0, 0.5, 10)
    assert vin["noise_level"] is not None and vout["noise_level"] is None
    _refused(lambda: wb.detect(1.0, 0.5), "span")
    _refused(lambda: wb.detect(0.0, 3.0), "span")
    print("[T68c] whole detection equal to si.read's (%d spikes, signal bit for bit); "
          "preview [%.2f, %.2f) of rec_B: %d spikes inside the span, equal to from_recording "
          "on the cut + %d frames; spans outside the preview refused" % (n_whole, t0, t1,
                                                                           n_prev, f0))


def test_t68d_store():
    _need()
    from sbitool.recordings import si
    _clear_store()
    wb = _engine()
    wb.open("rec_A")
    _settings_on(wb)
    wb.detect()
    ref = wb._open["rec_A"].whole
    assert wb.state()["steps"][0]["saved"] is True
    orig = si.from_recording

    def boom(*a, **k):
        raise AssertionError("from_recording called: the store was not read")
    si.from_recording = boom
    try:
        wb2 = _engine()
        wb2.open("rec_A")
        assert wb2.describe()["detected"]["scope"] is None    # the default settings: a miss
        _settings_on(wb2)                                     # now the stored parameters
        assert wb2.describe()["detected"]["scope"] == "whole"
        got = wb2._open["rec_A"].whole
        _same(got.spikes, ref.spikes, "spikes")
        _same(got.signal, ref.signal, "signal")
        assert got.source == ref.source
        assert wb2.state()["steps"][0]["saved"] is True
        _same(wb2.statistics(), wb.statistics(), "statistics")
        stale = wb2.set_settings({"detection": dict(wb2.settings()["detection"],
                                                    detect_threshold=10.0)})
        assert stale == ["spikes", "statistics", "regions", "trace", "windows"], stale
        assert wb2.describe()["detected"]["scope"] is None
        try:
            wb2.detect()
            raise RuntimeError("detect did not detect")
        except AssertionError as exc:
            assert "from_recording called" in str(exc)
        wb3 = _engine(use_store=False)
        wb3.open("rec_A")
        _settings_on(wb3)
        assert wb3.describe()["detected"]["scope"] is None    # no store: nothing read
    finally:
        si.from_recording = orig
    out = wb2.detect()
    n6 = sum(out["n_spikes"].values())
    assert n6 <= sum(v.size for v in ref.spikes.values())
    kinds = sorted(m["kind"] for m in wb2._store(wb2._open["rec_A"]).entries())
    assert kinds == ["spikes", "spikes"], kinds
    print("[T68d] a second engine reads the whole detection from the store (from_recording "
          "patched to raise): spikes, signal, source equal; after detect_threshold 10 it "
          "detects again (%d spikes against %d at 5); two results stored; use_store=False "
          "reads nothing" % (n6, sum(v.size for v in ref.spikes.values())))


def test_t68e_settings():
    _need()
    from sbitool import workbench as WB
    _clear_store()
    wb = _engine()
    _refused(lambda: wb.set_settings({"W": 3}), "open a recording")
    wb.open("rec_A")
    before = wb.settings()
    bad = [({"nope": 1}, "nope"),
           ({"W": 0}, "W"), ({"W": 2.5}, "W"), ({"W": True}, "W"),
           ({"excluded": [99]}, "99"), ({"excluded": "3"}, "excluded"),
           ({"bursts": {"max_begin_isi_s": 1}}, "missing"),
           ({"detection": {"method": "by_channel"}}, "detection"),
           ({"detection": dict(WB.SETTINGS_DEFAULT["detection"], detect_threshold=-1.0)},
            "detect_threshold"),
           ({"preprocessing": [{"name": "notch", "params": {}}]}, "notch"),
           ({"preprocessing": [{"name": "bandpass_filter",
                                "params": {"freq_min": 300.0, "freq_max": 6000.0,
                                           "filter_order": 2}}]}, "Nyquist"),
           ({"extraction": {"w_size_s": -1.0}}, "w_size_s"),
           ({"extraction": {"grid_width": 3}}, "grid_width"),
           ({"extraction": {"mfr_max_hz": 0.01}}, "mfr_max_hz"),
           ({"extraction": 3}, "extraction"),
           ({"W": 5, "excluded": [99]}, "99")]
    for ch, word in bad:
        _refused(lambda: wb.set_settings(ch), word)
        assert wb.settings() == before, "a refusal changed the settings: %r" % (ch,)
    cases = [({"W": 10}, ["windows"]), ({"W": 10}, []),
             ({"bursts": dict(WB.SETTINGS_DEFAULT["bursts"], min_spikes=4)}, ["statistics"]),
             ({"excluded": [3, 1, 3]}, ["statistics", "regions", "trace"]),
             ({"extraction": {"w_size_s": 0.01}}, ["trace", "windows"]),
             ({"extraction": {"gaussian_window_s": 0.05}}, ["trace"]),
             ({"extraction": {"n_subsets": 2}}, ["regions", "trace"]),
             # [block 74 corrects block 68: the two rate thresholds also make "statistics" stale]
             ({"extraction": {"mfr_max_hz": 100.0}}, ["statistics", "regions", "trace"]),
             ({"extraction": {"mfr_threshold_hz": 0.2}}, ["statistics", "regions", "trace"]),
             ({"preprocessing": [BAND]}, ["spikes", "statistics", "regions", "trace",
                                          "windows"]),
             ({"preprocessing": [BAND]}, []),
             ({"detection": dict(WB.SETTINGS_DEFAULT["detection"], exclude_sweep_ms=0.5)},
              ["spikes", "statistics", "regions", "trace", "windows"]),
             ({"W": None, "bursts": WB.SETTINGS_DEFAULT["bursts"]}, ["statistics", "windows"])]
    for ch, want in cases:
        got = wb.set_settings(copy.deepcopy(ch))
        assert got == want, "stale of %r: %r, expected %r" % (ch, got, want)
    s = wb.settings()
    assert s["excluded"] == [1, 3] and s["extraction"]["w_size_s"] == 0.01
    assert s["extraction"]["electrodes_per_subset"] == 9       # untouched key kept
    s["W"] = 77
    assert wb.settings()["W"] is None, "settings() is not a copy"
    print("[T68e] %d refusals leave the settings unchanged; %d stale lists as the engine "
          "states them" % (len(bad) + 1, len(cases)))


def test_t68f_panels():
    _need()
    from sbitool import analysis, panels
    _clear_store()
    wb = _engine()
    wb.open("rec_B")
    wb.open("rec_A")
    _settings_on(wb)
    wb.set_settings({"excluded": [2]})
    wb.detect()
    wb.detect(name="rec_B")
    A, B = wb._open["rec_A"].whole, wb._open["rec_B"].whole
    s = wb.settings()
    bu = s["bursts"]
    # [block 74 corrects block 68] the map, kde and boxes leave out every electrode whose status is
    # not "ok" (here the hand-excluded 2 and any outside the default rate thresholds)
    nok_A = _not_ok(A, s["extraction"], [2])
    nok_B = _not_ok(B, s["extraction"], [2])
    assert 2 in nok_A and 2 in nok_B
    n = 0
    for (t0, t1) in ((None, None), (0.5, 3.25), (1.0, 1.4)):
        _same(wb.statistics(t0, t1), panels.statistics(A, t0, t1, bursts=bu), "statistics")
        _same(wb.statistics(t0, t1, electrodes=[0, 5]),
              panels.statistics(A, t0, t1, bursts=bu, electrodes=[0, 5]), "statistics e")
        _same(wb.spikes(t0, t1), panels.spike_times(A, t0, t1), "spikes")
        _same(wb.bursts(t0, t1), panels.bursts(A, t0, t1, bursts=bu), "bursts")
        _same(wb.isi([1, 4], t0, t1, window_ms=50.0, bin_ms=2.0),
              panels.isi(A, [1, 4], t0, t1, window_ms=50.0, bin_ms=2.0), "isi")
        for stat in ("rate_hz", "snr", "burst_count"):
            st = panels.statistics(A, t0, t1, bursts=bu)
            vals = {e: v[stat] for e, v in st.items()}
            _same(_scoped(wb.map(stat, t0, t1, px_per_pitch=4, smooth_um=10.0), "whole"),
                  panels.map(A, vals, excluded=nok_A, px_per_pitch=4, smooth_um=10.0), "map")
            _same(_scoped(wb.kde(stat, t0, t1, c=0.8), "whole"),
                  analysis.kde([vals[e] for e in sorted(vals) if e not in nok_A], c=0.8), "kde")
            n += 2
        n += 5
    nb = sum(v.size for v in panels.bursts(A, bursts=bu).values()) // 2
    # boxes: rec_B is the shorter, clipped at 2.5 s
    bx = wb.boxes(["rate_hz", "amp_median"], names=["rec_B", "rec_A"], t0=1.0, t1=3.5)
    ref = panels.boxes([A, B], 1.0, 3.5, ["rate_hz", "amp_median"], bursts=bu,
                       excluded={"rec_A": nok_A, "rec_B": nok_B})
    _same(bx, ref, "boxes")
    assert bx["spans"] == {"rec_A": [1.0, 3.5], "rec_B": [1.0, 2.5]}, bx["spans"]
    _same(wb.boxes(["n"]), panels.boxes([A], 0.0, 4.0, ["n"], bursts=bu,
                                        excluded={"rec_A": nok_A}), "boxes default")
    left = wb.boxes(["n"], names=["rec_A", "rec_B"], t0=3.0, t1=4.0)
    assert left["spans"]["rec_B"] is None
    ext = panels.configuration(A, {"detection": s["detection"],
                                   "extraction": dict(s["extraction"],
                                                      preprocessing=s["preprocessing"])})
    _same(wb.configuration(), ext, "configuration")
    assert ext["preprocessing"] == STEPS and ext["detection"] == s["detection"]
    _same(wb.regions(), panels.regions(A, ext, excluded=[2]), "regions")
    _same(wb.trace(), panels.trace(A, ext, excluded=[2]), "trace")
    _same(wb.window_bands(), panels.window_bands(A.duration_s, s["extraction"]["w_size_s"], 25),
          "window bands")
    side = {"w_size": 0.02, "W": 25}
    for args in ((None, True), (None, False), (side, True), ({"w_size": 0.05, "W": 25}, True)):
        _same(wb.compliance(*args), panels.compliance(ext, 25, args[0], active=args[1]),
              "compliance %r" % (args,))
    c_known = wb.compliance(side)
    c_diff = wb.compliance({"w_size": 0.05, "W": 25})
    assert c_known["state"] == "known" and c_diff["ok"] is False
    print("[T68f] %d panel calls on rec_A equal to block 70 / 67 called directly (%d bursts); "
          "boxes over rec_A and rec_B clipped to [1.0, 2.5); regions (%d), trace %s, %d window "
          "bands, configuration, compliance in 4 states (%s, %s) equal"
          % (n, nb, len(wb.regions()), wb.trace()["x"].shape, wb.window_bands()["n"],
             c_known["ok"], c_diff["state"]))


def test_t68g_spike_trains():
    _need()
    from sbitool import panels, recordings
    f = _fixture()
    ts = _trains_engine()
    ts.open("trains_C")
    _refused(lambda: ts.raw_view(0.0, 1.0, 10), "spike trains")
    _refused(lambda: ts.detect(), "spike trains")
    _refused(lambda: ts.detect(0.0, 1.0), "spike trains")
    ts.set_settings({"extraction": dict(EXTRACTION), "W": 10, "excluded": [7]})
    import dataclasses
    ref = recordings.read(os.path.join(f["folder"], "trains_C.npz"), "spikeinterface",
                          **copy.deepcopy(f["srt_opt"]))
    ref = dataclasses.replace(ref, name="trains_C")     # the listing's name (block 58)
    for e in range(NC):
        assert np.array_equal(ref.spikes[e], f["trains"][e])
    s = ts.settings()
    bu = s["bursts"]
    _same(ts.statistics(), panels.statistics(ref, bursts=bu), "statistics")
    _same(ts.spikes(0.5, 2.0), panels.spike_times(ref, 0.5, 2.0), "spikes")
    _same(ts.bursts(), panels.bursts(ref, bursts=bu), "bursts")
    _same(ts.isi([0]), panels.isi(ref, [0]), "isi")
    vals = {e: v["rate_hz"] for e, v in panels.statistics(ref, bursts=bu).items()}
    nok = _not_ok(ref, s["extraction"], [7])           # [block 74 corrects block 68]
    _same(_scoped(ts.map("rate_hz"), "whole"), panels.map(ref, vals, excluded=nok), "map")
    ext = panels.configuration(ref, {"detection": s["detection"],
                                     "extraction": dict(s["extraction"], preprocessing=None)})
    assert ext["detection"] is None
    _same(ts.configuration(), ext, "configuration")
    _same(ts.regions(), panels.regions(ref, ext, excluded=[7]), "regions")
    _same(ts.trace(), panels.trace(ref, ext, excluded=[7]), "trace")
    _same(ts.window_bands(), panels.window_bands(ref.duration_s, 0.02, 10), "bands")
    _same(ts.boxes(["n"]), panels.boxes([ref], 0.0, ref.duration_s, ["n"], bursts=bu,
                                        excluded={"trains_C": nok}), "boxes")
    assert ts.metadata()["spikeinterface"] is False and ts.chain() == []
    assert ts.state()["steps"][0]["scope"] == "whole"
    print("[T68g] trains_C refuses raw_view and detect (x2); statistics, spikes, bursts, isi, "
          "map, configuration (detection None), regions, trace, window bands, boxes equal to "
          "block 70 on recordings.read")


def test_t68h_state():
    _need()
    _clear_store()
    wb = _engine()
    wb.open("rec_A")
    st = wb.state()
    assert st["object_chain"] == []
    assert [s["name"] for s in st["steps"]] == ["detection", "exclusion", "regions", "trace",
                                                 "windows"]
    assert all(s["scope"] is None and s["when_utc"] is None and s["saved"] is False
               for s in st["steps"]), st
    _settings_on(wb)
    wb.detect(0.5, 1.5)
    st = wb.state()
    assert [c["name"] for c in st["object_chain"]] == ["bandpass_filter", "common_reference"]
    assert st["steps"][0]["scope"] == "span" and st["steps"][0]["saved"] is False
    wb.detect()
    wb.set_settings({"excluded": [4]})
    wb.regions()
    wb.trace()
    wb.window_bands()
    st = wb.state()
    sc = {s["name"]: (s["scope"], s["saved"]) for s in st["steps"]}
    assert sc == {"detection": ("whole", True), "exclusion": ("whole", False),
                  "regions": ("whole", False), "trace": ("whole", False),
                  "windows": ("whole", False)}, sc
    assert all(s["when_utc"] for s in st["steps"])
    wb.set_settings({"extraction": {"w_size_s": 0.01}})
    sc = {s["name"]: s["scope"] for s in wb.state()["steps"]}
    assert sc["regions"] == "whole" and sc["trace"] is None and sc["windows"] is None, sc
    wb.set_settings({"excluded": []})
    sc = {s["name"]: s["scope"] for s in wb.state()["steps"]}
    assert sc["exclusion"] is None and sc["regions"] is None, sc
    json.dumps(wb.state(), allow_nan=False)
    print("[T68h] state: nothing done; a preview (span, not saved) and the object's chain of "
          "2 steps; whole saved, exclusion, regions, trace, windows done; stale changes undo "
          "trace, windows, then regions and the exclusion")


def test_t73b_histogram_sidecar():
    _need()
    from sbitool import analysis, panels
    _clear_store()
    wb = _engine()
    wb.open("rec_A")
    _settings_on(wb)
    wb.set_settings({"excluded": [2, 5]})
    wb.detect()
    A = wb._open["rec_A"].whole
    bu = wb.settings()["bursts"]
    nok = _not_ok(A, wb.settings()["extraction"], [2, 5])    # [block 74 corrects block 68]
    n = 0
    for (t0, t1) in ((None, None), (0.5, 3.25), (1.0, 1.4)):
        st = panels.statistics(A, t0, t1, bursts=bu)
        for stat in ("rate_hz", "snr", "burst_count"):
            vals = {e: v[stat] for e, v in st.items()}
            kept = [vals[e] for e in sorted(vals) if e not in nok]
            for bins in (20, 1, 7):
                got = wb.histogram(stat, t0, t1) if bins == 20 else wb.histogram(stat, t0, t1,
                                                                                    bins=bins)
                _same(_scoped(got, "whole"), analysis.histogram(kept, bins=bins),
                      "histogram %s %s" % (stat, bins))
                n += 1
            # the values kde takes are the histogram's: same n
            k = wb.kde(stat, t0, t1)
            h = wb.histogram(stat, t0, t1)
            if k is not None:
                assert h is not None and h["n"] == k["n"], (stat, t0, t1)
    assert wb.histogram("rate_hz")["n"] == NC - len(nok)
    _refused(lambda: wb.histogram("no_such_stat"), "no_such_stat")
    _refused(lambda: wb.histogram("rate_hz", bins=0), "bins")
    _refused(lambda: wb.histogram("rate_hz", bins=2.5), "bins")
    # compliance by the sidecar's path
    d = _tmpdir("sidecar")
    side = {"w_size": 0.02, "W": 25, "note": "a shard's sidecar"}
    other = {"w_size": 0.05, "W": 25}
    paths = {}
    for name, obj in (("shard_000.json", side), ("any_name.json", other)):
        paths[name] = os.path.join(d, name)
        with open(paths[name], "w") as fh:
            json.dump(obj, fh)
    for name, obj in (("shard_000.json", side), ("any_name.json", other)):
        for active in (True, False):
            _same(wb.compliance(sidecar_path=paths[name], active=active),
                  wb.compliance(obj, active=active), "compliance %s %s" % (name, active))
    _same(wb.compliance(sidecar_path=paths["shard_000.json"]), wb.compliance(side), "known")
    assert wb.compliance(sidecar_path=paths["shard_000.json"])["state"] == "known"
    assert wb.compliance(sidecar_path=paths["any_name.json"])["ok"] is False
    for bad, text in (("list.json", "[1, 2]"), ("num.json", "3"), ("null.json", "null"),
                      ("broken.json", "{\"w_size\": "), ("empty.json", "")):
        with open(os.path.join(d, bad), "w") as fh:
            fh.write(text)
    with open(os.path.join(d, "latin.json"), "wb") as fh:
        fh.write(b"{\"a\": \"\xe9\"}")
    n_ref = 0
    for bad in ("list.json", "num.json", "null.json", "broken.json", "empty.json", "latin.json"):
        _refused(lambda: wb.compliance(sidecar_path=os.path.join(d, bad)), "sidecar")
        n_ref += 1
    _refused(lambda: wb.compliance(sidecar_path=os.path.join(d, "absent.json")), "sidecar")
    _refused(lambda: wb.compliance(sidecar_path=d), "sidecar")             # a folder
    _refused(lambda: wb.compliance(sidecar_path=3), "sidecar_path")
    _refused(lambda: wb.compliance(side, sidecar_path=paths["shard_000.json"]), "not both")
    n_ref += 4
    print("[T73b] %d histogram calls equal to block 67's on the values kde takes (2 excluded); "
          "compliance by path equal to sidecar= (2 files x active on/off); %d refusals"
          % (n, n_ref + 3))


def test_t74c_status():
    _need()
    import dataclasses
    from sbitool import analysis, panels, recordings
    f = _fixture()
    # (1) the spike-train recording (rates 13.3 .. 25 Hz, one per electrode): thresholds on two
    # of its rates (inclusive: those electrodes stay), electrode 0 below, 7 above, 3 by hand
    ts = _trains_engine()
    ts.open("trains_C")
    ref = dataclasses.replace(recordings.read(os.path.join(f["folder"], "trains_C.npz"),
                                              "spikeinterface", **copy.deepcopy(f["srt_opt"])),
                              name="trains_C")
    rates = panels.status(ref, {"mfr_threshold_hz": 0.0})["rate_hz"]
    lo, hi = rates[1], rates[6]
    ts.set_settings({"extraction": dict(EXTRACTION, mfr_threshold_hz=lo, mfr_max_hz=hi),
                     "excluded": [3]})
    s = ts.settings()
    ext, bu = s["extraction"], s["bursts"]
    st = ts.status()
    _same(st, panels.status(ref, ext, excluded=[3]), "status")
    assert st["scope"] == "whole" and st["span"] == [0.0, N_TRAINS / FS]
    assert st["status"] == {0: "below", 1: "ok", 2: "ok", 3: "hand", 4: "ok", 5: "ok", 6: "ok",
                            7: "above"}, st["status"]
    assert st["counts"] == {"ok": 5, "hand": 1, "below": 1, "above": 1}, st["counts"]
    nok = [0, 3, 7]
    g = panels.grid(ref)
    n = 0
    for (t0, t1) in ((None, None), (0.5, 2.25)):
        stats = panels.statistics(ref, t0, t1, bursts=bu)
        for stat in ("rate_hz", "burst_count", "isi_cv"):
            vals = {e: v[stat] for e, v in stats.items()}
            m = ts.map(stat, t0, t1, px_per_pitch=4)
            Mz = {e for e, (rr, cc) in g["cell"].items() if m["M"][rr, cc] == 0}
            undefined = {e for e, v in vals.items() if v is None or v != v}
            assert Mz == set(nok) | undefined, (sorted(Mz), nok, undefined)
            _same(_scoped(m, "whole"), panels.map(ref, vals, excluded=nok, px_per_pitch=4), "map")
            kept = [vals[e] for e in sorted(vals) if e not in nok]
            _same(_scoped(ts.kde(stat, t0, t1), "whole"), analysis.kde(kept), "kde")
            _same(_scoped(ts.histogram(stat, t0, t1, bins=5), "whole"),
                  analysis.histogram(kept, bins=5), "histogram")
            n += 3
        _same(ts.burst_sizes(t0, t1), panels.burst_sizes(ref, t0, t1, bursts=bu), "burst sizes")
        _same(ts.burst_sizes(t0, t1, electrodes=[1, 4]),
              panels.burst_sizes(ref, t0, t1, bursts=bu, electrodes=[1, 4]), "burst sizes e")
    _same(ts.boxes(["n"]), panels.boxes([ref], 0.0, ref.duration_s, ["n"], bursts=bu,
                                        excluded={"trains_C": nok}), "boxes trains")
    # (2) two raw recordings, each by its own status: rec_A's electrodes all at 3.0 Hz, rec_B's
    # at 3.6 Hz (the fixture plants as many spikes on each channel)
    _clear_store()
    wb = _engine()
    wb.open("rec_B")
    wb.open("rec_A")
    _settings_on(wb)
    _refused(lambda: wb.status(), "not detected")
    wb.set_settings({"excluded": [2]})
    wb.detect()
    wb.detect(name="rec_B")
    A, B = wb._open["rec_A"].whole, wb._open["rec_B"].whole
    bu = wb.settings()["bursts"]
    every = list(range(NC))
    n_box = 0
    for lo, hi, want_A, want_B in ((3.0, 3.0, "ok", "above"), (3.6, None, "below", "ok"),
                                   (0.1, None, "ok", "ok")):
        wb.set_settings({"extraction": {"mfr_threshold_hz": lo, "mfr_max_hz": hi}})
        ext = wb.settings()["extraction"]
        sa = wb.status()
        _same(sa, panels.status(A, ext, excluded=[2]), "status A")
        assert all(v == ("hand" if e == 2 else want_A) for e, v in sa["status"].items()), sa
        nok_A = _not_ok(A, ext, [2])
        nok_B = _not_ok(B, ext, [2])
        assert len(nok_B) == (NC if want_B != "ok" else 1), nok_B
        for pick in (None, [0, 1, 3], [2, 5], every, []):
            got = wb.boxes(["rate_hz", "n"], names=["rec_A", "rec_B"], t0=0.5, t1=3.5,
                           electrodes=pick)
            p = set(every) if pick is None else set(pick)
            refb = panels.boxes([A, B], 0.5, 3.5, ["rate_hz", "n"], bursts=bu,
                                excluded={"rec_A": sorted(set(nok_A) | (set(every) - p)),
                                          "rec_B": sorted(set(nok_B) | (set(every) - p))})
            _same(got, refb, "boxes %r %r" % ((lo, hi), pick))
            for row in got["stats"]["n"]["rows"]:
                nk = nok_A if row["recording"] == "rec_A" else nok_B
                assert set(row["values"]) == p - set(nk), (pick, row["values"])
            n_box += 1
    # an id a recording does not hold is ignored for it (rec_B's detection without electrode 7)
    ext = wb.settings()["extraction"]
    nok_A = _not_ok(A, ext, [2])
    o_B = wb._open["rec_B"]
    keep = [e for e in sorted(B.spikes) if e != 7]
    B7 = dataclasses.replace(B, spikes={e: B.spikes[e] for e in keep}, positions_um={
        e: B.positions_um[e] for e in keep} if B.positions_um else None, signal={
        "unit": B.signal["unit"], "noise_level": {e: B.signal["noise_level"][e] for e in keep},
        "amplitude": {e: B.signal["amplitude"][e] for e in keep}})
    assert B7.check() == [], B7.check()
    saved = (o_B.whole, o_B.ids)
    o_B.whole, o_B.ids = B7, keep
    try:
        got = wb.boxes(["n"], names=["rec_A", "rec_B"], t0=0.5, t1=2.0, electrodes=[7, 1])
        refb = panels.boxes([A, B7], 0.5, 2.0, ["n"], bursts=bu, excluded={
            "rec_A": sorted(set(nok_A) | (set(every) - {7, 1})),
            "rec_B": sorted(set(_not_ok(B7, ext, [2])) | (set(keep) - {7, 1}))})
        _same(got, refb, "boxes, an id rec_B lacks")
        assert [sorted(r["values"]) for r in got["stats"]["n"]["rows"]] == [[1, 7], [1]]
        _refused(lambda: wb.boxes(["n"], names=["rec_B"], t0=0.5, t1=2.0, electrodes=[7]),
                 "no recording named", "7")
    finally:
        o_B.whole, o_B.ids = saved
    _refused(lambda: wb.boxes(["n"], electrodes=[99]), "no recording named", "99")
    _refused(lambda: wb.boxes(["n"], electrodes=[True]), "integer")
    _refused(lambda: wb.boxes(["n"], electrodes=[1.0]), "integer")
    _refused(lambda: wb.boxes(["n"], electrodes="1"), "list")
    _refused(lambda: wb.boxes(["n"], electrodes=3), "list")
    # (3) only a preview in force: the status over the preview's span
    pv = _engine(use_store=False)
    pv.open("rec_A")
    _settings_on(pv)
    pv.set_settings({"excluded": [2], "extraction": {"mfr_threshold_hz": 1.0, "mfr_max_hz": 5.0}})
    pv.detect(0.5, 2.0)
    P_ = pv._open["rec_A"].preview
    ext = pv.settings()["extraction"]
    sp = pv.status()
    _same(sp, panels.status(P_, ext, excluded=[2], t0=0.5, t1=2.0), "preview status")
    assert sp["scope"] == "span" and sp["span"] == [0.5, 2.0]
    for e in sorted(P_.spikes):
        tt = P_.spikes[e] / FS
        assert sp["rate_hz"][e] == int(np.sum((tt >= 0.5) & (tt < 2.0))) / 1.5
    nok_P = sorted(e for e, v in sp["status"].items() if v != "ok")
    vals = {e: v["rate_hz"] for e, v in panels.statistics(P_, 0.5, 2.0, bursts=bu).items()}
    _same(_scoped(pv.map("rate_hz"), "span"), panels.map(P_, vals, excluded=nok_P), "map span")
    _same(_scoped(pv.kde("rate_hz", 1.0, 1.5), "span"),
          analysis.kde([v["rate_hz"] for e, v in panels.statistics(
              P_, 1.0, 1.5, bursts=bu).items() if e not in nok_P]), "kde span")
    print("[T74c] trains_C: status equal to block 70's (%s) with thresholds on two rates (%.4g, "
          "%.4g Hz, inclusive); M = 0 exactly at the electrodes not ok (and the undefined); %d "
          "map / kde / histogram calls, burst sizes and boxes equal to block 70 / 67 with that "
          "set, status_scope \"whole\"; rec_A / rec_B boxes by each one's own status under 3 "
          "threshold pairs x 5 selections (%d cases) equal to block 70, an id rec_B lacks "
          "ignored; 7 refusals; a preview's status over [0.5, 2.0) by hand, its map and kde "
          "scope \"span\"" % (st["counts"], rates[1], rates[6], n, n_box))


def test_t86c_stages():
    _need()
    from sbitool import analysis, cache as CA, workbench as WB
    from sbitool.recordings import si
    _clear_store()
    wb = _engine()
    wb.open("rec_A")
    _settings_on(wb)
    wb.detect()
    raw = wb._open["rec_A"].raw
    cols = analysis.view_columns(40000, FS, 0.7, 1.9, 60)
    k0, k1 = int(cols[:, 0].min()), int(cols[:, 1].max())
    for k, stage in enumerate(("raw", "filtered", "referenced")):
        tr = si.preprocess(raw, STEPS[:k]).get_traces(segment_index=0, start_frame=k0,
                                                      end_frame=k1, return_in_uV=True)
        mn, mx = _view_loops(tr, k0, cols)
        v = wb.raw_view(0.7, 1.9, 60, stage=stage)
        assert np.array_equal(v["min"], mn) and np.array_equal(v["max"], mx), stage
        assert (v["noise_level"] is None) == (v["threshold"] is None) == (k < 2), stage
    _same(v, wb.raw_view(0.7, 1.9, 60), "the whole chain")
    old = wb.raw_view(0.7, 1.9, 60, processed=False)
    _same({n: old[n] for n in ("min", "max")},
          {n: wb.raw_view(0.7, 1.9, 60, stage="raw")[n] for n in ("min", "max")}, "raw")
    assert old["threshold"] == v["threshold"]          # block 68's call: as before
    # by the envelope: the three stores' keys are block 68's form with the stage's steps
    limit = WB.MAX_VIEW_VALUES
    WB.MAX_VIEW_VALUES = 10
    try:
        env = [wb.raw_view(0.7, 1.9, 60, stage=s) for s in WB.STAGE_STEPS]
        _same(wb.raw_view(0.7, 1.9, 60), env[2], "envelope of the whole chain")
    finally:
        WB.MAX_VIEW_VALUES = limit
    assert not any(e["exact"] for e in env)
    assert set(wb._open["rec_A"].env) == {
        CA.key("envelope", {"preprocessing": s, "n_cols": 8192}) for s in (None, STEPS[:1], STEPS)}
    n = 0
    wb.set_settings({"preprocessing": [CAR_ROW]})
    _refused(lambda: wb.raw_view(0.0, 1.0, 5, stage="filtered"),
             "stage 'filtered': the settings have no bandpass_filter")
    wb.set_settings({"preprocessing": None})
    wb.detect()
    for s in ("filtered", "referenced", "other", 3):
        _refused(lambda: wb.raw_view(0.0, 1.0, 5, stage=s), "stage")
        n += 1
    assert wb.raw_view(0.0, 1.0, 5, stage="raw")["threshold"] is not None   # raw = the chain
    print("[T86c] the three stages equal plain loops on get_traces; the threshold on the whole "
          "chain only; three envelopes keyed by their steps; %d refusals" % (n + 1))


def test_t86e_project_store():
    _need()
    from sbitool import project as P, workbench as WB
    from sbitool.recordings import si
    _clear_store()
    f = _fixture()
    prj = P.create(_tmpdir("prj"), "prj")

    def engine(label):
        wb = WB.Workbench(f["folder"], "spikeinterface", pattern="rec_*",
                          options=dict(f["raw_opt"]), project=prj, label=label)
        wb.open("rec_A")
        _settings_on(wb)
        return wb
    for kw in ({"project": prj}, {"label": "b1"}):
        _refused(lambda: WB.Workbench(f["folder"], "spikeinterface", pattern="rec_*",
                                      options=dict(f["raw_opt"]), **kw), "project", "label")
    one = engine("b1")
    ext = one.configuration(need_detection=False)
    side = {"w_size": 0.02, "W": 25}
    known = one.compliance(side, need_detection=False)
    _refused(one.configuration, "not detected")
    _refused(lambda: one.compliance(side), "not detected")
    _refused(one.detection, "not detected")
    one.detect()
    _same(one.configuration(), ext, "configuration")
    _same(one.compliance(side), known, "compliance")
    assert not os.path.exists(os.path.join(f["folder"], "sbitool_cache"))
    d = os.path.join(prj.folder, "processed", "%s", "rec_A")
    assert len(os.listdir(d % "b1")) == 2
    arrays, meta = one.detection()
    assert sorted(arrays) == ["amplitude", "counts", "electrodes", "noise_level", "samples"]
    orig = si.from_recording

    def boom(*a, **k):
        raise AssertionError("a detection was run")
    si.from_recording = boom
    try:
        two = engine("b2")
        assert two.describe()["detected"]["scope"] is None
        assert two.adopt_detection("rec_A", arrays, meta) is True
        for wb in (two, engine("b2")):           # in force, then read from the store
            assert wb.state()["steps"][0]["saved"] is True
            _same(wb.detection(), (arrays, meta), "detection")
            _same(wb.statistics(), one.statistics(), "statistics")
        other = dict(arrays, electrodes=arrays["electrodes"] + 1)
        short = dict(arrays, amplitude=arrays["amplitude"][:-1])
        three = engine("b3")
        assert three.adopt_detection("rec_A", other, meta) is False
        assert three.adopt_detection("rec_A", short, meta) is False
        assert three.describe()["detected"]["scope"] is None
        assert not os.path.exists(d % "b3")
        _refused(lambda: three.adopt_detection("rec_B", arrays, meta), "not open")
        _refused(lambda: three.adopt_detection("rec_A", {}, meta), "arrays")
    finally:
        si.from_recording = orig
    ts = _trains_engine()
    ts.open("trains_C")
    a, m = ts.detection()
    assert sorted(a) == ["counts", "electrodes", "samples"] and m["unit"] is None
    assert np.array_equal(a["samples"], np.concatenate([f["trains"][e] for e in range(NC)]))
    _refused(lambda: ts.adopt_detection("trains_C", arrays, meta), "spike trains")
    print("[T86e] the store at processed/<label>/rec_A; a detection of %d spikes adopted without "
          "detecting, stored, read back; other electrodes and a short array refused (False)"
          % arrays["samples"].size)


CHECKS = [("test_t68a_listing_open", test_t68a_listing_open),
          ("test_t68b_raw_view", test_t68b_raw_view),
          ("test_t68c_detect", test_t68c_detect),
          ("test_t68d_store", test_t68d_store),
          ("test_t68e_settings", test_t68e_settings),
          ("test_t68f_panels", test_t68f_panels),
          ("test_t68g_spike_trains", test_t68g_spike_trains),
          ("test_t68h_state", test_t68h_state),
          ("test_t73b_histogram_sidecar", test_t73b_histogram_sidecar),
          ("test_t74c_status", test_t74c_status),
          ("test_t86c_stages", test_t86c_stages),
          ("test_t86e_project_store", test_t86e_project_store)]


def main():
    rows, bad = [], 0
    t0 = time.time()
    only = set(sys.argv[1:])
    try:
        for name, fn in CHECKS:
            if only and name not in only:
                continue
            t1 = time.time()
            try:
                fn()
                rows.append((name, "PASS", "", time.time() - t1))
            except NotImplementedError as exc:
                bad += 1
                rows.append((name, "TODO", str(exc), time.time() - t1))
            except unittest.SkipTest as exc:
                rows.append((name, "SKIP", str(exc), time.time() - t1))
            except AssertionError as exc:
                bad += 1
                rows.append((name, "FAIL", str(exc)[:3000], time.time() - t1))
            except Exception:
                bad += 1
                rows.append((name, "ERROR", traceback.format_exc()[-3000:], time.time() - t1))
    finally:
        _cleanup()
    print("| check | result | seconds |")
    print("|---|---|---|")
    for name, res, msg, dt in rows:
        print("| %s | %s | %.1f |" % (name, res, dt))
    for name, res, msg, dt in rows:
        if msg:
            print("\n== %s: %s\n%s" % (name, res, msg))
    print("\n%d of %d checks pass in %.0f s" % (sum(1 for r in rows if r[1] == "PASS"), len(rows),
                                               time.time() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
