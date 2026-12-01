"""Spec tests for blocks 59 (band-pass and reference before detection), 60
(noise level and peak amplitude) and 69 (recmeta), written from their SPEC
entries before the modules were read. Oracles: scipy.signal.sosfiltfilt of
scipy.signal.butter; numpy medians and means by row; the trace's value at
each planted peak; spikeinterface's get_noise_levels; the library's own
to_dict and annotations.

Run: python3 -m pytest -q tests/spec/test_spec_block59_60_signal.py
"""

import json
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

si_lib = pytest.importorskip("spikeinterface")
import spikeinterface.core as sc  # noqa: E402
from probeinterface import Probe  # noqa: E402

from sbitool import schema  # noqa: E402
from sbitool.recordings import si  # noqa: E402

FS = 20000.0
DET = {"method": "by_channel", "peak_sign": "neg", "detect_threshold": 5.0, "exclude_sweep_ms": 1.0}
BP = {"name": "bandpass_filter", "params": {"freq_min": 300.0, "freq_max": 3000.0, "filter_order": 2}}
CR_ROW = {"name": "common_reference", "params": {"operator": "average", "by": "probe_row"}}


def _make(seed=0, n_ch=8, secs=2.0, gains=None, drift=True, peaks_per_ch=10, amp=-150.0):
    rng = np.random.default_rng(seed)
    n = int(secs * FS)
    sd = rng.uniform(4.0, 9.0, size=n_ch)
    x = rng.normal(size=(n, n_ch)) * sd
    t = np.arange(n) / FS
    if drift:
        x += 400.0 * np.sin(2 * np.pi * 0.7 * t)[:, None]           # common slow drift
        x += 80.0 * np.sin(2 * np.pi * 50.0 * t)[:, None]           # common mode
    planted = {}
    for c in range(n_ch):
        pos = np.sort(rng.choice(np.arange(500, n - 500, 200), size=peaks_per_ch, replace=False))
        for p in pos:
            x[p - 2:p + 3, c] += amp * np.array([0.3, 0.7, 1.0, 0.7, 0.3])
        planted[c] = pos
    rec = sc.NumpyRecording([x.astype(np.float32)], FS, channel_ids=np.arange(n_ch))
    pr = Probe(ndim=2, si_units="um")
    pos = np.array([[(c % (n_ch // 2)) * 100.0, (c // (n_ch // 2)) * 100.0] for c in range(n_ch)])
    pr.set_contacts(positions=pos, shapes="circle", shape_params={"radius": 5})
    pr.set_device_channel_indices(np.arange(n_ch))
    r2 = rec.set_probe(pr)
    rec = rec if r2 is None else r2
    if gains is not None:
        rec.set_channel_gains(gains)
        rec.set_channel_offsets(0.0)
    return rec, x.astype(np.float32), planted, sd


def test_bandpass_equals_sosfiltfilt():
    from scipy.signal import butter, sosfiltfilt
    rec, x, _p, _sd = _make(1, drift=True)
    out = si.preprocess(rec, [BP])
    y = out.get_traces(segment_index=0)
    sos = butter(2, [300.0, 3000.0], "bandpass", fs=FS, output="sos")
    ref = sosfiltfilt(sos, x.astype(np.float64), axis=0)
    margin = int(5 / 300.0 * FS)
    scale = np.max(np.abs(ref))
    d = np.max(np.abs(y[margin:-margin] - ref[margin:-margin])) / scale
    # 1e-6 relative of the signal's scale (the SPEC's tolerance); the library
    # filters in chunks with a margin (block 59's known limit (1))
    assert d < 1e-6, d
    assert y.dtype == np.float32
    assert si.preprocess(rec, None) is rec and si.preprocess(rec, []) is rec


@pytest.mark.parametrize("operator,by", [("median", "all"), ("average", "all"),
                                         ("median", "probe_row"), ("average", "probe_row")])
def test_reference_exact(operator, by):
    rec, x, _p, _sd = _make(2, drift=False)
    out = si.preprocess(rec, [{"name": "common_reference",
                               "params": {"operator": operator, "by": by}}])
    y = out.get_traces(segment_index=0).astype(np.float64)
    f = np.median if operator == "median" else np.mean
    x64 = x.astype(np.float64)
    if by == "all":
        ref = x64 - f(x64, axis=1, keepdims=True)
    else:
        ref = np.empty_like(x64)
        for row in (range(0, 4), range(4, 8)):
            cols = list(row)
            ref[:, cols] = x64[:, cols] - f(x64[:, cols], axis=1, keepdims=True)
    # float32 arithmetic in the library: a few ulps of the signal's scale
    np.testing.assert_allclose(y, ref, rtol=0, atol=4 * np.spacing(np.float32(np.max(np.abs(x)))))


def test_order_matters_and_detection_with_steps():
    rec, x, planted, _sd = _make(3, drift=True)
    a = si.preprocess(rec, [BP, CR_ROW]).get_traces(segment_index=0)
    b = si.preprocess(rec, [CR_ROW, BP]).get_traces(segment_index=0)
    assert not np.array_equal(a, b)
    plain = si.from_recording(rec, DET)
    steps = si.from_recording(rec, DET, preprocessing=[BP, CR_ROW])
    found_plain = sum(np.isin(planted[c], plain.spikes[c], assume_unique=False).sum() for c in planted)
    found = 0
    for c in planted:
        for p in planted[c]:
            found += int(np.any(np.abs(steps.spikes[c] - p) <= 2))
    n_pl = sum(len(v) for v in planted.values())
    assert found == n_pl, (found, n_pl, found_plain)
    assert steps.source["preprocessing"] == [BP, CR_ROW]
    assert steps.source["is_filtered"] is True
    ref_only = si.from_recording(rec, DET, preprocessing=[CR_ROW])
    assert ref_only.source["is_filtered"] is False
    for none in (None, []):
        r = si.from_recording(rec, DET, preprocessing=none)
        assert all(np.array_equal(r.spikes[c], plain.spikes[c]) for c in plain.spikes)


@pytest.mark.parametrize("steps,needle", [
    ([{"name": "whiten", "params": {}}], "name"),
    ([{"name": "bandpass_filter", "kwargs": {}}], "kwargs"),
    ([{"name": "bandpass_filter", "params": {"freq_min": 300.0, "freq_max": 3000.0}}], "filter_order"),
    ([{"name": "bandpass_filter", "params": dict(BP["params"], margin_ms=5)}], "margin_ms"),
    ([{"name": "bandpass_filter", "params": dict(BP["params"], freq_min=3000.0)}], "freq_min"),
    ([{"name": "bandpass_filter", "params": dict(BP["params"], filter_order=0)}], "filter_order"),
    ([{"name": "bandpass_filter", "params": dict(BP["params"], freq_min=99.9)}], "freq_min"),
    ([BP, BP], "bandpass_filter"),
    ([{"name": "common_reference", "params": {"operator": "median", "by": "column"}}], "by"),
    ([{"name": "common_reference", "params": {"operator": "max", "by": "all"}}], "operator"),
    ({"name": "bandpass_filter"}, "preprocessing"),
])
def test_validator_refusals(steps, needle):
    probs = schema.validate_preprocessing(steps)
    assert probs and any(needle in p for p in probs), probs
    assert all("preprocessing" in p for p in probs)


def test_validator_accepts_and_constant():
    assert schema.validate_preprocessing(None) == []
    assert schema.validate_preprocessing([]) == []
    assert schema.validate_preprocessing([BP, CR_ROW]) == []
    ok = dict(BP, params=dict(BP["params"], freq_min=100.0))
    assert schema.validate_preprocessing([ok]) == []
    import importlib
    import inspect
    F = importlib.import_module("spikeinterface.preprocessing.filter")
    src = inspect.getsource(F)
    assert "HIGHPASS_ERROR_THRESHOLD_HZ = 100" in src
    assert schema.BANDPASS_MIN_FREQ_HZ == 100.0


def test_read_time_refusals():
    from sbitool.recordings import RecordingError
    rec, *_ = _make(4)
    with pytest.raises(RecordingError):
        si.preprocess(rec, [dict(BP, params=dict(BP["params"], freq_max=10000.0))])  # Nyquist
    noprobe = sc.NumpyRecording([np.zeros((1000, 4), dtype=np.float32)], FS,
                                channel_ids=np.arange(4))
    with pytest.raises(RecordingError):
        si.preprocess(noprobe, [CR_ROW])
    rec5, *_ = _make(5, n_ch=6)                         # rows of 3: fine
    si.preprocess(rec5, [CR_ROW])
    one = sc.NumpyRecording([np.zeros((1000, 3), dtype=np.float32)], FS, channel_ids=np.arange(3))
    pr = Probe(ndim=2, si_units="um")
    pr.set_contacts(positions=np.array([[0, 0], [100, 0], [0, 100.0]]), shapes="circle",
                    shape_params={"radius": 5})
    pr.set_device_channel_indices(np.arange(3))
    r2 = one.set_probe(pr)
    one = one if r2 is None else r2
    with pytest.raises(RecordingError):
        si.preprocess(one, [CR_ROW])     # a row of one channel


def test_signal_amplitudes_and_noise():
    from spikeinterface.core import get_noise_levels
    rec, x, planted, sd = _make(6, drift=False, peaks_per_ch=8)
    r = si.from_recording(rec, DET)
    assert r.signal["unit"] == "raw"
    for c in planted:
        s = r.spikes[c]
        # every planted peak found at its trough, its amplitude the trace's value there
        for p in planted[c]:
            assert p in s
        np.testing.assert_array_equal(r.signal["amplitude"][c], x[s, c])
        assert r.signal["amplitude"][c].dtype == np.float32
        # MAD noise level within 10 % of the planted SD (the SPEC's oracle)
        assert 0.9 < r.signal["noise_level"][c] / sd[c] < 1.1
    nl = get_noise_levels(rec, return_in_uV=False, method="mad", random_slices_kwargs={"seed": si.NOISE_SEED})
    np.testing.assert_allclose([r.signal["noise_level"][c] for c in sorted(planted)], nl, rtol=0, atol=0)
    rg, *_ = _make(6, drift=False, peaks_per_ch=8, gains=np.full(8, 0.5))
    g = si.from_recording(rg, DET)
    assert g.signal["unit"] == "uV"
    for c in planted:
        np.testing.assert_array_equal(g.spikes[c], r.spikes[c])
        np.testing.assert_array_equal(g.signal["amplitude"][c], r.signal["amplitude"][c] * np.float32(0.5))
        assert g.signal["noise_level"][c] == r.signal["noise_level"][c] * 0.5
    assert r.check() == []


def test_check_refuses_bad_signal():
    import dataclasses
    rec, *_ = _make(7, drift=False, peaks_per_ch=3)
    r = si.from_recording(rec, DET)
    s = dict(r.signal)
    s["noise_level"] = {k: v for k, v in s["noise_level"].items() if k != 0}
    assert dataclasses.replace(r, signal=s).check()
    s = dict(r.signal)
    s["amplitude"] = dict(s["amplitude"])
    s["amplitude"][1] = s["amplitude"][1][:-1]
    assert dataclasses.replace(r, signal=s).check()
    s = dict(r.signal)
    s["amplitude"] = dict(s["amplitude"])
    a = s["amplitude"][2].copy()
    a[0] = np.nan
    s["amplitude"][2] = a
    assert dataclasses.replace(r, signal=s).check()


def test_recmeta_groups_chain_and_json(tmp_path):
    from sbitool import recmeta
    rec, *_ = _make(8, drift=False, peaks_per_ch=2, gains=np.full(8, 0.25))
    rec.set_property("quality", np.array([1.0, np.nan] + [2.0] * 6))
    rec.annotate(lab="x")
    md = recmeta.metadata(rec)
    json.dumps(md, allow_nan=False)
    assert md["spikeinterface"] is True
    for g in ("recording", "channels", "annotations", "probe", "provenance"):
        assert g in md
    assert md["recording"]["n_channels"] == 8 and md["recording"]["sampling_frequency_hz"] == FS
    assert md["recording"]["scaleable_to_uV"] is True
    assert md["channels"]["properties"]["quality"][1] is None
    assert md["annotations"]["lab"] == "x"
    noprobe = sc.NumpyRecording([np.zeros((100, 2), dtype=np.float32)], FS, channel_ids=[0, 1])
    m2 = recmeta.metadata(noprobe)
    assert "probe" not in m2 and m2["recording"]["scaleable_to_uV"] is False
    proc = si.preprocess(rec, [BP, CR_ROW])
    ch = recmeta.chain(proc)
    assert [c["name"] for c in ch] == ["bandpass_filter", "common_reference"]
    assert ch[0]["params"]["freq_min"] == 300.0 and ch[0]["params"]["freq_max"] == 3000.0
    assert ch[1]["params"]["operator"] == "average"
    assert recmeta.chain(rec) == []
    assert recmeta.is_filtered(proc) is True and recmeta.is_filtered(rec) is False
    big = sc.NumpyRecording([np.zeros((10, 5000), dtype=np.float32)], FS)
    big.set_property("v", np.arange(5000, dtype=float))
    mb = recmeta.metadata(big)
    assert isinstance(mb["channels"]["ids"], dict) and mb["channels"]["ids"]["shape"] == [5000]
    with pytest.raises(recmeta.RecMetaError):
        recmeta.metadata(object())
