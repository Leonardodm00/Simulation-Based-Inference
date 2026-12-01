"""Spec tests for blocks 73 and 74 (the engine's additions the pages need)
and block 75's S5 (two electrodes at one position), written from their SPEC
entries before reading the implementation's tests.

Oracles (computed here, never by the code under test):
- analysis.histogram == numpy.histogram on the defined values; None for n = 0;
  bins an integer >= 1 (2.0, 0, True refused).
- panels.status: MFR_e = N_e / T by hand (T = n_samples / fs for the whole
  recording, t1 - t0 for a span with N_e counted on [t0, t1)); "hand" wins,
  then "below" (MFR < lo), then "above" (hi given and MFR > hi), else "ok";
  both thresholds inclusive. Rates are chosen exactly representable so the
  boundary cases are exact.
- burst_sizes == q - p + 1 of the reference port of sjemea's mi.find.bursts
  (docs/tool/checks/burst_definition_check.py, a test reference, not the code
  under test) on the electrode's spikes in [t0, t1).
- Workbench.map / kde / histogram / boxes leave out exactly the electrodes
  whose status is not "ok" (status computed by hand); map's M is 0 exactly
  there; kde equals scipy.stats.gaussian_kde with bw c n^(-1/5); histogram
  equals numpy.histogram; "status_scope" present.
- boxes(electrodes=...) rows hold only the selected analysed ids; an id no
  named recording holds is refused.
- set_settings: a change of mfr_threshold_hz or mfr_max_hz returns a stale
  list that holds "statistics" (and "regions", "trace").
- compliance(sidecar_path=...) == compliance(sidecar=...) for the same
  object; both given, an unreadable path, a non-object JSON: WorkbenchError.
- server.METHODS["workbench"] holds histogram, status, burst_sizes.
- recmeta.metadata: every key of "calls" is a dotted key of the metadata;
  calls spelled as meta_labels.json's items for the values the table has;
  reprs == repr of the library's own return values.
- panels.grid from positions: two electrodes at one position refused naming
  both (block 75, S5).

Run: SBIX_CLONE=<sbix> python3 -m pytest -q tests/spec/test_spec_block73_74_engine.py
"""

import copy
import importlib.util
import json
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, REPO)
os.environ.setdefault("SBIX_CLONE", "/home/claude/sbix")

FS = 10000.0
NS = 100000                       # T = 10 s exactly
T_REC = NS / FS
# electrode -> spike count: rate = count / 10 s, all exact in binary? 1.9, 2.1
# are not, but the comparison is made on the same N / T the spec defines, so
# exactness only matters at 2.0 and 5.0 (20 / 10.0 and 50 / 10.0 are exact).
COUNTS = {0: 19, 1: 20, 2: 21, 3: 49, 4: 50, 5: 51, 6: 30, 7: 0, 8: 35}
LO, HI = 2.0, 5.0
HAND = [6]
PITCH = 60.0


def _ref_port():
    p = os.path.join(REPO, "docs", "tool", "checks", "burst_definition_check.py")
    spec = importlib.util.spec_from_file_location("bdc", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.ref_port


def _trains(seed=7):
    rng = np.random.default_rng(seed)
    out = {}
    for e, n in COUNTS.items():
        if n == 0:
            out[e] = np.zeros(0, dtype=np.int64)
            continue
        # half of them in bursts (clusters 20 ms apart) so burst_sizes has something
        k = n // 2
        starts = np.sort(rng.choice(np.arange(1000, NS - 5000, 3000), size=max(1, k // 5),
                                    replace=False))
        b = np.concatenate([s + 200 * np.arange(5) for s in starts])[:k]
        rest = rng.choice(np.setdiff1d(np.arange(100, NS - 100), b), size=n - b.size,
                          replace=False)
        out[e] = np.sort(np.concatenate([b, rest])).astype(np.int64)
        assert out[e].size == n and np.unique(out[e]).size == n
    return out


def _positions():
    return {e: (float(PITCH * (e % 3)), float(PITCH * (e // 3))) for e in COUNTS}


def _recording(trains=None):
    from sbitool.interfaces import Recording
    trains = _trains() if trains is None else trains
    return Recording(name="r", spikes={e: v.copy() for e, v in trains.items()}, fs_raw_hz=FS,
                     n_samples=NS, positions_um=_positions(), grid=None)


def _rule(rate, hand, lo, hi):
    if hand:
        return "hand"
    if rate < lo:
        return "below"
    if hi is not None and rate > hi:
        return "above"
    return "ok"


# ------------------------------------------------------------------ block 73

def test_histogram_equals_numpy():
    from sbitool import analysis
    rng = np.random.default_rng(1)
    for n in (1, 2, 3, 17, 200):
        for bins in (1, 2, 7, 20):
            v = rng.normal(size=n)
            vals = list(v) + [None, float("nan")]
            h = analysis.histogram(vals, bins=bins)
            c, e = np.histogram(v, bins=bins)
            np.testing.assert_array_equal(h["counts"], c)   # exact: same call
            np.testing.assert_array_equal(h["edges"], e)
            assert h["counts"].dtype == np.int64 and h["edges"].dtype == np.float64
            assert h["counts"].shape == (bins,) and h["edges"].shape == (bins + 1,)
            assert h["n"] == n
    # all equal values: numpy widens the range
    h = analysis.histogram([3.0, 3.0, 3.0], bins=4)
    c, e = np.histogram([3.0, 3.0, 3.0], bins=4)
    np.testing.assert_array_equal(h["counts"], c)
    np.testing.assert_array_equal(h["edges"], e)
    assert analysis.histogram([], bins=3) is None
    assert analysis.histogram([None, float("nan")], bins=3) is None
    for bad in (0, -1, 2.0, True, "3", None):
        with pytest.raises(analysis.AnalysisError):
            analysis.histogram([1.0, 2.0], bins=bad)


# ------------------------------------------------------------------ block 74 (panels)

def test_status_whole_by_hand_boundaries():
    from sbitool import panels
    rec = _recording()
    st = panels.status(rec, {"mfr_threshold_hz": LO, "mfr_max_hz": HI}, excluded=HAND)
    assert st["scope"] == "whole"
    assert st["span"] == [0.0, T_REC]
    for e, n in COUNTS.items():
        rate = n / T_REC
        assert st["rate_hz"][e] == pytest.approx(rate, rel=1e-12, abs=0)
        assert st["status"][e] == _rule(rate, e in HAND, LO, HI), (e, rate, st["status"][e])
    # the boundary electrodes, explicitly (inclusive thresholds)
    assert st["status"][1] == "ok" and st["status"][4] == "ok"
    assert st["status"][0] == "below" and st["status"][5] == "above"
    assert st["status"][7] == "below" and st["status"][6] == "hand"
    exp = {k: sum(1 for e, n in COUNTS.items()
                  if _rule(n / T_REC, e in HAND, LO, HI) == k)
           for k in ("ok", "hand", "below", "above")}
    assert st["counts"] == exp
    # no upper threshold: nothing is "above"
    st2 = panels.status(rec, {"mfr_threshold_hz": LO, "mfr_max_hz": None})
    assert "above" not in st2["status"].values() and st2["counts"]["above"] == 0
    st3 = panels.status(rec, {"mfr_threshold_hz": LO})
    assert st3["status"] == st2["status"]
    # hand exclusion wins over below
    st4 = panels.status(rec, {"mfr_threshold_hz": LO}, excluded=[0, 7])
    assert st4["status"][0] == "hand" and st4["status"][7] == "hand"


def test_status_span_by_hand():
    from sbitool import panels
    trains = _trains()
    rec = _recording(trains)
    t0, t1 = 2.5, 7.0
    st = panels.status(rec, {"mfr_threshold_hz": 1.5, "mfr_max_hz": 4.0}, t0=t0, t1=t1)
    assert st["scope"] == "span" and st["span"] == [t0, t1]
    for e, s in trains.items():
        t = s / FS
        r = int(np.count_nonzero((t >= t0) & (t < t1))) / (t1 - t0)
        assert st["rate_hz"][e] == r
        assert st["status"][e] == _rule(r, False, 1.5, 4.0)


def test_status_refusals():
    from sbitool import panels
    rec = _recording()
    for bad in ({}, None, {"mfr_threshold_hz": -1.0}, {"mfr_threshold_hz": float("nan")},
                {"mfr_threshold_hz": True}):
        with pytest.raises(panels.PanelsError):
            panels.status(rec, bad)
    with pytest.raises(panels.PanelsError):
        panels.status(rec, {"mfr_threshold_hz": 1.0}, excluded=[99])
    with pytest.raises(panels.PanelsError):
        panels.status(rec, {"mfr_threshold_hz": 1.0}, t0=5.0, t1=5.0)


def test_burst_sizes_against_reference_port():
    from sbitool import panels
    ref = _ref_port()
    trains = _trains()
    rec = _recording(trains)
    for (t0, t1) in ((None, None), (1.0, 6.3)):
        out = panels.burst_sizes(rec, t0, t1)
        a, b = (0.0 if t0 is None else t0), (T_REC if t1 is None else t1)
        assert set(out) == set(COUNTS)
        n_bursts = 0
        for e, s in trains.items():
            t = s / FS
            x = t[(t >= a) & (t < b)]
            pairs, _ = ref(list(x), 0.17, 0.3, 0.2, 0.01, 3)
            exp = np.array([q - p + 1 for p, q in pairs], dtype=np.int64)
            assert out[e].dtype == np.int64
            np.testing.assert_array_equal(out[e], exp)
            n_bursts += exp.size
        assert n_bursts > 0, "the fixture holds no burst: the check would be vacuous"
    # consistent with panels.bursts' order and count
    bb = panels.bursts(rec)
    sz = panels.burst_sizes(rec)
    for e in COUNTS:
        assert bb[e].shape[0] == sz[e].shape[0]


def test_grid_two_electrodes_at_one_position_refused():
    """Block 75, S5."""
    from sbitool import panels
    from sbitool.interfaces import Recording
    pos = _positions()
    pos[8] = pos[4]                            # electrodes 4 and 8 at one place
    rec = Recording(name="dup", spikes={e: np.array([10, 20], dtype=np.int64) for e in pos},
                    fs_raw_hz=FS, n_samples=NS, positions_um=pos, grid=None)
    with pytest.raises(panels.PanelsError) as ei:
        panels.grid(rec)
    msg = str(ei.value)
    assert "4" in msg and "8" in msg


# ------------------------------------------------------------------ block 74 (engine)

@pytest.fixture(scope="module")
def wb(tmp_path_factory):
    pytest.importorskip("spikeinterface")
    from spikeinterface.core import NumpySorting, NpzSortingExtractor
    from sbitool import workbench as WB
    folder = str(tmp_path_factory.mktemp("wb74"))
    trains = _trains()
    srt = NumpySorting.from_unit_dict([{e: v for e, v in trains.items() if v.size}],
                                      sampling_frequency=FS)
    # a unit with no spike cannot be in a unit dict; electrode 7 (count 0) is then absent
    NpzSortingExtractor.write_sorting(srt, os.path.join(folder, "trains_A.npz"))
    # a second, shorter recording for the boxes (same ids)
    short = {e: v[v < NS // 2] for e, v in trains.items() if v.size}
    srt2 = NumpySorting.from_unit_dict([short], sampling_frequency=FS)
    NpzSortingExtractor.write_sorting(srt2, os.path.join(folder, "trains_B.npz"))
    pos = {str(e): [float(p[0]), float(p[1])] for e, p in _positions().items() if COUNTS[e]}
    opts = {"reader": "npz", "n_samples": NS, "positions_um": pos}
    w = WB.Workbench(folder, "spikeinterface", pattern="trains_*.npz", options=opts,
                     use_store=False)
    w.open("trains_A")
    return w, trains, folder


def _set_thresholds(w, lo, hi):
    return w.set_settings({"extraction": {"mfr_threshold_hz": lo, "mfr_max_hz": hi}})


def test_engine_status_and_panels_leave_out_not_ok(wb):
    w, trains, _f = wb
    from scipy.stats import gaussian_kde
    w.set_settings({"excluded": HAND})
    stale = _set_thresholds(w, LO, HI)
    assert "statistics" in stale and "regions" in stale and "trace" in stale, stale
    st = w.status()
    assert st["scope"] == "whole"
    ids = sorted(int(e) for e in st["status"])
    for e in ids:
        rate = trains[e].size / T_REC
        assert st["status"][e] == _rule(rate, e in HAND, LO, HI), (e, st["status"][e])
    ok = [e for e in ids if st["status"][e] == "ok"]
    not_ok = [e for e in ids if st["status"][e] != "ok"]
    assert not_ok, "vacuous: every electrode ok"
    t0, t1 = 0.0, T_REC
    # rate over [t0, t1) by hand
    vals = {e: trains[e][(trains[e] / FS >= t0) & (trains[e] / FS < t1)].size / (t1 - t0)
            for e in ids}
    m = w.map("rate_hz", t0, t1)
    assert m["status_scope"] == "whole"
    M = np.asarray(m["M"])
    cell = {e: (int(round(_positions()[e][1] / PITCH)), int(round(_positions()[e][0] / PITCH)))
            for e in ids}
    for e in ids:
        assert M[cell[e]] == (1 if e in ok else 0), (e, M[cell[e]])
    # kde over ok electrodes only
    v = np.array([vals[e] for e in ok])
    k = w.kde("rate_hz", t0, t1)
    assert k["status_scope"] == "whole" and k["n"] == len(ok)
    g = gaussian_kde(v, bw_method=1.0 * len(v) ** (-1 / 5))
    np.testing.assert_allclose(np.asarray(k["f"]), g(np.linspace(v.min(), v.max(), 31)),
                               rtol=1e-12, atol=0)   # same library call: rounding only
    h = w.histogram("rate_hz", t0, t1, bins=5)
    c, ed = np.histogram(v, bins=5)
    np.testing.assert_array_equal(h["counts"], c)
    np.testing.assert_array_equal(h["edges"], ed)
    assert h["status_scope"] == "whole" and h["n"] == len(ok)
    # boxes: the row's values are exactly the ok electrodes
    bx = w.boxes(["rate_hz"], t0=t0, t1=t1)
    row = bx["stats"]["rate_hz"]["rows"][0]
    assert sorted(int(e) for e in row["values"]) == ok
    for e, x in row["values"].items():
        assert x == vals[int(e)]


def test_engine_boxes_selection(wb):
    w, trains, _f = wb
    w.set_settings({"excluded": HAND})
    _set_thresholds(w, LO, HI)
    w.open("trains_B")
    w.open("trains_A")
    sel = [1, 2, 5, 6]          # 5 above, 6 hand: only 1 and 2 analysed
    bx = w.boxes(["n"], names=["trains_A", "trains_B"], t0=0.0, t1=T_REC, electrodes=sel)
    rows = bx["stats"]["n"]["rows"]
    assert [r["recording"] for r in rows] == ["trains_A", "trains_B"]
    a = rows[0]
    assert sorted(int(e) for e in a["values"]) == [1, 2]
    for e, x in a["values"].items():
        assert x == trains[int(e)].size
    # B: clipped to its own duration (5 s); its own status decides
    b = rows[1]
    for e, x in b["values"].items():
        assert int(e) in sel
        assert x == int(np.count_nonzero(trains[int(e)] < NS // 2))
    from sbitool.workbench import WorkbenchError
    with pytest.raises(WorkbenchError):
        w.boxes(["n"], t0=0.0, t1=T_REC, electrodes=[99])
    # empty selection gives empty rows (settled)
    e0 = w.boxes(["n"], t0=0.0, t1=T_REC, electrodes=[])
    assert e0["stats"]["n"]["rows"][0]["values"] == {}


def test_engine_burst_sizes_and_threshold_validation(wb):
    w, trains, _f = wb
    ref = _ref_port()
    out = w.burst_sizes(1.0, 6.3)
    for e, s in out.items():
        t = trains[int(e)] / FS
        x = t[(t >= 1.0) & (t < 6.3)]
        pairs, _ = ref(list(x), 0.17, 0.3, 0.2, 0.01, 3)
        np.testing.assert_array_equal(s, np.array([q - p + 1 for p, q in pairs], dtype=np.int64))
    from sbitool.workbench import WorkbenchError
    before = w.settings()
    with pytest.raises(WorkbenchError):
        _set_thresholds(w, 5.0, 1.0)        # upper below lower: no rate qualifies
    assert w.settings() == before


def test_compliance_sidecar_path(wb, tmp_path):
    w, _t, _f = wb
    from sbitool.workbench import WorkbenchError
    w.set_settings({"W": 10})
    side = {"w_size_s": 0.02, "W": 10}
    p = tmp_path / "shard_0.json"
    p.write_text(json.dumps(side))
    assert w.compliance(sidecar_path=str(p)) == w.compliance(sidecar=copy.deepcopy(side))
    with pytest.raises(WorkbenchError):
        w.compliance(sidecar=side, sidecar_path=str(p))
    with pytest.raises(WorkbenchError):
        w.compliance(sidecar_path=str(tmp_path / "missing.json"))
    q = tmp_path / "list.json"
    q.write_text("[1, 2]")
    with pytest.raises(WorkbenchError):
        w.compliance(sidecar_path=str(q))
    r = tmp_path / "bad.json"
    r.write_text("{not json")
    with pytest.raises(WorkbenchError):
        w.compliance(sidecar_path=str(r))


def test_server_lists_new_methods():
    from sbitool import server as SV
    for m in ("histogram", "status", "burst_sizes"):
        assert m in SV.METHODS["workbench"]
    from sbitool import workbench as WB
    for m in SV.METHODS["workbench"]:
        assert callable(getattr(WB.Workbench, m, None)), m


# ------------------------------------------------------------------ block 74 (recmeta)

def _dotted(obj, prefix=""):
    out = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            key = prefix + str(k)
            out.add(key)
            out |= _dotted(v, key + ".")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            key = prefix + str(i)
            out.add(key)
            out |= _dotted(v, key + ".")
    return out


def test_recmeta_calls_and_reprs():
    pytest.importorskip("spikeinterface")
    import probeinterface
    from spikeinterface.core import NumpyRecording
    from sbitool import recmeta
    rng = np.random.default_rng(3)
    rec = NumpyRecording([rng.normal(size=(2000, 4)).astype(np.float32)],
                         sampling_frequency=FS, channel_ids=np.arange(4))
    rec.set_channel_gains(0.5)
    rec.set_channel_offsets(0.0)
    rec.set_property("quality", np.array([1.0, 2.0, 3.0, 4.0]))
    rec.annotate(my_note=3.5)
    pr = probeinterface.Probe(ndim=2, si_units="um")
    pr.set_contacts(positions=np.array([[0, 0], [60, 0], [0, 60], [60, 60]], dtype=float),
                    shapes="circle", shape_params={"radius": 5})
    pr.set_device_channel_indices(np.arange(4))
    rec.set_probe(pr, in_place=True)
    md = recmeta.metadata(rec)
    json.dumps(md, allow_nan=False)
    calls, reprs = md["calls"], md["reprs"]
    body = {k: v for k, v in md.items() if k not in ("calls", "reprs")}
    keys = _dotted(body)
    missing = sorted(k for k in calls if k not in keys)
    assert not missing, missing
    assert set(reprs) <= set(calls)
    # the spec's own example and the table's spellings
    table = json.load(open(os.path.join(REPO, "sbitool", "web", "shared",
                                        "meta_labels.json")))["items"]
    expect = {"recording.n_channels": "get_num_channels()",
              "recording.sampling_frequency_hz": "get_sampling_frequency()",
              "recording.dtype": "get_dtype()",
              "recording.scaleable_to_uV": "has_scaleable_traces()",
              "channels.ids": "get_channel_ids()",
              "channels.properties.gain_to_uV": "get_property('gain_to_uV')",
              "probe.0.si_units": "get_probe().si_units",
              "probe.0.ndim": "get_probe().ndim",
              "probe.0.n_contacts": "get_probe().get_contact_count()"}
    for k, c in expect.items():
        assert c in table, "test premise: %r in the table" % c
        assert calls.get(k) == c, (k, calls.get(k), c)
    # reprs: repr of the library's own return values
    lib = {"recording.n_channels": rec.get_num_channels(),
           "recording.n_segments": rec.get_num_segments(),
           "recording.sampling_frequency_hz": rec.get_sampling_frequency(),
           "recording.scaleable_to_uV": rec.has_scaleable_traces(),
           "recording.memory_bytes": rec.get_total_memory_size(),
           "annotations.my_note": rec.get_annotation("my_note"),
           "probe.0.ndim": rec.get_probe().ndim,
           "probe.0.si_units": rec.get_probe().si_units}
    for k, v in lib.items():
        assert reprs.get(k) == repr(v), (k, reprs.get(k), repr(v))
    # containers are not in reprs
    assert "channels.ids" not in reprs and "channels.properties.quality" not in reprs
