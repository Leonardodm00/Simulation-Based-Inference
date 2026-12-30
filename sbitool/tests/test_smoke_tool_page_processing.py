#!/usr/bin/env python3
"""Smoke test of block 98: the Processing page (specs/SPEC.md block 98, checks T98*; section 0.5
of blocks 98 to 102).

The project is a real one: block 86's synthetic recordings (raw voltage of 8 channels, 4 s and
2.5 s; spike trains), and three made here: raw voltage with text for channel ids, in another order
than the ids'; raw voltage whose electrodes lie on no regular grid; spike trains of three spikes
each. The real engine writes the records, the real server carries them to the page. No tolerance
is used: numbers on the page equal the records' bit for bit.

Checks
    test_t98a_build      the committed page is what its sources give; no generator (the list of the
                         frame's own check), no illustrative recording outside the kit's palettes;
                         its tours have the frame's steps and targets
    test_t98b_frame      the frame regenerated from its scripts, and its own check on it
    test_t98c_contract   steps = the engine's LAYOUT; rows = config.params("processing") but the two
                         that no control has yet; before Detection the page's electrodes are the
                         metadata's channels: equal to the engine's electrode ids on every recording
    test_t98d_adapter    every value of the page against results.read, on raw voltage, on spike
                         trains, on trains too sparse for an interval CV; each with the arrays small,
                         in base64 and by reference; the voltage at three stages, whole and in part,
                         against processing.view; the threshold only while Detection is current; the
                         comparison with a bank against panels.compliance
    test_t98e_panels     every panel in the four layers and four views: before any step, after
                         Detection, after all; no regular grid; each array of the records away in turn
    test_t98f_problems   the engine's refusals and its advice as Problems, with the layout's fixes;
                         each fix removes its problem
    test_t98h_own        block G0: what is left out of one recording, from the frame's tools to the file, the run, the record
                         and the other recording; a refusal; what a result was computed with
    test_t98j_cluster    block G0: one stage's job written by the host, run by the job's own command, its results loaded
    test_t98i_kit        the kit's own checks (the seam, what pages need, the two views) on the page with its adapter's values
    test_t98g_browser    headless Chrome (processing_check.mjs): Settings and Results, stage by stage; the cluster, whose tasks
                         this suite runs with the job's own command

Run
    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 SBIX_CLONE=<clone> SBITOOL_TEST_LOCK=/tmp/heavy.lock \\
        python3 sbitool/tests/test_smoke_tool_page_processing.py [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then the full message of every failure. Exit 1
        if any check failed or errored. SBITOOL_PAGE_KEEP=<dir>: the browser's pictures are kept.

Not run here: a recording of real size through the engine (the drawing time is measured on
synthetic values of that size), the burst thresholds out of order (the server refuses that value in
its row; the frame's check has the fix), a real cluster, a browser other than Chrome.

Pure ASCII, LF only.
"""

import datetime
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import unittest
import unittest.mock as mock

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np  # noqa: E402

from sbitool import panels as PN  # noqa: E402
from sbitool import processing as PR  # noqa: E402
from sbitool import results as R  # noqa: E402
from sbitool import server as S  # noqa: E402
from sbitool import toolconfig as T  # noqa: E402
from sbitool.tests import test_smoke_tool_kithost as TK  # noqa: E402
from sbitool.tests import test_smoke_tool_processing as TP  # noqa: E402
from sbitool.tests import test_smoke_tool_web as TW  # noqa: E402
from sbitool.tests import test_smoke_tool_workbench as WT  # noqa: E402

WEB = os.path.join(_REPO, "sbitool", "web")
TESTS = os.path.join(WEB, "tests")
FRAMES = os.path.join(_REPO, "docs", "tool", "prototype", "frames")
FRAME = os.path.join(FRAMES, "processing")
KIT_CHECK = os.path.join(FRAMES, "shared", "kit", "kit_check.js")
PAGE = os.path.join(WEB, "pages", "processing.dc.html")
sys.path.insert(0, os.path.join(WEB, "pages", "src"))
import build_pages as BP  # noqa: E402

SEED = 20261223                 # every random number of this file derives from it
X, TOKEN = "processing.extraction.", "t98"
RAW, OTHER, TEXT, FREE, TRAINS, SPARSE = "batch1/rec_A", "batch1/rec_B", "more/text_ids", "more/no_grid", "trains/trains_C", "few/sparse"
B64_FORMS = (10 ** 9, S.B64_MAX, 1000)      # nothing by reference; as shipped; nearly all by reference
BANK = {"w_size": 0.02, "W": 32, "latent_spec": {"n_e": 3}, "provenance": {"extraction": {
    "gaussian_window_s": 0.04, "mfr_threshold_hz": 0.1, "rate_rule": "recorded, not applied"}}}
IDS = {"n": "n", "rate_hz": "rate", "isi_cv": "cv", "mean_isi_s": "meanIsi", "burst_rate_per_min": "burstRate",
       "burst_spike_fraction": "burstFrac", "burst_count": "burstCount"}
OWN, DROPPED, ALL_LIST = "processing.excluded_electrodes_by_recording", "processing.excluded_subregions_by_recording", "processing.excluded_electrodes"
LATER = {"raw_filter_order", "raw_reference_by",     # no control yet (the user's question U2)
         "excluded_electrodes"}                      # the project's one list: each recording has its own (block 107e, P1)
BROWSER_TIMEOUT_S = 1500
_TMP, _MORE = [], {}


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _need():
    if not shutil.which("node"):
        raise unittest.SkipTest("node is not installed")
    TP._need(True)


def _more():
    """The folder of this file's own recordings (built once)."""
    if _MORE:
        return _MORE["folder"]
    import probeinterface
    from spikeinterface.core import NumpyRecording, NumpySorting, NpzSortingExtractor
    folder, rng = _tmpdir("p98data"), np.random.default_rng(SEED)
    order = [3, 1, 0, 2, 7, 6, 4, 5]
    loose = WT.POS + np.array([[0, 0], [7, 3], [0, 11], [5, 5], [2, 9], [0, 0], [13, 1], [3, 3]], dtype=float)
    for name, ids, pos in (("text_ids", np.array([str(10 + k) for k in order]), WT.POS[order]),
                           ("no_grid", np.arange(WT.NC), loose)):
        rec = NumpyRecording([WT._signal(rng, int(2.5 * WT.FS))], sampling_frequency=WT.FS, channel_ids=ids)
        rec.set_channel_gains(0.5)
        rec.set_channel_offsets(0.0)
        probe = probeinterface.Probe(ndim=2, si_units="um")
        probe.set_contacts(positions=pos, shapes="circle", shape_params={"radius": 5})
        probe.set_device_channel_indices(np.arange(WT.NC))
        rec.set_probe(probe)
        rec.save(folder=os.path.join(folder, name), n_jobs=1, progress_bar=False, verbose=False)
    NpzSortingExtractor.write_sorting(NumpySorting.from_unit_dict(
        [{e: np.sort(rng.choice(np.arange(100, 29900), size=3, replace=False)).astype(np.int64) for e in range(8)}],
        sampling_frequency=WT.FS), os.path.join(folder, "sparse.npz"))
    _MORE["folder"] = folder
    return folder


def _project(tag, bank=BANK):
    prj = TP._project(tag, sources=(("batch1", "rec_[AB]"), ("trains", "trains_*")))
    prj.add_source("recordings", _more(), label="more", adapter="spikeinterface", pattern="[tn]*", options=TP.RAW_OPT)
    prj.add_source("recordings", _more(), label="few", adapter="spikeinterface", pattern="sparse*", options={
        "reader": "npz", "n_samples": WT.N_TRAINS, "positions_um": {str(e): [float(v) for v in WT.POS[e]] for e in range(8)}})
    if bank is not None:
        d = _tmpdir("bank")
        with open(os.path.join(d, "shard_000.json"), "w") as f:
            json.dump(bank, f)
        prj.add_source("simulations", d, label="bank_A")
    return prj


def _run(prj, subject, steps=TP.ORDER):
    for s in steps:
        PR.run(prj, subject, s)


def _node(prj, mode, subject=RAW, b64=S.B64_MAX, **more):
    """processing_adapt.test.mjs over a real socket: (what it wrote, its PASS lines)."""
    from sbitool.tests import test_smoke_tool_server_project as TS
    d = _tmpdir("node")
    cfg = dict({"mode": mode, "token": TS.TOKEN, "page": PAGE, "kitCheck": KIT_CHECK, "subject": subject,
                "out": os.path.join(d, "out.json")}, **more)
    with mock.patch.object(S, "B64_MAX", b64):
        c = TS._open(prj, cls=TS.Socket)
        try:
            cfg["port"] = c.port
            with open(os.path.join(d, "config.json"), "w") as f:
                json.dump(cfg, f)
            r = subprocess.run([shutil.which("node"), os.path.join(TESTS, "processing_adapt.test.mjs"),
                                os.path.join(d, "config.json")], capture_output=True, text=True, timeout=900)
        finally:
            c.app.extensions["sbitool"].desk.stop()
            c.close()
    good = [ln for ln in r.stdout.splitlines() if ln.startswith("PASS ")]
    assert r.returncode == 0 and good and "FAIL" not in r.stdout, "%s: exit %d\n%s\n%s" % (
        mode, r.returncode, r.stdout[-3000:], r.stderr[-3000:])
    with open(cfg["out"]) as f:
        return json.load(f), good


KIND = {"Float32Array": "<f4", "Float64Array": "<f8", "Int8Array": "|i1", "Int32Array": "<i4"}


def _bits(got, want, what, exact=None):
    """got ([class, hex]) holds want's values; exact: want's own bytes in this dtype."""
    a = np.frombuffer(bytes.fromhex(got[1]), dtype=KIND[got[0]])
    want = np.asarray(want)
    assert a.shape == (want.size,) and np.array_equal(a.astype(np.float64), want.ravel().astype(np.float64),
                                                      equal_nan=True), what
    if exact:
        assert a.astype(exact).tobytes() == want.astype(exact).tobytes(), what


def _nones(a):
    return [None if np.isnan(v) else v for v in np.asarray(a, dtype=np.float64).tolist()]


# ------------------------------------------------------------------ T98a
def test_t98a_build():
    text = BP.build("processing")
    with open(PAGE, encoding="utf8", newline="") as f:
        assert f.read() == text, "pages/processing.dc.html is not what its sources give: run build_pages.py processing"
    with mock.patch("builtins.print"):
        assert BP.main(["--check", "processing"]) == 0
    assert "@illustrative" not in text and ".dc.html" not in text
    gone = TK._no_generator(text)
    lines = [ln[:40] for ln in text.splitlines() if "culture_0" in ln]
    assert all(ln.startswith(("var KIT_COLORS", "var KIT_PALS")) for ln in lines), lines
    with open(os.path.join(FRAME, "processing.tours.json")) as f, \
            open(os.path.join(WEB, "pages", "src", "processing", "tours.json")) as g:
        frame, page = json.load(f), json.load(g)
    steps = [[(t["id"], q["target"], q["title"], q.get("action"), q.get("expect")) for q in t["steps"]] for t in frame["tours"]]
    # the frame's steps, but that no tour of the page changes the project's settings (block G0b): the step that discards a
    # subregion only shows its tool, and none chooses the cluster or a layer, which the page would save
    writes = [("exclude", "tool-trace-drop-region", "Discard it", "dropRegion", "dropped")]
    want = [[(x[:3] + (None, None)) if x in writes else x for x in t] for t in steps]
    assert want != steps and want == [[(t["id"], q["target"], q["title"], q.get("action"), q.get("expect")) for q in t["steps"]] for t in page["tours"]]
    every = [q for t in page["tours"] for q in t["steps"]]
    assert {q.get("action") for q in every} == {None, "runPre", "runAn", "pickRegion"}, "an action that is not known to leave the settings alone"
    assert {k for q in every for k in q.get("open") or {}} <= {"phase", "preset", "param"}
    assert "culture" not in json.dumps(page) and "the frame" not in json.dumps(page) and "in this frame its ports" not in text
    print("[T98a] %d bytes; none of %d generators' names; %d tours" % (len(text), len(gone), len(steps)))


# ------------------------------------------------------------------ T98b
def test_t98b_frame():
    if not shutil.which("node"):
        raise unittest.SkipTest("node is not installed")
    data = os.path.join(TK.BUILT, "proc", "data", "proc_data.json")
    if not os.path.isfile(data):
        raise unittest.SkipTest("no %s (proc_data.py writes it)" % data)
    out = _tmpdir("frame")
    os.makedirs(os.path.join(out, "data"))
    shutil.copy(data, os.path.join(out, "data"))
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    for cmd in ([sys.executable, "gen_proc.py", out],
                TW._heavy(["node", "--max-old-space-size=3000", "proc_check.js", os.path.join(out, "Processing.dc.html")])):
        r = subprocess.run(cmd, cwd=FRAME, capture_output=True, text=True, env=env, timeout=None if len(cmd) > 3 else 600)
        assert r.returncode == 0, "%s\n%s\n%s" % (cmd, r.stdout[-2000:], r.stderr[-2000:])
    assert re.search(r"ALL PASS (\d+) of \1 checks", r.stdout), r.stdout[-500:]
    print("[T98b] %s" % r.stdout.strip().splitlines()[-1])


# ------------------------------------------------------------------ T98c
def test_t98c_contract():
    _need()
    prj, told = _project("t98c"), {}
    for subject in (RAW, TEXT, TRAINS):
        o, _g = _node(prj, "values", subject)
        assert o["errors"] == [], o["errors"]       # a row without a control is no error: rows, below
        PR.run(prj, subject, "filt")
        PR.run(prj, subject, "ref")
        PR.run(prj, subject, "det")
        det = PR.read(prj, subject, "det")
        ids = det["arrays"]["electrodes"].tolist()
        assert o["rec"]["T"] == det["summary"]["T_rec_s"] and o["rec"]["fs"] == det["summary"]["fs_hz"] \
            and o["rec"]["kind"] == det["summary"]["kind"], o["rec"]
        if subject == TRAINS:       # its electrodes are known after Detection, and it says so
            assert o["rec"]["ids"] is None and "not been read" in o["state"]["raster"]["none"], o["state"]["raster"]
        else:
            assert o["rec"]["ids"] == ids, (subject, o["rec"]["ids"], ids)
            assert o["state"]["probe"]["none"] == "The electrodes\u2019 places are known after Detection.", o["state"]["probe"]
        told[subject] = o["rec"]["ids"]
        assert o["activity"] is None and len([q for q in o["meta"] if q.get("head")]) >= 2, o["meta"][:4]
    assert [(s["id"], s["name"], s["needs"]) for s in o["steps"]] == [
        (s.id, s.name, [n for lay, n in s.needs if lay == "processing"]) for s in PR.STEPS], o["steps"]
    rows = {q["key"]: q["id"] for q in T.params_for_kit("processing")}
    assert (rows[OWN], rows[DROPPED]) == ("excluded_here", "dropped_here")
    assert {q["key"]: q["id"] for q in o["rows"]} == rows and o["model"] is None
    assert {q["id"] for q in o["rows"] if q["name"] == q["key"]} == LATER
    assert o["subjects"] == [{"id": r["subject"], "name": r["name"], "batch": r["label"]} for r in prj.recordings()]
    print("[T98c] 8 steps, %d rows; electrode ids from the metadata: %s" % (len(rows), told))


# ------------------------------------------------------------------ T98d
def _same_values(prj, subject, o):
    rec = {s: R.read(prj, "processing", subject, s) for s in TP.ORDER}
    V, D = o["results"], o["rec"]
    for s in TP.ORDER:
        assert V[s]["digest"] == R.digest(prj, "processing", subject, s) and V[s]["rec"] == subject, s
    q, a = rec["filt"]["summary"], rec["ref"]["summary"]
    assert (V["filt"]["band"], V["filt"]["order"], V["filt"]["given"]) == (q["band"], q["filter_order"], q["given"])
    assert (V["ref"]["operator"], V["ref"]["by"], V["ref"]["given"]) == (a["operator"], a["by"], a["given"])
    q, a = rec["det"]["summary"], rec["det"]["arrays"]
    ids, at = a["electrodes"].tolist(), 0
    assert (D["T"], D["fs"], D["ids"], D["kind"]) == (q["T_rec_s"], q["fs_hz"], ids, q["kind"])
    assert D["place"] == {str(k): v for k, v in q["grid"]["cell"].items()} and D["pitch_um"] == q["grid"]["pitch_um"]
    assert V["det"]["counts"] == a["counts"].tolist() and V["det"]["sweepSamples"] == q["sweep_samples"]
    for e, n in zip(ids, a["counts"]):
        _bits(V["det"]["trains"][str(e)], a["samples"][at:at + n], "the spikes of %d" % e)
        at += n
    assert (D["trains"] is None) == (q["kind"] == "raw")
    w = np.floor(a["samples"] / q["fs_hz"] / 0.25).astype(int)
    n = int(np.ceil(q["T_rec_s"] / 0.25))
    assert o["activity"] == np.bincount(np.minimum(w, n - 1), minlength=n).tolist()
    q, a, W = rec["win"]["summary"], rec["win"]["arrays"], V["win"]
    assert D["rate"] == {str(e): v for e, v in zip(ids, a["rate_hz"].tolist())}
    assert W["status"] == {str(e): PN.STATUSES[k] for e, k in zip(ids, a["status"])}
    assert [s["members"] for s in W["subs"]] == a["sub_members"].tolist() and [s["center"] for s in W["subs"]] == a["sub_center"].tolist()
    assert (W["none"], W["K"], W["dt"], W["W"], W["starts"]) == (q["n_none"], q["K"], q["dt_s"], q["W"], a["window_start"].tolist())
    for got, x in zip(W["traces"], a["traces"]):
        _bits(got, x, "a trace", "<f4")
    a, V1 = rec["rates"]["arrays"], V["rates"]["per"]
    for s in PR.RATE_STATS:
        assert [V1[str(e)][IDS[s]] for e in ids] == _nones(a[s]), s
    a = rec["bursts"]["arrays"]
    assert [x for e in ids for x in V["bursts"]["per"][str(e)]] == a["burst_times"].reshape(-1, 2).tolist()
    assert [len(V["bursts"]["per"][str(e)]) for e in ids] == a["burst_counts"].tolist() and V["bursts"]["total"] == rec["bursts"]["summary"]["total"]
    for s, k in (("burst_rate_per_min", "burstRate"), ("burst_spike_fraction", "burstFrac"), ("burst_counts", "burstCount")):
        assert [V["bursts"]["stats"][str(e)][k] for e in ids] == _nones(a[s]), s
    q, a, undefined = rec["stats"]["summary"], rec["stats"]["arrays"], 0
    for j, s in enumerate(PR.STATS):
        g = V["stats"]["per"][IDS[s]]
        want = [{"e": int(e), "v": v} for e, v in zip(a["ok_electrodes"], a["values"][j].tolist()) if v == v]
        assert g["pts"] == want and g["n"] == len(want) and g["box"] == q["box"][s], s
        undefined += g["box"] is None
    q, a = rec["hist"]["summary"], rec["hist"]["arrays"]
    assert V["hist"]["rule"] == q["rule"]
    for s in PR.STATS:
        g, p = V["hist"]["per"][IDS[s]], q["per"][s]
        if p["n"] == 0:
            assert g == {"n": 0}, g
            continue
        assert (g["counts"], g["edges"], g["n"], g["w"], g["med"]) == (a["counts_" + s].tolist(), a["edges_" + s].tolist(), p["n"], p["w"], p["med"]), s
        assert g["kde"] == (None if p["kde_h"] is None else {"x": a["kde_x_" + s].tolist(), "y": a["kde_y_" + s].tolist(), "h": p["kde_h"]}), s
    return undefined


def _same_view(prj, subject, v, first=False):
    q = v["args"]
    w = PR.view(prj, subject, q["t0"], q["t1"], q["n_px"], electrodes=q["electrodes"], stage=q["stage"])
    g = v["value"]
    assert (v["waited"] or first) and not v["wait"] and not v["none"] and v["drawn"], (v["waited"], v["wait"], v["none"])
    assert g["electrodes"] == list(w["electrodes"]) == q["electrodes"] and g["unit"] == w["unit"], q
    for k in ("min", "max"):
        assert np.array_equal(np.array([np.frombuffer(bytes.fromhex(x[1]), KIND[x[0]]) for x in g[k]], dtype=np.float64),
                              w[k].astype(np.float64)), (k, q)
    for k, e in (("noise", "noise_level"), ("thr", "threshold")):
        assert g[k] == (None if w[e] is None else {str(i): x for i, x in w[e].items()}), (k, g[k], w[e])
    assert v["hits"] == ["e%d" % e for e in q["electrodes"]]
    assert ("detection threshold" in v["legend"]) == (w["threshold"] is not None), v["legend"]
    return w["threshold"] is not None


def test_t98d_adapter():
    _need()
    prj, told = _project("t98d"), []
    T.set_value(prj, "processing.histograms.kde_factor", 0.5)
    for subject in (RAW, TRAINS, SPARSE):
        if subject == SPARSE:           # three spikes an electrode: a rate, no interval CV
            T.set_value(prj, X + "mfr_threshold_hz", 0)
        _run(prj, subject)
        for b64 in B64_FORMS:
            o, _g = _node(prj, "values", subject, b64)
            assert o["errors"] == [], o["errors"]
            undefined = _same_values(prj, subject, o)
        assert all(v["drawn"] and v["none"] is None for k, v in o["state"].items()), o["state"]
        assert (undefined, subject) in ((0, RAW), (0, TRAINS), (1, SPARSE)), (undefined, subject)
        told.append("%s: %d statistics on no electrode" % (subject, undefined))
    T.reset(prj, X + "mfr_threshold_hz")
    # the voltage: three stages, the whole recording and a part, some electrodes and one, in the three forms
    views = [{"time": t, "stage": s, "sel": e} for t, e in (((0, 4), None), ((1.013, 1.4), [6, 2]), ((3.9, 4), [5]))
             for s in ("raw", "filtered", "referenced")]
    for b64 in B64_FORMS:
        o, _g = _node(prj, "values", RAW, b64, views=views)
        lines = [_same_view(prj, RAW, v, i == 0) for i, v in enumerate(o["views"])]      # the first is there when the page opens
        assert lines == [False, False, True] * 3, lines                 # only at the end of the chain
    # Detection not current (its threshold changed): the same voltage, no line; its own spikes stay
    T.set_value(prj, X + "detection.detect_threshold", 7)
    o, _g = _node(prj, "values", RAW, views=views[2:3])
    assert not _same_view(prj, RAW, o["views"][0]) and o["results"]["det"]["thr"] == 5.0
    T.reset(prj, X + "detection.detect_threshold")
    # the comparison with the bank: the engine's own, its label added
    want = PR.compliance(prj, RAW)
    want["label"] = want["source"]
    assert o["compliance"] == want and want["state"] == "known" and want["ok"] and want["label"] == "bank_A", o["compliance"]
    assert o["state"]["checks"]["hits"] == ["c:" + r["name"] for r in want["rows"]] and len(want["rows"]) == 6
    print("[T98d] 3 forms of transport each: %s; %d voltages bit for bit; %s" % ("; ".join(told), 3 * len(views) + 1, want["rows"][-1]))


# ------------------------------------------------------------------ T98e
def test_t98e_panels():
    _need()
    prj, said = _project("t98e", bank=None), {}

    def every(tag, subject=RAW, b64=1000):
        o, lines = _node(prj, "panels", subject, b64)
        said[tag] = [ln.split(": ", 1)[1] for ln in lines]
        return o
    o = every("before any step")
    assert o["raster"][0] and o["raster"][2] == "notrun" and "places are known" in o["probe"][1], o
    assert o["checks"][1] == "There are no simulated data to compare with." and all(not o[k][0] for k in ("trace", "map", "stats", "well")), o
    _run(prj, RAW, TP.ORDER[:3])
    o = every("after Detection")
    assert o["probe"][0] and o["raster"][0] and not o["map"][0], o
    _run(prj, RAW, TP.ORDER[3:])
    o = every("after every step")
    assert all(o[k][0] and o[k][1] is None for k in ("probe", "raster", "trace", "map", "stats", "well")), o
    _run(prj, SPARSE, TP.ORDER[:3])
    every("sparse trains, after Detection", SPARSE)
    # positions that are no lattice: the engine refuses the recording at the first step, and the page says so
    try:
        PR.run(prj, FREE, "filt")
        raise AssertionError("Filtering accepted a recording without a grid")
    except PR.ProcessingRefused as exc:
        why = exc.line
    o, _g = _node(prj, "values", FREE)
    assert why.endswith("um)") and "not a lattice" in why and [q[1:] for q in o["problems"]] == [[why, "refuse"]], (why, o["problems"])
    said["no lattice"] = (o["problems"][0][0], o["state"]["probe"]["none"], o["state"]["raster"]["none"])
    print("[T98e] %s" % said)


# ------------------------------------------------------------------ T98f
def test_t98f_problems():
    _need()
    prj = _project("t98f")
    _run(prj, RAW, TP.ORDER[:3])
    n, sweep, w = X + "n_subsets", X + "detection.exclude_sweep_ms", "processing.windows.window_bins"
    cases = [("The subregions cannot be formed", {n: 9}, {n: 2}), ("The dead time is under one sample", {sweep: 0.05}, {sweep: 1}),
             ("No window fits the recording", {w: 1024}, {w: 32}),
             ("The windows differ from the simulated data", {w: 48, X + "w_size_s": 0.03}, {w: 32, X + "w_size_s": 0.02})]
    out, lines = _node(prj, "problems", problems=[{"name": k, "set": s, "back": b} for k, s, b in cases])
    for (name, cfg, _b), q in zip(cases, out):
        p = [x for x in PR.problems(prj, RAW, cfg) if x["name"] == name][0]
        assert (q["line"], q["what"], q["id"]) == (p["line"], p["what"], "%s:%s" % (name, p["key"])), (q, p)
        assert q["severity"] == ("refuse" if p["severity"] == "refuse" else "advice") and q["why"], q
    c = out[3]["compliance"]
    assert c["state"] == "known" and not c["ok"] and [r["name"] for r in c["rows"] if r["outcome"] == "differs"] == ["w_size_s", "W"]
    assert out[3]["checks"] == [True, ["c:" + r["name"] for r in c["rows"]], "flag"], out[3]["checks"]
    print("[T98f] %s" % "; ".join(ln.split(": ", 1)[1] for ln in lines))


# ------------------------------------------------------------------ T98j
def _cluster_file(prj, hold):
    """The project's cluster (this computer's folders), and what stands in for it: once the driver has written the folder of a
    job into hold/job, every task of it is run by the job's own command (`steps task`), then hold/job-done says so."""
    from sbitool import jobs as J
    J.save_cluster(prj, {
        "schema": J.CLUSTER_SCHEMA, "name": "here", "sbi_dir": _REPO, "sbix_dir": os.environ.get("SBIX_CLONE"), "env": "sbi_env",
        "queue": "q", "max_running": 2, "roadmap_stage": None,
        "resources": {k: {"ncpus": 2, "mem": "4gb", "walltime": "01:00:00", "rounds": 1} for k in J.KINDS},
        "paths": {"model": None, "simulations": {}, "recordings": {"batch1": TP._data(), "trains": TP._data(), "more": _more(), "few": _more()}}})
    said = []

    def run():
        while not os.path.exists(os.path.join(hold, "job")):
            if os.path.exists(os.path.join(hold, "stop")):
                return
            time.sleep(0.1)
        time.sleep(0.2)
        with open(os.path.join(hold, "job")) as f:
            folder = f.read().strip()
        plan = J.read_plan(folder)
        for st in plan["stages"]:
            for k in range(len(st["tasks"])):
                r = subprocess.run([sys.executable, "-m", "sbitool", "steps", "task", "--job", folder, "--stage", st["name"], "--task", str(k)],
                                   cwd=_REPO, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
                said.append((st["name"], r.returncode, (r.stdout + r.stderr)[-1500:]))
        said.append(plan)
        with open(os.path.join(hold, "job-done"), "w"):
            pass
    t = threading.Thread(target=run)
    t.start()
    return t, said


def test_t98j_cluster():
    """Block G0, point 3: one stage for the cluster, through the page's host and the real server: written, every task of it run
    by the job's own command, loaded (the kit's own buttons for it: T98g)."""
    _need()
    if not os.environ.get("SBIX_CLONE"):
        raise unittest.SkipTest("SBIX_CLONE is not set")
    prj, hold, an = _project("t98j"), _tmpdir("cluster"), list(TP.ORDER[4:])
    _run(prj, RAW, TP.ORDER[:4])
    t, said = _cluster_file(prj, hold)
    try:
        o, lines = _node(prj, "cluster", RAW, steps=an, hold=hold)
    finally:
        with open(os.path.join(hold, "stop"), "w"):
            pass
        t.join(300)
    plan = said[-1]
    assert [x[1] for x in said[:-1]] == [0] * (len(said) - 1) and len(said) > 2, said[:-1]
    assert (plan["layout"], plan["subjects"], plan["steps"], plan["id"]) == ("processing", [RAW], an, o["job"]["id"]), plan
    assert set(o["states"].values()) == {"done"} and sorted(o["has"]) == sorted(TP.ORDER) and o["line"] == "", o
    for k in TP.ORDER:
        rec = R.read(prj, "processing", RAW, k)
        assert o["ran"][k] == [rec["route"], _utc_ms(rec)] and rec["route"] == ("hpc" if k in an else "local"), (k, o["ran"][k])
    assert "from a job on the cluster" in o["stage"] and "on this computer" in o["withs"][0], o
    print("[T98j] %s: %d tasks" % (lines[0], len(said) - 1))


# ------------------------------------------------------------------ T98h
def _utc_ms(record):
    t = datetime.datetime.strptime(record["timing"]["finished_utc"], "%Y-%m-%dT%H:%M:%SZ")
    return int(t.replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)


def test_t98h_own():
    """Block G0, points 4 to 6, on the real server: what is left out of ONE recording."""
    _need()
    prj, other = _project("t98h", bank=None), OTHER
    T.set_value(prj, OWN, {other: [6]})
    for subject in (RAW, other):
        _run(prj, subject)
    before = {s: R.read(prj, "processing", RAW, s) for s in TP.ORDER}
    o, lines = _node(prj, "own", RAW, other=other, electrode=int(before["win"]["arrays"]["sub_members"][0][1]))
    # computed with: the record's own values, place and end
    ids = {q["key"]: q["id"] for q in T.params_for_kit("processing")}
    for s, rec in before.items():
        want = {ids[k]: v for k, v in rec["params"].items() if k != ALL_LIST and ids.get(k)}
        got = {k: v for k, v in o["ran"][s]["params"].items() }
        assert (o["ran"][s]["at"], o["ran"][s]["route"]) == (_utc_ms(rec), "local"), (s, o["ran"][s])
        assert {k: got[k] for k in want if want[k] is not None} == {k: v for k, v in want.items() if v is not None}, (s, got, want)
    e = int(before["win"]["arrays"]["sub_members"][0][1])
    assert o["opened"] == [] and o["file1"] == {other: [6], RAW: [e]}, o["file1"]
    # out of date: what rests on the partition, of this recording alone; the bar says which setting
    assert o["states1"] == {k: "done" if k in ("filt", "ref", "det") else "stale" for k in TP.ORDER}, o["states1"]
    assert "1 setting changed" in o["bar"][0] and o["reasons"] and "-1" in o["line"], (o["bar"], o["reasons"], o["line"])
    # run again: the engine's record, its own time
    rec = R.read(prj, "processing", RAW, "win")
    assert o["ranSteps"] == ["win"] and o["fail"] == {} and o["states2"]["win"] == "done" and o["at"] == _utc_ms(rec), (o["states2"], o["ranSteps"], o["fail"], o["at"], _utc_ms(rec))
    assert o["status"][str(e)] == "hand" and [k for k, v in o["status"].items() if v == "hand"] == [str(e)], o["status"]
    assert o["subs"] == [[int(c), m] for c, m in zip(rec["arrays"]["sub_center"], rec["arrays"]["sub_members"].tolist())]
    assert e not in o["subs"][0][1] and o["given"] == [rec["summary"]["dropped"], rec["summary"]["drop_absent"]] == [[], []]
    # a subregion: its electrodes join this recording's list
    d, two = o["drop"], o["subs"]           # S1 discarded, by its centre: S2 keeps its number, colour, electrodes and trace
    rec2 = R.read(prj, "processing", RAW, "win")
    assert rec2["arrays"]["sub_center"].tolist() == [c for c, _m in two] and len(two) == 2 and two[0][0] in two[0][1], two
    assert d["file"] == {RAW: [two[0][0]]} and d["states"] == o["states1"] and d["bar"] == "1 setting changed", d
    a = d["after"]
    assert (a["subs"], a["n"], a["dropped"]) == ([two[1]], 1, [two[0][0]]) and a["legend"] == [d["legend"][1]] and d["legend"][1][0] == "S2" and a["hits"] == ["r2"], a
    assert [set(m) for m, _n in a["regions"]] == [set(m) for m, _n in d["regions"]] and [n for _m, n in a["regions"]] == ["discarded", None], a["regions"]
    _bits(a["traces"][0], rec2["arrays"]["traces"][1], "the trace of S2", "<f4")
    assert d["back"] == {"legend": d["legend"], "subs": two} and rec2["summary"]["dropped"] == [], d["back"]
    assert o["list2"] == sorted([e] + o["subs"][0][1]) and o["file2"] == {other: [6], RAW: o["list2"]}, o["file2"]
    # the other recording: its own list, its steps untouched by all this; emptied, it leaves the file
    q = o["other"]
    assert (q["list"], q["own"], set(q["states"].values())) == ([6], [6], {"done"}) and q["after"] == [[], False], q
    assert o["file3"] == {RAW: o["list2"]} and o["back"] == o["list2"] and o["file4"] == {} and T.stored(prj).get(OWN) in (None, {})
    print("[T98h] %s" % "; ".join(ln.split("processing/", 1)[1] for ln in lines))


def test_t98i_kit():
    """The kit's own checks of the seam and of the two views (block G0, point 8) on the real page, with its adapter's values."""
    _need()
    prj = _project("t98i")
    _run(prj, RAW)
    rec, _g = _node(prj, "record")
    d = _tmpdir("kit")
    with open(os.path.join(d, "recorded.json"), "w") as f:
        json.dump(rec, f)
    r = subprocess.run(TW._heavy([shutil.which("node"), os.path.join(TESTS, "host_kit_check.mjs"), PAGE, f.name, KIT_CHECK]),
                       capture_output=True, text=True)
    m = re.search(r"host (\d+), pageNeeds (\d+), views (\d+)\nALL PASS (\d+) of \4 checks", r.stdout)
    assert r.returncode == 0 and m and int(m.group(3)) > 500, r.stdout[-3000:] + r.stderr[-2000:]
    print("[T98i] %s" % m.group(0).replace("\n", "; "))


# ------------------------------------------------------------------ T98g
def _unbuilt(m):
    """The 404 of another layout's page that this checkout does not have yet."""
    name = str(m.get("url") or "").rsplit("/web/pages/", 1)
    return "status of 404" in m["text"] and len(name) == 2 and name[1].endswith(".dc.html") and not name[1].startswith("processing") \
        and not os.path.exists(os.path.join(WEB, "pages", name[1]))


def test_t98g_browser():
    _need()
    if not TW._chrome():
        raise unittest.SkipTest("no Chrome or Chromium found (set SBITOOL_CHROME)")
    if not TW._puppeteer_dir():
        raise unittest.SkipTest("puppeteer-core not found (SBITOOL_WEB_NODE_MODULES)")
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    prj, work = _project("t98g"), _tmpdir("browser")
    shots = os.environ.get("SBITOOL_PAGE_KEEP") or os.path.join(work, "shots")
    hold = os.path.join(work, "cluster")
    for d in (shots, os.path.join(work, "profile"), hold):
        os.makedirs(d, exist_ok=True)
    cluster, said = _cluster_file(prj, hold)
    write = T.set_value

    def refusing(project, key, *a, **k):            # the next write that the driver wants refused (hold/refuse)
        f = os.path.join(hold, "refuse")
        if os.path.exists(f):
            os.remove(f)
            raise T.ConfigRefused("Configuration", "refused, as the driver asked", "Nothing was written.", key=key)
        return write(project, key, *a, **k)
    app = S.create_app({}, TOKEN, project=prj)
    server, base = S.serve(app, "127.0.0.1", 0)
    th = threading.Thread(target=server.serve_forever)
    th.start()
    audit = os.path.join(_REPO, "docs", "tool", "prototype", "render", "audit.js")
    with open(os.path.join(WEB, "pages", "src", "processing", "tours.json")) as f:
        tours = [[t["id"], [q["target"] for q in t["steps"]]] for t in json.load(f)["tours"]]
    cfg = {"base": base, "token": TOKEN, "outdir": shots, "out": os.path.join(shots, "observed.json"), "chrome": TW._chrome(),
           "userDataDir": os.path.join(work, "profile"), "puppeteerDir": TW._puppeteer_dir(), "subject": RAW, "trains": TRAINS,
           "other": OTHER, "cluster": hold, "free": FREE, "tours": tours, "audit": audit if os.path.isfile(audit) else None}
    path = os.path.join(work, "config.json")
    with open(path, "w") as f:
        json.dump(cfg, f)
    try:
        with mock.patch.object(S, "B64_MAX", 1000), mock.patch.object(T, "set_value", refusing):
            r = subprocess.run(TW._heavy([shutil.which("node"), os.path.join(TESTS, "processing_check.mjs"), path]),
                               capture_output=True, text=True, timeout=None if os.environ.get("SBITOOL_TEST_LOCK") else BROWSER_TIMEOUT_S)
    finally:
        with open(os.path.join(hold, "stop"), "w"):
            pass
        app.extensions["sbitool"].desk.stop()
        server.shutdown()
        server.server_close()
        th.join(30)
        cluster.join(120)
    assert os.path.exists(cfg["out"]), "the driver wrote nothing: %s" % r.stderr[-3000:]
    with open(cfg["out"]) as f:
        obs = json.load(f)
    assert r.returncode == 0 and "error" not in obs, "%s\nconsole: %s\n%s" % (obs.get("error"), obs["console"][-8:], obs.get("appErrors"))
    s = obs["steps"]
    # a new project: Settings, the second stage locked
    q = s["opened"]
    assert (q["hash"], q["view"], q["errors"]) == ("#/processing", "settings", []) and q["pre"] == {
        "state": "Not run", "locked": False, "main": "Run preprocessing"} and q["an"]["locked"] and "Preprocessing" in q["an"]["state"], q
    # before a run: the first electrodes' voltage, the engine's; the probe says what it waits for
    b = s["bare"]
    assert b["at"] == {"hash": "#/processing/results", "view": "results"} and b["view"]["electrodes"] == list(range(8)) and b["view"]["thr"] is None, b
    w = PR.view(prj, RAW, b["view"]["t0"], b["view"]["t1"], b["view"]["n_px"], stage="raw")
    assert b["view"]["min0"] == w["min"][0].tolist() and "places are known after Detection" in b["probe"], b["probe"][-600:]
    q = s["set"]
    assert q["row"]["value"] == "6" and q["row"]["err"] is None and q["file"][X + "detection.detect_threshold"] == 6, q
    # the first stage: its steps alone; its results, and the way on
    q = s["pre"]
    assert q["ran"] == dict.fromkeys(("filt", "ref", "det", "win"), "done") and q["pre"]["main"] == "Open the results" \
        and q["an"] == {"state": "Not run", "locked": False, "main": "Run analysis"}, q
    q = s["check"]
    assert (q["hash"], q["view"]) == ("#/processing/results", "results") and q["bar"]["tour"] == "guide-line" \
        and "Go to Analysis" in q["bar"]["buttons"] and "omputed" in q["withs"][0] and "Not run" in q["withs"][1], q
    # results looked at stay so: the next stage is the filled button, after a reload and after another page; their time is the record's
    q = s["seen"]
    assert q["before"] == q["reloaded"] == q["back"] == ["run-an"] and re.match(r"Preprocessing: Computed today at \d\d:\d\d, on this computer", q["withs"][0]), q
    # left out on the pictures: out of date at once, the engine's partition after the run, of this recording alone
    q, one = s["out"], s["out"]["one"]
    e = q["electrode"]
    assert e["file"] == {RAW: [one[0]]} and e["bar"]["tour"] == "changed-bar" and e["bar"]["text"] == "1 setting changed" \
        and "Put the settings back" in e["bar"]["buttons"] and "1 added" in e["list"] and e["stage"]["main"] == "Run again", e
    w = q["after"]["win"]
    assert w["status"][str(one[0])] == "hand" and one[0] not in w["subs"][0][1] and len(w["subs"]) == 1 and (
        q["after"]["bar"] is None or q["after"]["bar"]["tour"] == "guide-line"), q["after"]
    e = q["region"]
    assert e["file"] == {RAW: e["all"]} and e["bar"]["tour"] == "changed-bar" and sorted(
        int(k) for k, v in e["win"]["status"].items() if v == "hand") == e["all"] and not set(e["win"]["subs"][0][1]) & set(e["all"]), e
    assert q["other"]["list"] == [] and q["other"]["file"] == {RAW: e["all"], OTHER: [7]} and q["other"]["stage"]["main"] == "Run preprocessing", q["other"]
    assert q["back"]["list"] == e["all"] and q["back"]["states"]["win"] == "done" and q["cleared"] == {OTHER: [7]}, (q["back"], q["cleared"])
    # a subregion discarded: nothing of it is left, no other is formed, the other keeps its number, colour, electrodes, trace
    q = s["drop"]
    one, two, only = q["first"]["subs"][0], q["first"]["subs"][1], q["after"]
    assert q["file"] == {RAW: [one[0]]} and q["bar"]["tour"] == "changed-bar" and q["bar"]["text"] == "1 setting changed" and q["stage"]["main"] == "Run again", q["bar"]
    assert [x[0] for x in q["first"]["legend"]] == ["S1", "S2"] and only["subs"] == [two] and only["n"] == 1 and only["legend"] == [q["first"]["legend"][1]], only["legend"]
    assert only["dropped"] == [one[0]] == q["record"]["dropped"] and only["second"] == q["first"]["second"] and q["record"]["C"] == 1, q["record"]
    assert q["barBack"]["tour"] == "changed-bar" and {k: v for k, v in q["back"].items() if k != "digest"} == {k: v for k, v in q["first"].items() if k != "digest"}, q["back"]["subs"]
    # a write refused in Results
    q = s["refused"]
    assert q["bar"]["tour"] == "refused-bar" and "refused, as the driver asked" in q["bar"]["text"] and "Close" in q["bar"]["buttons"], q["bar"]
    assert q["list"] == [] and q["file"] == {OTHER: [7]} and q["states"]["win"] == "done" and (q["after"] is None or q["after"]["tour"] == "guide-line"), q
    # the same view after a reload
    assert (s["analysis"]["hash"], s["analysis"]["view"]) == (s["reloadedAt"]["hash"], s["reloadedAt"]["view"]) == ("#/processing/results", "results")
    assert all(re.search(r": Computed today at \d\d:\d\d, on this computer", x) for x in s["reloadedAt"]["withs"]), s["reloadedAt"]
    # every local step from the Run button; what the page holds is the records'
    q = s["ran"]
    win, rates, hist = (R.read(prj, "processing", RAW, k) for k in ("win", "rates", "hist"))
    assert set(s["states"].values()) == {"done"} and len(s["states"]) == 8
    assert q["rate"] == {str(e): v for e, v in zip(win["arrays"]["electrodes"].tolist(), rates["arrays"]["rate_hz"].tolist())}
    assert q["traces0"] == win["arrays"]["traces"][0].tolist() and q["edges"] == hist["arrays"]["edges_rate_hz"].tolist()
    assert "electrodes are analysed" in q["info"], q["info"]
    assert s["reloaded"] == q | {"info": None}, "another content after a reload"
    # the traces follow the navigator: the last picture stays, said to wait, then the new window's
    m = s["moved"]
    assert m["during"]["wait"] and m["during"]["drawn"] == [m["before"]["t0"], m["before"]["t1"]] and m["during"]["busy"], m["during"]
    v = m["after"]
    w = PR.view(prj, RAW, v["t0"], v["t1"], v["n_px"], electrodes=v["electrodes"], stage="referenced")
    assert (v["t0"], v["t1"], v["stage"]) == (1, 2, "referenced") and v["min0"] == w["min"][0].tolist() and v["thr"] == {
        str(e): x for e, x in w["threshold"].items()}, v
    # one parameter: exactly the steps that rest on it
    assert s["stale"] == {k: "done" if k in ("filt", "ref") else "stale" for k in TP.ORDER} and s["staleThr"] is None, (s["stale"], s["staleThr"])
    assert s["staleBar"]["text"] == "1 setting changed" and s["putBack"] == {"bar": None, "value": 5}, (s["staleBar"], s["putBack"])
    assert s["bin"] == {k: "stale" if k == "hist" else "done" for k in TP.ORDER}, s["bin"]
    # a refusal, its fix clicked
    f = s["fixed"]
    assert f["text"] and "of 9 subregions of 3 electrodes" in f["text"] and f["disabled"] and f["stored"] == 2 and not f["left"], f
    # the bank known to the page
    assert s["bank"]["rows"] == [[r["name"], r["outcome"]] for r in PR.compliance(prj, RAW)["rows"]] and "bank_A" in s["bank"]["status"], s["bank"]
    # the cluster: one stage's job, written, run by its own command, loaded; the filled button is the driver's `main`
    q, plan = s["cluster"], said[-1]
    assert [x[1] for x in said[:-1]] == [0] * len(said[:-1]) and len(said) > 2, said[:-1]
    assert plan["steps"] == ["rates", "bursts", "stats", "hist"] and plan["subjects"] == [OTHER] and plan["layout"] == "processing", plan["steps"]
    assert q["before"]["main"] == "Write the job" and q["folder"] == q["offered"] and os.path.basename(q["folder"]) == plan["id"] and len(q["text"]) > 40, q
    assert (q["written"]["main"], q["written"]["filled"], q["written"]["first"]) == ("Load results", ["load-an"], "Write the job"), q["written"]
    assert q["loaded"]["main"] == "Open the results" and "from a job on the cluster" in q["loaded"]["state"] and "on this computer" in q["withs"][0] \
        and "from a job on the cluster" in q["withs"][1], q
    for k in TP.ORDER:
        rec = R.read(prj, "processing", OTHER, k)
        assert q["routes"][k] == [rec["route"], _utc_ms(rec)] and rec["route"] == ("hpc" if k in plan["steps"] else "local"), (k, q["routes"][k])
    # spike trains: no voltage, the raster of the given spikes; positions that are no lattice: the engine's refusal
    q = s["trains"]
    assert q["kind"] == "spikes" and q["view"] is None and set(q["states"].values()) == {"done"} and q["raster"] == 3, q
    q = s["free"]
    assert q["disabled"] and len(q["lines"]) == 1 and "not a lattice" in q["lines"][0], q
    # a tour step's target is on the page when the tour stands on it
    assert [t for t, _x in tours] == ["first", "exclude", "params", "hpc"], tours
    assert [[t, len(x)] for t, x in s["tours"]] == [[t, len(x)] for t, x in tours] and all(ok for _t, x in s["tours"] for ok in x), s["tours"]
    # a tour leaves the project as it found it, done to its end or left at the step that shows how a subregion is discarded
    q = s["kept"]
    assert q["before"] == q["after"] == q["early"] and q["step"]["tool"] and not q["step"]["does"] and "Discard it" in q["step"]["text"], q
    # pictures: the raster is not blank, and is drawn from the records as they are
    x = s["picture"]
    assert [p["id"] for p in x["panels"]] == ["probe", "raster", "trace", "map", "stats", "well"] and x["missing"] == [], x
    assert set(x["sent"]) == {"raster", "map", "stats"} and all(v["w"] == 1920 and v["colours"] > 20 for v in x["sent"].values()), x["sent"]
    assert x["sent"]["map"]["drawn"]["processing:rates"] == R.digest(prj, "processing", RAW, "rates") and x["sent"]["raster"]["ink"] > 5000, x["sent"]
    bad = [(n["name"], f) for n in s["looks"] for f in n["findings"] or [] if f["severity"] in ("high", "medium")]
    assert len(s["looks"]) == 30 and not bad, bad[:6]
    away = {q["url"] for q in obs["requests"] if not q["url"].startswith((base, "data:", "blob:"))}
    assert not away, away
    i0, i1 = s["free"]["console"]                          # the refused recording: its comparison and voltage are refused too
    refused = [i for i, m in enumerate(obs["console"][:i1]) if i >= i0 and "status of 400" in m["text"] and m["url"].endswith(("/processing/compliance", "/processing/view"))]
    # a job that the page cancelled for a newer question: a question about it still on its way finds it gone
    gone = {q["url"] for q in obs["requests"] if q["method"] == "DELETE" and "/api/jobs/" in q["url"]}
    noise = [m for i, m in enumerate(obs["console"]) if i not in refused and m["type"] in ("error", "pageerror")
             and not ("status of 400" in m["text"] and m["url"].endswith("/config/set_value"))      # the write refused above
             and "status of 409" not in m["text"]         # asked during a run: the server refuses, the host asks again
             and not _unbuilt(m) and not ("status of 404" in m["text"] and m["url"] in gone)]
    assert not noise and obs["appErrors"] == [], (noise[:5], obs["appErrors"])
    k = s["times"]
    assert k["applied"] == ["raster", "interp", 60] and k["drawn"] == k["E"], k
    print("[T98g] %d pictures; drawing time at 900 x 520 on synthetic values (%d electrodes, %d spikes, %d bins), median of 3 [ms]: %s" % (
        len(obs["shots"]), k["E"], k["spikes"], k["K"], {p: round(v) for p, v in k["ms"].items()}))
    print("[T98g] first drawing [ms]: %s; inked pixels: %s" % ({p: round(v) for p, v in k["first"].items()}, k["ink"]))


CHECKS = [(k, v) for k, v in list(globals().items()) if k.startswith("test_t98")]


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
                rows.append((name, "FAIL", traceback.format_exc()[-4000:], time.time() - t1))
            except Exception:
                bad += 1
                rows.append((name, "ERROR", traceback.format_exc()[-4000:], time.time() - t1))
    finally:
        for d in _TMP + TP._TMP + WT._TMP:
            shutil.rmtree(d, ignore_errors=True)
    print("| check | result | seconds |")
    print("|---|---|---|")
    for name, res, msg, dt in rows:
        print("| %s | %s | %.1f |" % (name, res, dt))
    for name, res, msg, dt in rows:
        if msg:
            print("\n== %s: %s\n%s" % (name, res, msg))
    print("\n%d of %d checks pass in %.0f s" % (sum(1 for r in rows if r[1] == "PASS"), len(rows), time.time() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
