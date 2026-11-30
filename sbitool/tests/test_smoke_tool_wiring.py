#!/usr/bin/env python3
"""Smoke test of block 65: the bundle's preprocessing reaches the reader
(specs/SPEC.md block 65, "Test oracles", checks T65*).

The fixture: a small synthetic raw recording (9 channels on a 3 x 3 probe of
pitch 60 um, 2 s at 10 kHz, float32) saved by SpikeInterface as a
binaryfolder, white noise of SD 1, 10 planted negative peaks of 15 SD per
channel (the channels' peaks at distinct slots) and a common-mode sine of
60 SD at 1000 Hz on every channel, which raises the detector's noise level so
that the planted peaks are hidden from it. The steps: a band-pass 300 to 3000
Hz of order 2, then the average reference over all channels (which removes
the common mode; the band-pass alone does not, 1000 Hz is in the band).

Every check is SKIP where the Sbi-extractor's checkout (SBIX_DIR or
SBIX_CLONE) or spikeinterface is absent.

Checks
    test_t65a_applied       from_file with a manifest whose extraction holds the steps:
                            preprocessing_applied (result and meta) equals the steps; the
                            recording's source holds them; every planted peak found; the
                            spikes and windows equal a direct read with the detection and
                            the steps; the manifest is not modified
    test_t65b_absent        the same manifest without the key (and with None): the spikes and
                            windows of the contract commit's from_file, preprocessing_applied
                            None; the planted peaks hidden; [] gives None's spikes and reports []
    test_t65c_spike_trains  a ptrain folder and a spikeinterface sorting: preprocessing_applied
                            None whatever the manifest holds, the windows those of the manifest
                            without the key
    test_t65d_refusals      an option `preprocessing` refused by from_file (WindowsError) and by
                            the windows and infer commands (exit 2, nothing written) with the
                            sentence of `detection`; `detection`'s refusal unchanged; the
                            windows command with the steps writes preprocessing_applied in meta
    test_t65s_session       a raw-voltage session (block 49's 4 x 4 device and bundle, as T60e
                            builds it, at 10 kHz with T65a's common mode) whose bundle's
                            extraction holds the steps: its spikes equal recordings.read with the
                            detection and the steps, the planted peaks found; describe() reports
                            both applied; without the key the spikes of the code before
                            (9ec954f's session.py), preprocessing_applied None; a spike-train
                            session reports None for both; the user's option refused with the
                            sentence

The existing windows, infer and session suites are run on their own (they take
minutes): test_smoke_tool_windows.py, test_smoke_tool_infer.py,
test_smoke_tool_session.py.

Run
    SBIX_CLONE=<the Sbi-extractor's checkout> PYTHONDONTWRITEBYTECODE=1 \
        python3 sbitool/tests/test_smoke_tool_wiring.py [check ...]
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full
        message of every failure. Exit 1 if any check failed, errored or
        is still TODO.

Pure ASCII, LF only.
"""

import contextlib
import copy
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import unittest
from unittest import mock

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np  # noqa: E402

from sbitool import _sources  # noqa: E402
from sbitool import schema as S  # noqa: E402

SEED = 20261130  # every random number of this file derives from it
_TMP = []

# the contract commit of block 65: its windows.py is "today's code" (T65b)
CONTRACT_COMMIT = "f116a48"

FS, N, SIDE, PITCH = 10000.0, 20000, 3, 60.0
NC = SIDE * SIDE
N_PEAKS, PEAK_SD = 10, 15.0
CM_AMP, CM_HZ = 60.0, 1000.0
TOL_SAMPLES = 2                  # a found peak matches a planted one within this
W_LEN = 7                        # the manifest's W: K = 2 s / 0.02 s = 100 bins, 14 windows

BAND = {"name": "bandpass_filter",
        "params": {"freq_min": 300.0, "freq_max": 3000.0, "filter_order": 2}}
CAR_ALL = {"name": "common_reference", "params": {"operator": "average", "by": "all"}}
STEPS = [BAND, CAR_ALL]

REFUSAL = ("--option preprocessing is refused: the preprocessing is the bundle's (its "
           "extraction.preprocessing), never the user's")
REFUSAL_DET = ("--option detection is refused: the detection is the bundle's (its "
               "extraction.detection), never the user's")


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)


def _need():
    try:
        _sources.extractor_dir()
    except _sources.SourceError as exc:
        raise unittest.SkipTest("the Sbi-extractor's checkout is absent (set SBIX_DIR or "
                                "SBIX_CLONE): %s" % exc)
    try:
        import spikeinterface  # noqa: F401
        import probeinterface  # noqa: F401
    except ImportError as exc:
        raise unittest.SkipTest("spikeinterface or probeinterface not installed: %s" % exc)


def _W():
    from sbitool import windows
    return windows


def _extraction(**kw):
    e = {"electrodes_per_subset": NC, "n_subsets": 1, "mfr_threshold_hz": 0.0,
         "w_size_s": 0.02, "gaussian_window_s": 0.04, "grid_width": SIDE, "index_base": 0,
         "pitch_um": PITCH, "fs_raw_hz": FS, "detection": dict(S.DETECTION_DEFAULT)}
    e.update(kw)
    probs = S.validate_extraction(e)
    assert not probs, "the test's extraction is not valid: %s" % probs
    return e


def _manifest(**kw):
    return {"extraction": _extraction(**kw), "W": W_LEN}


# ------------------------------------------------------------ the fixture

_FIX = {}


def _fixture():
    """The raw binaryfolder, its planted peaks, a ptrain folder and a
    spikeinterface sorting of the planted trains (cached)."""
    if _FIX:
        return _FIX
    import probeinterface
    import scipy.io as sio
    from spikeinterface.core import NpzSortingExtractor, NumpyRecording, NumpySorting
    rng = np.random.default_rng(SEED)
    t = np.arange(N) / FS
    x = rng.normal(0.0, 1.0, size=(N, NC))
    shape = np.array([0.3, 0.7, 1.0, 0.7, 0.3])
    # distinct slots for every channel's peaks (so that the average over channels holds at
    # most one peak at a time), 150 samples apart, 500 samples from either end
    n_slots = (N - 1000) // 150
    slots = rng.permutation(n_slots)[:N_PEAKS * NC].reshape(NC, N_PEAKS)
    planted = {}
    for c in range(NC):
        s = 500 + np.sort(slots[c]) * 150 + rng.integers(0, 40, size=N_PEAKS)
        for k in s:
            x[k - 2:k + 3, c] -= PEAK_SD * shape
        planted[c] = s.astype(np.int64)
    x += CM_AMP * np.sin(2 * np.pi * CM_HZ * t)[:, None]
    rec = NumpyRecording([x.astype(np.float32)], sampling_frequency=FS,
                         channel_ids=np.arange(NC))
    probe = probeinterface.Probe(ndim=2, si_units="um")
    probe.set_contacts(positions=np.array([[PITCH * (c % SIDE), PITCH * (c // SIDE)]
                                           for c in range(NC)]),
                       shapes="circle", shape_params={"radius": 5})
    probe.set_device_channel_indices(np.arange(NC))
    rec.set_probe(probe)
    root = _tmpdir("w65")
    raw = os.path.join(root, "raw")
    rec.save(folder=raw, n_jobs=1, progress_bar=False, verbose=False)
    # the planted trains as spike trains: a ptrain folder (ids = channel = linear index,
    # base 0, row-major as the probe) and a spikeinterface sorting
    pfolder = os.path.join(root, "ptrain")
    os.makedirs(pfolder)
    for e, tr in planted.items():
        r = np.zeros((N, 1), dtype=np.uint8)
        r[tr, 0] = 1
        sio.savemat(os.path.join(pfolder, "ptrain_%d.mat" % e), {"ptrain": r}, format="5",
                    do_compression=True)
    sorting = NumpySorting.from_unit_dict([{int(e): tr for e, tr in planted.items()}],
                                          sampling_frequency=FS)
    spath = os.path.join(root, "sorting.npz")
    NpzSortingExtractor.write_sorting(sorting, spath)
    _FIX.update(raw=raw, planted=planted, ptrain=pfolder, sorting=spath, root=root)
    return _FIX


def _match(planted, found, tol):
    used = np.zeros(found.size, bool)
    missed = 0
    for s in planted:
        idx = np.nonzero((~used) & (np.abs(found - s) <= tol))[0]
        if idx.size:
            used[idx[0]] = True
        else:
            missed += 1
    return missed, int((~used).sum())


def _counts(rec, planted):
    """[planted, found, missed, spurious] over the channels."""
    tot = [0, 0, 0, 0]
    for c, tr in planted.items():
        found = np.asarray(rec.spikes.get(c, np.zeros(0, np.int64)))
        missed, spur = _match(tr, found, TOL_SAMPLES)
        tot[0] += tr.size
        tot[1] += found.size
        tot[2] += missed
        tot[3] += spur
    return tot


def _same_spikes(a, b, label):
    assert sorted(a.spikes) == sorted(b.spikes), (label, sorted(a.spikes), sorted(b.spikes))
    for e in a.spikes:
        assert np.array_equal(a.spikes[e], b.spikes[e]), (label, e)


def _contract_windows():
    """sbitool/windows.py of the contract commit (today's code), loaded under
    another name."""
    try:
        src = subprocess.run(["git", "-C", _REPO, "show",
                              CONTRACT_COMMIT + ":sbitool/windows.py"],
                             check=True, capture_output=True, text=True).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        raise unittest.SkipTest("the contract commit %s is not readable here: %s"
                                % (CONTRACT_COMMIT, exc))
    path = os.path.join(_tmpdir("t65b"), "windows_contract.py")
    with open(path, "w") as f:
        f.write(src)
    spec = importlib.util.spec_from_file_location("windows_contract", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


RAW_OPTS = {"reader": "binaryfolder"}


# ------------------------------------------------------------ checks

def test_t65a_applied():
    """the bundle's steps reach the adapter for raw voltage (block 65)."""
    _need()
    from sbitool import recordings
    W = _W()
    fx = _fixture()
    man = _manifest(preprocessing=copy.deepcopy(STEPS))
    before = copy.deepcopy(man)
    r = W.from_file(man, fx["raw"], "spikeinterface", dict(RAW_OPTS))
    assert man == before, "from_file modified the manifest"
    assert r["preprocessing_applied"] == STEPS, r["preprocessing_applied"]
    assert r["preprocessing_applied"] is not man["extraction"]["preprocessing"]
    assert r["meta"]["preprocessing_applied"] == STEPS, r["meta"]
    assert json.loads(json.dumps(r["meta"]))["preprocessing_applied"] == STEPS
    assert r["detection_applied"] == S.DETECTION_DEFAULT
    rec = r["recording"]
    assert rec.source["preprocessing"] == STEPS and rec.source["is_filtered"] is True, rec.source
    c = _counts(rec, fx["planted"])
    # every planted peak found; spurious: P(Gaussian < -5 SD) = 2.9e-7 per sample, 1.8e5
    # samples, 0.05 expected; 2 allowed
    assert c[2] == 0 and c[3] <= 2, "planted %d, found %d, missed %d, spurious %d" % tuple(c)
    direct = recordings.read(fx["raw"], "spikeinterface", detection=dict(S.DETECTION_DEFAULT),
                             preprocessing=copy.deepcopy(STEPS), **RAW_OPTS)
    _same_spikes(rec, direct, "from_file vs a direct read with the steps")
    ref = W.extract(direct, man["extraction"], W_LEN)[0]
    assert r["windows"].shape == (14, W_LEN), r["windows"].shape
    assert np.array_equal(r["windows"], ref), "the windows differ from the direct read's"
    print("[T65a] with the steps: planted %d, found %d, missed %d, spurious %d; %d windows "
          "equal to a direct read's" % (c[0], c[1], c[2], c[3], r["windows"].shape[0]))


def test_t65b_absent():
    """without the key: today's code, None reported (block 65)."""
    _need()
    W = _W()
    fx = _fixture()
    old = _contract_windows()
    man_abs = _manifest()
    assert "preprocessing" not in man_abs["extraction"]
    r_old = old.from_file(man_abs, fx["raw"], "spikeinterface", dict(RAW_OPTS))
    c_old = _counts(r_old["recording"], fx["planted"])
    # the common mode hides (nearly) every planted peak from today's code
    assert c_old[2] >= 0.9 * c_old[0], c_old
    out = {}
    for label, man in (("absent", man_abs), ("None", _manifest(preprocessing=None))):
        r = W.from_file(man, fx["raw"], "spikeinterface", dict(RAW_OPTS))
        assert r["preprocessing_applied"] is None and r["meta"]["preprocessing_applied"] is None
        _same_spikes(r["recording"], r_old["recording"], label)
        assert np.array_equal(r["windows"], r_old["windows"]), label
        assert np.array_equal(r["x"], r_old["x"]), label
        for k in ("subregion", "window_idx", "t_start_s"):
            assert np.array_equal(r["ids"][k], r_old["ids"][k]), (label, k)
        # every key of today's meta, with today's values (the extraction: the manifest's own,
        # which holds the key None in the second case)
        for k, v in r_old["meta"].items():
            want = json.loads(json.dumps(man["extraction"])) if k == "extraction" else v
            assert r["meta"][k] == want, (label, k)
        assert r["recording"].source["preprocessing"] is None
        out[label] = r
    # [] is not None: no step, the spikes of None, and the empty list reported as applied
    r_e = W.from_file(_manifest(preprocessing=[]), fx["raw"], "spikeinterface", dict(RAW_OPTS))
    _same_spikes(r_e["recording"], r_old["recording"], "[]")
    assert np.array_equal(r_e["windows"], r_old["windows"])
    assert r_e["preprocessing_applied"] == [] and r_e["meta"]["preprocessing_applied"] == []
    print("[T65b] without the key (absent, None): the contract commit %s's from_file, planted "
          "%d, found %d, missed %d, spurious %d; preprocessing_applied None; [] the same spikes, "
          "reported []" % (CONTRACT_COMMIT, c_old[0], c_old[1], c_old[2], c_old[3]))


def test_t65c_spike_trains():
    """spike trains: None whatever the manifest holds (block 65)."""
    _need()
    W = _W()
    fx = _fixture()
    cases = [("ptrain", fx["ptrain"], "ptrain",
              {"fs_raw_hz": FS, "grid_width": SIDE, "index_base": 0, "pitch_um": PITCH}),
             ("sorting", fx["sorting"], "spikeinterface",
              {"reader": "npz", "n_samples": N, "grid": (SIDE, 0, PITCH)})]
    n = 0
    for label, path, adapter, opts in cases:
        base = W.from_file(_manifest(), path, adapter, dict(opts))
        assert base["preprocessing_applied"] is None
        for pre in (copy.deepcopy(STEPS), [], None):
            for det in (dict(S.DETECTION_DEFAULT), None):
                man = _manifest(preprocessing=pre, detection=det)
                r = W.from_file(man, path, adapter, dict(opts))
                assert r["preprocessing_applied"] is None, (label, pre, det)
                assert r["meta"]["preprocessing_applied"] is None, (label, pre, det)
                assert r["detection_applied"] is None, (label, pre, det)
                assert np.array_equal(r["windows"], base["windows"]), (label, pre, det)
                _same_spikes(r["recording"], base["recording"], label)
                n += 1
        c = _counts(base["recording"], fx["planted"])
        assert c[2] == 0 and c[3] == 0, (label, c)
    print("[T65c] %d reads of a ptrain folder and a spikeinterface sorting with the steps, [] "
          "or None, a detection or None: preprocessing_applied None, the windows of the "
          "manifest without the key" % n)


def _run(main, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


def _stand_in(manifest):
    class _B(object):
        pass
    b = _B()
    b.manifest = manifest
    b.path = "stand-in"
    return b


def test_t65d_refusals():
    """the user's preprocessing refused by from_file and both commands (block 65)."""
    _need()
    from sbitool import bundle as bundle_mod
    from sbitool import infer
    W = _W()
    fx = _fixture()
    d = _tmpdir("t65d")
    man = _manifest(preprocessing=copy.deepcopy(STEPS))
    user = json.dumps([BAND])
    # from_file: WindowsError with the sentence, for any value (None included: the key)
    for val in ([BAND], None, []):
        try:
            W.from_file(man, fx["raw"], "spikeinterface", dict(RAW_OPTS, preprocessing=val))
        except W.WindowsError as exc:
            assert str(exc) == REFUSAL, str(exc)
        else:
            raise AssertionError("from_file accepted the user's preprocessing %r" % (val,))
    # the windows command: exit 2, the sentence, nothing written; the bundle is never read
    calls = []

    def read(path):
        calls.append(path)
        return _stand_in(man)
    with mock.patch.object(bundle_mod, "read", read):
        for key, val, sentence in (("preprocessing", user, REFUSAL),
                                   ("detection", json.dumps(S.DETECTION_DEFAULT), REFUSAL_DET)):
            out = os.path.join(d, "w_%s.npz" % key)
            code, so, se = _run(W.main, ["--bundle", "b.sbibundle", "--recording", fx["raw"],
                                         "--adapter", "spikeinterface", "--option",
                                         "reader=binaryfolder", "--option",
                                         "%s=%s" % (key, val), "--out", out])
            assert code == W.EXIT_ARGS, (code, so, se)
            assert se == "sbitool windows: %s\n" % sentence, se
            assert not os.path.exists(out)
        assert calls == [], calls
        # the infer command: exit 2, the sentence, nothing written
        for key, val, sentence in (("preprocessing", user, REFUSAL),
                                   ("detection", json.dumps(S.DETECTION_DEFAULT), REFUSAL_DET)):
            out = os.path.join(d, "i_%s" % key)
            code, so, se = _run(infer.main, ["--bundle", "b.sbibundle", "--recording", fx["raw"],
                                             "--adapter", "spikeinterface", "--option",
                                             "reader=binaryfolder", "--option",
                                             "%s=%s" % (key, val), "--out", out])
            assert code == infer.EXIT_ARGS, (code, so, se)
            assert se == "sbitool infer: %s\n" % sentence, se
            assert not os.path.exists(out)
        assert calls == [], calls
        # the windows command with the bundle's steps: they reach the reader and the meta
        out = os.path.join(d, "ok.npz")
        code, so, se = _run(W.main, ["--bundle", "b.sbibundle", "--recording", fx["raw"],
                                     "--adapter", "spikeinterface", "--option",
                                     "reader=binaryfolder", "--out", out])
    assert code == 0 and so.strip().splitlines()[-1] == "WINDOWS OK: 14 window(s) of 1 " \
        "subregion(s)", (code, so, se)
    with np.load(out, allow_pickle=False) as z:
        meta = json.loads(str(z["meta"]))
        win = z["windows"].copy()
    assert meta["preprocessing_applied"] == STEPS, meta
    ref = W.from_file(man, fx["raw"], "spikeinterface", dict(RAW_OPTS))["windows"]
    assert np.array_equal(win, ref)
    print("[T65d] from_file refuses the option (3 values); windows and infer exit 2 with the "
          "sentence for preprocessing and for detection, nothing written, the bundle not read; "
          "the windows command writes preprocessing_applied")


S_FS = 10000.0                   # T65s: T65a's rate, so that T65a's steps and common mode apply
S_CONTRACT = "9ec954f"           # T65s: the session.py of "the code before" (block 70's contract)
S_REFUSAL = ("the option preprocessing is refused: the preprocessing is the bundle's (its "
             "extraction.preprocessing), never the user's")
S_REFUSAL_DET = ("the option detection is refused: the detection is the bundle's (its "
                 "extraction.detection), never the user's")


def _session_contract():
    """sbitool/session.py of S_CONTRACT (before the session passed the steps)."""
    try:
        src = subprocess.run(["git", "-C", _REPO, "show", S_CONTRACT + ":sbitool/session.py"],
                             check=True, capture_output=True, text=True).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        raise unittest.SkipTest("the commit %s is not readable here: %s" % (S_CONTRACT, exc))
    path = os.path.join(_tmpdir("t65s_old"), "session_contract.py")
    with open(path, "w") as f:
        f.write(src)
    spec = importlib.util.spec_from_file_location("session_contract", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _session_raw(T49, n_samples):
    """(raw folder, planted {id: samples}, ids): block 49's 4 x 4 device (ids
    BASE.., electrode e at ((e - BASE) % GW, (e - BASE) // GW) x PITCH) at
    S_FS: white noise of SD 1, N_PEAKS planted negative peaks of PEAK_SD per
    channel at distinct slots (T65a's shape), and T65a's common-mode sine."""
    import probeinterface
    from spikeinterface.core import NumpyRecording
    rng = np.random.default_rng(SEED + 65)
    ids = list(range(T49.BASE, T49.BASE + T49.GW * T49.GW))
    nc = len(ids)
    t = np.arange(n_samples) / S_FS
    x = rng.normal(0.0, 1.0, size=(n_samples, nc))
    shape = np.array([0.3, 0.7, 1.0, 0.7, 0.3])
    n_slots = (n_samples - 1000) // 150
    assert n_slots >= N_PEAKS * nc, (n_slots, N_PEAKS * nc)
    slots = rng.permutation(n_slots)[:N_PEAKS * nc].reshape(nc, N_PEAKS)
    planted = {}
    for c, e in enumerate(ids):
        s = 500 + np.sort(slots[c]) * 150 + rng.integers(0, 40, size=N_PEAKS)
        for k in s:
            x[k - 2:k + 3, c] -= PEAK_SD * shape
        planted[e] = s.astype(np.int64)
    x += CM_AMP * np.sin(2 * np.pi * CM_HZ * t)[:, None]
    rec = NumpyRecording([x.astype(np.float32)], sampling_frequency=S_FS,
                         channel_ids=np.asarray(ids))
    pos = np.array([[((e - T49.BASE) % T49.GW) * T49.PITCH, ((e - T49.BASE) // T49.GW) * T49.PITCH]
                    for e in ids])
    probe = probeinterface.Probe(ndim=2, si_units="um")
    probe.set_contacts(positions=pos, shapes="circle", shape_params={"radius": 5})
    probe.set_device_channel_indices(np.arange(nc))
    rec.set_probe(probe)
    raw = os.path.join(_tmpdir("t65s_raw"), "raw")
    rec.save(folder=raw, n_jobs=1, progress_bar=False, verbose=False)
    return raw, planted, ids


def test_t65s_session():
    """the session's use of the bundle's steps (block 65's entry, 2026-11-30)."""
    _need()
    from sbitool import recordings, session
    from sbitool.tests import test_smoke_tool_session as T49
    try:
        T45 = T49._t45()
        side = T45._sim_sidecar()
        # block 49's duration (T45's n_samples at its 1 kHz), at S_FS
        n_samples = int(round(T45._n_samples(side) * S_FS / T49.FS))
        base = dict(T45._extraction(side), grid_width=T49.GW, index_base=T49.BASE,
                    pitch_um=T49.PITCH, fs_raw_hz=S_FS, mfr_threshold_hz=0.0,
                    detection=dict(S.DETECTION_DEFAULT))
        # a rate threshold of 0: every electrode is valid, also where the common mode hides
        # every peak (describe() needs the subregions for window_s)
        ext_pre = dict(base, preprocessing=copy.deepcopy(STEPS))
        assert not S.validate_extraction(ext_pre), S.validate_extraction(ext_pre)
        b_pre = T45._bundle_with_extraction(ext_pre)
        b_abs = T45._bundle_with_extraction(base)
        raw, planted, ids = _session_raw(T49, n_samples)
        # the session with the bundle's steps: the spikes of a direct read with them
        Sp = session.Session(b_pre, raw, "spikeinterface", dict(RAW_OPTS))
        direct = recordings.read(raw, "spikeinterface", detection=dict(S.DETECTION_DEFAULT),
                                 preprocessing=copy.deepcopy(STEPS), **RAW_OPTS)
        _same_spikes(Sp._recording, direct, "session vs a direct read with the steps")
        assert Sp._recording.source["preprocessing"] == STEPS, Sp._recording.source
        cp = _counts(Sp._recording, planted)
        # every planted peak found; spurious: P(Gaussian < -5 SD) = 2.9e-7 per sample (T65a),
        # 1.4 expected over 16 x 2.98e5 channel-samples; allowed 2 + 1e-6 per channel-sample
        assert cp[2] == 0 and cp[3] <= 2 + 1e-6 * n_samples * len(ids), cp
        sp = Sp.spikes()
        for e in ids:
            want = (np.asarray(direct.spikes.get(e, np.zeros(0, np.int64)), np.float64)
                    / S_FS).tolist()
            assert sp[e] == want, e
        d = Sp.describe()
        assert list(d)[-3:] == ["signal_unit", "detection_applied", "preprocessing_applied"]
        assert d["detection_applied"] == S.DETECTION_DEFAULT, d["detection_applied"]
        assert d["preprocessing_applied"] == STEPS, d["preprocessing_applied"]
        json.dumps(d)
        # describe() hands out copies: a caller's change does not reach the session
        d["preprocessing_applied"].append("x")
        assert Sp.describe()["preprocessing_applied"] == STEPS
        # without the key: the spikes of the code before, preprocessing_applied None
        old = _session_contract()
        Sa = session.Session(b_abs, raw, "spikeinterface", dict(RAW_OPTS))
        So = old.Session(b_abs, raw, "spikeinterface", dict(RAW_OPTS))
        _same_spikes(Sa._recording, So._recording, "without the key vs %s" % S_CONTRACT)
        assert Sa.spikes() == So.spikes()
        ca = _counts(Sa._recording, planted)
        assert ca[2] >= 0.9 * ca[0], ca          # the common mode hides the planted peaks
        da = Sa.describe()
        assert da["preprocessing_applied"] is None, da["preprocessing_applied"]
        assert da["detection_applied"] == S.DETECTION_DEFAULT, da["detection_applied"]
        assert {k: da[k] for k in So.describe()} == So.describe()
        # spike trains: None for both, whatever the bundle holds
        tfolder = T49._write_folder(os.path.join(_tmpdir("t65s_p"), "rec"), planted, n_samples)
        topt = T49._options(fs_raw_hz=S_FS)
        n_tr = 0
        for bp in (b_pre, b_abs):
            St = session.Session(bp, tfolder, "ptrain", dict(topt))
            dt = St.describe()
            assert dt["detection_applied"] is None and dt["preprocessing_applied"] is None, bp
            for e in ids:
                assert np.array_equal(St._recording.spikes[e], planted[e]), e
            n_tr += 1
        # the user's option: refused with the sentence (any value, None included)
        n_ref = 0
        for key, val, sentence in (("preprocessing", [BAND], S_REFUSAL),
                                   ("preprocessing", None, S_REFUSAL),
                                   ("preprocessing", [], S_REFUSAL),
                                   ("detection", dict(S.DETECTION_DEFAULT), S_REFUSAL_DET)):
            for bp in (b_pre, b_abs):
                try:
                    session.Session(bp, raw, "spikeinterface", dict(RAW_OPTS, **{key: val}))
                except session.SessionError as exc:
                    assert str(exc) == sentence, str(exc)
                else:
                    raise AssertionError("the session accepted the user's %s %r" % (key, val))
                n_ref += 1
    finally:
        T49._cleanup()
    print("[T65s] a raw-voltage session (16 channels, %d samples at %g Hz) with the bundle's "
          "steps: spikes = recordings.read with the detection and the steps; planted %d, found "
          "%d, missed %d, spurious %d; describe() reports both applied. Without the key: the "
          "spikes of %s's session (planted %d, found %d, missed %d, spurious %d), "
          "preprocessing_applied None. %d spike-train sessions: None for both. %d refusals with "
          "the sentence" % (n_samples, S_FS, cp[0], cp[1], cp[2], cp[3], S_CONTRACT, ca[0], ca[1],
                            ca[2], ca[3], n_tr, n_ref))


CHECKS = [("test_t65a_applied", test_t65a_applied),
          ("test_t65b_absent", test_t65b_absent),
          ("test_t65c_spike_trains", test_t65c_spike_trains),
          ("test_t65d_refusals", test_t65d_refusals),
          ("test_t65s_session", test_t65s_session)]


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
