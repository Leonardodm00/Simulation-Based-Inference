#!/usr/bin/env python3
"""Smoke test of block 81: the tool's configuration, ONE table of keys
(specs/SPEC.md block 81; GD7, D-243 (2), D-280 Q11 (a), Q12, Q14 (b), Q17,
Q21).

Checks
    test_t81a_rows          every row well formed; keys unique; every section non-empty
    test_t81b_validate      refusals (unknown key, kinds, range ends +- one step, step_only,
                            levels typed as percent, cross-key rules), defaults accepted,
                            the context rules applied only when given
    test_t81c_normalise     the stored forms
    test_t81d_processing    processing_settings in the shape of workbench.SETTINGS_DEFAULT; the
                            preprocessing list; on a SpikeInterface recording, the extraction
                            block of panels.configuration passes schema.validate_extraction
                            (SKIP without spikeinterface / probeinterface)
    test_t81e_file          read / write / set_value on a project folder (duck-typed path_for)
    test_t81f_kit_rows      params_for_kit against the kit's own row checks, restated
    test_t81g_contract      THE CONTRACT TEST: the built frames' params equal the table (SKIP
                            without node or the built pages)
    test_t81h_context_values  a value stored under a context: the file stays readable
                            without it (block 86a, ruling of 2026-12-22)
    test_t81i_node_rows     the five rows of the node and the three changed rows of the
                            conditionals hold exactly the values of D-305 (block 84a): the
                            fields T81g skips for them are pinned here
    test_t81j_only          read(only=...): a context binds only the keys named (D-307 (6))
    test_tx1_retired        block X1: a file written before a layout left the tool: its section is
                            ignored, whatever it holds, and is not written back
    test_t81k_only_set      the file holds only the values that were set: the others follow
                            the table's or the context's default; stored, reset, write

Tolerances (stated before running): a range end is inclusive up to 1e-12
relative (toolconfig.RANGE_RTOL); step_only within 1e-9 of an integer
(toolconfig.STEP_TOL); the contract compares numbers exactly (the rows copy
the frames' literals) and everything else by equality.

Run
    cd <checkout> && PYTHONDONTWRITEBYTECODE=1 \
        SBITOOL_FRAMES_BUILD=/home/claude/work/frames_d232 \
        python3 sbitool/tests/test_smoke_tool_toolconfig.py [check ...]
    or: python3 -m pytest sbitool/tests/test_smoke_tool_toolconfig.py
    Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full message
    of every failure. Exit 1 if any check failed, errored or is still TODO.

Pure ASCII, LF only.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import numpy as np  # noqa: E402

from sbitool import bursts as BU  # noqa: E402
from sbitool import schema, workbench  # noqa: E402
from sbitool import toolconfig as T  # noqa: E402

FRAMES = os.path.join(ROOT, "docs", "tool", "prototype", "frames")
BUILD = os.environ.get("SBITOOL_FRAMES_BUILD", "/home/claude/work/frames_d232")
# layout -> (built page relative to BUILD, the layout's source relative to FRAMES)
PAGES = {"processing": ("proc/Processing.dc.html", "processing/proc_layout.js"),
         "diagnostics": ("diag/Diagnostics.dc.html", "diagnostics/diag_layout.js"),
         "posteriors": ("post/Posteriors.dc.html", "posteriors/post_layout.js"),
         "embeddings": ("emb/Embeddings.dc.html", "embeddings/emb_layout.js")}
# The rows the frames may not have yet, or the fields that differ on purpose, each with its
# decision. "row": True = a row whose frame does not declare its param until its page block
# (98, 99, 101) has added it under the row's id; from then on it is compared as any other.
# "fields": the fields not compared.
DEPARTURES = {
    "processing.extraction.preprocessing.bandpass_filter.filter_order":
        {"row": True, "fields": (), "decision": "D-280 Q21 (filter order 2)"},
    "processing.extraction.preprocessing.common_reference.by":
        {"row": True, "fields": (), "decision": "D-280 Q21 (by probe_row)"},
    "processing.excluded_electrodes":
        {"row": True, "fields": (), "decision": "block 107e, P1: the project's one list has no control"},
    "processing.excluded_electrodes_by_recording":
        {"row": False, "fields": ("kind", "default"), "decision": "D-337 (D1), block E1: a page shows its recording's own list"},
    "processing.excluded_subregions_by_recording":
        {"row": False, "fields": ("kind", "default"), "decision": "D-337 (D1), block E1: a page shows its recording's own list"},
    "inference.left_out_subregions_by_recording":
        {"row": False, "fields": ("kind", "default"), "decision": "D-337 (D2), block E2: the table's kind is by_recording; a "
                                                                  "page shows its recording's own list (params_for_kit: ids, [])"},
    "processing.extraction.mfr_max_hz":
        {"row": False, "fields": (), "decision": "plan part C, schema.EXTRACTION_OPTIONAL_KEYS: "
                                                  "kit 0 stored None"},
    "inference.span.start_s":
        {"row": False, "fields": ("range",), "decision": "D-307: range [0, no static upper end], "
                                                         "[0, T_rec] with the context"},
    "inference.span.end_s":
        {"row": False, "fields": ("range", "default"),
         "decision": "D-307: range [0, no static upper end], [0, T_rec] with the context; "
                     "default T_rec"},
    "inference.n_post":
        {"row": False, "fields": (), "decision": "D-280 Q17: default the bundle's; multiple of M"},
    "inference.seed":
        {"row": False, "fields": (), "decision": "D-280 Q17: default the bundle's"},
    "inference.conditional.draw":
        {"row": False, "fields": ("range", "default", "options"),      # options: the frame's word for none, 'The first'
         "decision": "D-305: range [0, S - 1], S the draws of the node's posterior; D-337 (D3): "
                     "default the first conditioning draw, stored None (the frame: 0)"},
    "inference.conditional.point":
        {"row": False, "fields": ("default", "options"),
         "decision": "D-305: the node's best vector or a draw (the frame: median or draw); "
                     "D-337 (D3): default a draw"},
    "inference.conditional.n_draws":
        {"row": False, "fields": ("default", "range"),
         "decision": "D-305: 500, [2, 2000] (the frame: 20, [5, 60])"},
    "inference.conditional.grid":
        {"row": False, "fields": ("default", "range"),
         "decision": "D-305: 50, [16, 200] (the frame: 32, [16, 48])"},
    "inference.node.exclude_flagged":
        {"row": True, "fields": (), "decision": "D-305 (D-266 answer 2, D-278)"},
    "inference.node.candidates_per_window":
        {"row": True, "fields": (), "decision": "D-305 (K_h, D-278)"},
    "inference.node.chains":
        {"row": True, "fields": (), "decision": "D-305 (the measured setting)"},
    "inference.node.warmup":
        {"row": True, "fields": (), "decision": "D-305 (the measured setting)"},
    "inference.node.draws_per_chain":
        {"row": True, "fields": (),
         "decision": "D-305 (SPEC 84.4); default 400 by block 84's measurement"},
    "inference.node.whiten":
        {"row": True, "fields": (), "decision": "D-305, D-309: the whitened sampler, an option, off"},
    "diagnostics.draws.per_observation":
        {"row": False, "fields": (), "decision": "D-280 Q7: the evaluation's arrays decide"},
}
CTX = {"T_rec": 30.0, "bundle_sample": {"n_post": 300, "seed": 0, "M": 5}, "draws": 2000,
       "heldout_arrays": {"n_post": 100}}
_TMP = []


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)
    del _TMP[:]


class FakeProject(object):
    """Duck-typed stand-in for block 80's Project: path_for only."""

    def __init__(self, folder):
        self.folder = folder

    def path_for(self, folder, *parts, parents=False):
        d = os.path.join(self.folder, folder)
        if parents:
            os.makedirs(d, exist_ok=True)
        return os.path.join(d, *parts)


def _snapshot(folder):
    out = {}
    for dp, dn, fn in os.walk(folder):
        for f in fn:
            p = os.path.join(dp, f)
            with open(p, "rb") as h:
                out[os.path.relpath(p, folder)] = h.read()
        for d in dn:
            out[os.path.relpath(os.path.join(dp, d), folder) + "/"] = None
    return out


def _keys_of(probs):
    return [p["key"] for p in probs]


def _refused_with(cfg, key, context=None, word=None):
    probs = T.validate(cfg, context)
    hit = [p for p in probs if p["key"] == key]
    assert hit, "not refused: %s = %r (context %r); problems %r" % (key, cfg.get(key), context,
                                                                   probs)
    for p in hit:
        assert set(p) == {"severity", "name", "line", "what", "key"} and p["name"] == "Configuration" \
            and p["line"].startswith(key + ": "), p
    if word:
        assert any(word in p["line"] for p in hit), (word, hit)
    return hit


def _ok(cfg, context=None):
    probs = T.validate(cfg, context)
    assert probs == [], probs


def _with(key, value, base=None):
    c = dict(T.defaults() if base is None else base)
    c[key] = value
    return c


# ------------------------------------------------------------------ T81a
def test_t81a_rows():
    seen = set()
    for r in T.KEYS:
        assert tuple(r) == T.ROW_FIELDS, (r["key"], tuple(r))
        k = r["key"]
        assert k not in seen, "duplicate key %s" % k
        seen.add(k)
        assert r["section"] == k.split(".", 1)[0] and r["section"] in T.SECTIONS, k
        assert r["layout"] == T.LAYOUT_OF_SECTION[r["section"]], k
        assert r["kind"] in T.KINDS, k
        assert all(ord(ch) < 128 for ch in json.dumps(r)), k
        rng, d = r["range"], r["default"]
        if r["context"] == "T_rec":      # no static upper end (D-307)
            assert rng is not None and rng[1] is None, (k, rng)
        if rng is not None and rng[1] is None:
            assert r["context"] == "T_rec", k
            rng = [rng[0], float("inf")]
        if r["kind"] in ("int", "float"):
            assert r["step"] is not None and r["step"] > 0, k
            if rng is None:
                assert r["context"] == "draws", "%s: numeric without range" % k
            else:
                assert rng[0] < rng[1], k
                if d is not None:
                    assert rng[0] <= d <= rng[1], "%s: default %r outside %r" % (k, d, rng)
                    if r["step_only"]:
                        q = (d - rng[0]) / r["step"]
                        assert abs(q - round(q)) < 1e-9, k
                for o in r["options"] or []:
                    assert rng[0] <= o <= rng[1], "%s: chip %r outside %r" % (k, o, rng)
            if r["kind"] == "int" and d is not None:
                assert isinstance(d, int) and not isinstance(d, bool), k
            if d is None:
                assert k in T.NONE_MEANS_CONTEXT, k
        elif r["kind"] == "choice":
            assert r["options"] and all(isinstance(o, str) for o in r["options"]), k
            assert d in r["options"], k
        elif r["kind"] == "bool":
            assert isinstance(d, bool) and r["options"] is None and rng is None, k
        elif r["kind"] == T.BY_RECORDING:
            assert d == {} and rng is None, k
        else:
            assert d == [] and rng is None, k
        if r["display"] is not None:
            assert r["display"] == {"factor": 100, "unit": "%"}, k
            assert T._is_fraction_key(r) and rng[1] < 1, "%s: display on a non-fraction" % k
        if T._is_fraction_key(r):
            assert 0 < d < 1 and rng is not None and 0 < rng[0] and rng[1] < 1, k
        if r["fixed"] is not None:
            assert r["kind"] == "choice" and r["options"] == [d], k
        if r["none_at"] is not None:
            assert d == r["none_at"], k
        if r["context"] is not None:
            assert r["context"] in T.CONTEXTS, k
    for s in T.SECTIONS:
        assert T.keys(s), s
    assert T.keys() == [r["key"] for r in T.KEYS]
    counts = {s: len(T.keys(s)) for s in T.SECTIONS}
    assert counts == {"processing": 25, "diagnostics": 13, "inference": 18,
                      "embeddings": 10}, counts
    # the frame's burst defaults equal the detector's (bursts.DEFAULTS)
    d = T.defaults("processing")
    assert {k: d["processing.bursts." + k] for k in BU.DEFAULTS} == BU.DEFAULTS
    det = {k: d["processing.extraction.detection." + k] for k in schema.DETECTION_KEYS}
    assert det == schema.DETECTION_DEFAULT, det
    assert T.row("processing.extraction.preprocessing.common_reference.by")["options"] == \
        list(schema.PREPROCESSING_BY)


# ------------------------------------------------------------------ T81b
def test_t81b_validate():
    d = T.defaults()
    _ok(d)
    _ok(T.defaults(context=CTX), CTX)
    # unknown key
    c = dict(d, **{"processing.nope": 1})
    _refused_with(c, "processing.nope", word="not a key")
    # missing key
    c = dict(d)
    del c["inference.seed"]
    _refused_with(c, "inference.seed", word="missing")
    # kind errors
    bad_kind = {"float": "x", "int": 2.5, "bool": 1, "choice": 3, "ids": [-1]}
    for kind, v in bad_kind.items():
        for r in T.KEYS:
            if r["kind"] == kind and not r["fixed"]:
                _refused_with(_with(r["key"], v), r["key"], word="is not %s" % kind)
    _refused_with(_with("processing.extraction.n_subsets", True), "processing.extraction.n_subsets")
    _refused_with(_with("processing.extraction.w_size_s", float("nan")),
                  "processing.extraction.w_size_s")
    _refused_with(_with("processing.excluded_electrodes", "3"), "processing.excluded_electrodes")
    # each range end +- one step
    for r in T.KEYS:
        if r["kind"] not in ("int", "float") or r["range"] is None:
            continue
        lo, hi, st = r["range"][0], r["range"][1], r["step"]
        if hi is None:                               # no static upper end
            own = [p for p in T.validate(_with(r["key"], lo)) if "is below" in p["line"]]
            assert not own, own          # (an inference span ending at 0 is empty: another rule)
            _ok(_with(r["key"], 1e6))
            _refused_with(_with(r["key"], lo - st), r["key"], word="is below %s" % T._fmt(lo))
            continue
        for v in (lo, hi):
            # the end itself: no problem of its own (a cross-key rule may still apply,
            # e.g. n_post at 50 below ppc_draws at 100)
            own = [p for p in T.validate(_with(r["key"], v)) if p["key"] == r["key"]
                   and any(w in p["line"] for w in ("outside", "multiple", "fraction", "not "))]
            assert not own, own
        if r["context"] in T.WIDENING_CONTEXTS:      # the range needs the context (T81h)
            _ok(_with(r["key"], hi + st))
            _refused_with(_with(r["key"], min(1, lo) - 1), r["key"], word="is below")
            continue
        for v in (lo - st, hi + st):
            _refused_with(_with(r["key"], v), r["key"], word="outside")
    # step_only: window_bins 250 and the frames' own stepOnly keys
    _refused_with(_with("processing.windows.window_bins", 250), "processing.windows.window_bins",
                  word="multiple")
    _ok(_with("processing.windows.window_bins", 272))
    _refused_with(_with("diagnostics.draws.per_observation", 75),
                  "diagnostics.draws.per_observation", word="multiple")
    _refused_with(_with("embeddings.tsne.perplexity", 25), "embeddings.tsne.perplexity",
                  word="multiple")
    # a level typed as a percentage, for every level key; the message shows the display
    levels = [r["key"] for r in T.KEYS if "level" in r["key"]]
    assert len(levels) == 6, levels
    for k in levels:
        hit = _refused_with(_with(k, 95), k)
        assert any("fraction" in p["line"] for p in hit), hit
    hit = _refused_with(_with("diagnostics.embedding.variance_fraction", 0.995),
                        "diagnostics.embedding.variance_fraction")
    assert "0.995 (99.5 %) is outside 0.5 to 0.99" in hit[0]["line"], hit
    # choices and fixed keys
    _refused_with(_with("processing.histograms.bins", "auto"), "processing.histograms.bins")
    _refused_with(_with("processing.extraction.detection.peak_sign", "pos"),
                  "processing.extraction.detection.peak_sign", word="fixed")
    # cross-key rules
    c = _with("processing.extraction.mfr_max_hz", 0.5,
              _with("processing.extraction.mfr_threshold_hz", 1.0))
    _refused_with(c, "processing.extraction.mfr_max_hz", word="below")
    _ok(_with("processing.extraction.mfr_max_hz", 0, _with("processing.extraction.mfr_threshold_hz",
                                                              1.0)))
    c = _with("processing.bursts.max_end_isi_s", 0.1)
    _refused_with(c, "processing.bursts.max_end_isi_s")
    c = _with("inference.ppc_draws", 100, _with("inference.n_post", 50))
    _refused_with(c, "inference.ppc_draws", word="above n_post")
    c = _with("inference.span.end_s", 5.0, _with("inference.span.start_s", 5.0))
    _refused_with(c, "inference.span.end_s")
    c = _with("processing.extraction.preprocessing.bandpass_filter", "300-5000")
    _ok(c)
    # context rules: only when given
    c = _with("inference.span.end_s", 40.0)
    _ok(c)
    _refused_with(c, "inference.span.end_s", {"T_rec": 30.0}, word="outside 0 to 30")
    _ok(_with("inference.span.end_s", 30.0), {"T_rec": 30.0})
    _refused_with(_with("inference.span.start_s", 31.0), "inference.span.start_s", {"T_rec": 30.0})
    _ok(_with("inference.span.start_s", 31.0))
    for k in ("inference.span.start_s", "inference.span.end_s"):    # with and without a context
        _refused_with(_with(k, -5), k, word="-5 is below 0")
        _refused_with(_with(k, -5), k, {"T_rec": 30.0}, word="-5 is outside 0 to 30")
    assert T.defaults()["inference.span.end_s"] is None             # to the recording's end
    _ok(_with("inference.span.end_s", None), {"T_rec": 30.0})
    # a recording longer than the frame's 300 s (D-307): the span has no static upper end
    ks, ke, t500 = "inference.span.start_s", "inference.span.end_s", {"T_rec": 500.0}
    long = _with(ks, 450, _with(ke, 500))
    _ok(long)
    _ok(long, t500)
    assert len(_refused_with(_with(ks, 501, _with(ke, None)), ks, t500,
                             word="501 is outside 0 to 500")) == 1
    bs = {"bundle_sample": {"n_post": 300, "seed": 0, "M": 8}}
    _refused_with(_with("inference.n_post", 300, T.defaults(context=bs)), "inference.n_post", bs,
                  word="multiple of M")
    _ok(_with("inference.n_post", 296, T.defaults(context=bs)), bs)
    _ok(_with("inference.n_post", 100))     # no context: no M rule
    _ok(_with("inference.conditional.draw", 10 ** 6))
    # draws = S, the node's draws (10 chains x 200 at the defaults)
    _refused_with(_with("inference.conditional.draw", 2000), "inference.conditional.draw",
                  {"draws": 2000}, word="outside 0 to 1999")
    _ok(_with("inference.conditional.draw", 1999), {"draws": 2000})
    _refused_with(_with("diagnostics.draws.per_observation", 100),
                  "diagnostics.draws.per_observation", {"heldout_arrays": {"n_post": 50}})
    # block 86a (ruling P3): with the held-out arrays the range is [50, n_post of the arrays]
    dk, ha = "diagnostics.draws.per_observation", {"heldout_arrays": {"n_post": 1000}}
    for v in (50, 100, 500, 1000):
        _ok(_with(dk, v), ha)
    assert len(_refused_with(_with(dk, 1050), dk, ha, word="outside 50 to 1000")) == 1
    _refused_with(_with(dk, 0), dk, ha, word="outside 50 to 1000")
    _refused_with(_with(dk, 75), dk, ha, word="multiple")
    for v in (99, 101, 1050):       # fewer than 50 draws held: [n_post, n_post], never empty
        _refused_with(_with(dk, v), dk, {"heldout_arrays": {"n_post": 40}}, word="outside 40 to 40")
    _ok(_with(dk, 40), {"heldout_arrays": {"n_post": 40}})
    # without its context a WIDENING_CONTEXTS key is held to its kind, its step and a minimum of
    # 1 (the seed's is 0), not to its static range
    assert {r["key"] for r in T.KEYS if r["context"] in T.WIDENING_CONTEXTS} == {
        dk, "inference.n_post", "inference.seed"}
    _ok(_with(dk, 500))
    _ok(_with("inference.n_post", 300))
    _ok(_with("inference.seed", 123456))
    _ok(_with(dk, 40))
    _ok(_with("inference.seed", 0))
    _refused_with(_with(dk, 0), dk, word="0 is below 1")
    _refused_with(_with("inference.seed", -1), "inference.seed", word="-1 is below 0")
    _refused_with(_with(dk, 525), dk, word="multiple")
    _refused_with(_with(dk, 500.5), dk, word="not int")
    _refused_with(_with("inference.n_post", 0), "inference.n_post", word="0 is below 1")
    _ok(_with("inference.n_post", 40, _with("inference.ppc_draws", 40)))
    # a bad context is the caller's: refused
    try:
        T.validate(d, {"T_rec": -1})
        raise AssertionError("a negative T_rec was accepted")
    except T.ConfigRefused:
        pass
    # never raises on a JSON value
    for v in (None, [], "x", 3, {"a": {"b": 1}}, {1: 2}):
        assert T.validate(v) or v == {}, v


# ------------------------------------------------------------------ T81c
def test_t81c_normalise():
    v = T.normalise("processing.extraction.detection.detect_threshold", 5)
    assert v == 5.0 and type(v) is float
    v = T.normalise("processing.extraction.n_subsets", 5.0)
    assert v == 5 and type(v) is int
    for bad in (True, 5.5, "5"):
        try:
            T.normalise("processing.extraction.n_subsets", bad)
            raise AssertionError("accepted %r" % (bad,))
        except T.ConfigRefused as exc:
            assert exc.key == "processing.extraction.n_subsets"
            assert exc.line.startswith("processing.extraction.n_subsets: ")
            assert "is not int" in exc.line, exc.line
    assert T.normalise("processing.excluded_electrodes", ["12", 3, "3"]) == [3, 12]
    assert T.normalise("processing.extraction.mfr_max_hz", 0) is None
    assert T.normalise("processing.extraction.mfr_max_hz", 5) == 5.0
    assert T.normalise("processing.histograms.kde_factor", 0) == 0.0
    assert T.normalise("inference.node.whiten", np.bool_(False)) is False
    assert T.normalise("inference.span.end_s", None) is None
    assert T.normalise("processing.extraction.n_subsets", np.int64(4)) == 4
    for k, bad in (("inference.node.whiten", 0), ("processing.histograms.bins", None),
                   ("processing.excluded_electrodes", [1.0]), ("processing.excluded_electrodes",
                                                                ["-1"]),
                   ("processing.extraction.w_size_s", None), ("nope", 1)):
        try:
            T.normalise(k, bad)
            raise AssertionError("accepted %r for %s" % (bad, k))
        except T.ConfigRefused:
            pass


# ------------------------------------------------------------------ T81d
def _si_recording():
    try:
        import probeinterface
        from spikeinterface.core import generate_recording
    except ImportError as exc:
        raise unittest.SkipTest("spikeinterface / probeinterface not installed (%s)" % exc)
    rec = generate_recording(num_channels=8, durations=[0.5], sampling_frequency=20000.0, seed=1)
    pr = probeinterface.Probe(ndim=2, si_units="um")
    # two rows of four: the reference by probe_row needs rows of more than one channel
    pr.set_contacts(positions=np.array([[60.0 * (c % 4), 60.0 * (c // 4)] for c in range(8)]),
                    shapes="circle", shape_params={"radius": 5})
    pr.set_device_channel_indices(np.arange(8))
    rec.set_probe(pr)       # in place in spikeinterface 0.106
    return rec


def test_t81d_processing():
    s = T.processing_settings(T.defaults())
    assert set(s) == set(workbench.SETTINGS_DEFAULT), (set(s), set(workbench.SETTINGS_DEFAULT))
    assert set(s["extraction"]) == set(workbench.SETTINGS_DEFAULT["extraction"])
    assert set(s["bursts"]) == set(workbench.SETTINGS_DEFAULT["bursts"])
    assert set(s["detection"]) == set(workbench.SETTINGS_DEFAULT["detection"])
    assert s["preprocessing"] == [
        {"name": "bandpass_filter", "params": {"freq_min": 300.0, "freq_max": 3000.0,
                                               "filter_order": 2}},
        {"name": "common_reference", "params": {"operator": "median", "by": "probe_row"}}], \
        s["preprocessing"]
    assert schema.validate_preprocessing(s["preprocessing"]) == []
    assert s["W"] == 256 and s["excluded"] == [] and s["extraction"]["mfr_max_hz"] is None
    assert s["bursts"] == BU.DEFAULTS and s["detection"] == schema.DETECTION_DEFAULT
    off = T.processing_settings({
        "processing.extraction.preprocessing.bandpass_filter": "off",
        "processing.extraction.preprocessing.common_reference.operator": "none"})
    assert off["preprocessing"] is None
    one = T.processing_settings({"processing.extraction.preprocessing.common_reference.operator":
                                 "none", "processing.excluded_electrodes": ["7", 2]})
    assert [st["name"] for st in one["preprocessing"]] == ["bandpass_filter"]
    assert one["excluded"] == [2, 7]
    try:
        T.processing_settings({"processing.extraction.preprocessing.bandpass_filter": "1-2"})
        raise AssertionError("an unknown band was accepted")
    except T.ConfigRefused as exc:
        assert exc.key == "processing.extraction.preprocessing.bandpass_filter"
    # on a recording generated by SpikeInterface
    rec = _si_recording()
    from sbitool import panels
    from sbitool.recordings import si
    r = si.from_recording(rec, s["detection"], preprocessing=s["preprocessing"])
    ext = panels.configuration(r, s)
    assert schema.validate_extraction(ext) == [], schema.validate_extraction(ext)
    for k in ("electrodes_per_subset", "n_subsets", "mfr_threshold_hz", "w_size_s",
              "gaussian_window_s"):
        assert ext[k] == s["extraction"][k], k
    assert ext["detection"] == s["detection"]


# ------------------------------------------------------------------ T81e
def test_t81e_file():
    try:
        root = _tmpdir("t81e")
        P = FakeProject(root)
        # no file: the defaults, nothing written
        assert T.read(P) == T.defaults()
        assert _snapshot(root) == {}
        # round trip
        cfg = _with("processing.extraction.mfr_max_hz", 10,
                    _with("processing.excluded_electrodes", ["5", 1]))
        path = T.write(P, cfg)
        assert path == os.path.join(root, "config", "sbitool.json"), path
        back = T.read(P)
        assert back == {k: T.normalise(k, v) for k, v in cfg.items()}, T.diff(back)
        assert T.diff(back) == {"processing.extraction.mfr_max_hz": (10.0, None),
                                "processing.excluded_electrodes": ([1, 5], [])}, T.diff(back)
        with open(path, "rb") as f:
            raw = f.read()
        assert raw.endswith(b"\n") and all(b < 128 for b in raw) and b"\r" not in raw
        data = json.loads(raw.decode("ascii"))
        assert sorted(data) == sorted(("schema",) + T.SECTIONS) and \
            data["schema"] == T.CONFIG_SCHEMA
        assert data["processing"]["extraction.preprocessing.bandpass_filter"] == "300-3000"
        assert data["processing"]["extraction.preprocessing.bandpass_filter.filter_order"] == 2
        assert data["processing"]["extraction.mfr_max_hz"] == 10.0
        assert data["inference"]["span.end_s"] is None
        assert sum(len(data[s]) for s in T.SECTIONS) == len(T.KEYS)
        assert _snapshot(root).keys() == {"config/", "config/sbitool.json"}
        # read with a context: span end None stays None (the recording's end)
        assert T.read(P, {"T_rec": 30.0})["inference.span.end_s"] is None
        # set_value: a valid value
        new = T.set_value(P, "processing.windows.window_bins", 512)
        assert new["processing.windows.window_bins"] == 512 and T.read(P) == new
        # a refused value leaves the file byte-identical and names the key
        before = _snapshot(root)
        for key, v in (("processing.windows.window_bins", 250),
                       ("diagnostics.coverage.band_level", 95),
                       ("processing.extraction.n_subsets", "many"),
                       ("inference.ppc_draws", 101)):
            try:
                T.set_value(P, key, v)
                raise AssertionError("set_value accepted %s = %r" % (key, v))
            except T.ConfigRefused as exc:
                assert exc.key == key, (exc.key, key)
            assert _snapshot(root) == before, key
        try:
            T.set_value(P, "inference.span.end_s", 40.0, {"T_rec": 30.0})
            raise AssertionError("span end above T_rec accepted")
        except T.ConfigRefused as exc:
            assert exc.key == "inference.span.end_s"
        assert _snapshot(root) == before
        # set_value with a context: no default is written, the table's or the context's
        root2 = _tmpdir("t81e2")
        P2 = FakeProject(root2)
        T.set_value(P2, "inference.summaries.bins", 30, CTX)
        with open(os.path.join(root2, "config", "sbitool.json")) as f:
            d2 = json.load(f)
        assert d2 == dict({s: {} for s in T.SECTIONS}, schema=T.CONFIG_SCHEMA,
                          inference={"summaries.bins": 30}), d2
        assert _snapshot(root2).keys() == {"config/", "config/sbitool.json"}
        # a hand-edited file with an unknown key: refused, the key named
        data["processing"]["extraction.bogus"] = 1
        with open(path, "w") as f:
            json.dump(data, f)
        try:
            T.read(P)
            raise AssertionError("unknown key accepted")
        except T.ConfigRefused as exc:
            assert exc.name == "Configuration file"
            assert "processing.extraction.bogus" in _keys_of(exc.problems), exc.problems
        # not JSON; another schema; a section that is not one
        for text in ("{not json", json.dumps({"schema": "other/1"}),
                     json.dumps({"schema": T.CONFIG_SCHEMA, "pipeline": {}}),
                     '{"schema": "%s", "processing": {"extraction.w_size_s": NaN}}'
                     % T.CONFIG_SCHEMA):
            with open(path, "w") as f:
                f.write(text)
            try:
                T.read(P)
                raise AssertionError("accepted %r" % text)
            except T.ConfigRefused as exc:
                assert exc.name == "Configuration file" and exc.problems, exc
        # write refuses an invalid cfg and writes nothing
        root3 = _tmpdir("t81e3")
        try:
            T.write(FakeProject(root3), _with("processing.windows.window_bins", 250))
            raise AssertionError("write accepted an invalid cfg")
        except T.ConfigRefused as exc:
            assert exc.key == "processing.windows.window_bins"
        assert _snapshot(root3) == {}
    finally:
        _cleanup()


def _set_refused(P, key, v, context, words):
    before = _snapshot(P.folder)
    try:
        T.set_value(P, key, v, context)
    except T.ConfigRefused as exc:
        assert exc.key == key and words in exc.line, exc
        assert _snapshot(P.folder) == before
        return
    raise AssertionError("set_value accepted %s = %r" % (key, v))


def _read_refused(P, context, key, words):
    try:
        T.read(P, context)
    except T.ConfigRefused as exc:
        assert exc.key == key and words in exc.line, exc
        return
    raise AssertionError("read accepted %s with %r" % (key, context))


def test_t81h_context_values():
    """Block 86a, ruling of 2026-12-22: a value outside the static range is set only with its
    context, and then leaves the file readable without it."""
    other = "processing.bursts.min_spikes"
    try:
        for key, v, ctx, small, static, refusal in (
                ("diagnostics.draws.per_observation", 500, {"heldout_arrays": {"n_post": 1000}},
                 {"heldout_arrays": {"n_post": 200}}, "500 is outside 50 to 100",
                 "500 is outside 50 to 200"),
                ("inference.n_post", 300, {"bundle_sample": {"n_post": 300, "seed": 0, "M": 5}},
                 {"bundle_sample": {"n_post": 100, "seed": 0, "M": 5}},
                 "300 is outside 50 to 200", "300 is outside 50 to 200"),
                ("inference.seed", 123456,
                 {"bundle_sample": {"n_post": 100, "seed": 123456, "M": 5}},
                 {"bundle_sample": {"n_post": 100, "seed": 7, "M": 5}},
                 "123456 is outside 0 to 99999", "123456 is outside 0 to 99999")):
            P = FakeProject(_tmpdir("t81h"))
            _set_refused(P, key, v, None, static)
            assert T.set_value(P, key, v, ctx)[key] == v
            assert T.read(P)[key] == v and T.read(P, ctx)[key] == v
            new = T.set_value(P, other, 4)
            assert new[other] == 4 and new[key] == v
            _set_refused(P, key, v, None, static)
            _read_refused(P, small, key, refusal)
        # the default 100 above a small evaluation: refused with the context, and repairable
        key = "diagnostics.draws.per_observation"
        for n, rng in ((50, "50 to 50"), (40, "40 to 40")):
            P, ctx = FakeProject(_tmpdir("t81h")), {"heldout_arrays": {"n_post": n}}
            T.set_value(P, other, 4)
            _read_refused(P, ctx, key, "100 is outside " + rng)
            assert T.set_value(P, key, n, ctx)[key] == n
            assert T.read(P, ctx)[key] == n
        # a value below the static minimum, stored with the context of 40 draws
        for key, ctx, static in (
                ("diagnostics.draws.per_observation", {"heldout_arrays": {"n_post": 40}},
                 "40 is outside 50 to 100"),
                ("inference.n_post", {"bundle_sample": {"n_post": 40, "seed": 0, "M": 5}},
                 "40 is outside 50 to 200")):
            P = FakeProject(_tmpdir("t81h"))
            T.set_value(P, "inference.ppc_draws", 40)       # ppc_draws <= n_post
            _set_refused(P, key, 40, None, static)
            assert T.set_value(P, key, 40, ctx)[key] == 40
            assert T.read(P)[key] == 40 and T.read(P, ctx)[key] == 40
            new = T.set_value(P, other, 4)
            assert new[other] == 4 and new[key] == 40
            _set_refused(P, key, 40, None, static)
    finally:
        _cleanup()


# ------------------------------------------------------------------ T81i
def test_t81i_node_rows():
    """The table of SPEC "Blocks 84, 85, 89, section 0", 0.2 (b), field by field."""
    # key: (param_id, kind, default, range, step, step_only, options, unit)
    want = {
        "inference.node.exclude_flagged": ("node_exclude_flagged", "bool", True, None, None, False, None, ""),
        "inference.node.candidates_per_window":
            ("node_candidates", "int", 20, [1, 200], 1, False, None, "draws"),
        "inference.node.chains": ("node_chains", "int", 10, [4, 200], 1, False, None, "chains"),
        "inference.node.warmup":
            ("node_warmup", "int", 300, [25, 5000], 25, True, None, "iterations"),
        "inference.node.draws_per_chain":
            ("node_draws", "int", 400, [50, 20000], 25, True, None, "draws"),
        "inference.node.whiten": ("node_whiten", "bool", False, None, None, False, None, ""),
        "inference.conditional.point":
            ("cond_point", "choice", "draw", None, None, False, ["best", "draw"], ""),
        "inference.conditional.n_draws":
            ("cond_n", "int", 500, [2, 2000], 1, False, None, "draws"),
        "inference.conditional.grid":
            ("cond_grid", "int", 50, [16, 200], 1, False, None, "points per axis")}
    fields = ("param_id", "kind", "default", "range", "step", "step_only", "options", "unit")
    for k, w in want.items():
        r = T.row(k)
        assert tuple(r[f] for f in fields) == w, (k, r)
        assert (r["display"], r["fixed"], r["none_at"], r["context"]) == (None,) * 4, r
    assert {k for k in T.keys() if k.startswith("inference.node.")} == \
        {k for k in want if k.startswith("inference.node.")}
    assert {k for k, d in DEPARTURES.items() if "D-305" in d["decision"]} == \
        set(want) | {"inference.conditional.draw"}
    for k, v in (("inference.node.warmup", 310), ("inference.node.draws_per_chain", 210)):
        _refused_with(_with(k, v), k, word="multiple")
    _ok(_with("inference.node.warmup", 325))
    _ok(_with("inference.node.draws_per_chain", 225))
    _refused_with(_with("inference.conditional.point", "median"), "inference.conditional.point",
                  word="not one of best, draw")
    # block E3 (D-337): the chosen draw's default is "the first conditioning draw", stored None
    k = "inference.conditional.draw"
    q = T.row(k)
    assert (q["default"], q["none_at"], q["context"], q["range"]) == (-1, -1, "draws", None), q
    assert T.defaults("inference")[k] is None and T.normalise(k, -1) is None
    assert T.normalise(k, 0) == 0, "draw 0 is a draw, not the default"
    _ok(T.defaults(), {"draws": 2000})
    _refused_with(_with(k, -2), k, {"draws": 2000}, word="outside 0 to 1999")
    # stored in the file and read back; a refused value leaves the file as it was
    try:
        P = FakeProject(_tmpdir("t81i"))
        T.set_value(P, "inference.node.exclude_flagged", False)
        T.set_value(P, "inference.node.draws_per_chain", 600)
        back = T.read(P)
        assert T.diff(back) == {"inference.node.exclude_flagged": (False, True),
                                "inference.node.draws_per_chain": (600, 400)}, T.diff(back)
        _set_refused(P, "inference.node.chains", 3, None, "3 is outside 4 to 200")
    finally:
        _cleanup()


def test_t81j_only():
    """Block 86a, D-307 (6): read(only=...) holds only those keys to the context."""
    own, foreign = "inference.span.start_s", "inference.span.end_s"
    ctx = {"T_rec": 20.0}
    try:
        P = FakeProject(_tmpdir("t81j"))
        T.set_value(P, foreign, 30.0)
        _read_refused(P, ctx, foreign, "30 is outside 0 to 20")
        assert T.read(P, ctx, only=[own]) == T.read(P)
        assert T.read(P, None, only=[own]) == T.read(P)
        T.set_value(P, own, 25.0)
        for only, bound in (([own], [own]), (iter([foreign]), [foreign]),
                            (T.keys(), [own, foreign]), ([], [])):
            try:
                T.read(P, ctx, only=only)
                got = []
            except T.ConfigRefused as exc:
                got = _keys_of(exc.problems)
            assert got == bound, (got, bound)
        # a foreign key is still held to everything a read without a context checks
        for key, v in (("processing.windows.window_bins", 250), ("inference.bogus", 1)):
            path = T.write(P, T.read(P))
            with open(path) as f:
                data = json.load(f)
            sec, inner = key.split(".", 1)
            keep = json.dumps(data)
            data[sec][inner] = v
            with open(path, "w") as f:
                json.dump(data, f)
            try:
                T.read(P, None, only=[own])
                raise AssertionError("accepted %s = %r" % (key, v))
            except T.ConfigRefused as exc:
                assert _keys_of(exc.problems) == [key], exc.problems
            with open(path, "w") as f:
                f.write(keep)
        # a default the context supplies (n_post 40, below ppc_draws 100) is completed, and
        # does not make another layout refuse
        P2, bs = FakeProject(_tmpdir("t81j")), {"bundle_sample": {"n_post": 40, "seed": 7, "M": 5}}
        assert T.read(P2, bs, only=[own])["inference.n_post"] == 40
        _read_refused(P2, bs, "inference.ppc_draws", "100 is above n_post 40")
    finally:
        _cleanup()


def test_t81k_only_set():
    """Block 93's case: a key never set follows its default, whatever gives it."""
    a, b = "embeddings.neighbours.k", "processing.bursts.min_spikes"
    n, seed, end = "inference.n_post", "inference.seed", "inference.span.end_s"
    bs, tr = {"bundle_sample": {"n_post": 500, "seed": 7, "M": 5}}, {"T_rec": 42.0}
    try:
        P = FakeProject(_tmpdir("t81k"))
        assert T.stored(P) == {} and T.reset(P, a) == T.defaults() and _snapshot(P.folder) == {}
        assert T.set_value(P, a, 2) == dict(T.defaults(), **{a: 2})
        assert T.stored(P) == {a: 2}
        got = T.read(P, bs)
        assert (got[n], got[seed], got[a]) == (500, 7, 2)
        assert T.read(P, tr)[end] == 42.0 and T.read(P)[end] is None
        # set with a context: neither the bundle's sample nor the duration is stored
        ret = T.set_value(P, b, 4, dict(bs, **tr))
        assert (ret[n], ret[seed], ret[end], ret[b]) == (500, 7, 42.0, 4)
        assert T.stored(P) == {a: 2, b: 4}
        got = T.read(P, {"bundle_sample": {"n_post": 300, "seed": 1, "M": 5}, "T_rec": 9.0})
        assert (got[n], got[seed], got[end]) == (300, 1, 9.0)
        # a value equal to the default is stored: it was set, and no longer follows
        T.set_value(P, n, 100)
        T.set_value(P, end, None)
        assert T.stored(P) == {a: 2, b: 4, n: 100, end: None}
        assert T.read(P, bs)[n] == 100 and T.read(P, bs)[seed] == 7
        # reset: the default again; a key not in the file writes nothing
        assert T.reset(P, n) == dict(T.defaults(), **{a: 2, b: 4})
        assert T.stored(P) == {a: 2, b: 4, end: None} and T.read(P, bs)[n] == 500
        assert T.reset(P, end, tr)[end] == 42.0
        before = _snapshot(P.folder)
        path = os.path.join(P.folder, "config", "sbitool.json")
        ino = os.stat(path).st_ino
        T.reset(P, seed)
        assert _snapshot(P.folder) == before and os.stat(path).st_ino == ino
        # refused: an unknown key; a default that does not fit what the file holds
        begin, stop = "processing.bursts.max_begin_isi_s", "processing.bursts.max_end_isi_s"
        T.set_value(P, stop, 0.5)
        T.set_value(P, begin, 0.4)
        before = _snapshot(P.folder)
        for key in ("processing.bogus", stop):
            try:
                T.reset(P, key)
                raise AssertionError("reset accepted %s" % key)
            except T.ConfigRefused as exc:
                assert exc.key == key, exc.key
            assert _snapshot(P.folder) == before
        # write: exactly the keys given, in place of what the file held
        T.write(P, {b: 5.0, "processing.extraction.mfr_max_hz": 0})
        assert T.stored(P) == {b: 5, "processing.extraction.mfr_max_hz": None}
        T.write(P, {})
        assert T.stored(P) == {} and T.read(P, bs) == T.defaults(context=bs)
        # a file of every key (written before this rule) keeps its values, also when set again
        old = dict(T.defaults(), **{a: 5})
        T.write(P, old)
        assert T.stored(P) == old and len(old) == len(T.KEYS)
        got = T.set_value(P, b, 4, bs)
        assert (got[n], got[seed], got[a], got[b]) == (100, 4242, 5, 4)
        assert T.stored(P) == dict(old, **{b: 4})
        assert T.read(P, tr)[end] is None
    finally:
        _cleanup()


# ------------------------------------------------------------------ T81f
def _kit_row_problems(q, section):
    """The kit's own row checks (kit README params table, rows M and U8, the display
    scale section), restated."""
    out = []
    num = q["kind"] in ("int", "float")
    if q["kind"] not in ("int", "float", "choice", "bool", "ids"):
        out.append("kind %r" % q["kind"])
    if not q["key"].startswith(section + "."):
        out.append("key not in the section")
    if num:
        if q["range"] is None:
            out.append("a numeric parameter without a range (row M)")
        else:
            lo, hi = q["range"]
            if hi is None:       # the page takes the upper end from the context the row names
                if q["context"] != "T_rec":
                    out.append("no upper end and no context")
                hi = float("inf")
            dv = q["default"]
            if not (lo <= dv <= hi) and dv != q["none_at"]:     # the kit takes it outside (H4)
                out.append("default %r outside %r" % (dv, q["range"]))
            if q["stepOnly"]:
                k = (dv - lo) / q["step"]
                if abs(k - round(k)) > 1e-9:
                    out.append("default not a step from range[0]")
            words = (q["id"] + " " + q["key"]).lower()
            if "level" in words and hi > 1:
                out.append("a level with a range beyond 1")
        if q["kind"] == "int" and (isinstance(q["default"], bool)
                                   or not isinstance(q["default"], int)):
            out.append("int default %r" % (q["default"],))
    if q["kind"] == "choice":
        vs = [o["v"] for o in (q["options"] or [])]
        if not vs or q["default"] not in vs:
            out.append("choice default not in options")
        if vs and all(isinstance(v, (int, float)) for v in vs):
            out.append("a choice whose options are all numbers (U8)")
    if q["kind"] == "bool" and not isinstance(q["default"], bool):
        out.append("bool default")
    if q["display"] is not None and set(q["display"]) != {"factor", "unit"}:
        out.append("display")
    return out


def test_t81f_kit_rows():
    fields = {"id", "key", "kind", "range", "step", "stepOnly", "options", "default", "unit",
              "display", "fixed", "none_at", "context"}
    for sec in T.SECTIONS:
        rows = T.params_for_kit(sec, CTX)
        assert [q["key"] for q in rows] == T.keys(sec)
        ids = [q["id"] for q in rows]
        assert len(set(ids)) == len(ids), sec
        for q in rows:
            assert set(q) == fields, q
            probs = _kit_row_problems(q, sec)
            assert not probs, (q["key"], probs)
        # without a context only the context-ranged rows lack a range
        bare = [q["key"] for q in T.params_for_kit(sec) if q["kind"] in ("int", "float")
                and q["range"] is None]
        assert all(T.row(k)["context"] == "draws" for k in bare), bare
    pk = {q["key"]: q for q in T.params_for_kit("inference", CTX)}
    assert pk["inference.span.end_s"]["range"] == [0.0, 30.0]
    assert pk["inference.span.end_s"]["default"] == 30.0
    assert pk["inference.n_post"]["default"] == 300 and pk["inference.n_post"]["step"] == 5
    assert pk["inference.n_post"]["range"] == [50, 300]
    assert pk["inference.seed"]["default"] == 0
    assert pk["inference.conditional.draw"]["range"] == [0, 1999]
    for ctx, hi in ((None, 100), ({"heldout_arrays": {"n_post": 1000}}, 1000)):
        pd = {q["key"]: q for q in T.params_for_kit("diagnostics", ctx)}
        assert pd["diagnostics.draws.per_observation"]["range"] == [50, hi], (ctx, pd)
    for ctx, hi in ((None, None), ({"T_rec": 500.0}, 500.0)):
        py = {q["key"]: q for q in T.params_for_kit("inference", ctx)}
        assert py["inference.span.start_s"]["range"] == [0, hi]
        assert py["inference.span.end_s"]["range"] == [0, hi]
        assert {k for k, q in py.items() if q["context"] == "T_rec"} == {"inference.span.start_s",
                                                                       "inference.span.end_s"}
        json.dumps(py, allow_nan=False)
    pp = {q["key"]: q for q in T.params_for_kit("processing")}
    assert pp["processing.extraction.mfr_max_hz"]["default"] == 0     # the kit value
    assert pp["processing.windows.window_bins"]["stepOnly"] is True
    # block 96, S2: the value that means "none" is told, and normalises to the file's null
    told = {q["key"]: q["none_at"] for sec in T.SECTIONS for q in T.params_for_kit(sec, CTX)
            if q["none_at"] is not None}
    assert told == {"processing.extraction.mfr_max_hz": 0, "inference.conditional.draw": -1}, told
    assert all(T.normalise(k, v) is None for k, v in told.items())


# ------------------------------------------------------------------ T81g
def _strip_export(src):
    """The layout text as kit_build inlines it (its trailing `if (typeof module` line dropped)."""
    i = src.rfind("if (typeof module")
    return src[:i].rstrip() + "\n" if i >= 0 else src


def _frames():
    node = shutil.which("node")
    if node is None:
        raise unittest.SkipTest("node is not installed: the contract test needs it (O9)")
    missing = [p for p, _ in PAGES.values() if not os.path.isfile(os.path.join(BUILD, p))]
    if missing:
        raise unittest.SkipTest("the built pages are not under %s (missing %s); set "
                                "SBITOOL_FRAMES_BUILD (O9)" % (BUILD, ", ".join(missing)))
    stale = []
    for layout, (page, src) in PAGES.items():
        with open(os.path.join(BUILD, page), encoding="utf-8") as f:
            html = f.read()
        with open(os.path.join(FRAMES, src), encoding="utf-8") as f:
            text = f.read()
        if text not in html and _strip_export(text) not in html:
            stale.append("%s (built from another version of %s)" % (page, src))
    out = subprocess.run([node, os.path.join(HERE, "frames_params.js"), BUILD],
                         capture_output=True, text=True, timeout=300)
    assert out.returncode == 0, out.stderr[-3000:]
    return json.loads(out.stdout), stale


def _as_num(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else x


def test_t81g_contract():
    F, stale = _frames()
    diffs, seen = [], set()
    for layout, fr in F.items():
        section = [s for s, lay in T.LAYOUT_OF_SECTION.items() if lay == layout]
        assert section == [fr["section"]], (layout, fr["section"])
        rows = {r["param_id"]: r for r in T.KEYS if r["layout"] == layout and r["param_id"]}
        for p in fr["params"]:
            r = rows.get(p["id"])
            if r is None:
                diffs.append("%s: frame param %s (%s) has no row" % (layout, p["id"], p["key"]))
                continue
            seen.add(r["key"])
            skip = DEPARTURES.get(r["key"], {}).get("fields", ())
            mine = {"key": r["key"], "kind": r["kind"], "default": r["default"],
                    "range": r["range"], "step": r["step"], "stepOnly": r["step_only"],
                    "options": r["options"], "display": r["display"], "fixed": r["fixed"],
                    "unit": r["unit"]}
            theirs = {"key": p["key"], "kind": p["kind"], "default": p["default"],
                      "range": p["range"], "step": p["step"], "stepOnly": bool(p["stepOnly"]),
                      "options": p["options"] if p["kind"] != "bool" else None,
                      "display": p["display"], "fixed": p["fixed"], "unit": p["unit"]}
            for f in mine:
                if f in skip:
                    continue
                a, b = mine[f], theirs[f]
                if b == "context":
                    diffs.append("%s.%s: the frame's value is evaluated (context); list it in "
                                 "DEPARTURES" % (r["key"], f))
                    continue
                if isinstance(a, list) and isinstance(b, list):
                    a, b = [_as_num(x) for x in a], [_as_num(x) for x in b]
                else:
                    a, b = _as_num(a), _as_num(b)
                if a != b:
                    diffs.append("%s.%s: table %r, frame %r" % (r["key"], f, mine[f], theirs[f]))
    for r in T.KEYS:
        if r["key"] in seen:
            continue
        dep = DEPARTURES.get(r["key"])
        if not dep or not dep.get("row"):
            diffs.append("%s: no frame param and not in DEPARTURES" % r["key"])
    for k in DEPARTURES:
        assert k in T._BY_KEY, "DEPARTURES names an unknown key %s" % k
    # both reported together: the params' comparison is shown even when a page is stale
    assert not diffs and not stale, "params: %s\nbuilt pages that do not inline the " \
        "repository's layout: %s" % ("\n".join(diffs) or "all agree", stale or "none")
    n = sum(len(fr["params"]) for fr in F.values())
    lacking = {r["key"] for r in T.KEYS} - seen
    later = {k for k, d in DEPARTURES.items() if d["row"]}
    assert n == len(seen) and lacking <= later and len(T.KEYS) == 66 and len(later) == 9, lacking
    # every row has an id, and no two of a layout the same one (block 96b, E-a)
    ids = [(r["layout"], r["param_id"]) for r in T.KEYS]
    assert None not in {i for _l, i in ids} and len(set(ids)) == 66


# ------------------------------------------------------------------ TX1
# config/sbitool.json as set_value wrote it before block X1 (commit 1087be7), %s the retired section
OLD_FILE = ('{\n "diagnostics": {},\n "dynamics": %s,\n "embeddings": {},\n "inference": {},\n'
            ' "processing": {\n  "bursts.min_spikes": 4\n },\n "schema": "sbitool_config/1"\n}\n')
OLD_EMPTY, OLD_KEY = "{}", '{\n  "pca.n_components": 4\n }'


def test_tx1_retired():
    """Ruling 1 of block X1 (D-344): a retired section is skipped on read and not written back."""
    k = "processing.bursts.min_spikes"
    assert T.RETIRED_SECTIONS == ("dynamics",) and not set(T.RETIRED_SECTIONS) & set(T.SECTIONS)
    try:
        for held in (OLD_EMPTY, OLD_KEY, "3"):          # as written; and whatever it holds
            for act, left in ((lambda P: T.set_value(P, k, 5), {k: 5}), (lambda P: T.reset(P, k), {}),
                              (lambda P: T.set_value(P, "inference.seed", 7),
                               {k: 4, "inference.seed": 7})):
                P = FakeProject(_tmpdir("tx1"))
                path = P.path_for(*T.CONFIG_FILE, parents=True)
                with open(path, "w", newline="") as f:
                    f.write(OLD_FILE % held)
                before = _snapshot(P.folder)
                assert T.stored(P) == {k: 4} and T.read(P) == dict(T.defaults(), **{k: 4})
                assert _snapshot(P.folder) == before, "a read wrote"
                assert act(P) == dict(T.defaults(), **left) and T.stored(P) == left
                with open(path) as f:
                    assert sorted(json.load(f)) == sorted(("schema",) + T.SECTIONS)
        # neither known nor retired: refused as before
        with open(path, "w") as f:
            f.write((OLD_FILE % OLD_EMPTY).replace("dynamics", "dynamic"))
        try:
            T.read(P)
            raise AssertionError("an unknown section was accepted")
        except T.ConfigRefused as exc:
            assert exc.line.endswith("'dynamic' is not a section"), exc.line
        # a key of the retired section is no key: it cannot be set
        _set_refused(P, "dynamics.pca.n_components", 4, None, "not a key")
    finally:
        _cleanup()


# ------------------------------------------------------------------ TE1
def test_te1_by_recording():
    """block E1: the kind by_recording (its stored form, its refusals), one recording's list
    set beside the others', exclusions' E_r and D_r, the kit's rows, a file without the keys."""
    E, H, D, L = T.EXCLUDED, T.EXCLUDED_HERE, T.DROPPED_HERE, T.LEFT_OUT_HERE
    A, B, C = "b1/r A", "b1/r2", "b2/r A"
    for k in (H, D, L):
        assert T.normalise(k, {A: ["7", 2, 2], B: []}) == {A: [2, 7]} and T.defaults()[k] == {}
        for bad in ([1], None, 3, {A: 3}, {A: [-1]}, {A: [1.5]}, {"noslash": [1]}, {"a/b/c": [1]},
                    {"/x": [1]}, {"x/": [1]}, {5: [1]}):
            try:
                T.normalise(k, bad)
                raise AssertionError("accepted %r" % (bad,))
            except T.ConfigRefused as exc:
                assert exc.key == k and "is not by_recording" in exc.line, exc.line
    assert T.of_subject(H, {A: [1]}, A) == [1] and T.of_subject(H, {A: [1]}, B) == []
    assert T.of_subject(H, {A: [1]}, None) == {A: [1]} and T.of_subject(E, [4], A) == [4]
    # E_r and D_r: by hand
    cfg = dict(T.defaults(), **{E: [3, 77], H: {A: [5, 3], B: [9]}, D: {A: [2, 88], C: [4]}})
    held = range(8)
    for s, want in ((A, ([3, 5], [77], [2, 88])), (B, ([3, 9], [77], [])), (C, ([3], [77], [4])),
                    ("b9/none", ([3], [77], []))):
        got = T.exclusions(cfg, s, held)
        assert (got["excluded"], got["excluded_absent"], got["dropped"]) == want, (s, got)
    assert T.exclusions(T.defaults(), A, held) == {"excluded": [], "excluded_absent": [],
                                                   "dropped": []}
    assert T.processing_settings(cfg)["excluded"] == [3, 77]
    # Posteriors' own list (block E2) is in neither set: Processing and Embeddings do not read it
    assert T.exclusions(dict(cfg, **{L: {A: [6]}}), A, held) == T.exclusions(cfg, A, held)
    # one recording's list, the others' untouched, in the file's two mappings
    root = _tmpdir("te1")
    try:
        P = FakeProject(root)
        T.set_value(P, H, {A: [1], B: [2]})
        assert T.with_subject(P, H, ["6", 4], A) == {A: [4, 6], B: [2]}
        assert T.with_subject(P, H, [], A) == {B: [2]} and T.with_subject(P, D, [4], C) == {C: [4]}
        assert T.stored(P) == {H: {A: [1], B: [2]}}, "with_subject wrote"
        T.set_value(P, D, T.with_subject(P, D, [4], C))
        with open(os.path.join(root, "config", "sbitool.json")) as f:
            data = json.load(f)
        assert data["processing"] == {"excluded_electrodes_by_recording": {A: [1], B: [2]},
                                      "excluded_subregions_by_recording": {C: [4]}}, data
        # block E2's row, in its own section; a renamed source keeps it too
        T.set_value(P, L, T.with_subject(P, L, [7, 5], A))
        before = T.rename_label(P, "b1", "b9")
        assert T.stored(P)[L] == {"b9/r A": [5, 7]} and before[L] == {A: [5, 7]}
        T.write(P, before)
        with open(os.path.join(root, "config", "sbitool.json")) as f:
            assert json.load(f)["inference"] == {"left_out_subregions_by_recording": {A: [5, 7]}}
        assert T.reset(P, L)[L] == {}
        assert T.read(P)[H] == {A: [1], B: [2]} and T.reset(P, H)[H] == {}
        # a file of before the block: loads, the mappings empty, its values as they were
        old = {"schema": T.CONFIG_SCHEMA, "processing": {"excluded_electrodes": [3],
                                                         "windows.window_bins": 512}}
        with open(os.path.join(root, "config", "sbitool.json"), "w") as f:
            json.dump(old, f)
        now = _snapshot(root)
        assert T.read(P) == dict(T.defaults(), **{E: [3], "processing.windows.window_bins": 512})
        assert _snapshot(root) == now
    finally:
        _cleanup()
    rows = {q["id"]: q for q in T.params_for_kit("processing")}
    for i, k in (("excluded_here", H), ("dropped_here", D)):
        assert (rows[i]["key"], rows[i]["kind"], rows[i]["default"]) == (k, "ids", []), rows[i]
    r, = [q for q in T.params_for_kit("inference") if q["id"] == "left_out_here"]
    assert (r["key"], r["kind"], r["default"]) == (L, "ids", []), r


CHECKS = [(n, f) for n, f in sorted(globals().items())
          if n.startswith(("test_t81", "test_te1", "test_tx1")) and callable(f)]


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
