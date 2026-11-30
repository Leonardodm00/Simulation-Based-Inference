#!/usr/bin/env python3
"""Smoke test of block 60: the noise level and the peak amplitude per
electrode (specs/SPEC.md block 60, "Test oracles", checks T60*).

Checks
    test_t60a_adapter      on a seeded NumpyRecording with planted negative peaks of known
                           amplitudes on known channels and Gaussian noise of known SD per
                           channel: every planted peak found; each spike's amplitude is the
                           trace's value at its sample (exact) and aligned with spikes[e];
                           the noise level within 10 % of the planted SD (ratios printed) and
                           equal to spikeinterface.core.get_noise_levels with the same seed and
                           method on a fresh copy; unit "raw"
    test_t60b_gains        gains 0.5 (offset 3.0): unit "uV", the spikes unchanged, every noise
                           level and amplitude half the raw one (exact); the same through
                           si.read of a saved binary folder; with block 59's band-pass the
                           noise level is get_noise_levels of the processed signal
    test_t60c_check        Recording.check: None and a valid signal pass; a missing electrode,
                           an extra one, a length that differs, a NaN, an inf, a negative noise
                           level, a wrong unit, a wrong key set, a wrong dtype are refused
    test_t60d_no_signal    a sorting (from_sorting, si.read of an npz) and a ptrain folder have
                           signal None
    test_t60e_session      Session on raw voltage (a bundle with a detection, a binary folder
                           with gains 0.25): describe()["signal_unit"] "uV"; each electrode's
                           keys STAT_KEYS + BURST_STAT_KEYS + SIGNAL_STAT_KEYS; on spans holding
                           k planted spikes the median and quartiles equal numpy's on the
                           planted trace values x gain, snr = |median| / noise; None in an
                           empty span; snr None at noise level 0; on a ptrain folder and a
                           sorting signal_unit None and the five values None
    test_t60f_unchanged    the six keys of blocks 49 and 64 equal, bit for bit, those of the
                           contract commit's session.py on the same bundle and recordings
                           (raw voltage, ptrain, sorting); describe() unchanged but the new key

Run
    SBIX_CLONE=<Sbi-extractor checkout> PYTHONDONTWRITEBYTECODE=1 \
        python3 sbitool/tests/test_smoke_tool_signal.py [check ...]
        T60a-c need spikeinterface (SKIP without it); T60d's ptrain part and T60e-f need the
        Sbi-extractor (SBIX_CLONE or SBIX_DIR; SKIP without it); T60f needs git and the
        contract commit (SKIP without them). Prints a PASS / FAIL / ERROR / TODO / SKIP
        table, then the full message of every failure. Exit 1 if any check failed, errored
        or is still TODO.

Pure ASCII, LF only.
"""

import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np  # noqa: E402

SEED = 20261201  # every random number of this file derives from it
_TMP = []
_CASE = {}

# the contract commit of block 60: its session.py is "the values of today" (T60f)
CONTRACT_COMMIT = "f116a48"

# the adapter's recording (T60a, T60b): 4 channels, 3 s at 10 kHz, float32
A_FS, A_N = 10000.0, 30000
A_SD = np.array([1.0, 2.0, 4.0, 8.0])     # the planted noise SD per channel
A_PER = 20                                 # planted peaks per channel
A_DEPTH = (8.0, 20.0)                      # their depth, uniform, in the channel's SD
A_GAIN, A_OFFSET = 0.5, 3.0
NOISE_TOL = 0.10                           # the entry's: within 10 % of the planted SD

BAND = {"name": "bandpass_filter",
        "params": {"freq_min": 300.0, "freq_max": 3000.0, "filter_order": 2}}

# the session's raw recording (T60e, T60f): block 49's 4 x 4 device (ids 1..16) at 1 kHz
S_GAIN = 0.25
S_SD = 10.0                                # raw noise SD of every channel but ZERO_ID
S_DEPTH = (10.0, 30.0)                     # planted depth in S_SD
SILENT_ID = 3                              # no planted peak (pure noise)
ZERO_ID = 5                                # all zeros but its planted peaks: MAD 0


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)
    if "T49" in _CASE:
        _CASE["T49"]._cleanup()


def _need_si():
    try:
        import spikeinterface  # noqa: F401
        import probeinterface  # noqa: F401
    except ImportError as exc:
        raise unittest.SkipTest("spikeinterface / probeinterface not installed (%s)" % exc)


def _need_extractor():
    from sbitool import _sources
    try:
        _sources.extractor_dir()
    except _sources.SourceError as exc:
        raise unittest.SkipTest("the Sbi-extractor's checkout is absent (set SBIX_DIR or "
                                "SBIX_CLONE): %s" % exc)


def _det():
    from sbitool.schema import DETECTION_DEFAULT
    return dict(DETECTION_DEFAULT)


# ------------------------------------------------------------ the adapter's recording

def _adapter_traces():
    """(x float32 (A_N, 4), planted {channel index: sorted samples}): Gaussian
    noise of SD A_SD[c], and A_PER single-sample negative peaks per channel of
    depth uniform in A_DEPTH x A_SD[c], at least 100 samples apart, 500 from
    either end."""
    rng = np.random.default_rng(SEED)
    x = rng.normal(0.0, 1.0, size=(A_N, len(A_SD))) * A_SD[None, :]
    planted = {}
    n_slots = (A_N - 1000) // 100
    for c in range(len(A_SD)):
        s = 500 + np.sort(rng.permutation(n_slots)[:A_PER]) * 100 + rng.integers(0, 50, A_PER)
        x[s, c] -= rng.uniform(*A_DEPTH, size=A_PER) * A_SD[c]
        planted[c] = s.astype(np.int64)
    return x.astype(np.float32), planted


def _numpy_rec(x, fs, gains=None, offsets=None, channel_ids=None):
    from spikeinterface.core import NumpyRecording
    rec = NumpyRecording([x], sampling_frequency=fs,
                         channel_ids=None if channel_ids is None else np.asarray(channel_ids))
    if gains is not None:
        rec.set_channel_gains(gains)
        rec.set_channel_offsets(offsets)
    return rec


def test_t60a_adapter():
    """T60a: amplitudes exact at the spikes' samples, aligned; noise level against the planted SD
    and against get_noise_levels with the same seed and method; unit "raw"."""
    _need_si()
    from spikeinterface.core import get_noise_levels
    from sbitool.recordings import si
    x, planted = _adapter_traces()
    rec = si.from_recording(_numpy_rec(x, A_FS), _det())
    sig = rec.signal
    assert sig is not None and sig["unit"] == "raw", sig and sig["unit"]
    assert set(sig["noise_level"]) == set(sig["amplitude"]) == set(rec.spikes) == set(range(4))
    assert rec.check() == []
    fresh = get_noise_levels(_numpy_rec(x, A_FS), return_in_uV=False, method="mad",
                             random_slices_kwargs={"seed": si.NOISE_SEED})
    ratios, n_sp, n_extra = [], 0, 0
    for c in range(4):
        t = rec.spikes[c]
        a = sig["amplitude"][c]
        # aligned with spikes[e] after the sort, and exact: the trace's own float32 value
        assert a.dtype == np.float32 and a.shape == t.shape, (a.dtype, a.shape, t.shape)
        assert np.array_equal(a, x[t, c]), c
        assert np.all(np.diff(t) > 0)
        # every planted peak found (its amplitude then is the planted trace value)
        assert np.all(np.isin(planted[c], t)), (c, np.setdiff1d(planted[c], t))
        assert np.all(a[np.isin(t, planted[c])] < 0)
        n_sp += t.size
        n_extra += t.size - planted[c].size
        nl = sig["noise_level"][c]
        assert isinstance(nl, float)
        # the same library call, the same seed and method, on a fresh copy: identical
        assert nl == float(fresh[c]), (c, nl, float(fresh[c]))
        ratios.append(nl / A_SD[c])
    ratios = np.array(ratios)
    assert np.all(np.abs(ratios - 1.0) <= NOISE_TOL), ratios
    print("[T60a] %d spikes on 4 channels (%d planted, %d others), every amplitude equal to the "
          "trace at its sample; noise level / planted SD = %s (tolerance %.0f %%); equal to "
          "get_noise_levels(seed %d, mad) on a fresh copy"
          % (n_sp, 4 * A_PER, n_extra, np.array2string(ratios, precision=4), 100 * NOISE_TOL,
             si.NOISE_SEED))


def test_t60b_gains():
    """T60b: with gains 0.5 the unit is "uV" and every value half the raw one; si.read of a saved
    folder gives the same; with a band-pass the noise is that of the processed signal."""
    _need_si()
    from spikeinterface.core import get_noise_levels
    from sbitool import recordings
    from sbitool.recordings import si
    x, _planted = _adapter_traces()
    raw = si.from_recording(_numpy_rec(x, A_FS), _det())
    scaled_rec = _numpy_rec(x, A_FS, gains=A_GAIN, offsets=A_OFFSET)
    sc = si.from_recording(scaled_rec, _det())
    assert sc.signal["unit"] == "uV" and raw.signal["unit"] == "raw"
    for c in range(4):
        assert np.array_equal(sc.spikes[c], raw.spikes[c]), c
        # x 0.5 is exact in binary floating point: equality, the offset not applied
        assert sc.signal["noise_level"][c] == 0.5 * raw.signal["noise_level"][c], c
        assert np.array_equal(sc.signal["amplitude"][c], 0.5 * raw.signal["amplitude"][c]), c
    # the file route: a binary folder keeps the gains
    folder = os.path.join(_tmpdir("t60b"), "raw")
    _numpy_rec(x, A_FS, gains=A_GAIN, offsets=A_OFFSET).save(folder=folder, n_jobs=1,
                                                               progress_bar=False, verbose=False)
    rd = recordings.read(folder, "spikeinterface", reader="binaryfolder", detection=_det())
    assert rd.signal["unit"] == "uV"
    for c in range(4):
        assert np.array_equal(rd.spikes[c], sc.spikes[c])
        assert rd.signal["noise_level"][c] == sc.signal["noise_level"][c]
        assert np.array_equal(rd.signal["amplitude"][c], sc.signal["amplitude"][c])
    # block 59: the noise level is the one of the signal the detection saw
    bp = si.from_recording(_numpy_rec(x, A_FS, gains=A_GAIN, offsets=A_OFFSET), _det(),
                           preprocessing=[BAND])
    proc = si.preprocess(_numpy_rec(x, A_FS, gains=A_GAIN, offsets=A_OFFSET), [BAND])
    ref = get_noise_levels(proc, return_in_uV=False, method="mad",
                           random_slices_kwargs={"seed": si.NOISE_SEED})
    assert bp.signal["unit"] == "uV"
    rel = []
    for c in range(4):
        assert bp.signal["noise_level"][c] == float(np.float64(ref[c]) * A_GAIN), c
        rel.append(bp.signal["noise_level"][c] / sc.signal["noise_level"][c])
    print("[T60b] gains 0.5, offset 3.0: unit uV, spikes unchanged, 4 noise levels and %d "
          "amplitudes exactly half the raw ones; the same through si.read of a binary folder; "
          "with the band-pass 300-3000 Hz the noise level equals get_noise_levels of the "
          "processed signal x gain (band-passed / unfiltered noise level: %s)"
          % (sum(a.size for a in sc.signal["amplitude"].values()),
             np.array2string(np.array(rel), precision=3)))


# ------------------------------------------------------------ T60c

def test_t60c_check():
    """T60c: Recording.check on signal: valid passes; each fault refused naming it."""
    from sbitool.interfaces import Recording
    spikes = {1: np.array([3, 7, 9], dtype=np.int64), 2: np.array([5], dtype=np.int64),
              4: np.zeros(0, dtype=np.int64)}

    def good():
        return {"unit": "uV", "noise_level": {1: 2.5, 2: 0.0, 4: 1.0},
                "amplitude": {1: np.array([-10.0, -12.5, -9.0], dtype=np.float32),
                              2: np.array([-3.0], dtype=np.float32),
                              4: np.zeros(0, dtype=np.float32)}}

    def rec(sig):
        return Recording(name="r", spikes=spikes, fs_raw_hz=1000.0, n_samples=100, signal=sig)

    assert rec(None).check() == []
    assert rec(good()).check() == [], rec(good()).check()
    g = good()
    g["unit"] = "raw"
    assert rec(g).check() == []
    faults = []

    def fault(label, mutate, *words):
        g = good()
        mutate(g)
        probs = rec(g).check()
        assert probs, "%s: not refused" % label
        msg = "; ".join(probs)
        for w in words:
            assert w in msg, "%s: the refusal does not name %r: %s" % (label, w, msg)
        faults.append(label)

    fault("missing electrode (noise)", lambda g: g["noise_level"].pop(4), "noise_level", "[4]")
    fault("missing electrode (amplitude)", lambda g: g["amplitude"].pop(2), "amplitude", "[2]")
    fault("extra electrode", lambda g: g["noise_level"].update({9: 1.0}), "noise_level", "9")
    fault("length differs", lambda g: g["amplitude"].update(
        {1: np.array([-1.0, -2.0], dtype=np.float32)}), "amplitude[1]", "2 values for 3")
    fault("NaN amplitude", lambda g: g["amplitude"][1].__setitem__(1, np.nan), "amplitude[1]",
          "finite")
    fault("inf amplitude", lambda g: g["amplitude"][2].__setitem__(0, -np.inf),
          "amplitude[2]", "finite")
    fault("NaN noise", lambda g: g["noise_level"].update({1: float("nan")}), "noise_level[1]")
    fault("negative noise", lambda g: g["noise_level"].update({2: -0.1}), "noise_level[2]",
          ">= 0")
    fault("bool noise", lambda g: g["noise_level"].update({2: True}), "noise_level[2]")
    fault("wrong unit", lambda g: g.update(unit="mV"), "signal.unit", "mV")
    fault("missing key", lambda g: g.pop("unit"), "exactly the keys")
    fault("extra key", lambda g: g.update(offset=0.0), "exactly the keys")
    fault("not a dict", lambda g: g.clear() or g.update(x=1), "exactly the keys")
    fault("float64 amplitude", lambda g: g["amplitude"].update(
        {2: np.array([-3.0])}), "amplitude[2]", "float32")
    fault("list amplitude", lambda g: g["amplitude"].update({2: [-3.0]}), "amplitude[2]")
    probs = rec("x").check()
    assert probs and "signal" in probs[0], probs
    faults.append("signal not a dict")
    print("[T60c] None and two valid signals pass; %d faults refused naming the field: %s"
          % (len(faults), ", ".join(faults)))


# ------------------------------------------------------------ T60d

def test_t60d_no_signal():
    """T60d: a sorting and a ptrain folder have signal None."""
    _need_si()
    from spikeinterface.core import NpzSortingExtractor, NumpySorting
    from sbitool import recordings
    from sbitool.recordings import si
    rng = np.random.default_rng(SEED + 4)
    n, fs = 5000, 1000.0
    trains = {u: np.sort(rng.choice(n, size=30, replace=False)).astype(np.int64)
              for u in range(1, 5)}
    srt = NumpySorting.from_unit_dict([trains], sampling_frequency=fs)
    r1 = si.from_sorting(srt, n)
    assert r1.signal is None and r1.check() == []
    path = os.path.join(_tmpdir("t60d"), "s.npz")
    NpzSortingExtractor.write_sorting(srt, path)
    r2 = recordings.read(path, "spikeinterface", reader="npz", n_samples=n)
    assert r2.signal is None and r2.source["kind"] == "sorting"
    _need_extractor()
    T49 = _t49()
    folder = T49._write_folder(os.path.join(_tmpdir("t60d_p"), "rec"), {
        e: np.sort(rng.choice(n, size=20, replace=False)).astype(np.int64)
        for e in range(T49.BASE, T49.BASE + T49.GW * T49.GW)}, n)
    r3 = recordings.read(folder, "ptrain", **T49._options())
    assert r3.signal is None
    print("[T60d] from_sorting, si.read of an npz sorting and a ptrain folder: signal None")


# ------------------------------------------------------------ the session case

def _t49():
    """Block 49's suite as a module: its device, its ptrain helpers and, through
    block 45's, the bundle export (as test_smoke_tool_bursts.py loads it)."""
    if "T49" not in _CASE:
        path = os.path.join(HERE, "test_smoke_tool_session.py")
        spec = importlib.util.spec_from_file_location("_t49_suite_signal", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _CASE["T49"] = mod
    return _CASE["T49"]


def _session_raw(T49, n_samples):
    """(x float32 (n_samples, 16) raw, planted {electrode id: sorted samples},
    the SpikeInterface recording with gains S_GAIN and a probe on block 49's
    grid: electrode e at ((e - BASE) % GW, (e - BASE) // GW) x PITCH)."""
    import probeinterface
    rng = np.random.default_rng(SEED + 49)
    ids = list(range(T49.BASE, T49.BASE + T49.GW * T49.GW))
    x = rng.normal(0.0, S_SD, size=(n_samples, len(ids)))
    planted = {}
    others = [e for e in ids if e != SILENT_ID]
    counts = 30 + 7 * rng.permutation(len(others))      # distinct counts: no tie in the rates
    gap = 6                                              # samples between slots
    n_slots = (n_samples - 20) // gap
    for e, k in zip(others, counts):
        c = ids.index(e)
        s = 10 + np.sort(rng.permutation(n_slots)[:int(k)]) * gap
        if e == ZERO_ID:
            x[:, c] = 0.0
        x[s, c] -= rng.uniform(*S_DEPTH, size=s.size) * S_SD
        planted[e] = s.astype(np.int64)
    planted[SILENT_ID] = np.zeros(0, dtype=np.int64)
    x = x.astype(np.float32)
    rec = _numpy_rec(x, T49.FS, gains=S_GAIN, offsets=0.0, channel_ids=ids)
    pos = np.array([[((e - T49.BASE) % T49.GW) * T49.PITCH, ((e - T49.BASE) // T49.GW) * T49.PITCH]
                    for e in ids])
    probe = probeinterface.Probe(ndim=2, si_units="um")
    probe.set_contacts(positions=pos, shapes="circle", shape_params={"radius": 5})
    probe.set_device_channel_indices(np.arange(len(ids)))
    rec.set_probe(probe)                                 # in place (spikeinterface 0.106)
    return x, planted, rec, ids


def _case():
    """One bundle (block 49's extraction with the default detection), and three
    recordings that fit it: raw voltage (a binary folder), a ptrain folder and an
    npz sorting; the sessions on each."""
    if "S_raw" in _CASE:
        return _CASE
    _need_si()
    _need_extractor()
    from spikeinterface.core import NpzSortingExtractor, NumpySorting
    from sbitool import session
    T49 = _t49()
    T45 = T49._t45()
    side = T45._sim_sidecar()
    n_samples = T45._n_samples(side)
    ext = dict(T45._extraction(side), grid_width=T49.GW, index_base=T49.BASE,
               pitch_um=T49.PITCH, fs_raw_hz=T49.FS, mfr_threshold_hz=T49.MFR_THR,
               detection=_det())
    bpath = T45._bundle_with_extraction(ext)
    x, planted, rec, ids = _session_raw(T49, n_samples)
    raw_dir = os.path.join(_tmpdir("t60e_raw"), "raw")
    rec.save(folder=raw_dir, n_jobs=1, progress_bar=False, verbose=False)
    raw_opt = {"reader": "binaryfolder"}
    ptrain_dir = T49._write_folder(os.path.join(_tmpdir("t60e_p"), "rec"), planted, n_samples)
    srt = NumpySorting.from_unit_dict([{e: t for e, t in planted.items() if t.size}],
                                      sampling_frequency=T49.FS)
    srt_path = os.path.join(_tmpdir("t60e_s"), "s.npz")
    NpzSortingExtractor.write_sorting(srt, srt_path)
    pos = {str(e): [((e - T49.BASE) % T49.GW) * T49.PITCH, ((e - T49.BASE) // T49.GW) * T49.PITCH]
           for e in ids if planted[e].size}
    srt_opt = {"reader": "npz", "n_samples": n_samples, "positions_um": pos}
    _CASE.update(n_samples=n_samples, bpath=bpath, x=x, planted=planted, ids=ids,
                 raw=(raw_dir, "spikeinterface", raw_opt),
                 ptrain=(ptrain_dir, "ptrain", T49._options()),
                 sorting=(srt_path, "spikeinterface", srt_opt))
    for k in ("raw", "ptrain", "sorting"):
        path, adapter, opt = _CASE[k]
        _CASE["S_" + k] = session.Session(bpath, path, adapter, dict(opt))
    return _CASE


def test_t60e_session():
    """T60e: statistics' five signal keys by numpy on the planted spikes; None where stated;
    describe()["signal_unit"]; spike trains give None."""
    from sbitool import session
    assert session.SIGNAL_STAT_KEYS == ("noise_level", "amp_median", "amp_q25", "amp_q75",
                                        "snr")
    c = _case()
    S = c["S_raw"]
    T49 = c["T49"]
    keys = session.STAT_KEYS + session.BURST_STAT_KEYS + session.SIGNAL_STAT_KEYS
    d = S.describe()
    assert d["signal_unit"] == "uV", d["signal_unit"]
    x, planted, ids = c["x"], c["planted"], c["ids"]
    rec = S._recording
    # the detection finds exactly the planted peaks (so "k planted spikes" is literal)
    for e in ids:
        assert np.array_equal(rec.spikes[e], planted[e]), (e, rec.spikes[e].size,
                                                           planted[e].size)
    T = c["n_samples"] / T49.FS
    spans = [(None, None, 0.0, T), (0.25 * T, 0.75 * T, 0.25 * T, 0.75 * T),
             (0.0, 0.1 * T, 0.0, 0.1 * T)]
    n_es, n_amp, sizes = 0, 0, set()
    for a, b, t0, t1 in spans:
        st = S.statistics(a, b)
        assert sorted(st) == ids
        for e in ids:
            v = st[e]
            assert tuple(v) == keys, tuple(v)
            col = ids.index(e)
            t = planted[e] / T49.FS
            sel = planted[e][(t >= t0) & (t < t1)]
            noise = rec.signal["noise_level"][e]
            assert v["noise_level"] == noise and isinstance(noise, float)
            if e == ZERO_ID:
                assert noise == 0.0, noise
            else:
                assert abs(noise / (S_SD * S_GAIN) - 1.0) <= NOISE_TOL, (e, noise)
            if sel.size == 0:
                assert v["amp_median"] is None and v["amp_q25"] is None \
                    and v["amp_q75"] is None and v["snr"] is None, (e, v)
                continue
            # by hand: the planted trace values (float32) x gain, numpy's linear quantiles
            amp = (x[sel, col].astype(np.float64) * S_GAIN).astype(np.float32)
            q = np.quantile(amp, [0.25, 0.5, 0.75], method="linear")
            assert (v["amp_q25"], v["amp_median"], v["amp_q75"]) == tuple(float(u) for u in q), \
                (e, v, q)
            assert v["amp_q25"] <= v["amp_median"] <= v["amp_q75"] < 0
            if noise == 0.0:
                assert v["snr"] is None, (e, v["snr"])
            else:
                assert v["snr"] == abs(float(q[1])) / noise, (e, v["snr"])
            n_es += 1
            n_amp += sel.size
            sizes.add(int(sel.size))
    st = S.statistics()
    assert st[SILENT_ID]["amp_median"] is None and st[SILENT_ID]["snr"] is None
    assert st[SILENT_ID]["noise_level"] is not None
    # an empty span for every electrode: a span between two slots of no spike
    allt = np.unique(np.concatenate([planted[e] for e in ids])) / T49.FS
    g = int(np.argmax(np.diff(allt)))
    e0, e1 = allt[g] + 0.5 / T49.FS, allt[g + 1]
    st = S.statistics(e0, e1)
    for e in ids:
        assert st[e]["n"] == 0 and st[e]["amp_median"] is None and st[e]["snr"] is None, e
        assert st[e]["noise_level"] == rec.signal["noise_level"][e]
    # spike trains: no signal
    for k in ("ptrain", "sorting"):
        Sk = c["S_" + k]
        assert Sk._recording.signal is None
        assert Sk.describe()["signal_unit"] is None
        for e, v in Sk.statistics().items():
            assert tuple(v) == keys
            assert all(v[kk] is None for kk in session.SIGNAL_STAT_KEYS), (k, e, v)
    ratio = [rec.signal["noise_level"][e] / (S_SD * S_GAIN) for e in ids if e != ZERO_ID]
    print("[T60e] raw voltage with gains 0.25 (unit uV): detection = the %d planted peaks; %d "
          "electrode-spans with spikes (%d amplitudes, k from %d to %d) equal numpy's quantiles "
          "and |median| / noise; noise level / planted SD x gain in [%.4f, %.4f]; silent "
          "electrode, empty span: None; noise level 0 (electrode %d): snr None; ptrain and "
          "sorting: signal_unit None, five values None"
          % (sum(p.size for p in planted.values()), n_es, n_amp, min(sizes), max(sizes),
             min(ratio), max(ratio), ZERO_ID))


def _contract_session():
    """The contract commit's session.py as a module (git show), or SkipTest."""
    try:
        src = subprocess.run(["git", "-C", _REPO, "show", "%s:sbitool/session.py"
                              % CONTRACT_COMMIT], capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        raise unittest.SkipTest("the contract commit %s is not readable with git: %s"
                                % (CONTRACT_COMMIT, exc))
    path = os.path.join(_tmpdir("t60f_old"), "session_%s.py" % CONTRACT_COMMIT)
    with open(path, "wb") as fh:
        fh.write(src)
    spec = importlib.util.spec_from_file_location("_session_%s" % CONTRACT_COMMIT, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _same(a, b):
    """Equal values, bit for bit for floats (None, int and float alike)."""
    if a is None or b is None:
        return a is None and b is None
    if type(a) is not type(b):
        return False
    if isinstance(a, float):
        return np.float64(a).tobytes() == np.float64(b).tobytes()
    return a == b


def test_t60f_unchanged():
    """T60f: the six keys of blocks 49 and 64 and describe() equal the contract commit's."""
    from sbitool import session
    c = _case()
    old = _contract_session()
    assert old.STAT_KEYS + old.BURST_STAT_KEYS == session.STAT_KEYS + session.BURST_STAT_KEYS
    T = c["n_samples"] / c["T49"].FS
    n = 0
    for k in ("raw", "ptrain", "sorting"):
        path, adapter, opt = c[k]
        So = old.Session(c["bpath"], path, adapter, dict(opt))
        Sn = c["S_" + k]
        for a, b in ((None, None), (0.25 * T, 0.75 * T), (0.0, 0.1 * T)):
            for par in (None, {"max_begin_isi_s": 2.0, "max_end_isi_s": 3.0, "min_ibi_s": 0.0,
                               "min_duration_s": 0.0, "min_spikes": 2}):
                so, sn = So.statistics(a, b, bursts=par), Sn.statistics(a, b, bursts=par)
                assert sorted(so) == sorted(sn)
                for e in so:
                    assert tuple(sn[e])[:6] == tuple(so[e]), (k, e, tuple(sn[e]))
                    for kk in so[e]:
                        assert _same(so[e][kk], sn[e][kk]), (k, e, kk, so[e][kk], sn[e][kk])
                    n += 1
        do, dn = So.describe(), Sn.describe()
        assert list(dn) == list(do) + ["signal_unit", "detection_applied",
                                       "preprocessing_applied"], list(dn)
        assert {kk: dn[kk] for kk in do} == do, k
    print("[T60f] %d electrode-spans (raw voltage, ptrain, sorting; 3 spans; default and dense "
          "burst parameters): the 6 keys of blocks 49 and 64 bit for bit those of %s's "
          "session.py; describe() equal but the added signal_unit" % (n, CONTRACT_COMMIT))


CHECKS = [("test_t60a_adapter", test_t60a_adapter),
          ("test_t60b_gains", test_t60b_gains),
          ("test_t60c_check", test_t60c_check),
          ("test_t60d_no_signal", test_t60d_no_signal),
          ("test_t60e_session", test_t60e_session),
          ("test_t60f_unchanged", test_t60f_unchanged)]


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
