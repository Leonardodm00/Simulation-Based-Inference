#!/usr/bin/env python3
"""Smoke test of block 70: the panels' numbers from a recording
(specs/SPEC.md block 70, "Test oracles", checks T70*).

Seeded Recordings built here: a 4 x 4 grid (ids 1..16, index base 1, pitch
60 um, 1 kHz, 30 s) with a `signal` (unit uV, noise levels and signed
float32 amplitudes), and the same trains with lattice positions only and no
signal. Every oracle is the direct library call (numpy, scipy, block 64's
sbitool.bursts, block 67's sbitool.analysis, block 44's sbitool.windows,
block 61's export) on the same data, or the session's own result.

Checks
    test_t70a_session       on the signal suite's fixture (raw voltage, ptrain, sorting
                            sessions): panels.statistics(session's recording) equals
                            Session.statistics key by key, bit for bit, plus mean_isi_s
                            (= analysis.mean_isi of the span's spikes); panels.bursts equals
                            Session.bursts; Session.statistics and bursts equal the contract
                            commit's (9ec954f) bit for bit; session's three key names are
                            aliases of panels'
    test_t70b_functions     statistics, spike_times, bursts, isi on the grid and the positions
                            recording against numpy, scipy.stats.variation, numpy.quantile,
                            bursts.detect / summary, analysis.mean_isi, analysis.isi_histogram
                            and numpy.histogram; spans and electrodes refused
    test_t70c_grid          grid from a grid and from lattice positions agree; a non-lattice,
                            a missing column, a recording with neither and two electrodes at
                            one position are refused
    test_t70d_map           M is 0 exactly at the excluded, absent and undefined cells; the
                            fields equal analysis.map_fields on the same V and M; the
                            positions recording gives the same map; refusals
    test_t70e_boxes         a second recording shorter than t1 (clipped span, rate over it),
                            a third shorter than t0 (left out); lo and hi over both rows; the
                            boxes equal analysis.box; exclusion per recording; refusals
    test_t70f_extraction    regions and trace equal windows.subregions / traces; window_bands
                            equal to the windows windows.cut makes of the same recording's
                            traces (count and start times) at several durations
    test_t70g_configuration valid for a spike-train and a raw recording (grid and positions),
                            accepted by windows.subregions; refused for bad settings with the
                            schema's problem
    test_t70h_compliance    off, none, known; "differs" for a changed bin width with the
                            problem's text equal to the export's refusal; W; the outcomes
                            equal _extraction_vs_bank's when equal; "differs" refused by the
                            manifest's validator
    test_t74a_status        block 74: status against the extractor's mean_firing_rates called
                            directly, on electrodes with rates just below, on and just above
                            each threshold (thresholds moved by one ulp around each rate), with
                            and without an upper threshold, hand exclusion winning; the regions
                            drawn only from "ok" electrodes; the span scope by hand (a spike on
                            t0 counted, one on t1 not); refusals
    test_t74b_burst_sizes   block 74: burst_sizes equal to q - p + 1 of block 64's index pairs
                            (bursts.detect on the span's spikes), in the order of bursts(),
                            whose first and last times are t[p] and t[q]; electrodes; refusals

The session, burst, signal, wiring, bundle and bank-check suites are run on
their own (they take minutes).

Run
    SBIX_CLONE=<the Sbi-extractor's checkout> PYTHONDONTWRITEBYTECODE=1 \\
        python3 sbitool/tests/test_smoke_tool_panels.py [check ...]
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full
        message of every failure. Exit 1 if any check failed, errored or
        is still TODO. T70a, T70f and T70g's raw part are SKIP where the
        Sbi-extractor's checkout or spikeinterface is absent.

Pure ASCII, LF only.
"""

import copy
import importlib.util
import math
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

import numpy as np  # noqa: E402

from sbitool import schema as S  # noqa: E402

SEED = 20261201  # every random number of this file derives from it
_TMP = []
_MODS = {}

CONTRACT_COMMIT = "9ec954f"      # block 70's contract: its session.py is the code before
GW, BASE, PITCH, FS = 4, 1, 60.0, 1000.0
N_SAMPLES = 30000                # 30 s
DENSE = {"max_begin_isi_s": 2.0, "max_end_isi_s": 3.0, "min_ibi_s": 0.0, "min_duration_s": 0.0,
         "min_spikes": 2}


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)
    if "signal" in _MODS:
        _MODS["signal"]._cleanup()


def _need_extractor():
    from sbitool import _sources
    try:
        _sources.extractor_dir()
    except _sources.SourceError as exc:
        raise unittest.SkipTest("the Sbi-extractor's checkout is absent (set SBIX_DIR or "
                                "SBIX_CLONE): %s" % exc)


def _P():
    from sbitool import panels
    return panels


def _refused(fn, *says):
    """fn() raises PanelsError whose message holds every string of `says`."""
    P = _P()
    try:
        fn()
    except P.PanelsError as exc:
        msg = str(exc)
        for s in says:
            assert s in msg, (s, msg)
        return msg
    raise AssertionError("taken, but should be refused naming %s" % (says,))


def _same(a, b):
    """Equal values, bit for bit for floats (None, int and float alike)."""
    if a is None or b is None:
        return a is None and b is None
    if type(a) is not type(b):
        return False
    if isinstance(a, float):
        return np.float64(a).tobytes() == np.float64(b).tobytes()
    return a == b


# ------------------------------------------------------------ the seeded recordings

def _trains(rng, n_samples=N_SAMPLES, ids=None, bursty=True):
    """{id: sorted int64 samples}: distinct counts, half of them with bursts
    (groups of 5 spikes 20 ms apart), one electrode with 3 spikes, one silent."""
    ids = list(range(BASE, BASE + GW * GW)) if ids is None else list(ids)
    out = {}
    for k, e in enumerate(ids):
        if k == 2:
            out[e] = np.zeros(0, dtype=np.int64)
            continue
        if k == 3:
            out[e] = np.array([100, n_samples // 6, (2 * n_samples) // 5], dtype=np.int64)
            continue
        n = 20 + 6 * k
        s = set(rng.choice(n_samples, size=n, replace=False).tolist())
        if bursty and k % 2 == 0:
            for b0 in rng.choice(n_samples - 200, size=4, replace=False):
                s.update(int(b0) + 20 * j for j in range(5))
        out[e] = np.array(sorted(s), dtype=np.int64)
    return out


def _signal(rng, trains, unit="uV"):
    return {"unit": unit,
            "noise_level": {e: float(rng.uniform(2.0, 9.0)) if k != 5 else 0.0
                            for k, e in enumerate(sorted(trains))},
            "amplitude": {e: (-rng.uniform(20.0, 120.0, size=t.size)).astype(np.float32)
                          for e, t in trains.items()}}


def _recs(n_samples=N_SAMPLES, seed=0, name="grid"):
    """(grid recording with a signal, the same trains with lattice positions
    only and no signal)."""
    from sbitool.interfaces import Recording
    rng = np.random.default_rng(SEED + seed)
    tr = _trains(rng, n_samples)
    sig = _signal(rng, tr)
    g = Recording(name, tr, FS, n_samples, grid=(GW, BASE, PITCH), signal=sig)
    pos = {e: (float(((e - BASE) % GW) * PITCH + 17.0), float(((e - BASE) // GW) * PITCH - 5.0))
           for e in tr}
    p = Recording(name + "_pos", {e: t.copy() for e, t in tr.items()}, FS, n_samples,
                  positions_um=pos)
    assert g.check() == [] and p.check() == [], (g.check(), p.check())
    return g, p


# ------------------------------------------------------------ checks

def _signal_suite():
    if "signal" not in _MODS:
        path = os.path.join(_HERE, "test_smoke_tool_signal.py")
        spec = importlib.util.spec_from_file_location("_t60_suite_panels", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _MODS["signal"] = mod
    return _MODS["signal"]


def _old_session():
    try:
        src = subprocess.run(["git", "-C", _REPO, "show", CONTRACT_COMMIT + ":sbitool/session.py"],
                             check=True, capture_output=True, text=True).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        raise unittest.SkipTest("the commit %s is not readable here: %s" % (CONTRACT_COMMIT, exc))
    path = os.path.join(_tmpdir("t70a_old"), "session_contract.py")
    with open(path, "w") as f:
        f.write(src)
    spec = importlib.util.spec_from_file_location("session_contract_70", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_t70a_session():
    """the session's statistics and bursts are panels' (block 70)."""
    _need_extractor()
    from sbitool import analysis, session
    P = _P()
    assert session.STAT_KEYS is P.SPIKE_STAT_KEYS and session.BURST_STAT_KEYS is \
        P.BURST_STAT_KEYS and session.SIGNAL_STAT_KEYS is P.SIGNAL_STAT_KEYS
    assert P.STAT_KEYS == session.STAT_KEYS + session.BURST_STAT_KEYS + \
        session.SIGNAL_STAT_KEYS + ("mean_isi_s",)
    T60 = _signal_suite()
    c = T60._case()
    old = _old_session()
    T = c["n_samples"] / c["T49"].FS
    keys = session.STAT_KEYS + session.BURST_STAT_KEYS + session.SIGNAL_STAT_KEYS
    n_es = n_b = n_isi = 0
    for k in ("raw", "ptrain", "sorting"):
        Sn = c["S_" + k]
        path, adapter, opt = c[k]
        So = old.Session(c["bpath"], path, adapter, dict(opt))
        rec = Sn._recording
        for a, b in ((None, None), (0.25 * T, 0.75 * T), (0.0, 0.1 * T), (0.3 * T, T)):
            for par in (None, DENSE):
                ss = Sn.statistics(a, b, bursts=par)
                so = So.statistics(a, b, bursts=par)
                ps = P.statistics(rec, a, b, bursts=par)
                assert sorted(ss) == sorted(so) == sorted(ps)
                t0 = 0.0 if a is None else a
                t1 = T if b is None else b
                for e in ss:
                    assert tuple(ss[e]) == keys, tuple(ss[e])
                    assert tuple(ps[e]) == P.STAT_KEYS, tuple(ps[e])
                    for kk in keys:
                        assert _same(ss[e][kk], ps[e][kk]), (k, e, kk, ss[e][kk], ps[e][kk])
                        assert _same(ss[e][kk], so[e][kk]), (k, e, kk, ss[e][kk], so[e][kk])
                    t = np.asarray(rec.spikes[e], np.float64) / float(rec.fs_raw_hz)
                    t = t[(t >= t0) & (t < t1)]
                    want = analysis.mean_isi(t)
                    assert _same(ps[e]["mean_isi_s"], want), (k, e)
                    if t.size >= 2:
                        assert abs(want - (t[-1] - t[0]) / (t.size - 1)) <= 1e-15 * max(1.0, T)
                        n_isi += 1
                    n_es += 1
                bs, bo, bp = (Sn.bursts(a, b, bursts=par), So.bursts(a, b, bursts=par),
                              P.bursts(rec, a, b, bursts=par))
                for e in bs:
                    assert bs[e].dtype == np.float64 and bs[e].shape[1] == 2
                    assert np.array_equal(bs[e], bp[e]) and np.array_equal(bs[e], bo[e]), (k, e)
                    n_b += bs[e].shape[0]
    print("[T70a] %d electrode-spans (raw voltage, ptrain, sorting; 4 spans; default and dense "
          "burst parameters): Session.statistics = panels.statistics key by key, bit for bit, "
          "and = %s's session; mean_isi_s = analysis.mean_isi (%d with n >= 2, by hand within "
          "1e-15); %d bursts' times equal in the three" % (n_es, CONTRACT_COMMIT, n_isi, n_b))


def test_t70b_functions():
    """statistics, spike_times, bursts, isi against the direct library calls (block 70)."""
    from scipy.stats import variation
    from sbitool import analysis
    from sbitool import bursts as BU
    P = _P()
    g, p = _recs()
    T = g.duration_s
    n_cmp = n_cv = n_bu = 0
    worst_cv = 0.0
    for rec in (g, p):
        for a, b in ((None, None), (2.5, 17.25), (0.0, 1.6), (29.0, 30.0)):
            t0 = 0.0 if a is None else a
            t1 = T if b is None else b
            for par in (None, DENSE):
                st = P.statistics(rec, a, b, bursts=par)
                st_t = P.spike_times(rec, a, b)
                bt = P.bursts(rec, a, b, bursts=par)
                assert sorted(st) == sorted(st_t) == sorted(bt) == sorted(rec.spikes)
                for e in rec.spikes:
                    v = st[e]
                    assert tuple(v) == P.STAT_KEYS
                    tall = rec.spikes[e].astype(np.float64) / FS
                    m = (tall >= t0) & (tall < t1)
                    t = tall[m]
                    assert st_t[e].dtype == np.float64 and np.array_equal(st_t[e], t)
                    assert v["n"] == t.size and isinstance(v["n"], int)
                    assert v["rate_hz"] == t.size / (t1 - t0)
                    if t.size >= 4:
                        assert v["isi_cv"] == float(variation(np.diff(t)))
                        isi_ = np.diff(t)
                        d = abs(v["isi_cv"] - np.std(isi_) / np.mean(isi_))
                        worst_cv = max(worst_cv, d)
                        assert d <= 1e-12, d       # float64 roundoff of two formulas
                        n_cv += 1
                    else:
                        assert v["isi_cv"] is None
                    idx = BU.detect(t, par)
                    sm = BU.summary(int(t.size), idx, t0, t1)
                    for kk in P.BURST_STAT_KEYS:
                        assert _same(v[kk], sm[kk]), (e, kk)
                    assert np.array_equal(bt[e], t[idx].reshape(-1, 2))
                    n_bu += int(idx.shape[0])
                    assert _same(v["mean_isi_s"], analysis.mean_isi(t))
                    if rec.signal is None:
                        assert all(v[kk] is None for kk in P.SIGNAL_STAT_KEYS)
                    else:
                        noise = rec.signal["noise_level"][e]
                        assert v["noise_level"] == noise
                        amp = rec.signal["amplitude"][e][m]
                        if amp.size:
                            q = np.quantile(amp, [0.25, 0.5, 0.75], method="linear")
                            assert (v["amp_q25"], v["amp_median"], v["amp_q75"]) == \
                                tuple(float(u) for u in q)
                            assert _same(v["snr"], None if noise == 0 else abs(float(q[1])) / noise)
                        else:
                            assert v["amp_median"] is None and v["snr"] is None
                    n_cmp += 1
        # the ISI histogram: analysis.isi_histogram of the span's samples, and numpy directly
        for (a, b), (w, bn) in (((None, None), (100.0, 1.0)), ((2.5, 17.25), (50.0, 2.0))):
            t0 = 0.0 if a is None else a
            t1 = T if b is None else b
            h = P.isi(rec, [1, 5, 3], a, b, window_ms=w, bin_ms=bn)
            assert sorted(h) == [1, 3, 5]
            for e, he in h.items():
                s = rec.spikes[e]
                ss = s[(s / FS >= t0) & (s / FS < t1)]
                ref = analysis.isi_histogram(ss, FS, window_ms=w, bin_ms=bn)
                cnt, edges = np.histogram(np.diff(ss / FS * 1000.0), bins=np.arange(0, w, bn))
                assert np.array_equal(he["counts"], ref["counts"]) and \
                    np.array_equal(he["counts"], cnt)
                assert np.array_equal(he["edges_ms"], edges)
                assert he["n_intervals"] == ref["n_intervals"] == max(ss.size - 1, 0)
    # the span's ends on spikes: t0 kept, t1 left out (in every function)
    e = 1
    s1 = g.spikes[e]
    a, b = s1[3] / FS, s1[10] / FS
    assert P.statistics(g, a, b, electrodes=[e])[e]["n"] == 7
    assert np.array_equal(P.spike_times(g, a, b, [e])[e], s1[3:10] / FS)
    assert P.isi(g, [e], a, b)[e]["n_intervals"] == 6
    bb = P.bursts(g, a, b, bursts=DENSE, electrodes=[e])[e]
    assert bb[0, 0] == a and bb[-1, 1] == s1[9] / FS, bb
    # electrodes: a subset, in increasing id, each once; refusals
    assert sorted(P.spike_times(g, electrodes=[7, 2, 7])) == [2, 7]
    assert list(P.statistics(g, electrodes=(9, 1))) == [1, 9]
    _refused(lambda: P.spike_times(g, electrodes=[99]), "no electrode(s)", "99")
    _refused(lambda: P.statistics(g, electrodes=[True]), "no electrode(s)")
    _refused(lambda: P.isi(g, "12"), "iterable")
    n_ref = 4
    for a, b in ((-0.1, 1.0), (0.0, T + 1e-9), (5.0, 5.0), (6.0, 5.0), (float("nan"), 1.0),
                 (True, 2.0), ("0", 1.0)):
        for fn in (P.statistics, P.spike_times, P.bursts):
            _refused(lambda: fn(g, a, b))
            n_ref += 1
    _refused(lambda: P.statistics(g, bursts={"min_spikes": 3}), "burst parameters")
    _refused(lambda: P.bursts(g, bursts=dict(BU.DEFAULTS, min_spikes=1)), "burst parameters")
    _refused(lambda: P.isi(g, [1], window_ms=1.0, bin_ms=2.0), "window_ms")
    print("[T70b] %d electrode-span-settings on a grid recording with a signal and a positions "
          "recording without: spike times, n, rate, the CV (scipy.stats.variation exactly; "
          "numpy std / mean within %.2g on %d), the burst keys and %d bursts (bursts.detect / "
          "summary), the signal keys (numpy.quantile), mean_isi_s (analysis.mean_isi) equal; ISI "
          "histograms equal to analysis.isi_histogram and numpy.histogram; %d refusals"
          % (n_cmp, worst_cv, n_cv, n_bu, n_ref + 3))


def test_t70c_grid():
    """grid from a grid and from lattice positions agree; non-lattices refused (block 70)."""
    from sbitool.interfaces import Recording
    P = _P()
    g, p = _recs()
    gg, gp = P.grid(g), P.grid(p)
    assert (gg["rows"], gg["cols"], gg["pitch_um"]) == (4, 4, 60.0), gg
    assert (gp["rows"], gp["cols"]) == (4, 4) and abs(gp["pitch_um"] - 60.0) <= 1e-9, gp
    assert gg["cell"] == gp["cell"], (gg["cell"], gp["cell"])
    for e, (r, c) in gg["cell"].items():
        assert divmod(e - BASE, GW) == (r, c)
    # a grid of width 5 with ids 0..12 (base 0): rows = 1 + the largest r
    tr = {e: np.array([e], dtype=np.int64) for e in range(13)}
    g5 = P.grid(Recording("w5", tr, FS, 100, grid=(5, 0, None)))
    assert g5["rows"] == 3 and g5["cols"] == 5 and g5["pitch_um"] is None
    assert g5["cell"][12] == [2, 2] and g5["cell"][4] == [0, 4]
    # lattice positions in another order of ids, a rectangular 3 x 2, a pitch of 17.5 um
    pos = {0: (35.0, 17.5), 1: (0.0, 0.0), 2: (17.5, 0.0), 3: (0.0, 17.5), 4: (35.0, 0.0),
           5: (17.5, 17.5)}
    tr6 = {e: np.array([e], dtype=np.int64) for e in pos}
    q = P.grid(Recording("r", tr6, FS, 100, positions_um=pos))
    assert (q["rows"], q["cols"]) == (2, 3) and abs(q["pitch_um"] - 17.5) < 1e-12
    assert q["cell"] == {0: [1, 2], 1: [0, 0], 2: [0, 1], 3: [1, 0], 4: [0, 2], 5: [1, 1]}
    # a single electrode: one cell, no pitch
    one = P.grid(Recording("one", {4: np.array([1], np.int64)}, FS, 10,
                           positions_um={4: (3.0, 3.0)}))
    assert one == {"rows": 1, "cols": 1, "pitch_um": None, "cell": {4: [0, 0]}}
    # not a lattice: a column moved by 1e-3 of the pitch; a column missing (spacings 60, 120);
    # different pitches on x and y
    bad1 = dict(pos)
    bad1[0] = (35.0 + 0.0175, 17.5)
    bad1[4] = (35.0 + 0.0175, 0.0)
    bad2 = {e: (float(((e - BASE) % GW) * PITCH * (2 if (e - BASE) % GW == 3 else 1)),
                float(((e - BASE) // GW) * PITCH)) for e in g.spikes}
    bad3 = {e: (float(((e - BASE) % GW) * PITCH), float(((e - BASE) // GW) * 50.0))
            for e in g.spikes}
    n = 0
    for label, pp, tr_ in (("moved", bad1, tr6), ("missing column", bad2, g.spikes),
                           ("two pitches", bad3, g.spikes)):
        rec = Recording(label, {e: np.asarray(t) for e, t in tr_.items()}, FS, 30000,
                        positions_um=pp)
        _refused(lambda: P.grid(rec), "not a lattice")
        n += 1
    # within the tolerance: one position off by 1e-8 relative in its spacing is still a lattice
    ok = dict(pos)
    ok[0] = (35.0 * (1 + 1e-8), 17.5)
    ok[4] = (35.0 * (1 + 1e-8), 0.0)
    P.grid(Recording("ok", tr6, FS, 100, positions_um=ok))
    _refused(lambda: P.grid(Recording("none", tr6, FS, 100)), "neither a grid nor")
    # two electrodes at one position (block 75, S5): one cell, refused naming both
    dup = dict(pos)
    dup[5] = pos[2]
    _refused(lambda: P.grid(Recording("dup", tr6, FS, 100, positions_um=dup)),
             "electrodes 2 and 5", "one position")
    print("[T70c] a 4 x 4 grid and its lattice positions (offset origin) give the same 16 cells; "
          "a 5-wide grid with base 0, a 3 x 2 lattice of pitch 17.5 um in shuffled order, a "
          "single electrode as stated; %d non-lattices, a recording with neither and two electrodes "
          "at one position refused; a "
          "spacing off by 1e-8 relative accepted" % n)


def test_t70d_map():
    """map's M is 0 exactly at the excluded, absent and undefined cells (block 70)."""
    from sbitool import analysis
    from sbitool.interfaces import Recording
    P = _P()
    g, p = _recs()
    rng = np.random.default_rng(SEED + 4)
    absent = 7
    tr = {e: t for e, t in g.spikes.items() if e != absent}
    ga = Recording("gapped", tr, FS, N_SAMPLES, grid=(GW, BASE, PITCH))
    pa = Recording("gapped_pos", tr, FS, N_SAMPLES,
                   positions_um={e: p.positions_um[e] for e in tr})
    values = {e: float(rng.normal(5.0, 2.0)) for e in tr}
    values[5] = None
    values[9] = float("nan")
    del values[11]
    values[12] = int(3)            # an int is a number
    excluded = [3, 14]
    for smooth in (0.0, 30.0):
        m = P.map(ga, values, excluded=excluded, px_per_pitch=6, smooth_um=smooth)
        cell = m["grid"]["cell"]
        zero = {absent, 5, 9, 11, 3, 14}
        for e in range(BASE, BASE + GW * GW):
            r, c = divmod(e - BASE, GW)
            want = 0.0 if e in zero else 1.0
            assert m["M"][r, c] == want, (e, m["M"][r, c])
            if want:
                assert m["V"][r, c] == float(values[e]) and cell[e] == [r, c]
        assert int(m["M"].sum()) == GW * GW - len(zero)
        ref = analysis.map_fields(m["V"], m["M"], PITCH, 6, smooth)
        for k in ("colour", "opacity", "filled"):
            assert np.array_equal(m[k], ref[k]), k
        assert m["pixel_um"] == ref["pixel_um"] == PITCH / 6
        # the positions recording: the same cells, so the same map up to its pitch's roundoff
        mp = P.map(pa, values, excluded=excluded, px_per_pitch=6, smooth_um=smooth)
        assert np.array_equal(mp["M"], m["M"])
        assert np.array_equal(np.isnan(mp["V"]), np.isnan(m["V"]))
        assert np.allclose(mp["colour"], m["colour"], rtol=1e-9, atol=1e-12)
    # nothing defined: None; refusals
    assert P.map(ga, {e: None for e in tr}) is None
    assert P.map(ga, {}) is None
    _refused(lambda: P.map(ga, {absent: 1.0}), "no electrode(s) (values)")
    _refused(lambda: P.map(ga, values, excluded=[absent]), "to exclude")
    _refused(lambda: P.map(ga, {1: True}), "number or None")
    _refused(lambda: P.map(ga, {1: float("inf")}), "finite")
    _refused(lambda: P.map(Recording("np", tr, FS, N_SAMPLES, grid=(GW, BASE, None)), values),
             "no pitch")
    _refused(lambda: P.map(ga, [1.0]), "dict")
    print("[T70d] a 4 x 4 grid with one electrode absent, two excluded, None / NaN / a missing "
          "key: M = 0 at exactly those 6 cells, V the values elsewhere; colour, opacity and "
          "filled equal to analysis.map_fields (smoothing 0 and 30 um); the positions recording "
          "the same M; 6 refusals; nothing defined: None")


def test_t70e_boxes():
    """boxes: clipped span, left out, lo and hi over the rows (block 70)."""
    from sbitool import analysis
    P = _P()
    a = _recs(30000, seed=1, name="A")[0]
    b = _recs(20000, seed=2, name="B")[0]
    c = _recs(8000, seed=3, name="C")[0]
    t0, t1 = 10.0, 25.0
    stats = ["rate_hz", "isi_cv", "burst_count", "amp_median", "mean_isi_s"]
    res = P.boxes([a, b, c], t0, t1, stats, excluded={"B": [2, 9]})
    assert res["spans"] == {"A": [10.0, 25.0], "B": [10.0, 20.0], "C": None}, res["spans"]
    assert list(res["stats"]) == stats
    for s in stats:
        rows = res["stats"][s]["rows"]
        assert [r["recording"] for r in rows] == ["A", "B"]
        allv = []
        for row, rec, (u0, u1), ex in ((rows[0], a, (10.0, 25.0), ()), (rows[1], b, (10.0, 20.0),
                                                                        (2, 9))):
            st = P.statistics(rec, u0, u1)
            assert sorted(row["values"]) == sorted(e for e in rec.spikes if e not in ex)
            for e, v in row["values"].items():
                assert _same(v, st[e][s]), (s, e)
            if s == "rate_hz":
                for e, v in row["values"].items():
                    tt = rec.spikes[e] / FS
                    assert v == int(np.sum((tt >= u0) & (tt < u1))) / (u1 - u0)
            ref = analysis.box(list(row["values"].values()))
            if ref is None:
                assert row["box"] is None
            else:
                for k in ("q1", "med", "q3", "whislo", "whishi", "n"):
                    assert row["box"][k] == ref[k], (s, k)
                assert np.array_equal(row["box"]["fliers"], ref["fliers"])
            allv += [float(v) for v in row["values"].values()
                     if v is not None and not math.isnan(v)]
        assert res["stats"][s]["lo"] == min(allv) and res["stats"][s]["hi"] == max(allv), s
    # a span ending before every recording's end: no clipping; a statistic with no defined value
    r2 = P.boxes([a, b], 0.0, 5.0, ["rate_hz"])
    assert r2["spans"] == {"A": [0.0, 5.0], "B": [0.0, 5.0]}
    g_only, p_only = _recs(30000, seed=4, name="D")
    r3 = P.boxes([p_only], 0.0, 30.0, ["amp_median", "snr"])
    for s in ("amp_median", "snr"):
        assert r3["stats"][s]["lo"] is None and r3["stats"][s]["hi"] is None
        assert r3["stats"][s]["rows"][0]["box"] is None
    # every recording shorter than t0: no row
    r4 = P.boxes([c], 9.0, 12.0, ["n"])
    assert r4["spans"] == {"C": None} and r4["stats"]["n"]["rows"] == [] \
        and r4["stats"]["n"]["lo"] is None
    _refused(lambda: P.boxes([a], 5.0, 5.0, ["n"]), "t0 < t1")
    _refused(lambda: P.boxes([a], -1.0, 5.0, ["n"]), "t0 < t1")
    _refused(lambda: P.boxes([a], 0.0, 5.0, ["nope"]), "unknown statistic")
    _refused(lambda: P.boxes([a, a], 0.0, 5.0, ["n"]), "share a name")
    _refused(lambda: P.boxes([a], 0.0, 5.0, ["n"], excluded={"Z": [1]}), "not given")
    _refused(lambda: P.boxes([a], 0.0, 5.0, ["n"], excluded={"A": [99]}), "to exclude")
    _refused(lambda: P.boxes([], 0.0, 5.0, ["n"]), "empty")
    print("[T70e] A (30 s), B (20 s), C (8 s) over [10, 25): spans [10, 25], [10, 20] (rates "
          "over the clipped 10 s), C left out; 5 statistics, values = panels.statistics, boxes = "
          "analysis.box, lo / hi over both rows; B's two excluded electrodes absent; no defined "
          "value: lo, hi, box None; 7 refusals")


def _extraction(**kw):
    e = {"electrodes_per_subset": 4, "n_subsets": 2, "mfr_threshold_hz": 0.1, "w_size_s": 0.05,
         "gaussian_window_s": 0.1, "grid_width": GW, "index_base": BASE, "pitch_um": PITCH,
         "fs_raw_hz": FS, "detection": None}
    e.update(kw)
    assert S.validate_extraction(e) == [], S.validate_extraction(e)
    return e


def test_t70f_extraction():
    """regions, trace and window_bands against block 44's code (block 70)."""
    _need_extractor()
    from sbitool import windows as WIN
    P = _P()
    g, p = _recs()
    ext = _extraction()
    n_cmp, worst = 0, 0.0
    for rec, ex in ((g, ()), (g, [1, 6]), (p, ()), (p, [16])):
        subs = WIN.subregions(rec, ext, exclude=ex)
        reg = P.regions(rec, ext, excluded=ex)
        assert reg == [{"center": int(s.center), "members": [int(m) for m in s.members]}
                       for s in subs], reg
        tr = P.trace(rec, ext, excluded=ex)
        x, fs = WIN.traces(rec, subs, ext)
        assert tr["regions"] == reg and tr["fs_hz"] == fs and tr["x"].dtype == np.float32
        assert np.array_equal(tr["x"], x)
        for W in (7, 40, x.shape[1], x.shape[1] + 1):
            wb = P.window_bands(rec.duration_s, ext["w_size_s"], W)
            _w, ids = WIN.cut(x, W, fs)
            first = ids["t_start_s"][ids["subregion"] == 0]
            assert wb["n"] == first.size, (W, wb["n"], first.size)
            assert wb["bands"].shape == (first.size, 2) and wb["bands"].dtype == np.float64
            if first.size:
                d = np.abs(wb["bands"][:, 0] - first)
                worst = max(worst, float(d.max()))
                # cut writes window_idx W / fs_ifr, the entry start W w_size: equal up to the
                # roundoff of 1 / w_size (a few ulp of the time)
                assert np.all(d <= 4 * np.finfo(np.float64).eps * np.maximum(first, 1.0)), d.max()
                assert np.allclose(wb["bands"][:, 1] - wb["bands"][:, 0], W * ext["w_size_s"],
                                   rtol=1e-12, atol=0)
            assert wb["window_s"] == W * ext["w_size_s"]
            n_cmp += 1
    # other durations: K from the IFR code itself (a recording of that length)
    from sbitool.interfaces import Recording
    n_dur = 0
    for n_samples in (30000, 29990, 12345, 1049, 1050, 400):
        rr = Recording("d", {e: t[t < n_samples] for e, t in g.spikes.items()}, FS, n_samples,
                       grid=(GW, BASE, PITCH))
        x2, fs2 = WIN.traces(rr, WIN.subregions(rr, dict(ext, mfr_threshold_hz=0.0)), ext)
        for W in (7, 21):
            wb = P.window_bands(rr.duration_s, ext["w_size_s"], W)
            assert wb["n"] == len(WIN._windows_of()(int(x2.shape[1]), W)), (n_samples, W)
            _w, ids = WIN.cut(x2, W, fs2)
            first = ids["t_start_s"][ids["subregion"] == 0]
            assert wb["n"] == first.size
            if first.size:
                worst = max(worst, float(np.abs(wb["bands"][:, 0] - first).max()))
            n_dur += 1
    _refused(lambda: P.window_bands(0.0, 0.05, 7), "duration_s")
    _refused(lambda: P.window_bands(10.0, -0.05, 7), "w_size_s")
    _refused(lambda: P.window_bands(10.0, 0.05, 0), "W must")
    _refused(lambda: P.window_bands(10.0, 0.05, 7.0), "W must")
    _refused(lambda: P.regions(g, dict(ext, grid_width=5)), "grid_width")
    print("[T70f] regions and trace equal windows.subregions / traces (grid and positions, with "
          "and without exclusion); window_bands: %d (recording, W) and %d (duration, W) cases, "
          "count equal to windows.cut's, start times within %.3g s of cut's t_start_s (largest "
          "difference), lengths W w_size_s; 5 refusals" % (n_cmp, n_dur, worst))


def test_t70g_configuration():
    """configuration: valid for spike trains and raw voltage, refused for bad settings."""
    from sbitool.interfaces import Recording
    P = _P()
    g, p = _recs()
    band = [{"name": "bandpass_filter",
             "params": {"freq_min": 100.0, "freq_max": 400.0, "filter_order": 2}}]
    se = {"electrodes_per_subset": 4, "n_subsets": 2, "mfr_threshold_hz": 0.1, "w_size_s": 0.05,
          "gaussian_window_s": 0.1, "mfr_max_hz": None, "preprocessing": copy.deepcopy(band)}
    settings = {"extraction": se, "detection": dict(S.DETECTION_DEFAULT)}
    before = copy.deepcopy(settings)
    # raw voltage on a grid: detection and preprocessing kept
    c_raw = P.configuration(g, settings)
    assert settings == before
    assert S.validate_extraction(c_raw) == []
    assert list(c_raw)[:len(S.EXTRACTION_KEYS)] == list(S.EXTRACTION_KEYS)
    assert (c_raw["grid_width"], c_raw["index_base"], c_raw["pitch_um"], c_raw["fs_raw_hz"]) == \
        (GW, BASE, PITCH, FS)
    assert c_raw["detection"] == S.DETECTION_DEFAULT and c_raw["preprocessing"] == band
    assert "mfr_max_hz" not in c_raw
    c_raw["preprocessing"][0]["params"]["freq_min"] = 150.0
    assert settings == before, "the settings shared a list with the result"
    # spike trains (positions only): detection None, no preprocessing; mfr_max_hz kept
    s2 = copy.deepcopy(settings)
    s2["extraction"]["mfr_max_hz"] = 50.0
    c_sp = P.configuration(p, s2)
    assert S.validate_extraction(c_sp) == []
    assert c_sp["detection"] is None and "preprocessing" not in c_sp
    assert c_sp["mfr_max_hz"] == 50.0
    assert (c_sp["grid_width"], c_sp["index_base"]) == (GW, 0)
    assert abs(c_sp["pitch_um"] - PITCH) <= 1e-9
    # a spike-train recording does not need a detection in the settings
    P.configuration(p, {"extraction": se})
    # raw voltage with positions only
    p_raw = Recording("p_raw", p.spikes, FS, N_SAMPLES, positions_um=p.positions_um,
                      signal=g.signal)
    c_pr = P.configuration(p_raw, settings)
    assert S.validate_extraction(c_pr) == [] and c_pr["detection"] == S.DETECTION_DEFAULT
    # each is accepted by block 44's placement on its recording (where the extractor is here)
    n_fit = 0
    try:
        _need_extractor()
        from sbitool import windows as WIN
        for rec, c in ((g, c_raw), (p, c_sp), (p_raw, c_pr)):
            WIN.grid_of(rec, c)
            n_fit += 1
    except unittest.SkipTest:
        pass
    # refusals: the schema's problem in the message
    n = 0
    for key, val, says in (("n_subsets", 0, "extraction.n_subsets"),
                           ("w_size_s", -0.05, "extraction.w_size_s"),
                           ("mfr_max_hz", 0.01, "extraction.mfr_max_hz"),
                           ("preprocessing", [{"name": "bandpass_filter",
                                               "params": {"freq_min": 10.0, "freq_max": 400.0,
                                                          "filter_order": 2}}],
                            "freq_min")):
        bad = copy.deepcopy(settings)
        bad["extraction"][key] = val
        msg = _refused(lambda: P.configuration(g, bad), "not valid", says)
        probs = S.validate_extraction(dict(c_raw, **{key: val}))
        assert probs and all(pr in msg for pr in probs), (msg, probs)
        n += 1
    bad = copy.deepcopy(settings)
    bad["detection"] = dict(S.DETECTION_DEFAULT, peak_sign="pos")
    _refused(lambda: P.configuration(g, bad), "extraction.detection.peak_sign")
    bad = copy.deepcopy(settings)
    del bad["extraction"]["w_size_s"]
    _refused(lambda: P.configuration(g, bad), "lack", "w_size_s")
    _refused(lambda: P.configuration(g, {"extraction": se}), "lack", "detection")
    nopitch = Recording("np", g.spikes, FS, N_SAMPLES, grid=(GW, BASE, None))
    _refused(lambda: P.configuration(nopitch, {"extraction": se}), "extraction.pitch_um")
    print("[T70g] raw voltage (grid; positions) and spike trains (positions): valid extractions "
          "with the recording's grid, rate, the detection and steps for raw voltage only, "
          "mfr_max_hz only when set; %d accepted by windows.grid_of; %d bad settings refused "
          "with the schema's problems, and 4 more" % (n_fit, n))


def test_t70h_compliance():
    """compliance in its three states; "differs" (block 70)."""
    from sbitool import export as X
    P = _P()
    W_SIZE, W_BANK = 0.02, 50
    ext = _extraction(w_size_s=W_SIZE, gaussian_window_s=0.04, electrodes_per_subset=9,
                      n_subsets=1, grid_width=64, index_base=0)
    side = {"w_size": W_SIZE, "W": W_BANK, "latent_spec": {"kind": "campaign", "n_e": 9},
            "provenance": {"extraction": {"gaussian_window_s": 0.04, "mfr_threshold_hz": 0.1,
                                          "mfr_max_hz": None, "rate_rule": "applied"}}}
    assert P.compliance(ext, W_BANK, side, active=False) == {"state": "off"}
    assert P.compliance(ext, W_BANK, None) == {"state": "none"}
    k = P.compliance(ext, W_BANK, side)
    assert k["state"] == "known" and k["ok"] is True and k["problems"] == []
    want = X._extraction_vs_bank(ext, side, "x.json", W=W_BANK)
    assert {r["name"]: r["outcome"] for r in k["rows"]} == want
    assert [r["name"] for r in k["rows"]] == list(S.EXTRACTION_VS_BANK_NAMES)
    assert {r["name"]: (r["mine"], r["bank"]) for r in k["rows"]} == {
        "w_size_s": (W_SIZE, W_SIZE), "W": (W_BANK, W_BANK), "electrodes_per_subset": (9, 9),
        "gaussian_window_s": (0.04, 0.04), "mfr_threshold_hz": (0.1, 0.1),
        "mfr_max_hz": (None, None)}
    # the bin width changed: "differs", the problem the export's refusal names
    bad = dict(ext, w_size_s=0.025)
    k = P.compliance(bad, W_BANK, side)
    out = {r["name"]: r["outcome"] for r in k["rows"]}
    assert k["ok"] is False and out["w_size_s"] == S.VS_BANK_DIFFERS == "differs", out
    assert all(o == S.VS_BANK_EQUAL for n_, o in out.items() if n_ != "w_size_s"), out
    try:
        X._extraction_vs_bank(bad, side, "x.json", W=W_BANK)
    except X.ExportRefused as exc:
        refusal = str(exc)
    else:
        raise AssertionError("the export took a changed bin width")
    assert len(k["problems"]) == 1
    assert refusal == "--extraction x.json does not match the simulated bank: " + \
        k["problems"][0], (refusal, k["problems"])
    assert "w_size_s is 0.025" in k["problems"][0]
    # W changed: its problem is _w_vs_bank's sentence
    k = P.compliance(ext, W_BANK + 1, side)
    try:
        X._w_vs_bank(W_BANK + 1, side)
    except X.ExportRefused as exc:
        assert k["problems"] == [str(exc)], (k["problems"], str(exc))
    else:
        raise AssertionError("_w_vs_bank took another W")
    assert {r["name"]: r["outcome"] for r in k["rows"]}["W"] == "differs"
    # two differ and W differs: the export's refusal joins the extraction's, W's comes last
    bad2 = dict(ext, w_size_s=0.025, gaussian_window_s=0.05)
    res = X.compare_with_bank(bad2, side, W=W_BANK + 1)
    try:
        X._extraction_vs_bank(bad2, side, "x.json", W=W_BANK + 1)
    except X.ExportRefused as exc:
        assert str(exc) == "--extraction x.json does not match the simulated bank: " + \
            "; ".join(res["problems"][:2]), str(exc)
    assert len(res["problems"]) == 3 and "W = %d" % (W_BANK + 1) in res["problems"][2]
    # a bank that records nothing: not recorded, no problem; a rate rule "recorded, not applied"
    k = P.compliance(ext, None, {"w_size": W_SIZE})
    assert k["ok"] and {r["name"]: r["outcome"] for r in k["rows"]} == {
        "w_size_s": S.VS_BANK_EQUAL, "electrodes_per_subset": S.VS_BANK_NOT_RECORDED,
        "gaussian_window_s": S.VS_BANK_NOT_RECORDED, "mfr_threshold_hz": S.VS_BANK_NOT_RECORDED,
        "mfr_max_hz": S.VS_BANK_NOT_RECORDED}
    sim = copy.deepcopy(side)
    sim["provenance"]["extraction"]["rate_rule"] = "recorded, not applied"
    sim["provenance"]["extraction"]["mfr_threshold_hz"] = 9.0
    k = P.compliance(ext, W_BANK, sim)
    assert k["ok"] and {r["name"]: r["outcome"] for r in k["rows"]}["mfr_threshold_hz"] == \
        S.VS_BANK_NOT_APPLIED
    assert X._extraction_vs_bank(ext, sim, "x.json", W=W_BANK) == \
        {r["name"]: r["outcome"] for r in k["rows"]}
    # "differs" is never accepted by the manifest's validator
    assert S.VS_BANK_DIFFERS not in S.EXTRACTION_VS_BANK_OUTCOMES
    probs = []
    S._extraction_vs_bank(probs, "provenance.extraction_vs_bank",
                          dict(want, w_size_s=S.VS_BANK_DIFFERS))
    assert len(probs) == 1 and "w_size_s" in probs[0], probs
    probs = []
    S._extraction_vs_bank(probs, "provenance.extraction_vs_bank", want)
    assert probs == []
    print("[T70h] off, none, known; equal: the outcomes of _extraction_vs_bank with mine and the "
          "bank's values; a bin width 0.025 against 0.02: \"differs\", the export's refusal = its "
          "prefix + the problem; W: _w_vs_bank's sentence; three differences: the refusal joins "
          "the extraction's two; not recorded and not applied as the export; \"differs\" refused "
          "by the manifest's validator")


def _status_rec():
    """A 4 x 4 grid recording (ids 1..16, 1 kHz, 10 s): electrode 1 + k has
    COUNTS[k] spikes, spread over the recording, so that its whole-recording
    rate is COUNTS[k] / 10 Hz."""
    from sbitool.interfaces import Recording
    n = 10000
    rng = np.random.default_rng([SEED, 74])
    counts = [0, 4, 5, 6, 19, 20, 21, 40, 5, 20, 3, 30, 12, 1, 7, 25]
    tr = {}
    for k, c in enumerate(counts):
        tr[BASE + k] = np.sort(rng.choice(n, size=c, replace=False)).astype(np.int64)
    rec = Recording("st", tr, FS, n, grid=(GW, BASE, PITCH))
    assert rec.check() == []
    return rec


def _rule(rate, hand, lo, hi):
    if hand:
        return "hand"
    if rate < lo:
        return "below"
    if hi is not None and rate > hi:
        return "above"
    return "ok"


def test_t74a_status():
    """status: the extractor's rates, both thresholds inclusive, hand first (block 74)."""
    _need_extractor()
    from sbitool import windows as WIN
    P = _P()
    rec = _status_rec()
    cse = WIN._cse()
    T = rec.n_samples / rec.fs_raw_hz
    inv = cse.PtrainInventory(spikes={e: v.copy() for e, v in rec.spikes.items()},
                              n_samples=rec.n_samples, fs_raw=rec.fs_raw_hz, T_rec=T,
                              index_base=BASE)
    want_rate = cse.mean_firing_rates(inv, T)             # the extractor, called directly
    ids = sorted(rec.spikes)
    n_cases = 0
    edges = sorted(set(float(v) for v in want_rate.values()))
    for hand in ((), (6, 2), (7,)):
        for lo_r in edges:
            for lo in (lo_r, float(np.nextafter(lo_r, np.inf)), float(np.nextafter(lo_r, -np.inf))):
                lo = max(lo, 0.0)
                his = [None, "absent"] + [h for hr in edges if hr >= lo
                                          for h in (hr, float(np.nextafter(hr, np.inf)),
                                                    float(np.nextafter(hr, -np.inf))) if h >= lo]
                for hi in his:
                    ext = {"mfr_threshold_hz": lo}
                    if hi != "absent":
                        ext["mfr_max_hz"] = hi
                    hv = None if hi == "absent" else hi
                    st = P.status(rec, ext, excluded=list(hand))
                    assert st["scope"] == "whole" and st["span"] == [0.0, T], st["span"]
                    assert sorted(st["rate_hz"]) == ids and sorted(st["status"]) == ids
                    for e in ids:
                        assert _same(st["rate_hz"][e], float(want_rate[e])), (e, st["rate_hz"][e])
                        want = _rule(want_rate[e], e in hand, lo, hv)
                        assert st["status"][e] == want, (e, want_rate[e], lo, hv, hand,
                                                         st["status"][e], want)
                    assert st["counts"] == {k: sum(1 for v in st["status"].values() if v == k)
                                            for k in ("ok", "hand", "below", "above")}
                    assert sum(st["counts"].values()) == len(ids)
                    if hv is None:
                        assert st["counts"]["above"] == 0
                    n_cases += 1
    # the named cases: rates 0.5 and 2.0 Hz exactly on the thresholds stay, one ulp outside go
    st = P.status(rec, {"mfr_threshold_hz": 0.5, "mfr_max_hz": 2.0}, excluded=[7])
    assert [st["status"][e] for e in (2, 3, 4, 5, 6, 7, 9, 10)] == \
        ["below", "ok", "ok", "ok", "ok", "hand", "ok", "ok"], st["status"]
    assert st["status"][8] == "above" and st["rate_hz"][7] == 2.1
    st = P.status(rec, {"mfr_threshold_hz": float(np.nextafter(0.5, 1)),
                        "mfr_max_hz": float(np.nextafter(2.0, 0))})
    assert st["status"][3] == "below" and st["status"][6] == "above", st["status"]
    # the regions are drawn only from "ok" electrodes (windows.subregions applies the same rule)
    full = _extraction(electrodes_per_subset=2, n_subsets=2, mfr_threshold_hz=0.5,
                       mfr_max_hz=2.0)
    st = P.status(rec, full, excluded=[16])
    subs = WIN.subregions(rec, full, exclude=[16])
    members = set(int(m) for sub in subs for m in sub.members)
    assert members and members <= {e for e, v in st["status"].items() if v == "ok"}, members
    # the span scope, by hand: [t0, t1), a spike on t0 counted, one on t1 not
    from sbitool.interfaces import Recording
    tr = {e: v.copy() for e, v in rec.spikes.items()}
    tr[1] = np.array([2000, 2500, 6000], dtype=np.int64)      # 2.0 s (on t0), 2.5 s, 6.0 s (on t1)
    r2 = Recording("st2", tr, FS, rec.n_samples, grid=(GW, BASE, PITCH))
    for (t0, t1) in ((2.0, 6.0), (0.0, 10.0), (0.0, 0.001), (2.0, None), (None, 6.0)):
        st = P.status(r2, {"mfr_threshold_hz": 0.6, "mfr_max_hz": 3.0}, t0=t0, t1=t1)
        a = 0.0 if t0 is None else t0
        b = 10.0 if t1 is None else t1
        assert st["scope"] == "span" and st["span"] == [a, b]
        for e in ids:
            tt = r2.spikes[e] / FS
            r = int(np.sum((tt >= a) & (tt < b))) / (b - a)
            assert st["rate_hz"][e] == r, (e, st["rate_hz"][e], r)
            assert st["status"][e] == _rule(r, False, 0.6, 3.0)
        n_cases += 1
    st = P.status(r2, {"mfr_threshold_hz": 0.5}, t0=2.0, t1=6.0)
    assert st["rate_hz"][1] == 2 / 4.0 and st["status"][1] == "ok"
    # refusals
    _refused(lambda: P.status(rec, {"mfr_threshold_hz": 0.1}, excluded=[99]), "to exclude")
    _refused(lambda: P.status(rec, {"mfr_threshold_hz": 1.0, "mfr_max_hz": 0.5}), "below")
    _refused(lambda: P.status(rec, {"mfr_threshold_hz": -1.0}), "mfr_threshold_hz")
    _refused(lambda: P.status(rec, {"mfr_threshold_hz": 0.1, "mfr_max_hz": float("nan")}),
             "mfr_max_hz")
    _refused(lambda: P.status(rec, {}), "mfr_threshold_hz")
    _refused(lambda: P.status(rec, {"mfr_threshold_hz": 0.1}, t0=5.0, t1=5.0), "span")
    _refused(lambda: P.status(rec, {"mfr_threshold_hz": 0.1}, t0=0.0, t1=11.0), "span")
    print("[T74a] %d threshold cases (each rate of 16 electrodes as a threshold, one ulp either "
          "side, upper end None / absent / set, three hand sets) equal to the rule on the "
          "extractor's mean_firing_rates bit for bit; 0.5 and 2.0 Hz on the thresholds stay, an "
          "ulp outside go; %d region members all ok; 5 spans by hand; 7 refusals"
          % (n_cases, len(members)))


def test_t74b_burst_sizes():
    """burst_sizes = q - p + 1 of bursts.detect's pairs (block 74)."""
    from sbitool import bursts as BU
    P = _P()
    g, p = _recs()
    n_b = 0
    for rec in (g, p):
        for (t0, t1), params in (((None, None), None), ((3.0, 21.5), DENSE),
                                 ((0.0, 30.0), DENSE), ((12.0, 12.5), None)):
            got = P.burst_sizes(rec, t0, t1, bursts=params)
            bt = P.bursts(rec, t0, t1, bursts=params)
            a = 0.0 if t0 is None else t0
            b = rec.duration_s if t1 is None else t1
            assert sorted(got) == sorted(rec.spikes)
            for e, v in got.items():
                t = rec.spikes[e] / FS
                t = t[(t >= a) & (t < b)]
                idx = BU.detect(t, params)
                assert v.dtype == np.int64 and v.shape == (idx.shape[0],), (v.dtype, v.shape)
                assert np.array_equal(v, idx[:, 1] - idx[:, 0] + 1)
                assert np.all(v >= (BU.DEFAULTS if params is None else params)["min_spikes"])
                assert bt[e].shape[0] == v.size
                assert np.array_equal(bt[e][:, 0], t[idx[:, 0]]) \
                    and np.array_equal(bt[e][:, 1], t[idx[:, 1]])
                n_b += int(v.size)
    sel = P.burst_sizes(g, bursts=DENSE, electrodes=[5, 1, 5])
    assert list(sel) == [1, 5]
    _refused(lambda: P.burst_sizes(g, electrodes=[99]), "99")
    _refused(lambda: P.burst_sizes(g, 5.0, 4.0), "span")
    _refused(lambda: P.burst_sizes(g, bursts={"min_spikes": 0}), "burst")
    print("[T74b] %d bursts over 8 (recording, span, parameters) cases: sizes = q - p + 1 of "
          "bursts.detect, int64, in bursts()'s order (its times t[p], t[q]); electrodes sorted "
          "once; 3 refusals" % n_b)


CHECKS = [("test_t70a_session", test_t70a_session),
          ("test_t70b_functions", test_t70b_functions),
          ("test_t70c_grid", test_t70c_grid),
          ("test_t70d_map", test_t70d_map),
          ("test_t70e_boxes", test_t70e_boxes),
          ("test_t70f_extraction", test_t70f_extraction),
          ("test_t70g_configuration", test_t70g_configuration),
          ("test_t70h_compliance", test_t70h_compliance),
          ("test_t74a_status", test_t74a_status),
          ("test_t74b_burst_sizes", test_t74b_burst_sizes)]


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
                rows.append((name, "FAIL", (str(exc) + "\n" + traceback.format_exc())[-3000:],
                             time.time() - t1))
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
