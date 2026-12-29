#!/usr/bin/env python3
"""Smoke test of block 86: the Processing engine (sbitool/processing.py;
specs/SPEC.md, "Block 86", checks T86*). T86c (the view's stages), the
project's store and adopt_detection on the workbench alone are in
test_smoke_tool_workbench.py, T86d (the bin rules) in test_smoke_tool_analysis.py.

Fixture: temporary projects (block 80) over the synthetic recordings of
test_smoke_tool_workbench.py (two rows of four channels, planted spikes and
bursts, a sine common to each row): "rec_A" (4 s, gains 0.5), "rec_B" (2.5 s, no
gains), "rec_1row" (five channels, the second row of ONE channel), and the
spike trains "trains_C.npz". Two subregions of 3 electrodes, W = 32 bins of
0.02 s. Every comparison is exact (bit for bit): no tolerance is used.

Checks
    test_layout             the steps' ids, names, needs and keys as the entry's table;
                            every key of the section but the fixed ones is in a step
    test_t86a_steps         every step's arrays and summary on rec_A equal to blocks 70 / 67
                            called directly on si.read's Recording, the density curve too
    test_t86a_given         the eight steps on spike trains (given)
    test_t86b_preprocessing the two steps in win's extraction; "off" and "none": absent
    test_t86c_view          view's three stages against get_traces of the chain reduced by
                            plain loops; thresholds only for the whole chain; the refusal
    test_t86c_low_rate      a recording at 6 kHz, whose Nyquist frequency the default band
                            reaches: the raw stage is shown, the others are refused under
                            Filtering's name, problems names the band once
    test_t86e_labels        two labels holding a same-named recording: two records, two stores
    test_t86f_stale         a changed threshold, a changed burst key, a changed bin rule
    test_t86g_refusals      each refusal's exact name, line and key, from run and from
                            problems; an excluded id absent is ignored and named; a
                            recording of the source that refuses the settings does not stop
                            another one
    test_t86g_advice        the dead time under one sample: one named refusal, from problems
                            and from Detection; the windows' advice; compliance against a
                            simulations source
    test_te1_exclusions     block E1: a recording's own electrodes and discarded subregions, in
                            the records and in problems; empty lists give the same bits
    test_te1_stale          block E1: a list of one recording leaves another one's steps done
    test_te1_old            block E1: records without the two keys are done with empty lists
    test_te1_dynamics       block E1: Neuronal dynamics' view of Processing's steps with a
                            recording's own list in force: done, and done after another's changes
    test_t86h_adopt         det computed in another project is loaded and used: win and
                            stats run with the detection patched to raise
    test_t86i_cancel        cancel before and after detect writes no record; nothing is
                            written outside the project

Run
    PYTHONDONTWRITEBYTECODE=1 SBIX_CLONE=/path/to/Sbi-extractor \\
        python3 sbitool/tests/test_smoke_tool_processing.py [check ...]
        Without the extractor's checkout the checks that run win SKIP. Prints a
        PASS / FAIL / ERROR / SKIP table, then the full message of every
        failure. Exit 1 if any check failed or errored.

Pure ASCII, LF only.
"""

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

from sbitool import analysis, bursts as BU, panels, problems as PB, processing as PR
from sbitool import project as P, results as R, stepping as S, toolconfig as T, windows as WIN
from sbitool.tests import test_smoke_tool_workbench as TW

SEED = 20261222
_TMP = []
_DATA = {}
X = "processing.extraction."
B = "processing.bursts."
THR = X + "detection.detect_threshold"
SETTINGS = {X + "n_subsets": 2, X + "electrodes_per_subset": 3,
            "processing.windows.window_bins": 32}
ORDER = ("filt", "ref", "det", "win", "rates", "bursts", "stats", "hist")
RAW_OPT = {"reader": "binaryfolder"}
_same = TW._same


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _need(extractor=False):
    try:
        import spikeinterface  # noqa: F401
        import probeinterface  # noqa: F401
    except ImportError:
        raise unittest.SkipTest("spikeinterface / probeinterface not installed")
    if extractor and not os.environ.get("SBIX_CLONE"):
        raise unittest.SkipTest("SBIX_CLONE not set (the extractor's checkout: win and after)")


def _data():
    """The recordings' folder (built once)."""
    if _DATA:
        return _DATA["folder"]
    import probeinterface
    from spikeinterface.core import NumpyRecording, NumpySorting, NpzSortingExtractor
    rng = np.random.default_rng(SEED)
    folder = _tmpdir("procdata")
    pos1 = TW.POS[:5]
    for name, dur, gain, n_ch in (("rec_A", 4.0, 0.5, 8), ("rec_B", 2.5, None, 8),
                                  ("rec_1row", 2.5, None, 5)):
        rec = NumpyRecording([TW._signal(rng, int(dur * TW.FS))[:, :n_ch]],
                             sampling_frequency=TW.FS, channel_ids=np.arange(n_ch))
        if gain is not None:
            rec.set_channel_gains(gain)
            rec.set_channel_offsets(0.0)
        probe = TW._probe()
        if n_ch == 5:
            probe = probeinterface.Probe(ndim=2, si_units="um")
            probe.set_contacts(positions=pos1, shapes="circle", shape_params={"radius": 5})
            probe.set_device_channel_indices(np.arange(n_ch))
        rec.set_probe(probe)
        rec.save(folder=os.path.join(folder, name), n_jobs=1, progress_bar=False, verbose=False)
    trains = {e: np.sort(rng.choice(np.arange(100, TW.N_TRAINS - 100), size=40 + 5 * e,
                                    replace=False)).astype(np.int64) for e in range(8)}
    NpzSortingExtractor.write_sorting(
        NumpySorting.from_unit_dict([trains], sampling_frequency=TW.FS),
        os.path.join(folder, "trains_C.npz"))
    _DATA.update(folder=folder, trains=trains)
    return folder


def _project(tag, sources=(("batch1", "rec_[AB]"),), settings=SETTINGS, folder=None):
    prj = P.create(_tmpdir(tag), "prj")
    for label, pattern in sources:
        opt = RAW_OPT
        if pattern.startswith("trains"):
            opt = {"reader": "npz", "n_samples": TW.N_TRAINS,
                   "positions_um": {str(e): [float(v) for v in TW.POS[e]] for e in range(8)}}
        prj.add_source("recordings", folder or _data(), label=label, adapter="spikeinterface",
                       pattern=pattern, options=opt)
    for k, v in settings.items():
        T.set_value(prj, k, v)
    return prj


def _reference(cfg):
    """(Recording, extraction, burst parameters) of rec_A by blocks 43 and 70 alone."""
    from sbitool import recordings
    s = T.processing_settings(cfg)
    rec = recordings.read(os.path.join(_data(), "rec_A"), "spikeinterface", name="rec_A",
                          detection=s["detection"], preprocessing=s["preprocessing"], **RAW_OPT)
    ext = panels.configuration(rec, {"detection": s["detection"], "extraction": dict(
        s["extraction"], preprocessing=s["preprocessing"])})
    return rec, ext, s["bursts"]


def _run_all(engine, subject, steps=ORDER):
    for s in steps:
        rec = engine.run(subject, s)
        assert rec["step"] == s and rec["layout"] == "processing" and "arrays" not in rec
    return {s: engine.read(subject, s) for s in steps}


def _raised(cls, fn, name=None, line=None, key=None):
    try:
        fn()
    except cls as exc:
        for got, want in ((exc.name, name), (exc.line, line), (exc.key, key)):
            assert want is None or got == want, "%r, expected %r" % (got, want)
        return exc
    raise AssertionError("not refused (expected %s: %s)" % (cls.__name__, line))


def _files(folder):
    out = {}
    for dp, _dn, fn in os.walk(folder):
        for f in fn:
            st = os.stat(os.path.join(dp, f))
            out[os.path.relpath(os.path.join(dp, f), folder)] = (st.st_size, st.st_mtime_ns)
    return out


def _floats(values):
    return np.array([np.nan if v is None else v for v in values], dtype=np.float64)


# ------------------------------------------------------------ checks

def test_layout():
    L = PR.LAYOUT
    assert (L.layout, L.name) == ("processing", "Processing") and L.upstream is None
    five = tuple(B + k for k in BU.DEFAULTS)
    pre = X + "preprocessing."
    want = (("filt", "Filtering", None, {pre + "bandpass_filter",
                                         pre + "bandpass_filter.filter_order"}),
            ("ref", "Referencing", "filt", {pre + "common_reference.operator",
                                            pre + "common_reference.by"}),
            ("det", "Detection", "ref", {THR, X + "detection.exclude_sweep_ms"}),
            ("win", "Subregions and windows", "det",
             {X + k for k in ("mfr_threshold_hz", "mfr_max_hz", "n_subsets",
                              "electrodes_per_subset", "w_size_s", "gaussian_window_s")}
             | {"processing.excluded_electrodes", T.EXCLUDED_HERE, T.DROPPED_HERE,
                "processing.windows.window_bins"}),
            ("rates", "Map", "win", set()), ("bursts", "Bursts", "win", set(five)),
            ("stats", "Statistics", "win", set(five)),
            ("hist", "Histograms", "win", {"processing.histograms.bins",
                                           "processing.histograms.kde_factor"} | set(five)))
    got = tuple((s.id, s.name, s.needs, set(s.keys)) for s in L.steps)
    assert got == tuple((i, n, () if d is None else (("processing", d),), k)
                        for i, n, d, k in want), got
    fixed = {k for k in T.keys("processing") if T.row(k)["fixed"]}
    assert set().union(*(s.keys for s in L.steps)) == set(T.keys("processing")) - fixed
    print("[T86] 8 steps with the entry's names, needs and keys; %d keys in all, the %d fixed "
          "ones in none" % (len(T.keys("processing")) - len(fixed), len(fixed)))


def test_t86a_steps():
    _need(True)
    prj = _project("t86a", settings=dict(SETTINGS, **{"processing.histograms.kde_factor": 0.8,
                                                      "processing.excluded_electrodes": [6]}))
    subj, eng, seen = "batch1/rec_A", PR.Processing(prj), []
    eng.run(subj, "filt")
    eng.run(subj, "ref")
    eng.run(subj, "det", progress=seen.append)
    assert [r["operation"] for r in seen] == ["detect", "detect"], seen
    got = _run_all(eng, subj)
    cfg = T.read(prj)
    rec, ext, bu = _reference(cfg)
    ids = list(range(8))
    e8 = np.arange(8, dtype=np.int64)
    a = {s: got[s]["arrays"] for s in ORDER}
    m = {s: got[s]["summary"] for s in ORDER}
    assert all(m[s]["rec"] == subj for s in ORDER)
    # filt, ref
    assert a["filt"] == {} and a["ref"] == {}
    assert m["filt"] == {"rec": subj, "kind": "raw", "given": False, "band": [300.0, 3000.0],
                         "filter_order": 2}, m["filt"]
    assert (m["ref"]["operator"], m["ref"]["by"], m["ref"]["given"]) == ("median", "probe_row",
                                                                         False)
    assert [c["name"] for c in m["ref"]["chain"]] == ["bandpass_filter", "common_reference"]
    # det
    noise = np.array([rec.signal["noise_level"][e] for e in ids], dtype=np.float64)
    _same(a["det"], {
        "electrodes": e8, "counts": np.array([rec.spikes[e].size for e in ids], dtype=np.int64),
        "samples": np.concatenate([rec.spikes[e] for e in ids]),
        "amplitude": np.concatenate([rec.signal["amplitude"][e] for e in ids]),
        "noise_level": noise, "threshold": -5.0 * noise}, "det")
    d = m["det"]
    assert (d["unit"], d["kind"], d["given"]) == ("uV", "raw", False) and d["fs_hz"] == TW.FS
    assert (d["n_samples"], d["T_rec_s"], d["sweep_samples"]) == (40000, 4.0, 10)
    assert d["n_spikes"] == a["det"]["samples"].size > 50
    assert d["positions_um"]["5"] == [60.0, 60.0] and d["grid"]["cell"]["5"] == [1, 1]
    assert d["source"]["detection"] == T.processing_settings(cfg)["detection"]
    # win
    st = panels.status(rec, ext, excluded=[6])
    tr = panels.trace(rec, ext, excluded=[6])
    wb = panels.window_bands(4.0, 0.02, 32)
    _same(a["win"], {
        "electrodes": e8,
        "status": np.array([panels.STATUSES.index(st["status"][e]) for e in ids], dtype=np.int8),
        "rate_hz": np.array([st["rate_hz"][e] for e in ids]),
        "sub_center": np.array([s["center"] for s in tr["regions"]], dtype=np.int64),
        "sub_members": np.array([s["members"] for s in tr["regions"]], dtype=np.int64),
        "traces": tr["x"], "window_start": np.arange(6, dtype=np.int64) * 32,
        "window_bands": wb["bands"]}, "win")
    w = m["win"]
    assert a["win"]["traces"].shape == (2, 200) and a["win"]["traces"].dtype == np.float32
    assert w["counts"] == st["counts"] and st["counts"]["hand"] == 1
    assert (w["C"], w["n_none"], w["K"], w["dt_s"], w["W"], w["n_windows"]) == (2, 2, 200, 0.02,
                                                                                32, 6)
    assert w["window_s"] == wb["window_s"] and w["excluded_absent"] == []
    _same(w["extraction"], ext, "extraction")
    # rates, bursts
    s8 = panels.statistics(rec, bursts=bu)
    _same(a["rates"], dict({"electrodes": e8}, **{
        k: _floats(s8[e][k] for e in ids) for k in ("n", "rate_hz", "isi_cv", "mean_isi_s")}),
        "rates")
    bt, bs = panels.bursts(rec, bursts=bu), panels.burst_sizes(rec, bursts=bu)
    _same(a["bursts"], {
        "electrodes": e8, "burst_counts": np.array([len(bt[e]) for e in ids], dtype=np.int64),
        "burst_times": np.concatenate([bt[e] for e in ids]),
        "burst_sizes": np.concatenate([bs[e] for e in ids]),
        "burst_rate_per_min": _floats(s8[e]["burst_rate_per_min"] for e in ids),
        "burst_spike_fraction": _floats(s8[e]["burst_spike_fraction"] for e in ids)}, "bursts")
    assert m["bursts"]["total"] == len(a["bursts"]["burst_times"]) >= 7
    # stats, hist
    ok = [e for e in ids if st["status"][e] == "ok"]
    assert 6 not in ok and PR.STATS == ("n", "rate_hz", "isi_cv", "mean_isi_s",
                                        "burst_rate_per_min", "burst_spike_fraction",
                                        "burst_count")
    vals = {k: _floats(s8[e][k] for e in ok) for k in PR.STATS}
    _same(a["stats"], {"ok_electrodes": np.array(ok, dtype=np.int64),
                       "values": np.stack([vals[k] for k in PR.STATS])}, "stats")
    want = {}
    for k in PR.STATS:
        b = analysis.box(vals[k])
        v = vals[k][~np.isnan(vals[k])]
        assert m["stats"]["box"][k] == {
            "n": v.size, "q1": b["q1"], "med": b["med"], "q3": b["q3"], "whislo": b["whislo"],
            "whishi": b["whishi"], "min": v.min(), "max": v.max(),
            "n_fliers": b["fliers"].size}, k
        edges = np.histogram_bin_edges(v, bins="sturges")
        want["counts_" + k] = np.histogram(v, bins=edges)[0].astype(np.int64)
        want["edges_" + k] = edges
        width, kd = float(edges[1] - edges[0]), analysis.kde(v, 0.8, 121)
        if kd is not None:
            want["kde_x_" + k], want["kde_y_" + k] = kd["xs"], kd["f"] * v.size * width
        assert m["hist"]["per"][k] == {"n": v.size, "w": width, "med": b["med"],
                                       "kde_h": None if kd is None else kd["h"]}, k
    _same(a["hist"], want, "hist")
    assert m["hist"]["rule"] == "sturges" and "kde_y_rate_hz" in want
    assert set(s["state"] for s in PR.states(prj, subj).values()) == {"done"}
    # the module's LAYOUT (what block 91 runs) gives the same record
    S.run(PR.LAYOUT, prj, subj, "hist", route="hpc")
    again = PR.read(prj, subj, "hist")
    assert again["route"] == "hpc" and again["summary"] == m["hist"]
    _same(again["arrays"], a["hist"], "hist again")
    print("[T86a] rec_A: %d spikes, status %s, traces %s, %d windows, %d bursts, %d analysed, %d "
          "arrays of hist: the eight records equal blocks 70 / 67 called directly, bit for bit"
          % (d["n_spikes"], w["counts"], a["win"]["traces"].shape, w["n_windows"],
             m["bursts"]["total"], len(ok), len(want)))


def test_t86a_given():
    _need(True)
    prj = _project("t86g", (("trains", "trains_*.npz"),))
    got = _run_all(PR.Processing(prj), "trains/trains_C")
    m = {s: got[s]["summary"] for s in ORDER}
    assert m["filt"] == {"rec": "trains/trains_C", "kind": "spikes", "given": True, "band": None,
                         "filter_order": None}
    assert m["ref"] == {"rec": "trains/trains_C", "given": True, "operator": None, "by": None,
                        "chain": []}
    a, d = got["det"]["arrays"], m["det"]
    assert set(a) == {"electrodes", "counts", "samples"}
    assert np.array_equal(a["samples"], np.concatenate([_DATA["trains"][e] for e in range(8)]))
    assert (d["unit"], d["sweep_samples"], d["T_rec_s"], d["kind"]) == (None, None, 3.0, "spikes")
    assert "preprocessing" not in m["win"]["extraction"]
    assert m["win"]["extraction"]["detection"] is None
    assert got["rates"]["arrays"]["n"].tolist() == [40.0 + 5 * e for e in range(8)]
    _raised(PR.ProcessingRefused, lambda: PR.view(prj, "trains/trains_C", 0.0, 1.0, 5),
            name="Raw view")
    assert PR.problems(prj, "trains/trains_C") == []
    # a file that changes on disk: the engine that kept it open reads it again
    from spikeinterface.core import NumpySorting, NpzSortingExtractor
    folder = _tmpdir("trains")
    path = os.path.join(folder, "trains_C.npz")
    shutil.copy(os.path.join(_data(), "trains_C.npz"), path)
    two = _project("t86g2", (("trains", "trains_*.npz"),), folder=folder)
    eng = PR.Processing(two)
    _run_all(eng, "trains/trains_C", ORDER[:3])
    os.remove(path)
    NpzSortingExtractor.write_sorting(NumpySorting.from_unit_dict(
        [{e: v[:10] for e, v in _DATA["trains"].items()}], sampling_frequency=TW.FS), path)
    assert eng.states("trains/trains_C")["det"]["state"] == "stale"
    new = _run_all(eng, "trains/trains_C", ORDER[:3])["det"]["arrays"]
    assert new["counts"].tolist() == [10] * 8, new["counts"]
    print("[T86a] the eight steps on spike trains: given, no amplitude, detection None; a file "
          "changed on disk is stale and read again")


def test_t86b_preprocessing():
    _need(True)
    prj = _project("t86b", settings=dict(SETTINGS, **{
        X + "mfr_threshold_hz": 0.0,        # the unfiltered sines leave no spike
        X + "preprocessing.bandpass_filter": "off",
        X + "preprocessing.common_reference.operator": "none"}))
    subj = "batch1/rec_A"
    eng = PR.Processing(prj)
    off = _run_all(eng, subj, ORDER[:4])
    assert "preprocessing" not in off["win"]["summary"]["extraction"]
    assert off["filt"]["summary"]["band"] is None and off["ref"]["summary"]["chain"] == []
    T.set_value(prj, X + "preprocessing.bandpass_filter", "300-3000")
    T.set_value(prj, X + "preprocessing.common_reference.operator", "median")
    on = _run_all(eng, subj, ORDER[:4])["win"]["summary"]["extraction"]
    assert on["preprocessing"] == [
        {"name": "bandpass_filter", "params": {"freq_min": 300.0, "freq_max": 3000.0,
                                               "filter_order": 2}},
        {"name": "common_reference", "params": {"operator": "median", "by": "probe_row"}}], on
    print("[T86b] win's extraction holds the band-pass (order 2) and the median by probe row; "
          "with off and none the key is absent")


def test_t86c_view():
    _need()
    from sbitool.recordings import si
    prj = _project("t86c")
    subj, eng = "batch1/rec_A", PR.Processing(prj)
    steps = T.processing_settings(T.read(prj))["preprocessing"]
    raw = si.open_raw(os.path.join(_data(), "rec_A"), "binaryfolder")
    cols = analysis.view_columns(40000, TW.FS, 1.0, 1.3, 40)
    k0, k1 = int(cols[:, 0].min()), int(cols[:, 1].max())
    for done in (False, True):
        for k, stage in enumerate(("raw", "filtered", "referenced")):
            v = eng.view(subj, 1.0, 1.3, 40, electrodes=[1, 6], stage=stage)
            tr = si.preprocess(raw, steps[:k]).get_traces(
                segment_index=0, start_frame=k0, end_frame=k1, channel_ids=[1, 6],
                return_in_uV=True)
            mn, mx = TW._view_loops(tr, k0, cols)
            assert np.array_equal(v["min"], mn) and np.array_equal(v["max"], mx), stage
            assert (v["threshold"] is not None) == (done and k == 2), (stage, done)
        if not done:
            assert eng.view(subj, 1.0, 1.3, 40)["electrodes"] == list(range(8))
            det = _run_all(eng, subj, ORDER[:3])["det"]["arrays"]
            # a new engine whose store is gone reads the threshold from the record
            shutil.rmtree(os.path.join(prj.folder, "processed", "batch1"))
            eng = PR.Processing(prj)
    assert v["threshold"] == {1: det["threshold"][1], 6: det["threshold"][6]}
    T.set_value(prj, X + "preprocessing.bandpass_filter", "off")
    _raised(PR.ProcessingRefused, lambda: eng.view(subj, 0.0, 1.0, 5, stage="filtered"),
            "Filtering", "stage 'filtered': the settings have no bandpass_filter")
    assert eng.metadata(subj)["recording"]["n_channels"] == 8
    print("[T86c] the three stages equal get_traces of the chain's first 0, 1, 2 steps by plain "
          "loops; the threshold on the whole chain only, from the record when the store is gone")


def test_t86c_low_rate():
    _need()
    from spikeinterface.core import NumpyRecording
    folder, x = _tmpdir("low"), TW._signal(np.random.default_rng(SEED + 1), 25000)
    rec = NumpyRecording([x], sampling_frequency=6000.0, channel_ids=np.arange(8))
    rec.set_probe(TW._probe())
    rec.save(folder=os.path.join(folder, "rec_low"), n_jobs=1, progress_bar=False, verbose=False)
    prj = _project("t86low", (("low", "rec_*"),), folder=folder)
    subj, eng = "low/rec_low", PR.Processing(prj)
    mn, mx = TW._view_loops(x[600:1200], 600, analysis.view_columns(25000, 6000.0, 0.1, 0.2, 20))
    for _turn in range(2):          # before and after the refusals of the other stages
        v = eng.view(subj, 0.1, 0.2, 20, stage="raw")
        assert np.array_equal(v["min"], mn) and np.array_equal(v["max"], mx)
        assert v["threshold"] is None and v["noise_level"] is None
        for stage in ("filtered", "referenced", None):
            exc = _raised(PR.ProcessingRefused,
                          lambda: eng.view(subj, 0.1, 0.2, 20, stage=stage), "Filtering")
            assert "Nyquist" in exc.line, exc.line
    p, = eng.problems(subj)
    assert (p["name"], p["severity"], p["line"]) == ("Filtering", "refuse", exc.line), p
    print("[T86c] at 6 kHz with the band 300-3000: the raw stage equals the signal, the others "
          "are refused under Filtering, problems names it once")


def test_t86e_labels():
    _need()
    other = _tmpdir("batch2")
    shutil.copytree(os.path.join(_data(), "rec_B"), os.path.join(other, "rec_A"))
    prj = _project("t86e")
    prj.add_source("recordings", other, label="batch2", adapter="spikeinterface",
                   pattern="rec_*", options=RAW_OPT)
    eng = PR.Processing(prj)
    one = _run_all(eng, "batch1/rec_A", ORDER[:3])["det"]
    two = _run_all(eng, "batch2/rec_A", ORDER[:3])["det"]
    assert one["path"] != two["path"] and one["inputs"] != two["inputs"]
    assert (one["summary"]["n_samples"], two["summary"]["n_samples"]) == (40000, 25000)
    for label in ("batch1", "batch2"):
        d = os.path.join(prj.folder, "processed", label, "rec_A")
        assert sorted(f[:6] for f in os.listdir(d)) == ["spikes", "spikes"], os.listdir(d)
    print("[T86e] batch1/rec_A and batch2/rec_A: two records, two stores processed/<label>/rec_A")


def test_t86f_stale():
    _need(True)
    prj = _project("t86f")
    subj, eng = "batch1/rec_A", PR.Processing(prj)
    _run_all(eng, subj)

    def stale():
        st = eng.states(subj)
        assert set(s["state"] for s in st.values()) <= {"done", "stale"}
        return [s for s in ORDER if st[s]["state"] == "stale"]
    assert stale() == []
    for key, new, want in ((THR, 6.0, ["det", "win", "rates", "bursts", "stats", "hist"]),
                           (B + "min_spikes", 4, ["bursts", "stats", "hist"]),
                           ("processing.histograms.bins", "fd", ["hist"]),
                           ("processing.windows.window_bins", 48,
                            ["win", "rates", "bursts", "stats", "hist"]),
                           (X + "preprocessing.bandpass_filter", "off", list(ORDER))):
        old = T.read(prj)[key]
        T.set_value(prj, key, new)
        assert stale() == want, (key, stale())
        T.set_value(prj, key, old)
        assert stale() == []
    T.set_value(prj, THR, 6.0)
    _raised(S.StepRefused, lambda: eng.run(subj, "win"), "Subregions and windows",
            "Processing, Detection: stale (%s: ran with 5.0, now 6.0)" % THR)
    print("[T86f] five changed keys make exactly the steps after them stale; a stale need refused")


def test_t86g_refusals():
    _need(True)
    prj = _project("t86r", (("batch1", "rec_*"),))
    subj, eng = "batch1/rec_A", PR.Processing(prj)
    _raised(PR.ProcessingRefused, lambda: eng.run("batch1/nope", "filt"), "Unknown recording",
            "batch1/nope is not in the project's sources")
    assert [p["name"] for p in eng.problems("elsewhere/x")] == ["Unknown recording"]
    three = {X + "n_subsets": 5, X + "electrodes_per_subset": 3}
    assert eng.problems(subj, params=three) == []          # the partition needs Detection
    _raised(S.StepRefused, lambda: eng.run(subj, "win"), line="Processing, Detection: not run")
    _run_all(eng, subj, ORDER[:3])
    # the partition: the largest C' < C that succeeds, by calling windows.subregions
    rec, ext, _bu = _reference(T.read(prj))
    n_part = 0
    for C, n_e, hand in ((5, 3, []), (3, 4, []), (2, 8, []), (9, 9, []), (3, 2, [0, 1, 4, 5])):
        made = 0
        for c in range(1, C):
            try:
                WIN.subregions(rec, dict(ext, n_subsets=c, electrodes_per_subset=n_e),
                               exclude=hand)
                made = c
            except WIN.WindowsError:
                pass
        par = {X + "n_subsets": C, X + "electrodes_per_subset": n_e,
               "processing.excluded_electrodes": hand}
        line = "%d of %d subregions of %d electrodes" % (made, C, n_e)
        exc = _raised(PR.ProcessingRefused, lambda: eng.run(subj, "win", params=par),
                      "The subregions cannot be formed", line, X + "n_subsets")
        assert eng.problems(subj, params=par) == [exc.as_problem()], (C, n_e)
        assert exc.values == {"made": made, "wanted": C, "electrodes": n_e}, exc.values
        n_part += made > 0
    assert 0 < n_part < 5, n_part              # both kinds of `made` were met
    W = {"processing.windows.window_bins": 1024}
    exc = _raised(PR.ProcessingRefused, lambda: eng.run(subj, "win", params=W),
                  "No window fits the recording", "W = 1024 bins, the recording has 200",
                  "processing.windows.window_bins")
    assert eng.problems(subj, params=W) == [exc.as_problem()]
    assert exc.values == {"W": 1024, "K": 200}
    ab = {B + "max_begin_isi_s": 0.4}
    exc = _raised(PR.ProcessingRefused, lambda: eng.run(subj, "bursts", params=ab),
                  "Burst thresholds out of order", "a > b", B + "max_begin_isi_s")
    assert [p["line"] for p in exc.problems] == ["a > b"]
    assert exc.values == {"a": 0.4, "b": 0.3} == exc.problems[0]["values"]
    got = [p["name"] for p in eng.problems(subj, params=dict(ab, **W))]
    assert got == ["No window fits the recording", "Burst thresholds out of order"], got
    bad = {THR: 99.0}
    _raised(T.ConfigRefused, lambda: eng.run(subj, "det", params=bad), "Configuration", key=THR)
    assert [p["key"] for p in eng.problems(subj, params=dict(bad, **ab))] == [
        THR, B + "max_begin_isi_s"]
    assert eng.read(subj, "win") is None and eng.states(subj)["win"]["state"] == "not_run"
    # refusals of the workbench keep their first line under the step's name
    nyq = {X + "preprocessing.bandpass_filter": "300-5000"}
    exc = _raised(PR.ProcessingRefused, lambda: eng.run(subj, "filt", params=nyq), "Filtering")
    assert "Nyquist" in exc.line and "\n" not in exc.line
    one = "batch1/rec_1row"
    eng.run(one, "filt")
    exc = _raised(PR.ProcessingRefused, lambda: eng.run(one, "ref"), "Referencing")
    assert "row of one channel" in exc.line, exc.line
    assert [p["name"] for p in eng.problems(one)] == ["Referencing"]
    # rec_1row is open in the source's workbench and refuses the reference: not rec_A's affair
    kept = eng._open(one)
    eng.run(subj, "ref")
    assert eng._kept["batch1"].wb is not kept and set(eng._kept["batch1"].opened) == {"rec_A"}
    eng.run(subj, "det")
    # an excluded id the recording does not hold
    T.set_value(prj, "processing.excluded_electrodes", [3, 77])
    eng.run(subj, "win")
    win = eng.read(subj, "win")
    assert win["summary"]["excluded_absent"] == [77] and win["summary"]["counts"]["hand"] == 1
    assert win["arrays"]["status"][3] == panels.STATUSES.index("hand")
    assert win["params"]["processing.excluded_electrodes"] == [3, 77]
    print("[T86g] unknown recording, 5 partitions, no window, a > b, the Nyquist frequency, a "
          "row of one channel: exact refusals, the same from problems; the excluded 77 named")


def test_t86g_advice():
    _need(True)
    prj = _project("t86v")
    subj, eng = "batch1/rec_A", PR.Processing(prj)
    assert eng.compliance(subj) == {"state": "none", "source": None} and eng.problems(subj) == []
    for label, W in (("bankX", 32), ("bankY", 64)):
        d = _tmpdir(label)
        for i, w in ((1, 999), (0, W)):         # the first in sorted order is read
            with open(os.path.join(d, "shard_%03d.json" % i), "w") as f:
                json.dump({"w_size": 0.02, "W": w}, f)
        prj.add_source("simulations", d, label=label)
    c = eng.compliance(subj)
    assert c["state"] == "known" and c["ok"] and c["source"] == "bankX", c
    y = eng.compliance(subj, "bankY")
    assert (y["ok"], y["source"]) == (False, "bankY"), y
    assert set(y) == {"state", "ok", "problems", "rows", "source"}, y
    assert eng.compliance(subj, "bankZ") == {"state": "none", "source": None} and eng.problems(subj) == []
    for par, key in (({"processing.windows.window_bins": 48}, "processing.windows.window_bins"),
                     ({X + "w_size_s": 0.05}, X + "w_size_s")):
        p, = eng.problems(subj, params=par)
        assert (p["severity"], p["name"], p["line"], p["key"]) == (
            "advise", "The windows differ from the simulated data", "compared with bankX", key), p
    par = {X + "detection.exclude_sweep_ms": 0.05}
    for s in ORDER[:2]:                     # the steps before Detection do not depend on it
        eng.run(subj, s, params=par)
    exc = _raised(PR.ProcessingRefused, lambda: eng.run(subj, "det", params=par),
                  "The dead time is under one sample",
                  "0.05 ms at 10000 Hz, where one sample is 0.1 ms",
                  X + "detection.exclude_sweep_ms")
    assert eng.problems(subj, params=par) == [exc.as_problem()]
    assert exc.as_problem()["severity"] == "refuse"
    assert exc.values == {"ms": 0.05, "fs_hz": 10000.0, "sample_ms": 0.1}, exc.values
    trains = _project("t86v2", (("trains", "trains_*.npz"),))
    assert PR.problems(trains, "trains/trains_C", params=par) == []     # nothing to detect
    print("[T86g] the dead time under one sample refused once, by name; the windows' advice; "
          "compliance: none, known, by label")


def test_te1_exclusions():
    _need(True)
    prj = _project("te1")
    A, Bs, eng = "batch1/rec_A", "batch1/rec_B", PR.Processing(prj)
    base = _run_all(eng, A)
    base_b = _run_all(eng, Bs, ORDER[:4])["win"]
    w0 = base["win"]
    assert (w0["summary"]["C"], w0["summary"]["dropped"], w0["summary"]["drop_absent"]) == (2, [], [])
    # the mappings written, empty: the same bits, in every record
    for k in (T.EXCLUDED_HERE, T.DROPPED_HERE):
        T.set_value(prj, k, {})
    again = _run_all(eng, A)
    for s in ORDER:
        _same(again[s]["arrays"], base[s]["arrays"], s)
        assert again[s]["summary"] == base[s]["summary"], s
    # one subregion discarded: the other one's rows bit for bit, nothing in its place
    c0, c1 = w0["arrays"]["sub_center"].tolist()
    T.set_value(prj, T.DROPPED_HERE, {A: [c0]})
    assert eng.problems(A) == []
    w = _run_all(eng, A, ("win",))["win"]
    want = dict(w0["arrays"])
    for k in ("sub_center", "sub_members", "traces"):
        want[k] = w0["arrays"][k][1:]
    _same(w["arrays"], want, "win")
    s = w["summary"]
    assert (s["C"], s["dropped"], s["drop_absent"], s["n_none"]) == (1, [c0], [], 5), s
    assert {k: v for k, v in s.items() if k not in ("C", "dropped", "n_none")} == \
        {k: v for k, v in w0["summary"].items() if k not in ("C", "dropped", "n_none")}
    # a centre that is none: advice, no error; every subregion discarded: refused, both ways
    none = next(e for e in range(8) if e not in (c0, c1))
    T.set_value(prj, T.DROPPED_HERE, {A: [c0, none]})
    p, = eng.problems(A)
    assert (p["severity"], p["name"], p["key"]) == (
        "advise", "A discarded subregion no longer exists", T.DROPPED_HERE), p
    assert str(none) in p["line"] and "Remove it from the list" in p["what"], p
    assert _run_all(eng, A, ("win",))["win"]["summary"]["drop_absent"] == [none]
    exc = _raised(PR.ProcessingRefused, lambda: eng.run(A, "win", params={
        T.DROPPED_HERE: {A: [c0, c1]}}), "No subregion is left", "all 2 subregions are discarded",
        T.DROPPED_HERE)
    assert eng.problems(A, params={T.DROPPED_HERE: {A: [c0, c1]}}) == [exc.as_problem()]
    # E_r = the project's list, kept to what r holds, with r's own; the other recording has its own
    T.set_value(prj, T.DROPPED_HERE, {})
    T.set_value(prj, T.EXCLUDED, [6, 77])
    T.set_value(prj, T.EXCLUDED_HERE, {A: [1]})
    rec, ext, _bu = _reference(T.read(prj))
    w = _run_all(eng, A, ("win",))["win"]
    tr = panels.trace(rec, ext, excluded=[1, 6])
    assert w["arrays"]["traces"].tobytes() == tr["x"].tobytes()
    assert w["arrays"]["sub_center"].tolist() == [r["center"] for r in tr["regions"]]
    hand = panels.STATUSES.index("hand")
    assert np.flatnonzero(w["arrays"]["status"] == hand).tolist() == [1, 6]
    assert w["summary"]["excluded_absent"] == [77]
    wb = _run_all(eng, Bs, ("win",))["win"]
    assert np.flatnonzero(wb["arrays"]["status"] == hand).tolist() == [6], "rec_A's list reached rec_B"
    # rec_A's own list alone: rec_B as it was, bit for bit
    T.set_value(prj, T.EXCLUDED, [])
    _same(_run_all(eng, Bs, ("win",))["win"]["arrays"], base_b["arrays"], "rec_B")
    # an id of its OWN list that the recording does not hold: refused by name
    exc = _raised(PR.ProcessingRefused, lambda: eng.run(A, "win", params={
        T.EXCLUDED_HERE: {A: [99]}}), "Subregions and windows")
    assert "99" in exc.line, exc.line
    print("[TE1] empty lists: 8 records bit for bit; centre %d discarded: the other subregion bit "
          "for bit; an absent centre is advice; all: refused; E_r per recording" % c0)


def test_te1_stale():
    _need(True)
    prj = _project("te1s")
    A, Bs, eng = "batch1/rec_A", "batch1/rec_B", PR.Processing(prj)
    for s in (A, Bs):
        _run_all(eng, s)

    def stale(subj):
        return [s for s, v in eng.states(subj).items() if v["state"] != "done"]
    after = ["win", "rates", "bursts", "stats", "hist"]
    for k in (T.EXCLUDED_HERE, T.DROPPED_HERE):
        T.set_value(prj, k, {A: [0]})
        assert stale(A) == after and stale(Bs) == [], (k, stale(A), stale(Bs))
        T.set_value(prj, k, {A: [0], Bs: [1]})
        assert stale(A) == after and stale(Bs) == after, k
        T.set_value(prj, k, {})
        assert stale(A) == [] and stale(Bs) == [], k
    T.set_value(prj, T.EXCLUDED_HERE, {A: [6]})
    assert _run_all(eng, A, ("win",))["win"]["params"][T.EXCLUDED_HERE] == [6]
    assert stale(A) == after[1:] and stale(Bs) == []
    T.set_value(prj, T.EXCLUDED_HERE, {})           # removed again: not "done" with [6]
    assert stale(A) == after
    print("[TE1] rec_A's lists make rec_A's five steps stale and leave rec_B's eight done")


def test_te1_old():
    _need(True)
    from sbitool import dyn_engine as DY
    prj = _project("te1o", settings=dict(SETTINGS, **{"processing.excluded_electrodes": [6],
                                                      "dynamics.span.end_s": 4.0}))
    A, eng = "batch1/rec_A", PR.Processing(prj)
    _run_all(eng, A)
    path = eng.read(A, "win")["path"]
    with open(path) as f:
        text = f.read()
    rec = json.loads(text)
    for k in (T.EXCLUDED_HERE, T.DROPPED_HERE):
        assert rec["params"].pop(k) == []       # win.json as it was written before the block
    with open(path, "w") as f:
        json.dump(rec, f)
    for s in ORDER[4:]:                         # what was run on that record
        eng.run(A, s)
    DY.run(prj, A, "rates")

    def states():
        return ([v["state"] for v in eng.states(A).values()], DY.states(prj, A)["rates"]["state"])
    assert T.stored(prj).keys().isdisjoint((T.EXCLUDED_HERE, T.DROPPED_HERE))
    assert states() == (["done"] * 8, "done"), eng.states(A)
    T.set_value(prj, T.EXCLUDED_HERE, {"batch1/rec_B": [1]})
    assert states() == (["done"] * 8, "done")
    T.set_value(prj, T.EXCLUDED_HERE, {A: [1]})
    st = eng.states(A)
    assert st["win"] == {"state": "stale", "reasons": [
        "%s: not recorded, now [1]" % T.EXCLUDED_HERE]}, st["win"]
    assert states() == (["done"] * 3 + ["stale"] * 5, "stale")
    print("[TE1] win without the two keys: eight steps and Neuronal dynamics done; stale once "
          "rec_A has a list of its own")


def test_te1_dynamics():
    _need(True)
    from sbitool import dyn_engine as DY
    prj = _project("te1d", settings=dict(SETTINGS, **{"dynamics.span.end_s": 4.0}))
    A, Bs, eng = "batch1/rec_A", "batch1/rec_B", PR.Processing(prj)
    _run_all(eng, A)
    DY.run(prj, A, "rates")
    x0 = DY.read(prj, A, "rates")
    T.set_value(prj, T.EXCLUDED_HERE, {A: [6]})
    assert DY.states(prj, A)["rates"]["state"] == "stale"
    assert [p["name"] for p in DY.problems(prj, A)][0] == DY.NAME_OLD_PROCESSING
    _run_all(eng, A, ORDER[3:])
    center = int(eng.read(A, "win")["arrays"]["sub_center"][0])
    T.set_value(prj, T.DROPPED_HERE, {A: [center]})
    _run_all(eng, A, ORDER[3:])
    for s in ("rates", "pca"):
        DY.run(prj, A, s)                       # refused if Processing looked out of date from here

    def fine():
        return ({v["state"] for v in DY.states(prj, A).values()},
                [p for p in DY.problems(prj, A) if p["severity"] == "refuse"],
                {v["state"] for v in DY.overview(prj, A)["processing"].values()})
    assert fine() == ({"done"}, [], {"done"}), fine()
    # its electrodes are those of status "ok": E_r acts on them, a discarded subregion does not
    r = DY.read(prj, A, "rates")
    assert x0["summary"]["n_active"] - 1 == r["summary"]["n_active"] == 7
    assert 6 not in r["arrays"]["electrodes"].tolist()
    assert len(DY.overview(prj, A)["subregions"]["center"]) == 1
    for k in (T.EXCLUDED_HERE, T.DROPPED_HERE):
        T.set_value(prj, k, dict(T.read(prj)[k], **{Bs: [2]}))
        assert fine() == ({"done"}, [], {"done"}), (k, fine())
    print("[TE1] Neuronal dynamics: Processing done with rec_A's lists in force, and after rec_B's "
          "changed; 7 active electrodes of 8 (one excluded, none for the discarded subregion %d)"
          % center)


def test_t86h_adopt():
    _need(True)
    from sbitool.recordings import si
    one = _project("t86h1")
    subj = "batch1/rec_A"
    ref = _run_all(PR.Processing(one), subj)
    copy2 = _tmpdir("copy")
    for name in ("rec_A", "rec_B"):
        shutil.copytree(os.path.join(_data(), name), os.path.join(copy2, name))
    two = _project("t86h2", folder=copy2)
    back = _tmpdir("back")                  # the job's folder: the records up to det
    d = os.path.join("analysis", "batch1", "rec_A", "processing")
    os.makedirs(os.path.join(back, d))
    for s in ORDER[:3]:
        for f in (s + ".json", s + ".npz"):
            if os.path.exists(os.path.join(one.folder, d, f)):
                shutil.copy(os.path.join(one.folder, d, f), os.path.join(back, d, f))
    got = R.load_folder(two, back)
    assert [r["step"] for r in got["loaded"]] == ["det", "filt", "ref"] and not got["refused"]
    orig = si.from_recording

    def boom(*a, **k):
        raise AssertionError("a detection was run")
    si.from_recording = boom
    try:
        eng = PR.Processing(two)
        assert eng.states(subj)["det"]["state"] == "done"
        mine = _run_all(eng, subj, ORDER[3:])
        mine2 = {"stats": (PR.run(two, subj, "stats"), PR.read(two, subj, "stats"))[1]}
    finally:
        si.from_recording = orig
    for s in ORDER[3:]:
        _same(mine[s]["arrays"], ref[s]["arrays"], s)
        assert mine[s]["summary"] == ref[s]["summary"], s
    _same(mine2["stats"]["arrays"], ref["stats"]["arrays"], "stats")
    print("[T86h] det loaded from another project's folder: win to hist run without a detection, "
          "equal to the project that detected")


def test_t86i_cancel():
    _need()
    prj = _project("t86i")
    subj, eng = "batch1/rec_A", PR.Processing(prj)
    data = _files(_data())
    parent = os.path.dirname(prj.folder)
    _run_all(eng, subj, ORDER[:2])
    before = _files(os.path.join(prj.folder, "analysis"))
    asked = []

    def after_detect():
        asked.append(1)
        return len(asked) > 1               # false before compute, true after it
    for cancel in (lambda: True, after_detect):
        _raised(PB.Cancelled, lambda: eng.run(subj, "det", cancel=cancel), "Cancelled",
                "Detection: cancelled")
        assert _files(os.path.join(prj.folder, "analysis")) == before
        assert eng.states(subj)["det"]["state"] == "not_run"
    assert len(asked) == 2
    done = ORDER[2:] if os.environ.get("SBIX_CLONE") else ORDER[2:3]
    _run_all(eng, subj, done)
    eng.view(subj, 0.0, 4.0, 50)
    assert _files(_data()) == data and os.listdir(parent) == ["prj"]
    tops = {f.split(os.sep)[0] for f in _files(prj.folder)}
    assert tops <= {"project.json", "config", "analysis", "processed", "results"}, tops
    print("[T86i] cancelled before and after detect: no record; after %d steps the recordings' "
          "folder and the project's parent are as they were" % (2 + len(done)))


CHECKS = [(k, v) for k, v in list(globals().items()) if k.startswith("test_") and callable(v)]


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
            except unittest.SkipTest as exc:
                rows.append((name, "SKIP", str(exc), time.time() - t1))
            except AssertionError:
                bad += 1
                rows.append((name, "FAIL", traceback.format_exc()[-3000:], time.time() - t1))
            except Exception:
                bad += 1
                rows.append((name, "ERROR", traceback.format_exc()[-3000:], time.time() - t1))
    finally:
        for d in _TMP:
            shutil.rmtree(d, ignore_errors=True)
    print("| check | result | seconds |")
    print("|---|---|---|")
    for name, res, _msg, dt in rows:
        print("| %s | %s | %.1f |" % (name, res, dt))
    for name, res, msg, _dt in rows:
        if msg:
            print("\n== %s: %s\n%s" % (name, res, msg))
    print("\n%d of %d checks pass in %.0f s" % (sum(1 for r in rows if r[1] == "PASS"), len(rows),
                                               time.time() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
