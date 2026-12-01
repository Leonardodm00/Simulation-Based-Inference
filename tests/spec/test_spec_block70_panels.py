"""Spec tests for block 70 (sbitool.panels) and block 63 (the upper rate
threshold in windows.subregions), written from SPEC blocks 70, 63, 49, 60,
64 and sec. 2.8 before the modules were read. Oracles: numpy/scipy on the
planted trains; windows.cut on the same recording's traces for the window
bands; the extractor's own partition on a copy of the recording with the
electrodes above the threshold silenced (block 63's oracle).

Needs SBIX_CLONE (the Sbi-extractor checkout) for the regions and traces.

Run: SBIX_CLONE=/home/claude/sbix python3 -m pytest -q tests/spec/test_spec_block70_panels.py
"""

import dataclasses
import math
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from sbitool import panels as PA  # noqa: E402
from sbitool.interfaces import Recording  # noqa: E402

FS = 1000.0
N = 30000              # 30 s


def _rec(seed=0, n=N, side=6, pitch=100.0, name="r", signal=False, rates=None):
    rng = np.random.default_rng(seed)
    spikes, amp, noise = {}, {}, {}
    for e in range(side * side):
        rate = (rates[e] if rates is not None else rng.uniform(0.5, 12.0))
        k = rng.poisson(rate * n / FS)
        s = np.unique(rng.integers(0, n, size=k)).astype(np.int64)
        spikes[e] = s
        amp[e] = (-rng.uniform(20, 80, size=s.size)).astype(np.float32)
        noise[e] = float(rng.uniform(3, 6))
    sig = {"unit": "uV", "noise_level": noise, "amplitude": amp} if signal else None
    return Recording(name=name, spikes=spikes, fs_raw_hz=FS, n_samples=n, positions_um=None,
                     grid=(side, 0, pitch), source={}, signal=sig)


def test_statistics_against_numpy():
    from scipy.stats import variation
    from sbitool import bursts as BU
    rec = _rec(1, signal=True)
    for (t0, t1) in ((None, None), (2.5, 17.25), (0.0, 0.001), (29.0, 30.0)):
        st = PA.statistics(rec, t0, t1)
        a, b = (0.0 if t0 is None else t0), (30.0 if t1 is None else t1)
        assert list(st) == sorted(rec.spikes)
        for e, d in st.items():
            assert tuple(d) == PA.STAT_KEYS
            t = rec.spikes[e] / FS
            m = (t >= a) & (t < b)
            ts = t[m]
            assert d["n"] == ts.size
            assert d["rate_hz"] == ts.size / (b - a)
            if ts.size >= 4:
                isi = np.diff(ts)
                assert abs(d["isi_cv"] - np.std(isi) / np.mean(isi)) <= 1e-12 * max(1, d["isi_cv"])
            else:
                assert d["isi_cv"] is None
            assert d["mean_isi_s"] == (None if ts.size < 2 else (ts[-1] - ts[0]) / (ts.size - 1))
            bb = BU.detect(ts)
            assert d["burst_count"] == bb.shape[0]
            amp = rec.signal["amplitude"][e][m]
            if amp.size:
                q = np.quantile(amp, [0.25, 0.5, 0.75])
                assert (d["amp_q25"], d["amp_median"], d["amp_q75"]) == tuple(float(x) for x in q)
                assert d["snr"] == abs(d["amp_median"]) / rec.signal["noise_level"][e]
            else:
                assert d["amp_median"] is None and d["snr"] is None
            assert d["noise_level"] == rec.signal["noise_level"][e]
    st = PA.statistics(_rec(1), 0, 30)
    assert all(st[e][k] is None for e in st for k in PA.SIGNAL_STAT_KEYS)
    for bad in ((-1, 2), (2, 2), (0, 30.001), (float("nan"), 1)):
        with pytest.raises(PA.PanelsError):
            PA.statistics(rec, *bad)


def test_spike_on_t1_is_out():
    rec = Recording(name="x", spikes={0: np.array([0, 1000, 2000], dtype=np.int64)}, fs_raw_hz=FS,
                    n_samples=3000, positions_um=None, grid=(1, 0, 100.0), source={})
    assert PA.statistics(rec, 0.0, 2.0)[0]["n"] == 2
    np.testing.assert_array_equal(PA.spike_times(rec, 1.0, 2.0)[0], [1.0])


def test_grid_from_grid_and_from_positions():
    rec = _rec(2, side=4)
    g = PA.grid(rec)
    assert g["rows"] == 4 and g["cols"] == 4 and g["pitch_um"] == 100.0
    assert g["cell"][5] == [1, 1] and g["cell"][7] == [1, 3]
    pos = {e: (float((e % 4) * 50.0 + 10.0), float((e // 4) * 50.0 - 7.0)) for e in rec.spikes}
    rec2 = dataclasses.replace(rec, grid=None, positions_um=pos)
    g2 = PA.grid(rec2)
    assert g2["pitch_um"] == pytest.approx(50.0) and g2["cell"] == g["cell"]
    bad = dict(pos)
    bad[3] = (bad[3][0] + 13.0, bad[3][1])
    with pytest.raises(PA.PanelsError):
        PA.grid(dataclasses.replace(rec, grid=None, positions_um=bad))
    with pytest.raises(PA.PanelsError):
        PA.grid(dataclasses.replace(rec, grid=None, positions_um=None))


def test_map_mask():
    rec = _rec(3, side=4)
    vals = {e: float(e) for e in rec.spikes}
    vals[2] = None
    vals[6] = float("nan")
    vals.pop(9)
    out = PA.map(rec, vals, excluded=[0, 15])
    M = out["M"]
    exp = np.ones((4, 4))
    for e in (0, 15, 2, 6, 9):
        exp[e // 4, e % 4] = 0
    np.testing.assert_array_equal(M, exp)
    assert np.isnan(out["V"][0, 0]) and out["V"][1, 1] == 5.0
    assert out["colour"].shape == (3 * 8, 3 * 8)
    with pytest.raises(PA.PanelsError):
        PA.map(dataclasses.replace(rec, grid=(4, 0, None)), vals)


def test_boxes_clipped_and_left_out():
    a = _rec(4, n=30000, name="a")
    b = _rec(5, n=12000, name="b")          # 12 s: clipped
    c = _rec(6, n=4000, name="c")           # 4 s <= t0: left out
    out = PA.boxes([a, b, c], 5.0, 20.0, ["rate_hz", "n"], excluded={"a": [0, 1]})
    assert out["spans"] == {"a": [5.0, 20.0], "b": [5.0, 12.0], "c": None}
    rows = out["stats"]["rate_hz"]["rows"]
    assert [r["recording"] for r in rows] == ["a", "b"]
    assert 0 not in rows[0]["values"] and 1 not in rows[0]["values"]
    for e, v in rows[1]["values"].items():
        t = b.spikes[e] / FS
        assert v == np.sum((t >= 5.0) & (t < 12.0)) / 7.0
    allv = [v for r in rows for v in r["values"].values()]
    assert out["stats"]["rate_hz"]["lo"] == min(allv) and out["stats"]["rate_hz"]["hi"] == max(allv)
    from matplotlib.cbook import boxplot_stats
    ref = boxplot_stats(np.array(list(rows[1]["values"].values())))[0]
    assert rows[1]["box"]["med"] == float(ref["med"])


def _extraction(**kw):
    ext = {"electrodes_per_subset": 4, "n_subsets": 2, "mfr_threshold_hz": 0.1,
           "w_size_s": 0.02, "gaussian_window_s": 0.04, "grid_width": 6, "index_base": 0,
           "pitch_um": 100.0, "fs_raw_hz": FS, "detection": None}
    ext.update(kw)
    return ext


@pytest.fixture(scope="module")
def extractor():
    if not os.environ.get("SBIX_CLONE") and not os.environ.get("SBIX_DIR"):
        pytest.skip("SBIX_CLONE (the Sbi-extractor checkout) not set")
    from sbitool import windows
    return windows


@pytest.mark.parametrize("dur_n", [30000, 29999, 2900, 12345])
def test_window_bands_equal_cut(extractor, dur_n):
    W = 64
    rec = _rec(7, n=dur_n)
    ext = _extraction()
    subs = extractor.subregions(rec, ext)
    x, fs_ifr = extractor.traces(rec, subs, ext)
    _w, ids = extractor.cut(x, W, fs_ifr)
    first = ids["subregion"] == 0
    starts = ids["t_start_s"][first]
    wb = PA.window_bands(rec.duration_s, ext["w_size_s"], W)
    assert wb["n"] == int(first.sum())
    # 1e-12 s: two float64 products of one start index and the bin width
    np.testing.assert_allclose(wb["bands"][:, 0], starts, rtol=0, atol=1e-12)
    np.testing.assert_allclose(wb["bands"][:, 1] - wb["bands"][:, 0], W * ext["w_size_s"],
                               rtol=0, atol=1e-12)


def test_window_bands_k_does_not_depend_on_smoothing(extractor):
    rec = _rec(8, n=29999)
    for gw in (0.0201, 0.04, 0.5):
        ext = _extraction(gaussian_window_s=gw)
        subs = extractor.subregions(rec, ext)
        x, fs_ifr = extractor.traces(rec, subs, ext)
        K = x.shape[1]
        assert PA.window_bands(rec.duration_s, ext["w_size_s"], 10)["n"] == K // 10


def test_mfr_max_regions_equal_silenced_copy(extractor):
    """Block 63: with mfr_max_hz the regions equal the extractor's on a copy in
    which the electrodes with MFR_e > mfr_max_hz have no spike."""
    rates = {e: 0.2 + 0.4 * e for e in range(36)}
    rec = _rec(9, rates=rates)
    T = rec.duration_s
    mfr = {e: rec.spikes[e].size / T for e in rec.spikes}
    distinct = sorted(set(mfr.values()))
    checked = 0
    for hi in distinct[len(distinct) // 3:]:
        ext = _extraction(mfr_max_hz=hi)
        silenced = dataclasses.replace(rec, spikes={e: (rec.spikes[e] if mfr[e] <= hi else
                                                        np.zeros(0, dtype=np.int64))
                                                    for e in rec.spikes})
        try:
            ref = extractor.subregions(silenced, _extraction())
        except extractor.WindowsError:
            with pytest.raises(extractor.WindowsError):
                extractor.subregions(rec, ext)
            continue
        got = extractor.subregions(rec, ext)
        assert [(s.center, tuple(s.members)) for s in got] == \
               [(s.center, tuple(s.members)) for s in ref]
        assert all(mfr[m] <= hi for s in got for m in s.members)
        checked += 1
    assert checked > 3
    top = max(distinct)
    base = [(s.center, tuple(s.members)) for s in extractor.subregions(rec, _extraction())]
    for hi in (top, top * 2, None):
        assert [(s.center, tuple(s.members))
                for s in extractor.subregions(rec, _extraction(mfr_max_hz=hi))] == base
    # together with an exclusion
    hi = distinct[-5]
    ex = [e for e in rec.spikes if mfr[e] <= hi][-2:]
    got = extractor.subregions(rec, _extraction(mfr_max_hz=hi), exclude=ex)
    assert not ({m for s in got for m in s.members} & set(ex))


def test_configuration_and_compliance(extractor):
    rec = _rec(10, signal=True)
    det = {"method": "by_channel", "peak_sign": "neg", "detect_threshold": 5.0,
           "exclude_sweep_ms": 1.0}
    st = {"detection": det, "extraction": {"electrodes_per_subset": 9, "n_subsets": 2,
                                           "mfr_threshold_hz": 0.1, "w_size_s": 0.02,
                                           "gaussian_window_s": 0.04, "mfr_max_hz": None}}
    ext = PA.configuration(rec, st)
    from sbitool import schema
    assert schema.validate_extraction(ext) == []
    assert ext["detection"] == det and ext["grid_width"] == 6 and ext["fs_raw_hz"] == FS
    assert "mfr_max_hz" not in ext
    ext2 = PA.configuration(dataclasses.replace(rec, signal=None), st)
    assert ext2["detection"] is None
    bad = {"detection": det, "extraction": dict(st["extraction"], w_size_s=-1.0)}
    with pytest.raises(PA.PanelsError):
        PA.configuration(rec, bad)
    assert PA.compliance(ext, 64, None, active=False) == {"state": "off"}
    assert PA.compliance(ext, 64, None) == {"state": "none"}
    side = {"w_size": 0.02, "W": 64}
    ok = PA.compliance(ext, 64, side)
    assert ok["state"] == "known" and ok["ok"] is True
    diff = PA.compliance(ext, 64, {"w_size": 0.01, "W": 64})
    assert diff["ok"] is False
    row = [r for r in diff["rows"] if r["name"] == "w_size_s"][0]
    assert row["outcome"] == "differs" and row["mine"] == 0.02 and row["bank"] == 0.01
