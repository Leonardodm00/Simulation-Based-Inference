#!/usr/bin/env python3
"""Smoke test of block 69: what a recording object records about itself
(specs/SPEC.md block 69, "Test oracles", checks T69*).

Checks
    test_t69a_metadata     on a seeded NumpyRecording with a probe of two rows, gains, an extra
                           property holding a NaN and an annotation: exactly the entry's groups
                           and keys, each with the value the library returns for it; the NaN
                           gives None; the traces in the provenance (above MAX_ITEMS) are
                           summarised (shape, dtype, the first 16 elements); json.dumps with
                           allow_nan=False succeeds; t_start_s only when the object holds one;
                           samples_per_segment only with several segments
    test_t69b_plain        the serialisation rule at its edges: MAX_ITEMS elements give a list,
                           MAX_ITEMS + 1 a summary; numpy scalars, NaN, +-inf, nested containers,
                           another type as repr
    test_t69c_absent       without a probe no "probe" key; without gains scaleable_to_uV False
    test_t69d_chain        chain of si.preprocess(rec, [band-pass, reference by probe_row]) gives
                           the two steps in the order applied with the arguments given; the other
                           order gives the other order; the raw recording []; is_filtered False,
                           True after the band-pass; a recording read back from a folder saved by
                           the library (stated: what the library records)
    test_t74e_calls_reprs  block 74: every key of "calls" is a key of the metadata (its dotted
                           path); each call equal to the one the test writes for it and spelled
                           as an "items" key of meta_labels.json where the table has it (the
                           calls the table lacks listed here); "reprs" equal to repr of the
                           library's own return values for the scalar values, and none for
                           the containers; with two segments and a times' origin, and with a
                           probe group of two probes; an interfaces.Recording has neither key
    test_t69e_tool_and_refusals
                           an interfaces.Recording gives the tool's fields (signal_unit None
                           without `signal`, the unit with one); another object is refused by
                           metadata, chain and is_filtered

Run
    PYTHONDONTWRITEBYTECODE=1 python3 sbitool/tests/test_smoke_tool_recmeta.py [check ...]
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full
        message of every failure. Exit 1 if any check failed, errored or
        is still TODO.

Pure ASCII, LF only.
"""

import dataclasses
import json
import math
import os
import shutil
import sys
import tempfile
import time
import traceback
import unittest
from typing import Optional

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np

SEED = 20261130  # every random number of this file derives from it
_TMP = []

# the synthetic recording: 12 channels on a probe with two rows of six (y = 0 and 60 um),
# 2000 samples at 20 kHz, float32; 2000 x 12 = 24000 > MAX_ITEMS, so its traces in the
# provenance are summarised
FS, N, NC = 20000.0, 2000, 12
POS = np.array([[60.0 * (c % 6), 60.0 * (c // 6)] for c in range(NC)])
ROWS = [list(range(0, 6)), list(range(6, 12))]
GAIN = 0.195

BAND = {"name": "bandpass_filter",
        "params": {"freq_min": 300.0, "freq_max": 3000.0, "filter_order": 2}}
CMR_ROW = {"name": "common_reference", "params": {"operator": "median", "by": "probe_row"}}

# [block 74 amends block 69: metadata(obj) of a SpikeInterface recording gains "calls" and "reprs"]
SI_GROUPS = {"spikeinterface", "recording", "channels", "annotations", "probe", "provenance",
             "calls", "reprs"}
REC_KEYS = {"class", "n_channels", "n_segments", "n_samples", "sampling_frequency_hz",
            "duration_s", "dtype", "memory_bytes", "scaleable_to_uV"}
PROBE_KEYS = {"manufacturer", "model_name", "si_units", "ndim", "n_contacts", "contact_shapes",
              "contact_shape_params", "planar_contour", "device_channel_indices", "annotations"}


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


def _probe():
    import probeinterface
    probe = probeinterface.Probe(ndim=2, si_units="um", manufacturer="acme", model_name="grid-12")
    probe.set_contacts(positions=POS, shapes="circle", shape_params={"radius": 5})
    probe.set_device_channel_indices(np.arange(NC))
    probe.create_auto_shape("rect")
    probe.annotate(lab_note="two rows")
    return probe


def _recording(probe=True, gains=True, extra=True, t_starts=None, n_seg=1):
    from spikeinterface.core import NumpyRecording
    rng = np.random.default_rng(SEED)
    traces = [rng.normal(0.0, 1.0, size=(N + 100 * s, NC)).astype(np.float32) for s in range(n_seg)]
    rec = NumpyRecording(traces, sampling_frequency=FS, channel_ids=np.arange(NC),
                         t_starts=t_starts)
    if probe:
        rec.set_probe(_probe())       # in place in spikeinterface 0.106
    if gains:
        rec.set_channel_gains(GAIN)
        rec.set_channel_offsets(0.0)
    if extra:
        q = np.linspace(0.1, 1.2, NC)
        q[3] = np.nan
        rec.set_property("quality", q)
        rec.annotate(experimenter="seeded", session_id=7)
    return rec, traces


def _dumps(obj):
    return json.dumps(obj, allow_nan=False)


def _same(a, b):
    """Equality of plain data, NaN never expected here (it is None)."""
    return _dumps(a) == _dumps(b)


# ------------------------------------------------------------------ checks

def test_t69a_metadata():
    """Every group and key of the entry with the library's value (block 69)."""
    _need_si()
    from sbitool import recmeta as M
    rec, traces = _recording()
    md = M.metadata(rec)
    _dumps(md)                                                # allow_nan=False succeeds
    assert set(md) == SI_GROUPS, sorted(md)
    assert md["spikeinterface"] is True
    r = md["recording"]
    # no times' origin was given: get_time_info holds none, so no t_start_s key
    assert set(r) == REC_KEYS, sorted(r)
    assert r["class"] == "NumpyRecording" == type(rec).__name__
    assert r["n_channels"] == NC == rec.get_num_channels()
    assert r["n_segments"] == 1
    assert r["n_samples"] == N == rec.get_num_samples(0)
    assert r["sampling_frequency_hz"] == FS == rec.get_sampling_frequency()
    # the library's get_duration is end - start + 1/fs from the times, so it differs from
    # N / FS by float rounding (0.09999999999999999 against 0.1 here): the library's value
    # exactly, and N / FS to a few ulps
    assert r["duration_s"] == rec.get_duration(0)
    assert abs(r["duration_s"] - N / FS) < 1e-12, r["duration_s"]
    assert r["dtype"] == "float32"
    assert r["memory_bytes"] == rec.get_total_memory_size() == N * NC * 4
    assert r["scaleable_to_uV"] is True
    # channels: ids and every property key, with the library's values
    ch = md["channels"]
    assert set(ch) == {"ids", "properties"}
    assert ch["ids"] == list(range(NC))
    assert list(ch["properties"]) == rec.get_property_keys(), (list(ch["properties"]),
                                                                rec.get_property_keys())
    assert "quality" in ch["properties"] and "gain_to_uV" in ch["properties"]
    for k in rec.get_property_keys():
        lib = rec.get_property(k)
        got = ch["properties"][k]
        assert len(got) == len(lib), k
        for g, v in zip(got, lib.tolist()):
            if isinstance(v, float) and math.isnan(v):
                assert g is None, (k, g)
            else:
                assert g == v, (k, g, v)
    assert ch["properties"]["quality"][3] is None             # the NaN
    assert ch["properties"]["gain_to_uV"] == [GAIN] * NC
    # annotations: every key with the library's value
    assert list(md["annotations"]) == rec.get_annotation_keys()
    assert md["annotations"]["experimenter"] == "seeded"
    assert md["annotations"]["session_id"] == 7
    assert md["annotations"]["is_filtered"] is False
    # the probe
    pg = rec.get_probegroup()
    assert isinstance(md["probe"], list) and len(md["probe"]) == len(pg.probes) == 1
    p, lib = md["probe"][0], pg.probes[0]
    assert set(p) == PROBE_KEYS, sorted(p)
    assert p["manufacturer"] == "acme" and p["model_name"] == "grid-12"
    assert p["si_units"] == "um" and p["ndim"] == 2 and p["n_contacts"] == NC
    assert p["contact_shapes"] == ["circle"]
    assert p["contact_shape_params"] == [{"radius": 5}]
    assert _same(p["planar_contour"], lib.probe_planar_contour.tolist())
    assert p["device_channel_indices"] == list(range(NC))
    assert p["annotations"] == {k: v for k, v in lib.annotations.items()}
    assert p["annotations"]["lab_note"] == "two rows"
    # the provenance: the library's to_dict(recursive=True), made plain
    prov = md["provenance"]
    lib = rec.to_dict(recursive=True)
    assert set(prov) == set(lib), (sorted(prov), sorted(lib))
    for k in ("class", "module", "version", "kwargs"):
        assert k in prov, k
    assert prov["class"] == lib["class"] and prov["version"] == lib["version"]
    assert prov["module"] == lib["module"]
    tr = prov["kwargs"]["traces_list"][0]                      # 24000 elements > MAX_ITEMS
    assert tr == {"shape": [N, NC], "dtype": "float32",
                  "first": [float(v) for v in traces[0].reshape(-1)[:16]]}, tr
    assert prov["kwargs"]["sampling_frequency"] == FS
    # the times' origin, when the object holds one; several segments
    rec2, _ = _recording(t_starts=[1.5, 9.0], n_seg=2)
    r2 = M.metadata(rec2)["recording"]
    assert r2["t_start_s"] == 1.5 == rec2.get_start_time(0), r2
    assert r2["n_segments"] == 2
    assert r2["n_samples"] == N
    assert r2["samples_per_segment"] == [N, N + 100]
    assert r2["memory_bytes"] == rec2.get_total_memory_size() == (2 * N + 100) * NC * 4
    assert r2["duration_s"] == rec2.get_duration(0)
    _dumps(M.metadata(rec2))


def test_t69b_plain():
    """The serialisation rule of the entry at its edges."""
    from sbitool import recmeta as M
    a = np.arange(M.MAX_ITEMS, dtype=np.int16)
    assert M._plain(a) == list(range(M.MAX_ITEMS))
    b = np.arange(M.MAX_ITEMS + 1, dtype=np.float64).reshape(1, -1)
    assert M._plain(b) == {"shape": [1, M.MAX_ITEMS + 1], "dtype": "float64",
                           "first": [float(i) for i in range(16)]}
    c = np.array([1.0, np.nan, np.inf, -np.inf], dtype=np.float32)
    assert M._plain(c) == [1.0, None, None, None]
    assert M._plain(np.float32(np.nan)) is None and M._plain(float("inf")) is None
    assert M._plain(np.int64(3)) == 3 and type(M._plain(np.int64(3))) is int
    assert M._plain(np.float32(0.5)) == 0.5 and type(M._plain(np.float32(0.5))) is float
    assert M._plain(np.bool_(True)) is True
    assert M._plain(np.str_("x")) == "x" and type(M._plain(np.str_("x"))) is str
    nested = {"a": (1, np.float64(np.nan)), 2: [np.arange(2)], "o": np.array([{"r": 1}], object)}
    assert M._plain(nested) == {"a": [1, None], "2": [[0, 1]], "o": [{"r": 1}]}
    assert M._plain(1 + 2j) == repr(1 + 2j)
    p = M._plain(os.path)                                       # another type: repr
    assert p == repr(os.path)
    _dumps(M._plain({"x": nested, "big": b}))


def test_t69c_absent():
    """No probe: no "probe" key; no gains: scaleable_to_uV False."""
    _need_si()
    from sbitool import recmeta as M
    rec, _ = _recording(probe=False, gains=False, extra=False)
    assert not rec.has_probe() and not rec.has_scaleable_traces()
    md = M.metadata(rec)
    _dumps(md)
    assert set(md) == SI_GROUPS - {"probe"}, sorted(md)
    assert md["recording"]["scaleable_to_uV"] is False
    assert "gain_to_uV" not in md["channels"]["properties"]
    assert list(md["channels"]["properties"]) == rec.get_property_keys()
    assert list(md["annotations"]) == rec.get_annotation_keys()


def test_t69d_chain():
    """chain and is_filtered on block 59's preprocess, the raw recording and a
    folder saved by the library."""
    _need_si()
    from sbitool import recmeta as M
    from sbitool.recordings import si
    rec, _ = _recording()
    assert M.chain(rec) == []
    assert M.is_filtered(rec) is False
    pre = si.preprocess(rec, [BAND, CMR_ROW])
    steps = M.chain(pre)
    _dumps(steps)
    assert [s["name"] for s in steps] == ["bandpass_filter", "common_reference"], steps
    assert [s["class"] for s in steps] == ["BandpassFilterRecording", "CommonReferenceRecording"]
    for s in steps:
        assert set(s) == {"class", "name", "params"}
        assert "recording" not in s["params"]
    bp = steps[0]["params"]
    assert (bp["freq_min"], bp["freq_max"], bp["filter_order"]) == (300.0, 3000.0, 2), bp
    cr = steps[1]["params"]
    assert cr["operator"] == "median" and cr["reference"] == "global", cr
    assert cr["groups"] == ROWS, cr["groups"]
    # every argument the library records, and nothing else
    lib = pre.to_dict(recursive=True)
    assert set(cr) == set(lib["kwargs"]) - {"recording"}
    assert set(bp) == set(lib["kwargs"]["recording"]["kwargs"]) - {"recording"}
    assert M.is_filtered(pre) is True
    # the provenance holds the nested recordings as dicts, down to the raw one
    prov = M.metadata(pre)["provenance"]
    _dumps(prov)
    assert prov["class"].endswith(".CommonReferenceRecording"), prov["class"]
    assert prov["kwargs"]["recording"]["class"].endswith(".BandpassFilterRecording")
    assert prov["kwargs"]["recording"]["kwargs"]["recording"]["class"].endswith(".NumpyRecording")
    # the other order is kept as applied
    other = M.chain(si.preprocess(rec, [CMR_ROW, BAND]))
    assert [s["name"] for s in other] == ["common_reference", "bandpass_filter"], other
    # the reference alone does not set is_filtered (only the filter classes do)
    cmr_only = si.preprocess(rec, [CMR_ROW])
    assert M.is_filtered(cmr_only) is False and len(M.chain(cmr_only)) == 1
    # read back from a folder saved by the library: what it records
    from spikeinterface.core import load
    folder = os.path.join(_tmpdir("recmeta"), "saved")
    pre.save(folder=folder, n_jobs=1, chunk_duration="1s", progress_bar=False, verbose=False)
    back = load(folder)
    md = M.metadata(back)
    _dumps(md)
    # stated (spikeinterface 0.106.0): the object read back is a BinaryFolderRecording whose
    # only kwarg is folder_path; it keeps no parent, so it records no step; its is_filtered
    # annotation (True), its probe and its properties are saved with it
    assert md["recording"]["class"] == "BinaryFolderRecording", md["recording"]["class"]
    assert M.chain(back) == []
    assert M.is_filtered(back) is True
    assert "probe" in md and md["probe"][0]["n_contacts"] == NC
    assert md["channels"]["properties"]["quality"][3] is None
    assert md["recording"]["n_samples"] == N


def test_t69e_tool_and_refusals():
    """An interfaces.Recording gives the tool's fields; another object is refused."""
    from sbitool import recmeta as M
    from sbitool.interfaces import Recording
    spikes = {0: np.array([1, 5], np.int64), 1: np.array([2], np.int64)}
    src = {"adapter": "ptrain", "path": "/x", "options": {"fs": np.float64(1e4)}}
    rec = Recording(name="r", spikes=spikes, fs_raw_hz=1e4, n_samples=20000,
                    positions_um={0: (0.0, 0.0), 1: (60.0, 0.0)}, grid=(2, 0, 60.0), source=src)
    md = M.metadata(rec)
    _dumps(md)
    assert set(md) == {"spikeinterface", "recording", "source"}, sorted(md)
    assert md["spikeinterface"] is False
    assert md["recording"] == {"name": "r", "fs_raw_hz": 1e4, "n_samples": 20000,
                               "duration_s": 2.0, "n_electrodes": 2, "grid": [2, 0, 60.0],
                               "has_positions": True, "signal_unit": None}, md["recording"]
    assert md["source"] == {"adapter": "ptrain", "path": "/x", "options": {"fs": 1e4}}
    bare = Recording(name="b", spikes=spikes, fs_raw_hz=1e4, n_samples=20000)
    mb = M.metadata(bare)["recording"]
    assert mb["has_positions"] is False and mb["grid"] is None and mb["signal_unit"] is None
    # block 60's `signal` field (not on the contract commit's Recording): its unit when set
    names = [f.name for f in dataclasses.fields(Recording)]
    if "signal" in names:
        withsig = dataclasses.replace(rec, signal={"unit": "uV", "noise_level": {},
                                                   "amplitude": {}})
    else:
        @dataclasses.dataclass(frozen=True)
        class _WithSignal(Recording):
            signal: Optional[dict] = None
        withsig = _WithSignal(**{n: getattr(rec, n) for n in names}, signal={"unit": "raw"})
    unit = withsig.signal["unit"]
    assert M.metadata(withsig)["recording"]["signal_unit"] == unit
    # refusals
    for bad in (None, {"a": 1}, np.zeros((3, 3)), "rec"):
        for fn in (M.metadata, M.chain, M.is_filtered):
            try:
                fn(bad)
            except M.RecMetaError as exc:
                assert isinstance(exc, ValueError)
            else:
                raise AssertionError("%s(%r) not refused" % (fn.__name__, bad))
    for fn in (M.chain, M.is_filtered):        # a Recording is not a SpikeInterface recording
        try:
            fn(rec)
        except M.RecMetaError:
            pass
        else:
            raise AssertionError("%s(Recording) not refused" % fn.__name__)
    try:
        from spikeinterface.core import NumpySorting
    except ImportError:
        return
    sorting = NumpySorting.from_samples_and_labels([np.array([1, 2])], [np.array([0, 0])], FS)
    try:
        M.metadata(sorting)
    except M.RecMetaError:
        pass
    else:
        raise AssertionError("a sorting is not refused")


# the calls of metadata() that meta_labels.json's "items" do not hold (block 74)
CALLS_NOT_IN_TABLE = {
    "[get_num_samples(segment_index=s) for s in range(get_num_segments())]",
    "get_property('quality')",
    "get_annotation('experimenter')",
    "get_annotation('session_id')",
    "to_dict(recursive=True)",
}


def _at(md, dotted):
    """The value at a dotted key of the metadata (dict keys, list indices)."""
    node = md
    for part in dotted.split("."):
        if isinstance(node, list):
            assert part.isdigit() and int(part) < len(node), (dotted, part)
            node = node[int(part)]
        else:
            assert isinstance(node, dict) and part in node, (dotted, part)
            node = node[part]
    return node


def _expected_calls(rec):
    """{dotted key: (call, the library's own return value, scalar)} written here, independently
    of recmeta, for the keys metadata() holds of `rec`."""
    out = {"recording.class": ("type(recording).__name__", type(rec).__name__, True),
           "recording.n_channels": ("get_num_channels()", rec.get_num_channels(), True),
           "recording.n_segments": ("get_num_segments()", rec.get_num_segments(), True),
           "recording.n_samples": ("get_num_samples()", rec.get_num_samples(segment_index=0),
                                   True),
           "recording.sampling_frequency_hz": ("get_sampling_frequency()",
                                               rec.get_sampling_frequency(), True),
           "recording.duration_s": ("get_duration()", rec.get_duration(segment_index=0), True),
           "recording.dtype": ("get_dtype()", rec.get_dtype(), True),
           "recording.memory_bytes": ("get_total_memory_size()", rec.get_total_memory_size(),
                                      True),
           "recording.scaleable_to_uV": ("has_scaleable_traces()", rec.has_scaleable_traces(),
                                         True),
           "channels.ids": ("get_channel_ids()", rec.get_channel_ids(), False),
           "provenance": ("to_dict(recursive=True)", None, False)}
    if rec.get_num_segments() > 1:
        out["recording.samples_per_segment"] = (
            "[get_num_samples(segment_index=s) for s in range(get_num_segments())]", None, False)
    info = rec.get_time_info(segment_index=0)
    if info.get("t_start") is not None or info.get("time_vector") is not None:
        out["recording.t_start_s"] = ("get_start_time()", rec.get_start_time(segment_index=0),
                                      True)
    for k in rec.get_property_keys():
        out["channels.properties." + k] = ("get_property('%s')" % k, rec.get_property(k), False)
    for k in rec.get_annotation_keys():
        out["annotations." + k] = ("get_annotation('%s')" % k, rec.get_annotation(k), True)
    if rec.has_probe():
        probes = rec.get_probegroup().probes
        for i, pr in enumerate(probes):
            via = "get_probe()" if len(probes) == 1 else "get_probegroup().probes[%d]" % i
            pre = "probe.%d." % i
            for key, attr, val, scalar in (
                    ("manufacturer", "manufacturer", pr.manufacturer, True),
                    ("model_name", "model_name", pr.model_name, True),
                    ("si_units", "si_units", pr.si_units, True),
                    ("ndim", "ndim", pr.ndim, True),
                    ("n_contacts", "get_contact_count()", pr.get_contact_count(), True),
                    ("contact_shapes", "contact_shapes (distinct)", pr.contact_shapes, False),
                    ("contact_shape_params", "contact_shape_params (distinct)",
                     pr.contact_shape_params, False),
                    ("planar_contour", "probe_planar_contour", pr.probe_planar_contour, False),
                    ("device_channel_indices", "device_channel_indices",
                     pr.device_channel_indices, False),
                    ("annotations", "annotations", pr.annotations, False)):
                if key in ("manufacturer", "model_name") and val is None:
                    continue
                out[pre + key] = (via + "." + attr, val, scalar)
    return out


def test_t74e_calls_reprs():
    """calls and reprs of metadata() (block 74)."""
    _need_si()
    import probeinterface
    from sbitool import recmeta as M
    with open(os.path.join(_REPO, "sbitool", "web", "shared", "meta_labels.json")) as fh:
        table = json.load(fh)["items"]
    assert not CALLS_NOT_IN_TABLE & set(table), CALLS_NOT_IN_TABLE & set(table)
    one, _ = _recording()
    two_seg, _ = _recording(t_starts=[3.5, 10.0], n_seg=2)
    multi, _ = _recording(probe=False)
    pa, pb = _probe(), _probe()
    pa = pa.get_slice(np.arange(6))
    pb = pb.get_slice(np.arange(6, NC))
    pb.model_name = "second"
    pa.set_device_channel_indices(np.arange(6))
    pb.set_device_channel_indices(np.arange(6, NC))
    pg = probeinterface.ProbeGroup()
    pg.add_probe(pa)
    pg.add_probe(pb)
    multi.set_probegroup(pg)
    bare, _ = _recording(probe=False, gains=False, extra=False)
    n_calls = n_reprs = 0
    lacking = set()
    for rec in (one, two_seg, multi, bare):
        md = M.metadata(rec)
        _dumps(md)
        calls, reprs = md["calls"], md["reprs"]
        exp = _expected_calls(rec)
        assert set(calls) == set(exp), (sorted(set(calls) ^ set(exp)))
        for key, call in calls.items():
            _at(md, key)                                       # a key of the metadata
            assert call == exp[key][0], (key, call, exp[key][0])
            if call not in table:
                lacking.add(call)
                assert call in CALLS_NOT_IN_TABLE or call.startswith("get_probegroup().probes["), \
                    "a call neither in the table nor listed as lacking: %r" % call
            n_calls += 1
        want_reprs = {k: repr(v[1]) for k, v in exp.items() if v[2]}
        assert reprs == want_reprs, sorted(set(reprs.items()) ^ set(want_reprs.items()))
        n_reprs += len(reprs)
        assert all(isinstance(v, str) for v in reprs.values())
    md = M.metadata(two_seg)
    assert md["reprs"]["recording.t_start_s"] == repr(two_seg.get_start_time(segment_index=0))
    assert md["reprs"]["recording.dtype"] == repr(two_seg.get_dtype()) == "dtype('float32')"
    assert md["calls"]["recording.samples_per_segment"].startswith("[get_num_samples(")
    md = M.metadata(multi)
    assert md["calls"]["probe.1.model_name"] == "get_probegroup().probes[1].model_name"
    assert md["reprs"]["probe.1.model_name"] == "'second'"
    from sbitool.interfaces import Recording
    tool = Recording("r", {0: np.array([1, 2], dtype=np.int64)}, 1e4, 20000)
    assert "calls" not in M.metadata(tool) and "reprs" not in M.metadata(tool)
    print("[T74e] %d calls over 4 recordings (one probe, two segments with an origin, a group of "
          "two probes, bare): each a key of the metadata, each as written here, spelled as the "
          "table's where it has it; the table lacks %d: %s; %d reprs equal to repr of the "
          "library's own values; an interfaces.Recording has neither"
          % (n_calls, len(lacking), sorted(lacking), n_reprs))


CHECKS = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]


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
