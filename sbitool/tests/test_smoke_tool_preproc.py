#!/usr/bin/env python3
"""Smoke test of block 59: the raw signal before detection -- band-pass and
reference (specs/SPEC.md block 59, "Test oracles", checks T59*).

Checks
    test_t59a_validator    schema.validate_preprocessing: None, [] and valid lists pass; every
                           refusal (unknown name, kwargs, a missing or extra parameter,
                           f_lo >= f_hi, order 0, two band-passes, a wrong `by`, ...) with its
                           path; the same through validate_extraction and validate_manifest
    test_t59b_bandpass     preprocess with the band-pass equals scipy's sosfiltfilt of
                           butter(n, [f_lo, f_hi], "bandpass", fs, output="sos") away from the
                           ends by the library's margin, to 1e-6 of the signal's scale; dtype
                           kept; is_filtered set
    test_t59c_reference    the reference "all" / "probe_row" equals the samples minus the median
                           (average) over all channels / over the channels of the same row
    test_t59d_order        the order of the steps matters (median) and is kept
    test_t59e_detection    from_recording with the steps finds the planted peaks that the drift
                           and the common mode hide without them; source holds the steps and
                           is_filtered; None, absent and [] give the spikes of the contract
                           commit's from_recording
    test_t59f_read_time    refused at read time: f_hi at or above Nyquist, positions missing, a
                           one-channel row, invalid steps; si.read passes the steps on for a raw
                           folder and refuses them for a sorting

Run
    PYTHONDONTWRITEBYTECODE=1 python3 sbitool/tests/test_smoke_tool_preproc.py [check ...]
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full
        message of every failure. Exit 1 if any check failed, errored or
        is still TODO.

Pure ASCII, LF only.
"""

import copy
import importlib.util
import os
import shutil
import subprocess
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

SEED = 20261130  # every random number of this file derives from it
_TMP = []

# the contract commit of block 59: its si.py is "today's call" (T59e)
CONTRACT_COMMIT = "be2eb50"

# the synthetic recording: 12 channels on a probe with two rows of six (y = 0 and 60 um,
# pitch 60 um), 3 s at 20 kHz, float32. Rows of an even number of channels: the median of
# an odd row equals one of its channels, which the reference then leaves at exactly zero
# at that sample, and the MAD noise estimate of the detection collapses (seen with rows of
# three: MAD 0.22 against a band-passed noise SD near 0.5)
FS, N, NC = 20000.0, 60000, 12
POS = np.array([[60.0 * (c % 6), 60.0 * (c // 6)] for c in range(NC)])
ROWS = [list(range(0, 6)), list(range(6, 12))]
SIGMA = 1.0                      # white noise SD on every channel
AMP_SD = 20.0                    # the planted trough's depth, in SIGMA
SHAPE = np.array([-0.1, -0.5, -1.0, -0.5, -0.1])   # the spike's waveform, trough at offset 0
DRIFT_AMP, DRIFT_HZ = 200.0, 0.7          # a slow drift, its phase differing per channel
CM_AMP, CM_HZ = 60.0, 1000.0              # a common-mode sine inside the band, on every channel
ROW_CM_AMP, ROW_CM_HZ = 30.0, 700.0       # a sine common to row 1 only (the row reference)
TOL_SAMPLES = 2                  # the match tolerance of a found peak (zero-phase filter)

BAND = {"name": "bandpass_filter",
        "params": {"freq_min": 300.0, "freq_max": 3000.0, "filter_order": 2}}
CMR_ALL = {"name": "common_reference", "params": {"operator": "median", "by": "all"}}
CAR_ALL = {"name": "common_reference", "params": {"operator": "average", "by": "all"}}
CMR_ROW = {"name": "common_reference", "params": {"operator": "median", "by": "probe_row"}}
CAR_ROW = {"name": "common_reference", "params": {"operator": "average", "by": "probe_row"}}


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)


def _need_si():
    try:
        import spikeinterface  # noqa: F401
        import probeinterface  # noqa: F401
    except ImportError as exc:
        raise unittest.SkipTest("spikeinterface / probeinterface not installed (%s)" % exc)


def _refused(fn, *words):
    """fn() must raise RecordingError whose message holds every word."""
    from sbitool.recordings import RecordingError
    try:
        fn()
    except RecordingError as exc:
        msg = str(exc)
        for w in words:
            assert w in msg, "the refusal does not name %r: %s" % (w, msg)
        return msg
    raise AssertionError("not refused (expected a RecordingError naming %s)" % (words,))


def _probe(positions):
    import probeinterface
    probe = probeinterface.Probe(ndim=2, si_units="um")
    probe.set_contacts(positions=np.asarray(positions, float), shapes="circle",
                       shape_params={"radius": 5})
    probe.set_device_channel_indices(np.arange(len(positions)))
    return probe


def _signal(rng, drift=True, common=True):
    """(x float32 (N, NC), planted {channel: samples}): noise, planted negative
    spikes, a per-channel slow drift, a common-mode sine and a row-1 sine."""
    t = np.arange(N) / FS
    x = rng.normal(0.0, SIGMA, size=(N, NC))
    planted = {}
    # 15 spikes per channel, the channels' spikes at distinct slots (so that no two
    # channels spike together and the median over channels is the background's),
    # at least 150 samples apart and 1000 samples from either end
    n_slots = (N - 2000) // 150
    slots = rng.permutation(n_slots)[:15 * NC].reshape(NC, 15)
    for c in range(NC):
        s = 1000 + np.sort(slots[c]) * 150 + rng.integers(0, 40, size=15)
        for k in s:
            x[k - 2:k + 3, c] += AMP_SD * SIGMA * SHAPE
        planted[c] = s.astype(np.int64)
    if drift:
        phase = rng.uniform(0, 2 * np.pi, size=NC)
        x += DRIFT_AMP * np.sin(2 * np.pi * DRIFT_HZ * t[:, None] + phase[None, :])
    if common:
        x += CM_AMP * np.sin(2 * np.pi * CM_HZ * t)[:, None]
        x[:, ROWS[1]] += ROW_CM_AMP * np.sin(2 * np.pi * ROW_CM_HZ * t)[:, None]
    return x.astype(np.float32), planted


def _recording(x, probe=True, positions=POS):
    from spikeinterface.core import NumpyRecording
    rec = NumpyRecording([x], sampling_frequency=FS, channel_ids=np.arange(x.shape[1]))
    if probe:
        rec.set_probe(_probe(positions))      # in place in spikeinterface 0.106
    return rec


def _match(planted, found, tol):
    """(missed, spurious) with a found peak matched to at most one planted
    spike within tol samples."""
    used = np.zeros(found.size, bool)
    missed = 0
    for s in planted:
        idx = np.nonzero((~used) & (np.abs(found - s) <= tol))[0]
        if idx.size:
            used[idx[0]] = True
        else:
            missed += 1
    return missed, int((~used).sum())


def _counts(rec_out, planted):
    tot = [0, 0, 0, 0]   # planted, found, missed, spurious
    for c, t in planted.items():
        missed, spur = _match(t, rec_out.spikes[c], TOL_SAMPLES)
        tot[0] += t.size
        tot[1] += rec_out.spikes[c].size
        tot[2] += missed
        tot[3] += spur
    return tot


# ------------------------------------------------------------------ checks

def test_t59a_validator():
    """schema.validate_preprocessing and its paths (specs/SPEC.md block 59)."""
    from sbitool import schema as S
    assert "preprocessing" in S.EXTRACTION_OPTIONAL_KEYS
    assert "preprocessing" not in S.EXTRACTION_KEYS
    assert S.EXTRACTION_OPTIONAL_KEYS[0] == "mfr_max_hz"     # block 63's key keeps its place
    # the lower bound of the low cut is the library's own (a change of the library is seen here)
    try:
        from spikeinterface.preprocessing.filter import HIGHPASS_ERROR_THRESHOLD_HZ
    except ImportError as exc:
        raise unittest.SkipTest("spikeinterface not installed (%s)" % exc)
    assert S.BANDPASS_MIN_FREQ_HZ == float(HIGHPASS_ERROR_THRESHOLD_HZ), (
        S.BANDPASS_MIN_FREQ_HZ, HIGHPASS_ERROR_THRESHOLD_HZ)
    valid = [None, [], [BAND], [CMR_ALL], [CAR_ROW], [BAND, CMR_ROW], [CMR_ALL, BAND],
             [dict(BAND, params=dict(BAND["params"], freq_min=100, freq_max=200, filter_order=8))],
             [dict(BAND, params=dict(BAND["params"], freq_min=100.0))]]
    for v in valid:
        assert S.validate_preprocessing(v) == [], (v, S.validate_preprocessing(v))

    def bp(**kw):
        p = dict(BAND["params"])
        for k, v in kw.items():
            if v is _DEL:
                del p[k]
            else:
                p[k] = v
        return {"name": "bandpass_filter", "params": p}

    # (steps, the words every problem list must hold, the number of problems)
    bad = [
        ({"bandpass_filter": BAND["params"]}, ["preprocessing must be null or a list"], 1),
        ("bandpass_filter", ["preprocessing must be null or a list"], 1),
        ([{"name": "whiten", "params": {}}], ["preprocessing[0].name", "whiten"], 1),
        ([{"name": ["x"], "params": {}}], ["preprocessing[0].name"], 1),
        ([{"name": "bandpass_filter", "kwargs": BAND["params"]}],
         ["missing key preprocessing[0].params", "unknown key preprocessing[0].kwargs"], 2),
        ([{"name": "bandpass_filter"}], ["missing key preprocessing[0].params"], 1),
        ([dict(BAND, extra=1)], ["unknown key preprocessing[0].extra"], 1),
        ([BAND["params"]], ["preprocessing[0]"], 5),
        ([bp(freq_min=_DEL)], ["missing key preprocessing[0].params.freq_min"], 1),
        ([bp(filter_order=_DEL)], ["missing key preprocessing[0].params.filter_order"], 1),
        ([bp(margin_ms=10.0)], ["unknown key preprocessing[0].params.margin_ms"], 1),
        ([bp(freq_min=3000.0)], ["preprocessing[0].params.freq_min", "freq_max", "empty"], 1),
        ([bp(freq_min=4000.0)], ["preprocessing[0].params.freq_min", "freq_max", "empty"], 1),
        ([bp(freq_min=99.9)], ["preprocessing[0].params.freq_min", "below 100 Hz",
                               "SpikeInterface"], 1),
        ([bp(freq_min=1.0, freq_max=2.0)], ["preprocessing[0].params.freq_min", "100"], 1),
        ([bp(freq_min=0.0)], ["preprocessing[0].params.freq_min"], 1),
        ([bp(freq_min=-5.0)], ["preprocessing[0].params.freq_min"], 1),
        ([bp(freq_max=float("inf"))], ["preprocessing[0].params.freq_max"], 1),
        ([bp(freq_max=float("nan"))], ["preprocessing[0].params.freq_max"], 1),
        ([bp(freq_min="300")], ["preprocessing[0].params.freq_min"], 1),
        ([bp(filter_order=0)], ["preprocessing[0].params.filter_order", ">= 1"], 1),
        ([bp(filter_order=2.0)], ["preprocessing[0].params.filter_order"], 1),
        ([bp(filter_order=True)], ["preprocessing[0].params.filter_order"], 1),
        ([BAND, CMR_ALL, BAND], ["preprocessing[2].name", "second bandpass_filter",
                                 "preprocessing[0]"], 1),
        ([CMR_ALL, CAR_ROW], ["preprocessing[1].name", "second common_reference"], 1),
        ([{"name": "common_reference", "params": {"operator": "median", "by": "local"}}],
         ["preprocessing[0].params.by", "local"], 1),
        ([{"name": "common_reference", "params": {"operator": "median", "by": "global"}}],
         ["preprocessing[0].params.by"], 1),
        ([{"name": "common_reference", "params": {"operator": "mean", "by": "all"}}],
         ["preprocessing[0].params.operator"], 1),
        ([{"name": "common_reference", "params": {"operator": "median"}}],
         ["missing key preprocessing[0].params.by"], 1),
        ([{"name": "common_reference", "params": {"operator": "median", "by": "all",
                                                  "reference": "global"}}],
         ["unknown key preprocessing[0].params.reference"], 1),
        ([{"name": "common_reference", "params": None}], ["preprocessing[0].params"], 1),
    ]
    for steps, words, n in bad:
        probs = S.validate_preprocessing(steps)
        assert len(probs) == n, (steps, probs)
        text = " | ".join(probs)
        for w in words:
            assert w in text, (steps, w, probs)
    # through the extraction block (the path extraction.preprocessing) and the manifest
    ext = {"electrodes_per_subset": 9, "n_subsets": 9, "mfr_threshold_hz": 0.1,
           "w_size_s": 0.02, "gaussian_window_s": 0.04, "grid_width": 64, "index_base": 0,
           "pitch_um": 60.0, "fs_raw_hz": 10000.0, "detection": dict(S.DETECTION_DEFAULT)}
    assert S.validate_extraction(ext) == []                          # absent: as before
    for v in (None, [], [BAND, CMR_ROW]):
        e = dict(ext, preprocessing=copy.deepcopy(v))
        assert S.validate_extraction(e) == [], (v, S.validate_extraction(e))
    n_ext = 0
    for steps, words, n in bad:
        probs = S.validate_extraction(dict(ext, preprocessing=copy.deepcopy(steps)))
        assert len(probs) == n, (steps, probs)
        text = " | ".join(probs)
        for w in words:
            assert w.replace("preprocessing", "extraction.preprocessing") in text, (w, probs)
        n_ext += 1
    sys.path.insert(0, _HERE)
    try:
        import test_smoke_tool_schema as TS
    finally:
        sys.path.remove(_HERE)
    man = TS._valid_manifest()
    man["extraction"]["preprocessing"] = [BAND, CMR_ALL]
    assert S.validate_manifest(man) == [], S.validate_manifest(man)
    man["extraction"]["preprocessing"] = [dict(BAND, params=dict(BAND["params"],
                                                                 filter_order=0))]
    assert any("extraction.preprocessing[0].params.filter_order" in q
               for q in S.validate_manifest(man)), S.validate_manifest(man)
    print("[T59a] %d valid lists pass; %d refusals, each with its path, also under "
          "extraction.preprocessing (%d) and through the manifest" % (len(valid), len(bad), n_ext))


_DEL = object()


def test_t59b_bandpass():
    """the band-pass against scipy's sosfiltfilt (specs/SPEC.md block 59)."""
    _need_si()
    from scipy.signal import butter, sosfiltfilt
    from spikeinterface.preprocessing.filter import adjust_margin_ms_for_highpass
    from sbitool.recordings import si
    rng = np.random.default_rng(SEED + 1)
    x, _ = _signal(rng)
    rec = _recording(x)
    report = []
    for f_lo, f_hi, n in ((300.0, 3000.0, 2), (300.0, 6000.0, 5), (500.0, 2000.0, 3)):
        step = {"name": "bandpass_filter",
                "params": {"freq_min": f_lo, "freq_max": f_hi, "filter_order": n}}
        out = si.preprocess(rec, [step])
        assert out is not rec and type(out).__name__ == "BandpassFilterRecording"
        assert out.get_dtype() == np.float32 and out.is_filtered() is True   # dtype kept
        assert out._kwargs["filter_order"] == n and out._kwargs["freq_min"] == f_lo
        sos = butter(n, [f_lo, f_hi], "bandpass", fs=FS, output="sos")
        ref = sosfiltfilt(sos, x, axis=0)
        # the library's margin [samples]: int(margin_ms * fs / 1000), margin_ms "auto"
        margin = int(adjust_margin_ms_for_highpass(f_lo) * FS / 1000.0)
        assert out.margin_samples == margin, (out.margin_samples, margin)
        inner = slice(margin, N - margin)
        scale = float(np.max(np.abs(ref[inner])))
        # read as one chunk
        got = out.get_traces(segment_index=0)
        d_whole = float(np.max(np.abs(got[inner].astype(np.float64) - ref[inner]))) / scale
        # read in 1 s chunks, as detect_peaks reads it (each chunk with the library's margin)
        parts = [out.get_traces(segment_index=0, start_frame=a, end_frame=min(a + 20000, N))
                 for a in range(0, N, 20000)]
        got_c = np.concatenate(parts, axis=0)
        d_chunk = float(np.max(np.abs(got_c[inner].astype(np.float64) - ref[inner]))) / scale
        # Tolerance 1e-6 of the scale (SPEC): the output is float32 (eps 1.2e-7), so the
        # one-chunk read differs from the float64 oracle by rounding only
        assert d_whole <= 1e-6, (f_lo, f_hi, n, d_whole)
        report.append("%g-%g Hz order %d: margin %d samples, one chunk %.2e, 1 s chunks %.2e"
                      % (f_lo, f_hi, n, margin, d_whole, d_chunk))
        # read in chunks (as detect_peaks reads it) the library's margin truncates the
        # filter's transient at each inner chunk boundary: measured and stated, bounded
        # only loosely (1e-3 of the scale, far below the noise relative to a 5-SD threshold)
        assert d_chunk <= 1e-3, ("1 s chunks", f_lo, f_hi, n, d_chunk)
    print("[T59b] max |preprocess - sosfiltfilt| / max |sosfiltfilt| away from the ends: "
          + "; ".join(report))


def test_t59c_reference():
    """the reference by all channels and by probe row (specs/SPEC.md block 59)."""
    _need_si()
    from sbitool.recordings import si
    rng = np.random.default_rng(SEED + 2)
    x, _ = _signal(rng)
    rec = _recording(x)
    report = []
    for step, fn, groups in ((CMR_ALL, np.median, [list(range(NC))]),
                             (CAR_ALL, np.mean, [list(range(NC))]),
                             (CMR_ROW, np.median, ROWS),
                             (CAR_ROW, np.mean, ROWS)):
        out = si.preprocess(rec, [step])
        assert type(out).__name__ == "CommonReferenceRecording"
        assert out._kwargs["reference"] == "global"
        assert out._kwargs["operator"] == step["params"]["operator"]
        if step["params"]["by"] == "probe_row":
            assert [list(map(int, g)) for g in out._kwargs["groups"]] == ROWS, out._kwargs
        else:
            assert out._kwargs["groups"] is None
        assert out.is_filtered() is False       # set by the filter classes only
        got = out.get_traces(segment_index=0)
        ref = np.empty_like(x)
        for g in groups:
            ref[:, g] = x[:, g] - fn(x[:, g], axis=1, keepdims=True)
        # Tolerance: float32 rounding. The median is one sample or the mean of two, then one
        # subtraction; the average sums up to NC float32 values in an order (numpy's
        # pairwise summation on the library's array layout) that may differ from this
        # one's: at most NC ulps of the largest value
        tol = NC * float(np.spacing(np.float32(np.max(np.abs(x)))))
        d = float(np.max(np.abs(got.astype(np.float64) - ref.astype(np.float64))))
        assert got.dtype == np.float32 and d <= tol, (step, d, tol)
        report.append("%s by %s: %.1e" % (step["params"]["operator"], step["params"]["by"], d))
    # the row reference removes the row's own common mode: row 1's sine is gone from row 1
    t = np.arange(N) / FS
    s = np.sin(2 * np.pi * ROW_CM_HZ * t)
    row = si.preprocess(rec, [CAR_ROW]).get_traces(segment_index=0).astype(np.float64)
    allr = si.preprocess(rec, [CAR_ALL]).get_traces(segment_index=0).astype(np.float64)
    proj_row = float(np.abs(row[:, ROWS[1]].T @ s).max() / (s @ s))
    proj_all = float(np.abs(allr[:, ROWS[1]].T @ s).max() / (s @ s))
    assert proj_row < 0.05 * ROW_CM_AMP and proj_all > 0.4 * ROW_CM_AMP, (proj_row, proj_all)
    print("[T59c] max |preprocess - (x - operator over the group)|: %s (tolerance one float32 "
          "ulp per channel); row-1 sine (amplitude %g) left on row 1: by row %.3f, by all %.2f"
          % ("; ".join(report), ROW_CM_AMP, proj_row, proj_all))


def test_t59d_order():
    """the order of the steps matters and is kept (specs/SPEC.md block 59)."""
    _need_si()
    from scipy.signal import butter, sosfiltfilt
    from spikeinterface.preprocessing.filter import adjust_margin_ms_for_highpass
    from sbitool.recordings import si
    rng = np.random.default_rng(SEED + 3)
    x, _ = _signal(rng)
    rec = _recording(x)
    p = BAND["params"]
    sos = butter(p["filter_order"], [p["freq_min"], p["freq_max"]], "bandpass", fs=FS,
                 output="sos")
    margin = int(adjust_margin_ms_for_highpass(p["freq_min"]) * FS / 1000.0)
    inner = slice(margin, N - margin)

    def bp(a):
        return sosfiltfilt(sos, a.astype(np.float32), axis=0).astype(np.float32)

    def cmr(a):
        return (a - np.median(a, axis=1, keepdims=True)).astype(np.float32)

    a = si.preprocess(rec, [BAND, CMR_ALL])
    b = si.preprocess(rec, [CMR_ALL, BAND])
    # the chain is kept: the outermost is the last step written
    assert type(a).__name__ == "CommonReferenceRecording"
    assert type(a._parent).__name__ == "BandpassFilterRecording" and a._parent._parent is rec
    assert type(b).__name__ == "BandpassFilterRecording"
    assert type(b._parent).__name__ == "CommonReferenceRecording" and b._parent._parent is rec
    ga = a.get_traces(segment_index=0).astype(np.float64)
    gb = b.get_traces(segment_index=0).astype(np.float64)
    ra, rb = cmr(bp(x)).astype(np.float64), bp(cmr(x)).astype(np.float64)
    scale = float(np.max(np.abs(ra[inner])))
    da = float(np.max(np.abs(ga[inner] - ra[inner]))) / scale
    db = float(np.max(np.abs(gb[inner] - rb[inner]))) / scale
    dab = float(np.max(np.abs(ga[inner] - gb[inner]))) / scale
    # Tolerance 1e-6 as T59b (float32 rounding); the two orders differ by far more
    assert da <= 1e-6 and db <= 1e-6, (da, db)
    assert dab > 1e-3, dab
    print("[T59d] band-pass then median: %.2e from its composition; median then band-pass: "
          "%.2e from its composition; the two orders differ by %.2e (relative)" % (da, db, dab))


def _contract_si():
    """The module sbitool/recordings/si.py of the contract commit (today's
    call), loaded under another name."""
    try:
        src = subprocess.run(["git", "-C", _REPO, "show",
                              CONTRACT_COMMIT + ":sbitool/recordings/si.py"],
                             check=True, capture_output=True, text=True).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        raise unittest.SkipTest("the contract commit %s is not readable here: %s"
                                % (CONTRACT_COMMIT, exc))
    path = os.path.join(_tmpdir("t59e"), "si_contract.py")
    with open(path, "w") as f:
        f.write(src)
    spec = importlib.util.spec_from_file_location("si_contract", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_t59e_detection():
    """the detection with and without the steps; the source; None, absent
    and [] as today (specs/SPEC.md block 59)."""
    _need_si()
    from sbitool.recordings import si
    from sbitool.schema import DETECTION_DEFAULT
    rng = np.random.default_rng(SEED + 4)
    x, planted = _signal(rng)
    rec = _recording(x)
    det = dict(DETECTION_DEFAULT)
    without = si.from_recording(rec, det)
    steps = [BAND, CAR_ROW]
    given = copy.deepcopy(steps)
    with_ = si.from_recording(rec, det, preprocessing=given)
    c_without, c_with = _counts(without, planted), _counts(with_, planted)
    other = {}
    for label, st in (("band-pass only", [BAND]), ("band-pass, median by all", [BAND, CMR_ALL]),
                      ("band-pass, median by row", [BAND, CMR_ROW])):
        other[label] = _counts(si.from_recording(rec, det, preprocessing=st), planted)
    # without the steps the drift and the common mode hide the planted peaks
    assert c_without[2] >= 0.9 * c_without[0], c_without
    # with them every planted peak is found; spurious: P(Gaussian < -5 SD) = 2.9e-7 per
    # sample, 7.2e5 samples, 0.2 expected; 2 allowed
    assert c_with[2] == 0 and c_with[3] <= 2, c_with
    # the median by row finds every planted peak too; its spurious peaks are stated, not
    # bounded: the residual of a median over six channels is not Gaussian (MAD / SD 0.83,
    # P(< -5 MAD) about 1e-4 on pure noise), so a 5-MAD threshold crosses it more often
    assert other["band-pass, median by row"][2] == 0, other
    # the source: the steps as given (a copy), and the processed recording's annotation
    assert with_.source["preprocessing"] == steps and with_.source["preprocessing"] is not given
    assert with_.source["preprocessing"][0] is not given[0]
    assert given == steps                           # the argument is not modified
    assert with_.source["is_filtered"] is True
    assert without.source["preprocessing"] is None and without.source["is_filtered"] is False
    ref_only = si.from_recording(rec, det, preprocessing=[CMR_ALL])
    assert ref_only.source["is_filtered"] is False
    assert ref_only.source["preprocessing"] == [CMR_ALL]
    # None, absent and []: the spikes of the contract commit's from_recording
    old = _contract_si().from_recording(rec, det)
    for label, r in (("absent", without),
                     ("None", si.from_recording(rec, det, preprocessing=None)),
                     ("[]", si.from_recording(rec, det, preprocessing=[]))):
        assert sorted(r.spikes) == sorted(old.spikes), label
        for c in old.spikes:
            assert np.array_equal(r.spikes[c], old.spikes[c]), (label, c)
        assert r.n_samples == old.n_samples and r.positions_um == old.positions_um
    # also on the clean recording, where today's call finds the peaks
    xc, pc = _signal(np.random.default_rng(SEED + 5), drift=False, common=False)
    recc = _recording(xc)
    oldc = _contract_si().from_recording(recc, det)
    for pre in (None, []):
        r = si.from_recording(recc, det, preprocessing=pre)
        for c in oldc.spikes:
            assert np.array_equal(r.spikes[c], oldc.spikes[c]), (pre, c)
    c_clean = _counts(oldc, pc)
    print("[T59e] planted %d: without steps found %d (missed %d, spurious %d); %s; band-pass "
          "then average by probe row found %d (missed %d, spurious %d); None, absent, [] equal "
          "to the contract commit's spikes (%d peaks; on a clean recording %d peaks, %d missed)"
          % (c_without[0], c_without[1], c_without[2], c_without[3],
             "; ".join("%s found %d (missed %d, spurious %d)" % (k, v[1], v[2], v[3])
                       for k, v in other.items()),
             c_with[1], c_with[2], c_with[3],
             sum(v.size for v in old.spikes.values()), c_clean[1], c_clean[2]))


def test_t59f_read_time():
    """the refusals when the recording is read; si.read (specs/SPEC.md block 59)."""
    _need_si()
    from spikeinterface.core import NumpySorting
    from sbitool import recordings
    from sbitool.recordings import si
    from sbitool.schema import DETECTION_DEFAULT
    det = dict(DETECTION_DEFAULT)
    rng = np.random.default_rng(SEED + 6)
    x, planted = _signal(rng)
    rec = _recording(x)
    nyq = FS / 2.0
    n = 0
    for f_hi in (nyq, nyq + 1.0, 2 * FS):
        step = {"name": "bandpass_filter",
                "params": {"freq_min": 300.0, "freq_max": f_hi, "filter_order": 2}}
        _refused(lambda: si.preprocess(rec, [step]), "Nyquist")
        _refused(lambda: si.from_recording(rec, det, preprocessing=[step]), "Nyquist")
        n += 1
    # a freq_min below schema.BANDPASS_MIN_FREQ_HZ (the library's own bound) is refused by the
    # validator through preprocess: it never reaches the library
    low = {"name": "bandpass_filter",
           "params": {"freq_min": 50.0, "freq_max": 3000.0, "filter_order": 2}}
    msg = _refused(lambda: si.from_recording(rec, det, preprocessing=[low]),
                   "the preprocessing is refused", "preprocessing[0].params.freq_min", "100 Hz")
    assert "refused by the library" not in msg, msg
    n += 1
    # just below Nyquist is accepted
    ok = {"name": "bandpass_filter",
          "params": {"freq_min": 300.0, "freq_max": nyq - 1.0, "filter_order": 2}}
    assert si.preprocess(rec, [ok]).is_filtered()
    # positions missing
    bare = _recording(x, probe=False)
    for step in (CMR_ROW, CAR_ROW):
        _refused(lambda: si.from_recording(bare, det, preprocessing=[BAND, step]),
                 "probe_row", "positions")
        n += 1
    assert si.preprocess(bare, [CMR_ALL]) is not bare      # "all" needs no position
    # a row of one channel (channel 11 alone at y = 120)
    pos1 = POS.copy()
    pos1[11] = [300.0, 120.0]
    one = _recording(x, positions=pos1)
    _refused(lambda: si.from_recording(one, det, preprocessing=[CMR_ROW]), "one channel",
             "y = 120", "channel 11")
    n += 1
    # invalid steps are refused at read time with the validator's problem
    _refused(lambda: si.preprocess(rec, [{"name": "bandpass_filter", "kwargs": {}}]),
             "preprocessing[0].kwargs")
    _refused(lambda: si.from_recording(rec, det, preprocessing=[BAND, BAND]), "second")
    n += 2
    # None and [] give the same object
    assert si.preprocess(rec, None) is rec and si.preprocess(rec, []) is rec
    # si.read: a raw folder with the steps gives from_recording's spikes; a sorting refuses them
    folder = os.path.join(_tmpdir("t59f"), "raw")
    rec.save(folder=folder, n_jobs=1, progress_bar=False, verbose=False)
    steps = [BAND, CAR_ROW]
    r_read = recordings.read(folder, "spikeinterface", reader="binaryfolder", detection=det,
                             preprocessing=copy.deepcopy(steps))
    r_mem = si.from_recording(rec, det, preprocessing=steps)
    for c in r_mem.spikes:
        assert np.array_equal(r_read.spikes[c], r_mem.spikes[c]), c
    assert r_read.source["preprocessing"] == steps and r_read.source["is_filtered"] is True
    assert r_read.source["reader"] == "binaryfolder"
    r_none = recordings.read(folder, "spikeinterface", reader="binaryfolder", detection=det)
    assert r_none.source["preprocessing"] is None
    sorting = NumpySorting.from_unit_dict([{0: planted[0], 1: planted[1]}], sampling_frequency=FS)
    spath = os.path.join(_tmpdir("t59f"), "sorting.npz")
    from spikeinterface.core import NpzSortingExtractor
    NpzSortingExtractor.write_sorting(sorting, spath)
    for pre in (steps, []):
        _refused(lambda: recordings.read(spath, "spikeinterface", reader="npz", n_samples=N,
                                         preprocessing=pre), "preprocessing", "sorting")
        n += 1
    srt = recordings.read(spath, "spikeinterface", reader="npz", n_samples=N, preprocessing=None)
    assert sorted(srt.spikes) == [0, 1]
    print("[T59f] %d read-time refusals (Nyquist x3, freq_min below the library's 100 Hz, "
          "positions missing x2, a one-channel row, invalid steps x2, a sorting x2); si.read "
          "on a raw folder equals from_recording's %d peaks"
          % (n, sum(v.size for v in r_read.spikes.values())))


CHECKS = [("test_t59a_validator", test_t59a_validator),
          ("test_t59b_bandpass", test_t59b_bandpass),
          ("test_t59c_reference", test_t59c_reference),
          ("test_t59d_order", test_t59d_order),
          ("test_t59e_detection", test_t59e_detection),
          ("test_t59f_read_time", test_t59f_read_time)]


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
