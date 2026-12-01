"""Spec tests for block 68 (sbitool.workbench), written from SPEC block 68
before the module was read. Fixture: a temporary folder with two raw
recordings saved by SpikeInterface as binary folders (planted peaks on a
probe of two rows; the second shorter). Oracles: get_traces reduced by plain
loops; si.read with the same detection and preprocessing; block 70's
functions called directly; numpy.

Run: SBIX_CLONE=/home/claude/sbix python3 -m pytest -q tests/spec/test_spec_block68_workbench.py
"""

import os
import shutil
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

pytest.importorskip("spikeinterface")
import spikeinterface.core as sc  # noqa: E402
from probeinterface import Probe  # noqa: E402

FS = 10000.0
DET = {"method": "by_channel", "peak_sign": "neg", "detect_threshold": 5.0, "exclude_sweep_ms": 1.0}
BP = {"name": "bandpass_filter", "params": {"freq_min": 300.0, "freq_max": 3000.0, "filter_order": 2}}
CR = {"name": "common_reference", "params": {"operator": "average", "by": "probe_row"}}


def _raw(seed, secs, n_ch=8, gains=None):
    rng = np.random.default_rng(seed)
    n = int(secs * FS)
    x = rng.normal(size=(n, n_ch)) * 5.0
    for c in range(n_ch):
        for p in np.sort(rng.choice(np.arange(200, n - 200, 97), size=int(6 * secs), replace=False)):
            x[p - 1:p + 2, c] += np.array([-40.0, -90.0, -40.0])
    rec = sc.NumpyRecording([x.astype(np.float32)], FS, channel_ids=np.arange(n_ch))
    pr = Probe(ndim=2, si_units="um")
    pr.set_contacts(positions=np.array([[(c % 4) * 100.0, (c // 4) * 100.0] for c in range(n_ch)]),
                    shapes="circle", shape_params={"radius": 5})
    pr.set_device_channel_indices(np.arange(n_ch))
    r2 = rec.set_probe(pr)
    rec = rec if r2 is None else r2
    if gains is not None:
        rec.set_channel_gains(gains)
        rec.set_channel_offsets(0.0)
    return rec


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    d = tmp_path_factory.mktemp("wb")
    _raw(1, 6.0, gains=np.full(8, 0.195)).save(folder=str(d / "rec_a"), n_jobs=1, progress_bar=False)
    _raw(2, 3.0).save(folder=str(d / "rec_b"), n_jobs=1, progress_bar=False)
    return str(d)


def _wb(folder, **kw):
    from sbitool import workbench
    return workbench.Workbench(folder, "spikeinterface", pattern="rec_*",
                               options={"reader": "binaryfolder"}, **kw)


def test_listing_open_describe(folder):
    wb = _wb(folder)
    names = [e["name"] for e in wb.recordings()]
    assert names == ["rec_a", "rec_b"]
    d = wb.open("rec_a")
    assert d["kind"] == "raw" and d["fs_hz"] == FS and d["n_samples"] == 60000
    assert d["duration_s"] == 6.0 and d["signal_unit"] == "uV"
    assert d["detected"] == {"scope": None, "span": None}
    assert [e["open"] for e in wb.recordings()] == [True, False]


def test_raw_view_exact_and_envelope(folder, monkeypatch):
    from sbitool import workbench as WB
    from sbitool.recordings import si
    wb = _wb(folder, use_store=False)
    wb.open("rec_a")
    wb.set_settings({"preprocessing": [BP, CR]})
    v = wb.raw_view(1.0, 2.5, 50, electrodes=[0, 5])
    assert v["exact"] is True and v["unit"] == "uV" and v["electrodes"] == [0, 5]
    assert v["noise_level"] is None and v["threshold"] is None
    raw = si.open_raw(os.path.join(folder, "rec_a"), "binaryfolder")
    proc = si.preprocess(raw, [BP, CR])
    for k, e in enumerate([0, 5]):
        for j in range(50):
            sa = int(np.floor((1.0 + 1.5 * j / 50) * FS))
            sb = max(sa + 1, int(np.floor((1.0 + 1.5 * (j + 1) / 50) * FS)))
            seg = proc.get_traces(segment_index=0, start_frame=sa, end_frame=sb,
                                  channel_ids=[e], return_in_uV=True)[:, 0]
            assert v["min"][k, j] == seg.min() and v["max"][k, j] == seg.max()
    vr = wb.raw_view(1.0, 2.5, 50, electrodes=[0], processed=False)
    assert not np.array_equal(vr["min"], v["min"][:1])
    monkeypatch.setattr(WB, "MAX_VIEW_VALUES", 100)
    ve = wb.raw_view(1.0, 2.5, 50, electrodes=[0, 5])
    assert ve["exact"] is False
    assert np.all(ve["min"] <= v["min"]) and np.all(ve["max"] >= v["max"])


def test_detect_whole_equals_si_read_and_store(folder, monkeypatch):
    from sbitool import workbench as WB
    from sbitool.recordings import si
    # a fresh store
    shutil.rmtree(os.path.join(folder, "sbitool_cache"), ignore_errors=True)
    wb = _wb(folder)
    wb.open("rec_a")
    wb.set_settings({"preprocessing": [BP, CR]})
    out = wb.detect()
    assert out["scope"] == "whole"
    ref = si.read(os.path.join(folder, "rec_a"), reader="binaryfolder", detection=dict(DET),
                  preprocessing=[BP, CR])
    sp = wb.spikes()
    for e in ref.spikes:
        np.testing.assert_array_equal(sp[e], ref.spikes[e] / FS)
        assert out["n_spikes"][e] == ref.spikes[e].size
    st = wb.statistics()
    from sbitool import panels
    exp = panels.statistics(ref, bursts=wb.settings()["bursts"])
    for e in exp:
        for k in panels.STAT_KEYS:
            a, b = st[e][k], exp[e][k]
            assert (a is None and b is None) or a == b, (e, k, a, b)
    assert [s for s in wb.state()["steps"] if s["name"] == "detection"][0]["saved"] is True
    # a second engine reads the whole detection from the store without detecting
    def boom(*a, **k):
        raise AssertionError("detected again")
    monkeypatch.setattr(si, "from_recording", boom)
    wb2 = _wb(folder)
    wb2.open("rec_a")
    assert wb2.describe()["detected"]["scope"] is None      # default settings: no stored result
    wb2.set_settings({"preprocessing": [BP, CR]})
    assert wb2.describe()["detected"]["scope"] == "whole"
    sp2 = wb2.spikes()
    for e in sp:
        np.testing.assert_array_equal(sp2[e], sp[e])


def test_preview_span_and_refusals(folder):
    wb = _wb(folder, use_store=False)
    wb.open("rec_b")
    out = wb.detect(0.5, 1.75)
    assert out["scope"] == "span" and out["span"] == [0.5, 1.75]
    sp = wb.spikes()
    for e, t in sp.items():
        assert np.all((t >= 0.5) & (t < 1.75))
    with pytest.raises(ValueError):
        wb.spikes(0.0, 1.0)                 # outside the preview
    with pytest.raises(ValueError):
        wb.regions()                        # needs the whole detection
    with pytest.raises(ValueError):
        wb.set_settings({"W": 0})
    before = wb.settings()
    with pytest.raises(ValueError):
        wb.set_settings({"bursts": {"min_spikes": 1}})
    with pytest.raises(ValueError):
        wb.set_settings({"preprocessing": [dict(BP, params=dict(BP["params"], freq_max=6000.0))]})
    assert wb.settings() == before
    stale = wb.set_settings({"extraction": {"w_size_s": 0.01}})
    assert stale == ["trace", "windows"]
    stale = wb.set_settings({"detection": dict(DET, detect_threshold=6.0)})
    assert stale == ["spikes", "statistics", "regions", "trace", "windows"]
    assert wb.describe()["detected"]["scope"] is None


def test_boxes_two_recordings_clipped(folder):
    from sbitool import panels
    wb = _wb(folder, use_store=False)
    wb.open("rec_b")
    wb.detect()
    wb.open("rec_a")
    wb.detect()
    out = wb.boxes(["rate_hz"], names=["rec_a", "rec_b"], t0=1.0, t1=5.0)
    assert out["spans"] == {"rec_a": [1.0, 5.0], "rec_b": [1.0, 3.0]}
    rows = out["stats"]["rate_hz"]["rows"]
    assert [r["recording"] for r in rows] == ["rec_a", "rec_b"]
    with pytest.raises(ValueError):
        wb.window_bands()                   # W not set
    wb.set_settings({"W": 50})
    wb_out = wb.window_bands()
    exp = panels.window_bands(6.0, 0.02, 50)
    np.testing.assert_array_equal(wb_out["bands"], exp["bands"])
