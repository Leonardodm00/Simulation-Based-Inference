#!/usr/bin/env python3
"""Smoke test of block 87: the Neuronal dynamics engine (specs/SPEC.md block 87, checks T87*).

Block 86 (sbitool/processing.py) is not needed: a fake module exposes a LAYOUT with the step
ids, names, needs and keys of its entry, and its records det, win and bursts are written by
stepping.run on that layout, with the arrays (names, shapes, dtypes) the entry states. The
fake stands in even when the real module exists. No extractor and no SpikeInterface are used.

Tolerances (stated before running)
    T87a  the frame's reference: |a - b| <= 1e-10 + 1e-8 |b|; K, E, ids, dropped, k*,
          burst_need, the activity exactly; network bursts exactly after rounding to 3 decimals
    all other checks: exact (arrays bit for bit)

Checks
    test_t87a_frame_reference   the frame's six cases through the engine (SKIP without node)
    test_t87b_equals_block83    run = block 83's functions; pca from the record = in memory
    test_t87c_active            active = status "ok"; an electrode chosen by hand is used
    test_t87d_burst_need        12 electrodes: need 1 at 0.05, 6 at 0.5
    test_t87e_staleness         what a rewritten record or a changed key makes stale
    test_t87f_refusals          each refusal, exact name and line; nothing written
    test_t87g_problems          `problems` without a run; its lines are the run's
    test_t87h_overview          the arrays shown before any run
    test_t87i_layout            the table of the entry; cancel, progress, route
    test_t87j_other_layouts     a key of another layout blocks nothing; the span end clipped

Run
    PYTHONDONTWRITEBYTECODE=1 flock /tmp/heavy.lock python3 sbitool/tests/test_smoke_tool_dyn_engine.py [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then the full message of
        every failure. Exit 1 if any check failed or errored.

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
import types
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np  # noqa: E402

import sbitool  # noqa: E402
from sbitool import bursts as BU  # noqa: E402
from sbitool import cache as CA  # noqa: E402
from sbitool import dyn_engine as DE  # noqa: E402
from sbitool import dynamics as DY  # noqa: E402
from sbitool import panels as PN  # noqa: E402
from sbitool import progress as PG  # noqa: E402
from sbitool import project as P  # noqa: E402
from sbitool import results as R  # noqa: E402
from sbitool import stepping as S  # noqa: E402
from sbitool import toolconfig as T  # noqa: E402
from sbitool.problems import Cancelled  # noqa: E402

SEED = 20261222  # every random number of this file derives from it
FRAME_DIR = os.path.join(_REPO, "docs", "tool", "prototype", "frames", "dynamics")
REF_RTOL, REF_ATOL = 1e-8, 1e-10
SUBJ = "batch1/well_A1"
FS = 10000.0                    # [Hz] of the synthetic recordings
FIRST = "Run that step first."
_TMP = []
_STORE = {}                     # {step: (arrays, summary)}: what the fake Processing computes

# ------------------------------------------------------------------ the fake of block 86
_PE = "processing.extraction."
_BK = tuple("processing.bursts." + k for k in BU.DEFAULTS)


def _fake_inputs(project, subject):
    path = next(e["path"] for e in project.recordings() if e["subject"] == subject)
    return {"source": R.digest_source(project, path)}


def _fake_compute(ctx):
    arrays, summary = _STORE.get(ctx.step, ({}, {}))
    return arrays, dict(summary, rec=ctx.subject), ()


def _n(*steps):
    return tuple(("processing", s) for s in steps)


_FAKE_STEPS = (
    S.Step("filt", "Filtering", (), (_PE + "preprocessing.bandpass_filter",
                                     _PE + "preprocessing.bandpass_filter.filter_order")),
    S.Step("ref", "Referencing", _n("filt"), (_PE + "preprocessing.common_reference.operator",
                                              _PE + "preprocessing.common_reference.by")),
    S.Step("det", "Detection", _n("ref"), (_PE + "detection.detect_threshold",
                                           _PE + "detection.exclude_sweep_ms")),
    S.Step("win", "Subregions and windows", _n("det"),
           (_PE + "mfr_threshold_hz", _PE + "mfr_max_hz", _PE + "n_subsets",
            _PE + "electrodes_per_subset", "processing.excluded_electrodes",
            _PE + "w_size_s", _PE + "gaussian_window_s", "processing.windows.window_bins")),
    S.Step("rates", "Map", _n("win"), ()),
    S.Step("bursts", "Bursts", _n("win"), _BK),
    S.Step("stats", "Statistics", _n("win"), _BK),
    S.Step("hist", "Histograms", _n("win"),
           ("processing.histograms.bins", "processing.histograms.kde_factor") + _BK))
FAKE = types.ModuleType("sbitool.processing")
FAKE.LAYOUT = S.Layout("processing", "Processing", _FAKE_STEPS, _fake_inputs,
                       {s.id: _fake_compute for s in _FAKE_STEPS}, None)


class _Faked(object):
    """`from sbitool import processing` gives FAKE inside the with block."""

    def __enter__(self):
        self.mod = sys.modules.get("sbitool.processing")
        self.attr = getattr(sbitool, "processing", None)
        sys.modules["sbitool.processing"] = FAKE
        sbitool.processing = FAKE

    def __exit__(self, *exc):
        if self.mod is None:
            del sys.modules["sbitool.processing"]
        else:
            sys.modules["sbitool.processing"] = self.mod
        if self.attr is None:
            del sbitool.processing
        else:
            sbitool.processing = self.attr


def _faked(fn):
    def check():
        with _Faked():
            fn()
    check.__name__ = fn.__name__
    check.__doc__ = fn.__doc__
    return check


def _records(ids, samples, bursts, status, fs, T_rec, w=None):
    """Fills _STORE with det, win and bursts as block 86's entry shapes them.

    samples {e: (N_e,) int}; bursts {e: (B_e, 2) [s]}; status {e: name}; w: fields of win."""
    ids = list(ids)
    E0 = np.array(ids, dtype=np.int64)
    N = np.array([len(samples[e]) for e in ids], dtype=np.int64)
    B = [np.asarray(bursts[e], dtype=np.float64).reshape(-1, 2) for e in ids]
    _STORE.clear()
    _STORE["det"] = ({"electrodes": E0, "counts": N,
                      "samples": np.concatenate([np.asarray(samples[e], dtype=np.int64)
                                                 for e in ids])},
                     {"given": True, "kind": "spikes", "unit": None, "fs_hz": fs,
                      "n_samples": int(round(T_rec * fs)), "T_rec_s": T_rec,
                      "n_spikes": int(N.sum()), "sweep_samples": None,
                      "positions_um": {str(e): [60.0 * (e % 12), 60.0 * (e // 12)] for e in ids},
                      "grid": None, "source": {}})
    win = {"electrodes": E0,
           "status": np.array([PN.STATUSES.index(status[e]) for e in ids], dtype=np.int8),
           "rate_hz": N / T_rec, "sub_center": np.zeros(0, dtype=np.int64),
           "sub_members": np.zeros((0, 9), dtype=np.int64),
           "traces": np.zeros((0, 10), dtype=np.float32),
           "window_start": np.zeros(0, dtype=np.int64), "window_bands": np.zeros((0, 2))}
    win.update(w or {})
    _STORE["win"] = (win, {})
    n_b = np.array([len(b) for b in B], dtype=np.int64)
    _STORE["bursts"] = ({"electrodes": E0, "burst_counts": n_b, "burst_times": np.concatenate(B),
                         "burst_sizes": np.full(int(n_b.sum()), 3, dtype=np.int64),
                         "burst_rate_per_min": n_b * 60.0 / T_rec,
                         "burst_spike_fraction": np.zeros(len(ids))}, {"total": int(n_b.sum())})


def _process(prj, steps=("filt", "ref", "det", "win", "bursts")):
    for s in steps:
        S.run(FAKE.LAYOUT, prj, SUBJ, s)


# ------------------------------------------------------------------ helpers
def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)


def _project(tag):
    """A real project whose source "batch1" lists the recording "well_A1" (a few bytes: no
    step of this suite opens it)."""
    top = _tmpdir(tag)
    data = os.path.join(top, "data")
    os.makedirs(data)
    with open(os.path.join(data, "well_A1.dat"), "wb") as f:
        f.write(b"\x01\x02" * 50)
    prj = P.create(top, "prj")
    prj.add_source("recordings", data, label="batch1", adapter="spikeinterface",
                   pattern="*.dat", options={"reader": "binary"})
    return prj


def _synthetic(n=12, T_rec=20.0, status=None):
    """n electrodes: background spikes and four population bursts; their MaxInterval bursts
    (block 64). Returns (ids, {e: samples}, {e: (B_e, 2) [s]})."""
    rng = np.random.default_rng(SEED)
    ids, samples, bursts = list(range(n)), {}, {}
    for e in ids:
        t = np.concatenate([rng.uniform(0, T_rec, 40)]
                           + [c + rng.uniform(0, 0.4, 12) for c in (3.0, 8.0, 12.5, 17.0)])
        samples[e] = np.unique(np.floor(t[t < T_rec] * FS).astype(np.int64))
        tt = samples[e] / FS
        bursts[e] = tt[np.asarray(BU.detect(tt), dtype=np.int64).reshape(-1, 2)]
    _records(ids, samples, bursts, {e: (status or {}).get(e, "ok") for e in ids}, FS, T_rec)
    return ids, samples, bursts


def _raised(cls, fn, name, line=None, what=None, key=None):
    try:
        fn()
    except cls as exc:
        assert type(exc) is cls, type(exc)
        assert exc.name == name, "name %r, expected %r" % (exc.name, name)
        assert line is None or exc.line == line, "line %r, expected %r" % (exc.line, line)
        assert what is None or exc.what == what, "what %r" % exc.what
        assert key is None or exc.key == key, "key %r" % exc.key
        return exc
    raise AssertionError("not refused (expected %s: %s)" % (name, line))


def _snapshot(folder):
    out = {}
    for dp, _, fn in os.walk(folder):
        for f in fn:
            if f != R.DIGEST_MEMO:
                with open(os.path.join(dp, f), "rb") as h:
                    out[os.path.relpath(os.path.join(dp, f), folder)] = h.read()
    return out


def _same(a, b, what):
    a, b = np.asarray(a), np.asarray(b)
    assert a.dtype == b.dtype and a.shape == b.shape, "%s: %s %s vs %s %s" % (
        what, a.dtype, a.shape, b.dtype, b.shape)
    assert a.tobytes() == b.tobytes(), "%s: values differ" % what


def _close(a, b, what):
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    assert a.shape == b.shape, "%s: shape %s != %s" % (what, a.shape, b.shape)
    assert np.allclose(a, b, rtol=REF_RTOL, atol=REF_ATOL), "%s: max |diff| %.3e" % (
        what, np.abs(a - b).max())


def _st(prj):
    return {k: v["state"] for k, v in DE.states(prj, SUBJ).items()}


# ------------------------------------------------------------------ the checks
def test_t87a_frame_reference():
    node = shutil.which("node")
    if node is None:
        raise unittest.SkipTest("node is absent: dyn_dump.js cannot regenerate the reference")
    out = _tmpdir("dynref")
    for cmd in ([node, "dyn_dump.js", out], [sys.executable, "dyn_data.py", out]):
        r = subprocess.run(cmd, cwd=FRAME_DIR, capture_output=True, text=True, timeout=300,
                           env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        assert r.returncode == 0, "%s failed:\n%s" % (cmd, r.stderr[-2000:])

    def load(name):
        with open(os.path.join(out, name)) as f:
            return json.load(f)
    ref, data = load("dyn_ref.json"), load("dyn_data.json")
    assert len(ref["cases"]) == 6
    prj, last = _project("t87a"), None
    # the dumped times have 6 decimals: with fs = 1e6 Hz, sample / fs is the same float64
    fs = 1e6
    for i, c in enumerate(ref["cases"]):
        name, cfg = c["rec"], c["cfg"]
        raw, D = load("dyn_raw_%s.json" % name), data["recs"][name]
        ids = raw["ids"]
        if name != last:
            last = name
            assert raw["burst_par"] == dict(zip(("a", "b", "g", "dmin", "m"),
                                                BU.DEFAULTS.values())), raw["burst_par"]
            samples = {e: np.rint(np.array(t) * fs).astype(np.int64)
                       for e, t in zip(ids, raw["trains"])}
            for e, t in zip(ids, raw["trains"]):
                assert np.array_equal(samples[e] / fs, np.array(t, dtype=np.float64))
            status = {e: "ok" if m >= raw["mfr_threshold_hz"] else "below"
                      for e, m in zip(ids, raw["mfr"])}
            _records(ids, samples, dict(zip(ids, raw["bursts_per_electrode"])), status, fs,
                     float(raw["T"]))
            _process(prj)
            _same(DE.overview(prj, SUBJ)["activity"], np.array(D["act"], dtype=np.int64), "act")
        par = {"dynamics.rates.bin_s": cfg["bin_s"], "dynamics.rates.smoothing_s": cfg["smooth_s"],
               "dynamics.span.start_s": cfg["span_start"],
               "dynamics.span.to_end": cfg["span_to_end"], "dynamics.span.end_s": cfg["span_end"],
               "dynamics.electrodes": cfg["electrodes"],
               "dynamics.pca.standardise": cfg["standardise"],
               "dynamics.pca.n_components": cfg["n_keep"],
               "dynamics.pca.variance_fraction": cfg["frac"]}
        DE.run(prj, SUBJ, "rates", par)
        DE.run(prj, SUBJ, "pca", par)
        r, p = DE.read(prj, SUBJ, "rates"), DE.read(prj, SUBJ, "pca")
        A, V, tag = r["arrays"], p["arrays"], "case %d" % i
        s, X, Y = r["summary"], A["x"], V["scores"]
        assert (s["K"], s["E"], s["n_dropped"]) == (c["T"], c["E"], c["dropped"]), (tag, s)
        assert A["electrodes"].tolist() == c["ids"], tag
        _close([A["t"][0], A["t"][-1]], [c["t_first"], c["t_last"]], tag + " t")
        _close(X.sum(), c["X_sum"], tag + " X_sum")
        _close(X[[0, X.shape[0] // 2, -1]], c["X_rows"], tag + " X rows")
        _close(A["pop"].mean(), c["pop_mean"], tag + " pop")
        _close(V["lambda"][:20], c["lam"], tag + " lambda")
        _close(p["summary"]["total"], c["lam_sum"], tag + " total")
        _close(V["cum"][:20], c["F"], tag + " F")
        assert p["summary"]["k_star"] == c["kstar"], tag
        _close(V["loadings"].T, c["V"], tag + " V")
        _close(Y[[0, Y.shape[0] // 3, -1]], c["Y_rows"], tag + " Y rows")
        _close(np.abs(Y).max(axis=0), c["Y_absmax"], tag + " |Y|max")
        assert s["burst_need"] == D["burst_need"], tag
        assert np.round(A["network_bursts"], 3).tolist() == D["bursts"], tag + ": bursts"


def test_t87b_equals_block83():
    prj = _project("t87b")
    ids, samples, bursts = _synthetic(status={3: "below", 7: "hand"})
    _process(prj)
    active = [e for e in ids if e not in (3, 7)]
    trains = {e: samples[e] / FS for e in ids}
    for std, par in ((False, {}), (True, {"dynamics.rates.bin_s": 0.05, "dynamics.span.start_s": 2,
                                          "dynamics.span.to_end": False,
                                          "dynamics.span.end_s": 9.5,
                                          "dynamics.electrodes": [9, 3, 1, 4, 99]})):
        par = dict(par, **{"dynamics.pca.standardise": std})
        rec = DE.run(prj, SUBJ, "rates", par)
        r = DE.read(prj, SUBJ, "rates")
        a = r["arrays"]
        chosen = [1, 3, 4, 9] if std else active
        t0, t1 = (2.0, 9.5) if std else (0.0, 20.0)
        w = DY.rates(trains, chosen, t0, t1, 0.05 if std else 0.02, 0.1)
        nb = DY.network_bursts(bursts, active, 20.0, 0.05)
        assert set(a) == {"t", "x", "pop", "electrodes", "dropped", "network_bursts"}
        for k in ("t", "x", "pop"):
            _same(a[k], w[k], k)
        _same(a["electrodes"], np.array(w["electrodes"], dtype=np.int64), "electrodes")
        _same(a["dropped"], np.array(w["dropped"], dtype=np.int64), "dropped")
        _same(a["network_bursts"], nb["bursts"], "network_bursts")
        assert len(nb["bursts"]) >= 4
        assert rec["summary"] == {
            "rec": SUBJ, "K": w["K"], "E": w["E"], "dt": w["dt"], "t0": t0, "t1": w["t1"],
            "T_rec": 20.0, "n_chosen": len(chosen), "n_dropped": 0,
            "radius_bins": w["radius_bins"], "kernel_exceeds_span": False, "n_active": 10,
            "burst_need": 1, "min_fraction": 0.05}, rec["summary"]
        rec = DE.run(prj, SUBJ, "pca", par)
        v = DE.read(prj, SUBJ, "pca")["arrays"]
        q = DY.pca(w["x"], std, 3, 0.8)             # in memory
        names = {"scores", "loadings", "lambda", "cum", "held", "mean", "burst_mean", "burst_n"}
        assert set(v) == names | ({"sd"} if std else set())
        for k in names - {"burst_mean", "burst_n"} | ({"sd"} if std else set()):
            _same(v[k], q[k], k)
        m = DY.interval_means(q["scores"], w["t"], nb["bursts"])
        want = np.array([np.full(3, np.nan) if x is None else x for x in m["means"]])
        _same(v["burst_mean"], want, "burst_mean")
        _same(v["burst_n"], np.array(m["n"], dtype=np.int64), "burst_n")
        if std:                                      # the bursts outside the span
            assert np.isnan(v["burst_mean"]).any() and (v["burst_n"] == 0).any()
        io = DY.inside_outside(q["scores"][:, 0], w["t"], nb["bursts"])
        assert rec["summary"] == {
            "rec": SUBJ, "K": q["K"], "E": q["E"], "q": q["q"], "n": 3, "k_star": q["k_star"],
            "total": q["total"], "inside": io["inside"], "outside": io["outside"],
            "n_inside": io["n_inside"], "standardised": std}, rec["summary"]


def test_t87c_active():
    prj = _project("t87c")
    _synthetic(status={2: "hand", 5: "above", 6: "below"})
    _process(prj)
    rate = _STORE["win"][0]["rate_hz"]
    assert rate[2] > 0.1 and rate[5] > 0.1          # above Processing's threshold, not active
    r = DE.run(prj, SUBJ, "rates")
    ids = DE.read(prj, SUBJ, "rates")["arrays"]["electrodes"].tolist()
    assert ids == [0, 1, 3, 4, 7, 8, 9, 10, 11] and r["summary"]["n_active"] == 9
    r = DE.run(prj, SUBJ, "rates", {"dynamics.electrodes": [5, 6, 2]})
    ids = DE.read(prj, SUBJ, "rates")["arrays"]["electrodes"].tolist()
    assert ids == [2, 5, 6]
    assert r["summary"]["n_active"] == 9            # the network bursts stay on A


def test_t87d_burst_need():
    prj = _project("t87d")
    _synthetic(n=12)
    _process(prj)
    for f, need in ((0.05, 1), (0.5, 6)):
        s = DE.run(prj, SUBJ, "rates", {"dynamics.network_bursts.min_fraction": f})["summary"]
        assert (s["n_active"], s["burst_need"], s["min_fraction"]) == (12, need, f), s


def test_t87e_staleness():
    prj = _project("t87e")
    _synthetic()
    _process(prj)
    assert _st(prj) == {"rates": "not_run", "pca": "not_run"}
    DE.run(prj, SUBJ, "rates")
    DE.run(prj, SUBJ, "pca")
    done = {"rates": "done", "pca": "done"}
    assert _st(prj) == done
    T.set_value(prj, "dynamics.pca.variance_fraction", 0.9)
    assert _st(prj) == {"rates": "done", "pca": "stale"}
    T.set_value(prj, "dynamics.pca.variance_fraction", 0.8)
    assert _st(prj) == done
    T.set_value(prj, "dynamics.network_bursts.min_fraction", 0.1)
    assert _st(prj) == {"rates": "stale", "pca": "stale"}
    T.set_value(prj, "dynamics.network_bursts.min_fraction", 0.05)
    T.set_value(prj, "processing.bursts.min_spikes", 4)     # Processing's own value, upstream
    assert _st(prj) == {"rates": "stale", "pca": "stale"}
    T.set_value(prj, "processing.bursts.min_spikes", 3)
    T.set_value(prj, "processing.histograms.kde_factor", 1)  # of a step nothing here needs
    assert _st(prj) == done
    before = R.digest(prj, "processing", SUBJ, "bursts")
    _STORE["bursts"][1]["total"] += 1                        # so that the record's bytes differ
    _process(prj, ("bursts",))
    assert R.digest(prj, "processing", SUBJ, "bursts") != before
    st = DE.states(prj, SUBJ)
    assert st["rates"] == {"state": "stale",
                           "reasons": ["processing:bursts ran again after it"]}, st
    assert st["pca"] == {"state": "stale", "reasons": ["dynamics:rates is stale"]}, st


def test_t87f_refusals():
    prj = _project("t87f")
    _synthetic(status={e: "below" for e in range(2, 12)})   # A = {0, 1}

    def rates(**kw):
        return lambda: DE.run(prj, SUBJ, "rates", {"dynamics." + k.replace("__", "."): v
                                                   for k, v in kw.items()})
    n = 0
    for step, name in (("det", "Detection"), ("win", "Subregions and windows"),
                       ("bursts", "Bursts")):
        before = _snapshot(prj.folder)
        _raised(S.StepRefused, rates(), "Smoothed rates", "Processing, %s: not run" % name, FIRST)
        assert _snapshot(prj.folder) == before
        _process(prj, ("filt", "ref", "det") if step == "det" else (step,))
        n += 1
    _raised(S.StepRefused, lambda: DE.run(prj, SUBJ, "pca"), "PCA",
            "Neuronal dynamics, Smoothed rates: not run", FIRST)
    _raised(S.StepRefused, lambda: DE.run(prj, SUBJ, "umap"), "Unknown step",
            "umap is not a step of Neuronal dynamics")
    before = _snapshot(prj.folder)
    few = DY.DynamicsRefused
    _raised(few, rates(electrodes=[4]), "Too few electrodes", "1 electrode chosen",
            key="dynamics.electrodes")
    # ids the recording does not hold are left out; none left is not "the active ones"
    _raised(few, rates(electrodes=[4, 99]), "Too few electrodes", "1 electrode chosen")
    _raised(few, rates(electrodes=[98, 99]), "Too few electrodes", "0 electrodes chosen")
    # T_rec = 20 s: every span that does not fit, by the run and by `problems` alike
    after = "it lies after the recording's end (20.0 s)"
    for start, end, line in ((19.5, None, "0.5 s of the recording"), (20, None, after),
                             (21, None, after), (21, 25, after),
                             (19.5, 25, "0.5 s of the recording"),
                             (5, 5.5, "0.5 s of the recording"),
                             (10, 5, "the span ends before it starts")):    # P99-1
        par = {"span__start_s": start}
        if end is not None:
            par.update(span__to_end=False, span__end_s=end)
        exc = _raised(few, rates(**par), "Span too short", line, key="dynamics.span.start_s")
        par = {"dynamics." + k.replace("__", "."): v for k, v in par.items()}
        par["dynamics.pca.n_components"] = 2
        assert DE.problems(prj, SUBJ, par) == [exc.as_problem()], (start, end)
    kept, CA.MAX_ARRAY_BYTES = CA.MAX_ARRAY_BYTES, 8 * 1000 * 2 - 1
    real, called = DY.rates, []
    DY.rates = lambda *a: called.append(1)
    try:
        _raised(few, rates(), "The rates are too large", "1000 bins x 2 electrodes",
                key="dynamics.rates.bin_s")
    finally:
        CA.MAX_ARRAY_BYTES, DY.rates = kept, real
    assert not called and _snapshot(prj.folder) == before
    # block 83's refusal of a damaged train, unchanged
    _STORE["det"][0]["samples"][:2] = [50, 10]
    _process(prj, ("det", "win", "bursts"))
    _raised(few, rates(), "Invalid data", "spike times of electrode 0 decrease")
    _synthetic(status={e: "below" for e in range(2, 12)})
    _process(prj, ("det", "win", "bursts"))
    rates()()
    _raised(few, lambda: DE.run(prj, SUBJ, "pca"), "More components than electrodes",
            "3 components from 2 electrodes", key="dynamics.pca.n_components")
    assert _st(prj) == {"rates": "done", "pca": "not_run"}
    # one of the two chosen has no spike in the span: `rates` runs, `pca` refuses
    _STORE["det"][0]["samples"][:] = 0
    _process(prj, ("det", "win", "bursts"))
    s = rates(span__start_s=1)()["summary"]
    assert (s["E"], s["n_dropped"]) == (0, 2)
    _raised(few, lambda: DE.run(prj, SUBJ, "pca", {"dynamics.span.start_s": 1}),
            "Too few electrodes", "0 electrodes with activity")
    # a stale need
    T.set_value(prj, "processing.extraction.mfr_threshold_hz", 0.2)
    _raised(S.StepRefused, rates(), "Smoothed rates",
            "Processing, Subregions and windows: stale "
            "(processing.extraction.mfr_threshold_hz: ran with 0.1, now 0.2)", FIRST)


def test_t87g_problems():
    prj = _project("t87g")
    _synthetic(status={e: "below" for e in range(2, 12)})   # A = {0, 1}
    before = _snapshot(prj.folder)

    def told(**kw):
        par = {"dynamics." + k.replace("__", "."): v for k, v in kw.items()}
        return [(q["severity"], q["name"], q["line"], q["key"])
                for q in DE.problems(prj, SUBJ, par)]
    narrow = ("advise", "Smoothing narrower than a bin", "10.0 ms against bins of 20.0 ms",
              "dynamics.rates.smoothing_s")
    # nothing of Processing yet: that, first of all, then only what the values alone tell
    def first(*steps):
        return ("refuse", "Processing has not been run for this recording",
                "not run: " + ", ".join(steps), None)
    none = first("Detection", "Subregions and windows", "Bursts")
    assert told(electrodes=[4], span__start_s=250, rates__smoothing_s=0.01) == [none, narrow]
    assert told() == [none] and "values" not in DE.problems(prj, SUBJ)[0]
    _raised(S.StepRefused, lambda: DE.run(prj, SUBJ, "rates"), "Smoothed rates",
            "Processing, Detection: not run")
    assert _snapshot(prj.folder) == before
    _process(prj, ("filt", "ref", "det"))
    few = ("refuse", "Too few electrodes", "1 electrode chosen", "dynamics.electrodes")
    some = first("Subregions and windows", "Bursts")
    assert told() == [some] and told(electrodes=[4]) == [some, few]   # A needs win; a list does not
    _process(prj, ("win",))
    assert told(pca__n_components=2) == [first("Bursts")]
    _process(prj, ("bursts",))
    before = _snapshot(prj.folder)
    more = ("refuse", "More components than electrodes", "3 components from 2 electrodes",
            "dynamics.pca.n_components")
    short = ("refuse", "Span too short", "0.5 s of the recording", "dynamics.span.start_s")
    assert told() == [more] and told(pca__n_components=2) == []
    q = DE.problems(prj, SUBJ, {"dynamics.rates.smoothing_s": 0.01})       # ruling P98-2
    assert [p["values"] for p in q] == [{"components": 3, "electrodes": 2},
                                        {"smoothing_s": 0.01, "bin_s": 0.02}], q
    assert told(electrodes=[1, 2, 3]) == []
    assert told(electrodes=[4, 99], span__start_s=19.5, rates__smoothing_s=0.01) \
        == [few, short, narrow]
    assert told(rates__smoothing_s=0.02, pca__n_components=2) == []   # equal: no advice
    assert told(nope=1)[0][1] == "Configuration"
    assert _snapshot(prj.folder) == before
    # a stale step of Processing: told before the run, as the run refuses it
    T.set_value(prj, "processing.extraction.mfr_threshold_hz", 0.2)
    old = [(q["severity"], q["name"], q["line"], q["key"]) for q in DE.problems(prj, SUBJ)]
    assert old[0][:2] == ("refuse", "Processing is out of date for this recording") \
        and old[0][3] is None, old
    # the step whose value changed, with its reason, and the step that rests on it
    assert old[0][2].startswith("out of date: Subregions and windows (processing.extraction."
                                "mfr_threshold_hz: ran with 0.1, now 0.2); Bursts ("), old
    _raised(S.StepRefused, lambda: DE.run(prj, SUBJ, "rates"), "Smoothed rates")
    T.reset(prj, "processing.extraction.mfr_threshold_hz")
    assert told(pca__n_components=2) == []
    # the same dictionaries as the run's refusals (two of the three: block 83 makes them)
    for par in ({"dynamics.electrodes": [4]}, {"dynamics.span.start_s": 19.5,
                                               "dynamics.pca.n_components": 2}):
        try:
            DE.run(prj, SUBJ, "rates", par)
            raise AssertionError("not refused: %s" % par)
        except DY.DynamicsRefused as exc:
            assert DE.problems(prj, SUBJ, par) == [exc.as_problem()]


def test_t87h_overview():
    prj = _project("t87h")
    ids, samples, _ = _synthetic(T_rec=20.0, status={3: "below", 7: "hand"})
    _raised(S.StepRefused, lambda: DE.overview(prj, SUBJ), "Neuronal dynamics",
            "Processing, Detection: not run", FIRST)
    _STORE["win"][0].update(sub_center=np.array([5]), sub_members=np.array([[4, 5, 6]]),
                            window_bands=np.array([[0.0, 5.12], [5.12, 10.24]]))
    _process(prj, ("filt", "ref", "det"))
    _raised(S.StepRefused, lambda: DE.overview(prj, SUBJ), "Neuronal dynamics",
            "Processing, Subregions and windows: not run", FIRST)
    _process(prj, ("win",))
    before = _snapshot(prj.folder)
    o = DE.overview(prj, SUBJ)
    assert _snapshot(prj.folder) == before
    want = [0] * 200                                # a plain loop over the bins' edges
    for e in ids:
        for s in samples[e] / FS if e not in (3, 7) else ():
            want[next(i for i in range(200) if i * 0.1 <= s < (i + 1) * 0.1)] += 1
    _same(o["activity"], np.array(want, dtype=np.int64), "activity")
    win = _STORE["win"][0]
    for k, v in (("electrodes", win["electrodes"]), ("status", win["status"]),
                 ("window_bands", win["window_bands"])):
        _same(o[k], v, k)
    _same(o["subregions"]["center"], win["sub_center"], "center")
    _same(o["subregions"]["members"], win["sub_members"], "members")
    assert o["positions"] == _STORE["det"][1]["positions_um"] and o["T_rec"] == 20.0
    assert o["rec"] == SUBJ and o["activity_dt"] == 0.1
    assert {k: v["state"] for k, v in o["processing"].items()} == {"det": "done", "win": "done"}
    T.set_value(prj, "processing.extraction.mfr_threshold_hz", 0.2)
    o = DE.overview(prj, SUBJ)                      # stale: shown, and said so
    assert o["processing"]["win"]["state"] == "stale" and o["processing"]["det"]["state"] == "done"
    # floor(T_rec / 0.1) when the quotient is an integer up to rounding: the last 0.1 s is kept
    assert 1.2 / 0.1 < 12
    _, samples, _ = _synthetic(T_rec=1.2)
    _process(prj)
    got = DE.overview(prj, SUBJ)["activity"]
    assert got.shape == (12,) and got.sum() == sum(v.size for v in samples.values())
    _synthetic(T_rec=1.2, status={e: "below" for e in ids})     # no active electrode
    _process(prj)
    got = DE.overview(prj, SUBJ)["activity"]
    assert got.shape == (12,) and not got.any()


def test_t87j_other_layouts():
    prj = _project("t87j")
    _synthetic(T_rec=20.0)
    _process(prj)
    T.set_value(prj, "inference.span.end_s", 30)    # of Posteriors, for a longer recording
    assert DE.problems(prj, SUBJ) == []
    assert DE.run(prj, SUBJ, "rates")["summary"]["T_rec"] == 20.0
    DE.run(prj, SUBJ, "pca")
    assert _st(prj) == {"rates": "done", "pca": "done"}
    assert DE.overview(prj, SUBJ)["T_rec"] == 20.0
    # a span end beyond the recording is clipped at its end, not refused
    par = {"dynamics.span.start_s": 5, "dynamics.span.to_end": False, "dynamics.span.end_s": 25}
    assert DE.problems(prj, SUBJ, par) == []
    s = DE.run(prj, SUBJ, "rates", par)["summary"]
    assert (s["K"], s["t0"], s["t1"]) == (750, 5.0, 20.0), s


def test_t87i_layout():
    assert [(s.id, s.name, s.needs) for s in DE.LAYOUT.steps] == [
        ("rates", "Smoothed rates", _n("det", "win", "bursts")),
        ("pca", "PCA", (("dynamics", "rates"),))]
    keys = [k for s in DE.LAYOUT.steps for k in s.keys]
    assert sorted(keys) == sorted(T.keys("dynamics"))       # every key, once
    assert DE.LAYOUT.steps[1].keys == ("dynamics.pca.standardise", "dynamics.pca.n_components",
                                       "dynamics.pca.variance_fraction")
    fake = {(FAKE.LAYOUT.layout, s.id): (FAKE.LAYOUT.name, s.name) for s in FAKE.LAYOUT.steps}
    assert all(fake[k] == v for k, v in DE.LAYOUT.need_names.items())
    prj = _project("t87i")
    _synthetic()
    _process(prj)
    before, polls = _snapshot(prj.folder), []

    def cancel(after):
        del polls[:]

        def poll():
            polls.append(1)
            return len(polls) > after
        return poll
    for after in (0, 1, 2):                          # before, between the two parts, after
        _raised(Cancelled, lambda: DE.run(prj, SUBJ, "rates", cancel=cancel(after)), "Cancelled",
                "Smoothed rates: cancelled")
        assert _snapshot(prj.folder) == before
    seen = []
    r = DE.run(prj, SUBJ, "rates", progress=seen.append, cancel=lambda: False, route="hpc")
    assert r["route"] == "hpc" and set(r["inputs"]) == {"source"}
    assert set(r["needs"]) == {"processing:det", "processing:win", "processing:bursts"}
    assert [q["stage"] for q in seen] == ["Smoothed rates", "Network bursts", "Network bursts"]
    assert set(seen[0]) == set(PG.RECORD_KEYS)
    _raised(Cancelled, lambda: DE.run(prj, SUBJ, "pca", cancel=cancel(1)), "Cancelled",
            "PCA: cancelled")
    DE.run(prj, SUBJ, "pca", progress=seen.append)
    assert seen[-1]["operation"] == "PCA" and _st(prj) == {"rates": "done", "pca": "done"}


test_t87a_frame_reference = _faked(test_t87a_frame_reference)
test_t87b_equals_block83 = _faked(test_t87b_equals_block83)
test_t87c_active = _faked(test_t87c_active)
test_t87d_burst_need = _faked(test_t87d_burst_need)
test_t87e_staleness = _faked(test_t87e_staleness)
test_t87f_refusals = _faked(test_t87f_refusals)
test_t87g_problems = _faked(test_t87g_problems)
test_t87h_overview = _faked(test_t87h_overview)
test_t87i_layout = _faked(test_t87i_layout)
test_t87j_other_layouts = _faked(test_t87j_other_layouts)

CHECKS = [(f.__name__, f) for f in
          (test_t87a_frame_reference, test_t87b_equals_block83, test_t87c_active,
           test_t87d_burst_need, test_t87e_staleness, test_t87f_refusals, test_t87g_problems,
           test_t87h_overview, test_t87i_layout, test_t87j_other_layouts)]


def main():
    rows, bad, t0, only = [], 0, time.time(), set(sys.argv[1:])
    try:
        for name, fn in CHECKS:
            if only and name not in only:
                continue
            t1 = time.time()
            try:
                fn()
                rows.append((name, "PASS", "", time.time() - t1))
            except unittest.SkipTest as exc:
                rows.append((name, "SKIP", str(exc), time.time() - t1))
            except AssertionError:
                bad += 1
                rows.append((name, "FAIL", traceback.format_exc()[-3000:], time.time() - t1))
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
