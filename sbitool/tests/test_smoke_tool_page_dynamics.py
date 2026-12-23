#!/usr/bin/env python3
"""Smoke test of block 99: the Neuronal dynamics page (specs/SPEC.md block 99, checks T99*; section
0.5 of blocks 98 to 102).

The project is a real one: two synthetic recordings of spike trains (14 electrodes on a grid of
4 columns, 20 s; population bursts; one electrode below Processing's rate threshold, one silent
in the first ten seconds), read by SpikeInterface, processed by the real Processing engine, then
by the real dynamics engine; everything reaches the page through the real server. No tolerance is
used: numbers on the page equal the records' bit for bit.

Checks
    test_t99a_build      the committed page is what its sources give; no generator, no placeholder
                         name, no illustrative recording outside the kit's palettes; its tours are
                         the frame's, their targets on the page (T99g opens them)
    test_t99b_frame      the frame regenerated from its scripts, and its own check on it
    test_t99c_contract   steps = the engine's LAYOUT; rows = config.params("dynamics"); no error
    test_t99d_adapter    every value of the page against results.read: the defaults; a standardised
                         run of five components over a span that some bursts lie outside of, with an
                         electrode left out; four electrodes (fewer than ten components); each with
                         the arrays small, in base64 and by reference
    test_t99e_panels     every panel in the four layers, 1D to 3D: before Processing, after
                         Detection only, after Processing, after the rates alone (E = 1: the PCA
                         refused), after both; each array of the records away in turn
    test_t99f_problems   the engine's five refusals and advice as Problems, with the layout's fixes;
                         each fix removes its problem
    test_t99g_browser    headless Chrome (dynamics_check.mjs)

Run
    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 SBIX_CLONE=<clone> SBITOOL_TEST_LOCK=/tmp/heavy.lock \\
        python3 sbitool/tests/test_smoke_tool_page_dynamics.py [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then the full message of every failure. Exit 1
        if any check failed or errored. SBITOOL_PAGE_KEEP=<dir>: the browser's pictures are kept.

Not run here: a recording of real size through the engine (the drawing time is measured on
synthetic values of that size), raw voltage (block 96's suite), the cluster, a browser other than
Chrome.

Pure ASCII, LF only.
"""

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

from sbitool import dyn_engine as DE  # noqa: E402
from sbitool import panels as PN  # noqa: E402
from sbitool import project as P  # noqa: E402
from sbitool import results as R  # noqa: E402
from sbitool import server as S  # noqa: E402
from sbitool import toolconfig as T  # noqa: E402
from sbitool.tests import test_smoke_tool_web as TW  # noqa: E402

WEB = os.path.join(_REPO, "sbitool", "web")
TESTS = os.path.join(WEB, "tests")
FRAMES = os.path.join(_REPO, "docs", "tool", "prototype", "frames")
FRAME = os.path.join(FRAMES, "dynamics")
KIT_CHECK = os.path.join(FRAMES, "shared", "kit", "kit_check.js")
PAGE = os.path.join(WEB, "pages", "dynamics.dc.html")
sys.path.insert(0, os.path.join(WEB, "pages", "src"))
import build_pages as BP  # noqa: E402

SEED = 20261223                 # every random number of this file derives from it
FS, T_REC = 10000.0, 20.0       # [Hz], [s]
N, WIDE = 14, 4                 # electrodes; columns of the grid
LOW, LATE = 13, 12              # below the rate threshold; silent in the first LATE_S seconds
LATE_S = 10.0
SUBJ, OTHER = "batch1/cult_A", "batch1/cult_B"
X = "processing.extraction."
SETTINGS = {X + "n_subsets": 2, X + "electrodes_per_subset": 3, "processing.windows.window_bins": 128}
PROCESSING = ("filt", "ref", "det", "win", "rates", "bursts")
KD = "dynamics."
TOKEN = "t99"
B64_FORMS = (10 ** 9, S.B64_MAX, 1000)      # nothing by reference; as shipped; nearly all by reference
BROWSER_TIMEOUT_S = 900
_TMP, _DATA = [], {}


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _need():
    if not shutil.which("node"):
        raise unittest.SkipTest("node is not installed")
    try:
        import spikeinterface  # noqa: F401
    except ImportError:
        raise unittest.SkipTest("spikeinterface not installed")
    if not os.environ.get("SBIX_CLONE"):
        raise unittest.SkipTest("SBIX_CLONE not set (the extractor's checkout)")


def _data():
    """The folder of the two recordings (built once)."""
    if _DATA:
        return _DATA["folder"]
    from spikeinterface.core import NumpySorting, NpzSortingExtractor
    folder = _tmpdir("dyndata")
    for i, name in enumerate(("cult_A", "cult_B")):
        rng, trains = np.random.default_rng(SEED + i), {}
        for e in range(N):
            t = np.concatenate([rng.uniform(0, T_REC, 40)] + [c + rng.uniform(0, 0.4, 12) for c in (3.0, 8.0, 12.5, 17.0)])
            t = t[t > LATE_S] if e == LATE else t[:1] if e == LOW else t
            trains[e] = np.unique(np.floor(t * FS).astype(np.int64))
        NpzSortingExtractor.write_sorting(NumpySorting.from_unit_dict([trains], sampling_frequency=FS),
                                          os.path.join(folder, name + ".npz"))
    _DATA["folder"] = folder
    return folder


def _project(tag):
    prj = P.create(_tmpdir(tag), "prj")
    prj.add_source("recordings", _data(), label="batch1", adapter="spikeinterface", pattern="cult_*",
                   options={"reader": "npz", "n_samples": int(T_REC * FS),
                            "positions_um": {str(e): [60.0 * (e % WIDE), 60.0 * (e // WIDE)] for e in range(N)}})
    for k, v in SETTINGS.items():
        T.set_value(prj, k, v)
    return prj


def _process(prj, steps=PROCESSING, subject=SUBJ):
    from sbitool import processing as PR
    for s in steps:
        PR.run(prj, subject, s)


def _node(prj, mode, b64=S.B64_MAX, problems=()):
    """dynamics_adapt.test.mjs over a real socket: (what it wrote, its PASS lines)."""
    from sbitool.tests import test_smoke_tool_server_project as TS
    d = _tmpdir("node")
    cfg = {"mode": mode, "token": TS.TOKEN, "page": PAGE, "kitCheck": KIT_CHECK, "subject": SUBJ,
           "problems": list(problems), "out": os.path.join(d, "out.json")}
    with mock.patch.object(S, "B64_MAX", b64):
        c = TS._open(prj, cls=TS.Socket)
        try:
            cfg["port"] = c.port
            with open(os.path.join(d, "config.json"), "w") as f:
                json.dump(cfg, f)
            r = subprocess.run([shutil.which("node"), os.path.join(TESTS, "dynamics_adapt.test.mjs"),
                                os.path.join(d, "config.json")], capture_output=True, text=True, timeout=300)
        finally:
            c.app.extensions["sbitool"].desk.stop()
            c.close()
    good = [ln for ln in r.stdout.splitlines() if ln.startswith("PASS ")]
    assert r.returncode == 0 and good and "FAIL" not in r.stdout, "%s: exit %d\n%s\n%s" % (
        mode, r.returncode, r.stdout[-3000:], r.stderr[-3000:])
    with open(cfg["out"]) as f:
        return json.load(f), good


def _floats(hexed):
    return np.frombuffer(bytes.fromhex(hexed), dtype="<f8")


def _bits(hexed, want, what):
    got, want = _floats(hexed), np.asarray(want, dtype=np.float64).ravel()
    assert got.shape == want.shape and got.tobytes() == want.astype("<f8").tobytes(), "%s: %s values, %s wanted" % (
        what, got.shape, want.shape)


# ------------------------------------------------------------------ T99a
def test_t99a_build():
    text = BP.build("dynamics")
    with open(PAGE, encoding="utf8", newline="") as f:
        assert f.read() == text, "pages/dynamics.dc.html is not what its sources give: run build_pages.py dynamics"
    with mock.patch("builtins.print"):
        assert BP.main(["--check", "dynamics"]) == 0
    assert "@illustrative" not in text and ".dc.html" not in text
    with open(os.path.join(FRAME, "dyn_layout.js"), encoding="ascii") as f:
        layout = BP.strip(f.read(), "dyn_layout.js")
    for name in ("dynCore", "networkBursts", "jacobi", "Jacobi", "dyn_data", "dyn_check", "planted", "culture_0", "placeholder"):
        assert name not in layout, name
    # the kit's own tables name the illustrative recordings (KIT_COLORS: the host replaces them) and nothing else does
    lines = [ln[:40] for ln in text.splitlines() if "culture_0" in ln]
    assert all(ln.startswith(("var KIT_COLORS", "var KIT_PALS")) for ln in lines), lines
    for name in ("dynCore", "networkBursts", "KIT_DATA.planted", "placeholder_model"):
        assert name not in text, name
    with open(os.path.join(FRAME, "dynamics.tours.json")) as f, \
            open(os.path.join(WEB, "pages", "src", "dynamics", "tours.json")) as g:
        frame, page = json.load(f), json.load(g)
    assert page["tours"] == frame["tours"] and "culture" not in json.dumps(page)
    print("[T99a] %d bytes; %d tours, the frame's" % (len(text), len(page["tours"])))


# ------------------------------------------------------------------ T99b
def test_t99b_frame():
    if not shutil.which("node"):
        raise unittest.SkipTest("node is not installed")
    out = _tmpdir("frame")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    for cmd in (["node", "dyn_dump.js", os.path.join(out, "data")], [sys.executable, "dyn_data.py", os.path.join(out, "data")],
                [sys.executable, "gen_dyn.py", out], TW._heavy(["node", "dyn_check.js", os.path.join(out, "Dynamics.dc.html")])):
        r = subprocess.run(cmd, cwd=FRAME, capture_output=True, text=True, env=env, timeout=3000)
        assert r.returncode == 0, "%s\n%s\n%s" % (cmd, r.stdout[-2000:], r.stderr[-2000:])
    assert re.search(r"ALL PASS (\d+) of \1 checks", r.stdout), r.stdout[-500:]
    print("[T99b] %s" % r.stdout.strip().splitlines()[-1])


# ------------------------------------------------------------------ T99c
def test_t99c_contract():
    _need()
    o, _g = _node(_project("t99c"), "values")
    assert o["errors"] == [], o["errors"]
    assert [(s["id"], s["name"], s["needs"]) for s in o["steps"]] == [
        (s.id, s.name, [n for lay, n in s.needs if lay == "dynamics"]) for s in DE.STEPS], o["steps"]
    rows = {q["key"]: q for q in T.params_for_kit("dynamics")}
    assert {q["key"]: q["id"] for q in o["rows"]} == {k: q["id"] for k, q in rows.items()} and len(o["rows"]) == 10
    assert {q["id"]: q["name"] for q in o["rows"]}["burst_min_fraction"] == "Electrodes in a burst at once"
    assert o["subjects"] == [{"id": s, "name": s[7:], "batch": "batch1"} for s in (SUBJ, OTHER)], o["subjects"]
    print("[T99c] 2 steps, 10 rows, no error of the host")


# ------------------------------------------------------------------ T99d
def _same_values(prj, o, forms):
    det, win = R.read(prj, "processing", SUBJ, "det"), R.read(prj, "processing", SUBJ, "win")
    rec, D, W = o["rec"], det["arrays"], win["arrays"]
    ids = D["electrodes"].tolist()
    assert rec["ids"] == ids and rec["T"] == det["summary"]["T_rec_s"] and rec["name"] == "cult_A"
    for e, t in DE._spike_times(det).items():
        _bits(o["trains"][str(e)], t, "trains of %d" % e)
    ok = PN.STATUSES.index("ok")
    assert sorted(map(int, rec["active"])) == W["electrodes"][W["status"] == ok].tolist() and LOW not in map(int, rec["active"])
    assert rec["mfr"] == {str(e): v for e, v in zip(ids, W["rate_hz"].tolist())}
    assert rec["windows"] == W["window_bands"].tolist() and [g["members"] for g in rec["subregions"]] == W["sub_members"].tolist()
    assert (rec["rows"], rec["cols"], rec["pitch_um"]) == (4, WIDE, 60.0) and rec["place"] == {str(e): [e // WIDE, e % WIDE] for e in ids}
    ext = win["summary"]["extraction"]
    assert (rec["mfr_threshold_hz"], rec["mfr_max_hz"], rec["W"], rec["w_size_s"]) == (
        ext["mfr_threshold_hz"], ext.get("mfr_max_hz"), win["summary"]["W"], win["summary"]["dt_s"])
    _bits(o["rec"]["activity"], DE.overview(prj, SUBJ)["activity"], "activity")
    assert rec["stale"] == {}
    r, p = DE.read(prj, SUBJ, "rates"), DE.read(prj, SUBJ, "pca")
    A, s, V = r["arrays"], r["summary"], o["rates"]
    _bits(V["t"], A["t"], "t")
    _bits(V["pop"], A["pop"], "pop")
    assert V["ids"] == A["electrodes"].tolist() and V["bursts"] == A["network_bursts"].tolist()
    assert [V[k] for k in ("dropped", "K", "E", "dt", "t0", "t1", "need", "nActive", "minFraction")] == [
        s[k] for k in ("n_dropped", "K", "E", "dt", "t0", "t1", "burst_need", "n_active", "min_fraction")]
    assert V["digest"] == R.digest(prj, "dynamics", SUBJ, "rates")
    assert "x" in o["waiting"]["rates"] or A["x"].nbytes <= forms, o["waiting"]        # never fetched by the page
    B, q, U = p["arrays"], p["summary"], o["pca"]
    assert len(U["Y"]) == s["K"] and U["views"] is True
    for k, h in enumerate(U["Y"]):
        _bits(h, B["scores"][k], "scores")
    for j, h in enumerate(U["V"]):
        _bits(h, B["loadings"][:, j], "loadings")
    assert len(U["V"]) == B["loadings"].shape[1] == min(10, q["q"])
    _bits(U["lam"], B["lambda"], "lambda")
    _bits(U["F"], B["cum"], "cum")
    assert U["held"] == B["held"].tolist()
    assert [U[k] for k in ("nk", "kstar", "tot", "q", "E", "inBurst", "outBurst", "nIn")] == [
        q[k] for k in ("n", "k_star", "total", "q", "E", "inside", "outside", "n_inside")]
    assert U["from"] == V["digest"] and U["digest"] == R.digest(prj, "dynamics", SUBJ, "pca")
    keep = [i for i in range(len(B["burst_n"])) if B["burst_n"][i] > 0]
    assert [(c["id"], c["t0"], c["t1"], c["n"], c["c"]) for c in U["cent"]] == [
        ("b%d" % (i + 1), *A["network_bursts"][i].tolist(), int(B["burst_n"][i]), B["burst_mean"][i].tolist()) for i in keep]
    few = q["n"] < 3                                    # two components on three axes: said, not drawn
    assert all(v[0] and v[1] is None if not few or k not in ("path", "play") else not v[0] and "component 3" in v[1]
               for k, v in o["state"].items()), o["state"]
    return len(keep), len(B["burst_n"])


CASES = (("the defaults", {}),
         ("standardised, span 0 to 9 s", {KD + "pca.standardise": True, KD + "pca.n_components": 5, KD + "span.to_end": False,
                                          KD + "span.end_s": 9, KD + "rates.smoothing_s": 0.05, KD + "pca.variance_fraction": 0.6}),
         ("four electrodes", {KD + "electrodes": [0, 3, 5, 9], KD + "pca.n_components": 2, KD + "network_bursts.min_fraction": 0.3}))


def test_t99d_adapter():
    _need()
    prj, told = _project("t99d"), []
    _process(prj)
    for name, cfg in CASES:
        for k in T.stored(prj):
            if k.startswith(KD):
                T.reset(prj, k)
        for k, v in cfg.items():
            T.set_value(prj, k, v)
        DE.run(prj, SUBJ, "rates")
        DE.run(prj, SUBJ, "pca")
        for b64 in B64_FORMS:
            o, _g = _node(prj, "values", b64)
            assert o["errors"] == [], o["errors"]
            got = _same_values(prj, o, b64)
        r, p = DE.read(prj, SUBJ, "rates")["summary"], DE.read(prj, SUBJ, "pca")["summary"]
        told.append((name, r["K"], r["E"], r["n_dropped"], p["q"], "%d of %d bursts have a mean" % got))
        if cfg.get(KD + "pca.standardise"):
            assert r["n_dropped"] == 1 and got[0] < got[1] and " sd" in o["says"]["path"], (r, got, o["says"]["path"])
        if KD + "electrodes" in cfg:
            assert p["q"] == 4 and "of the 4 components" in o["says"]["decay"], o["says"]["decay"]
    # a parameter of Processing changed: its records are shown and said to be out of date
    T.set_value(prj, X + "mfr_threshold_hz", 0.2)
    o, _g = _node(prj, "values")
    st = DE.overview(prj, SUBJ)["processing"]
    assert st["win"]["state"] == "stale" and o["rec"]["stale"] == {"Subregions and windows": st["win"]["reasons"]}, o["rec"]["stale"]
    assert any(q["k"] == "Subregions and windows" and "out of date" in q["v"] for q in o["data"]), o["data"]
    # new rates under an old PCA: the two are not drawn together
    T.reset(prj, X + "mfr_threshold_hz")
    T.set_value(prj, KD + "rates.bin_s", 0.05)
    DE.run(prj, SUBJ, "rates")
    o, _g = _node(prj, "values")
    assert o["pca"]["cent"] is None and "earlier rates" in o["state"]["path"][1] and o["state"]["decay"][0], o["state"]
    print("[T99d] 3 forms of transport each: %s" % (told,))


# ------------------------------------------------------------------ T99e
def test_t99e_panels():
    _need()
    prj, said = _project("t99e"), {}
    first = "run Detection and Subregions and windows in Processing first"

    def every(tag, b64=1000):
        out, lines = _node(prj, "panels", b64)
        said[tag] = [ln.split(": ", 1)[1] for ln in lines]
        return out
    for tag, steps in (("before Processing", ()), ("after Detection", ("filt", "ref", "det"))):
        _process(prj, steps)
        o = every(tag)
        assert all(not v[0] and first in v[1] and v[2] == "notrun" for v in o.values()), (tag, o)
    _process(prj, ("win", "rates", "bursts"))
    o = every("after Processing")
    assert o["activity"][0] and all(not o[k][0] and o[k][1] is None and o[k][2] == "notrun" for k in ("path", "play", "decay", "loadings", "comps")), o
    # one of the two chosen electrodes is silent over the span: rates of one electrode, and no PCA
    for k, v in ((KD + "electrodes", [0, LATE]), (KD + "span.to_end", False), (KD + "span.end_s", 9), (KD + "pca.n_components", 1)):
        T.set_value(prj, k, v)
    assert DE.run(prj, SUBJ, "rates")["summary"]["E"] == 1
    try:
        DE.run(prj, SUBJ, "pca")
        raise AssertionError("the PCA of one electrode was not refused")
    except Exception as exc:
        assert getattr(exc, "name", None) == "Too few electrodes", repr(exc)
    o = every("rates of one electrode")
    assert o["rate"][0] and not o["path"][0], o
    for k in ("electrodes", "span.to_end", "span.end_s", "pca.n_components"):
        T.reset(prj, KD + k)
    DE.run(prj, SUBJ, "rates")
    DE.run(prj, SUBJ, "pca")
    o = every("after both")
    assert all(v[0] and v[1] is None for v in o.values()), o
    print("[T99e] %s" % said)


# ------------------------------------------------------------------ T99f
def test_t99f_problems():
    _need()
    prj = _project("t99f")
    _process(prj)
    base = {KD + "electrodes": [], KD + "span.start_s": 0, KD + "span.to_end": True, KD + "span.end_s": 20,
            KD + "pca.n_components": 3, KD + "rates.smoothing_s": 0.1, KD + "rates.bin_s": 0.02}
    cases = [("Too few electrodes", {KD + "electrodes": [3]}, 0), ("Span too short", {KD + "span.start_s": 19.5}, 0),
             ("Span too short", {KD + "span.to_end": False, KD + "span.start_s": 12, KD + "span.end_s": 8}, 1),
             ("More components than electrodes", {KD + "electrodes": [1, 2], KD + "pca.n_components": 5}, 0),
             ("Smoothing narrower than a bin", {KD + "rates.smoothing_s": 0.01, KD + "rates.bin_s": 0.05}, 0)]
    out, lines = _node(prj, "problems", problems=[{"name": n, "set": s, "fix": f, "back": base} for n, s, f in cases])
    for (name, cfg, _f), q in zip(cases, out):
        for k in T.stored(prj):
            if k.startswith(KD):
                T.reset(prj, k)
        p = [x for x in DE.problems(prj, SUBJ, cfg) if x["name"] == name][0]
        assert (q["line"], q["what"], q["id"]) == (p["line"], p["what"], "%s:%s" % (name, p["key"])), (q, p)
        assert q["severity"] == ("refuse" if p["severity"] == "refuse" else "advice") and q["fixes"], q
    assert out[2]["line"] == "the span ends before it starts"
    print("[T99f] %s" % "; ".join(ln.split(": ", 1)[1] for ln in lines))


# ------------------------------------------------------------------ T99g
def test_t99g_browser():
    _need()
    if not TW._chrome():
        raise unittest.SkipTest("no Chrome or Chromium found (set SBITOOL_CHROME)")
    if not TW._puppeteer_dir():
        raise unittest.SkipTest("puppeteer-core not found (SBITOOL_WEB_NODE_MODULES)")
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    prj, work = _project("t99g"), _tmpdir("browser")
    shots = os.environ.get("SBITOOL_PAGE_KEEP") or os.path.join(work, "shots")
    for d in (shots, os.path.join(work, "profile")):
        os.makedirs(d, exist_ok=True)
    app = S.create_app({}, TOKEN, project=prj)
    server, base = S.serve(app, "127.0.0.1", 0)
    th = threading.Thread(target=server.serve_forever)
    th.start()
    audit = os.path.join(_REPO, "docs", "tool", "prototype", "render", "audit.js")
    five = [0, 1, 4, 6, 10]
    cfg = {"base": base, "token": TOKEN, "outdir": shots, "out": os.path.join(shots, "observed.json"), "chrome": TW._chrome(),
           "userDataDir": os.path.join(work, "profile"), "puppeteerDir": TW._puppeteer_dir(), "subject": SUBJ, "other": OTHER,
           "processing": list(PROCESSING), "five": five, "silent": [0, LATE], "audit": audit if os.path.isfile(audit) else None}
    path = os.path.join(work, "config.json")
    with open(path, "w") as f:
        json.dump(cfg, f)
    try:
        with mock.patch.object(S, "B64_MAX", 1000):
            r = subprocess.run(TW._heavy([shutil.which("node"), os.path.join(TESTS, "dynamics_check.mjs"), path]),
                               capture_output=True, text=True, timeout=None if os.environ.get("SBITOOL_TEST_LOCK") else BROWSER_TIMEOUT_S)
    finally:
        app.extensions["sbitool"].desk.stop()
        server.shutdown()
        server.server_close()
        th.join(30)
    assert os.path.exists(cfg["out"]), "the driver wrote nothing: %s" % r.stderr[-3000:]
    with open(cfg["out"]) as f:
        obs = json.load(f)
    assert r.returncode == 0 and "error" not in obs, "%s\nconsole: %s\n%s" % (obs.get("error"), obs["console"][-8:], obs.get("appErrors"))
    s = obs["steps"]
    # before Processing: the duration known, nothing else; every panel says what to run, with the way there
    b = s["bare"]
    assert b["errors"] == [] and b["look"]["T"] == T_REC and b["look"]["ids"] is None and b["look"]["marks"] == [], b
    assert len(b["names"]) == 6 and all("run Detection" in v[1] and v[0] == ("Nothing yet" if k == "activity" else "Not run")
                                        for k, v in b["names"].items()), b["names"]
    assert b["link"] == ["Open Processing", "#/processing"], b["link"]
    first = DE.NAME_NO_PROCESSING
    assert b["run"]["disabled"] and b["run"]["problems"] == [
        ["refuse", first, "not run: Detection, Subregions and windows, Bursts"]] and first in b["told"] and "Open Processing" in b["told"], (b["run"], b["told"])
    # Processing has run: the spikes and the windows are there, the recording's bursts are not
    q = s["ready"]
    assert len(q["ids"]) == N and {m[0] for m in q["marks"]} == {"window"} and q["rates"] is None, q["marks"]
    # the runs: what the page holds is what the engine gives for these settings, bit for bit
    for k in ("ran", "five"):
        if k == "five":
            rr, pp = DE.read(prj, SUBJ, "rates"), DE.read(prj, SUBJ, "pca")
        else:
            two = _project("t99g2")
            _process(two)
            DE.run(two, SUBJ, "rates")
            DE.run(two, SUBJ, "pca")
            rr, pp = DE.read(two, SUBJ, "rates"), DE.read(two, SUBJ, "pca")
        g = s[k]
        assert g["rates"]["pop"] == rr["arrays"]["pop"].tolist() and g["rates"]["t"] == rr["arrays"]["t"].tolist(), k
        assert g["rates"]["bursts"] == rr["arrays"]["network_bursts"].tolist() and g["rates"]["ids"] == rr["arrays"]["electrodes"].tolist()
        assert g["pca"]["lam"] == pp["arrays"]["lambda"].tolist() and g["pca"]["Y0"] == pp["arrays"]["scores"][0].tolist(), k
        assert g["pca"]["V0"] == pp["arrays"]["loadings"][:, 0].tolist() and g["pca"]["kstar"] == pp["summary"]["k_star"], k
        assert sum(m[0] == "burst" for m in g["marks"]) == len(g["rates"]["bursts"]) > 0, k
    assert all(v == ["Done", None] for v in s["ran"]["stats"].values()), s["ran"]["stats"]
    assert s["five"]["rates"]["ids"] == five and "E = %d electrodes" % s["ran"]["rates"]["E"] in s["ran"]["info"], s["ran"]["info"]
    assert {k: v for k, v in s["back"]["rates"].items() if k != "digest"} == {
        k: v for k, v in s["five"]["rates"].items() if k != "digest"}, "the first recording again (run once more since)"
    assert s["reloaded"]["rates"] == s["five"]["rates"] and s["reloaded"]["pca"] == s["five"]["pca"]
    # refused at the run: the step has failed, as in the frame; the rates stand; every panel of the PCA says why
    q = s["refused"]
    assert "failed" in q["step"][0] and "Too few electrodes: 1 electrode with activity" in q["step"][1], q["step"]
    assert q["states"]["rates"] == "done" and q["states"]["pca"] != "done" and "1 of 2" in q["count"], (q["states"], q["count"])
    assert all(v[0] == "Failed" and v[1] == "PCA needs at least two electrodes with activity over the span; there is 1."
               for v in q["panels"].values()), q["panels"]
    assert "Failed: Too few electrodes: 1 electrode with activity" in q["told"], q["told"]
    assert s["again"][0] == s["again"][1]
    assert "Electrodes in a burst at once" in s["share"] and s["shareErr"], (s["share"], s["shareErr"])
    assert s["wheel"] == {"path": True, "play": True}, s["wheel"]
    assert len(s["playing"]) >= 4 and s["playing"][0] < s["playing"][2], s["playing"]
    assert s["other"]["subject"] == OTHER and s["other"]["rates"] is None and len(s["other"]["ids"]) == N, s["other"]["subject"]
    x = s["picture"]
    assert [p["id"] for p in x["panels"]] == ["path", "play", "activity", "decay", "loadings", "comps"] and x["missing"] == [], x
    assert set(x["sent"]) == {"path", "activity", "loadings"} and all(v["w"] == 1920 and v["bytes"] > 5000 for v in x["sent"].values()), x["sent"]
    assert x["sent"]["path"]["drawn"] == {"dynamics:" + k: R.digest(prj, "dynamics", SUBJ, k) for k in ("rates", "pca")}, x["sent"]["path"]
    bad = [(n["name"], f) for n in s["looks"] for f in n["findings"] or [] if f["severity"] in ("high", "medium")]
    assert len(s["looks"]) == 12 and not bad, bad[:6]
    away = {q["url"] for q in obs["requests"] if not q["url"].startswith((base, "data:", "blob:"))}
    assert not away, away
    # the browser's own line for an answer that is not 2xx: `overview` before Processing, the pages not built yet
    noise = [m for m in obs["console"] if m["type"] in ("error", "pageerror") and not (
        m["text"].startswith("Failed to load resource")
        and re.search(r"/api/call/dynamics/overview$|/web/pages/\w+\.dc\.html$", m["url"]))]
    assert not noise and obs["appErrors"] == [], (noise[:5], obs["appErrors"])
    ms = s["times"]["ms"]
    print("[T99g] %d pictures; drawing time at 900 x 520 on synthetic values (%d electrodes, %d spikes, %d bins), [first, again: ms]: %s" % (
        len(obs["shots"]), s["times"]["E"], s["times"]["spikes"], s["times"]["K"], {k: [round(x) for x in v] for k, v in ms.items()}))


CHECKS = [(k, v) for k, v in list(globals().items()) if k.startswith("test_t99")]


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
        for d in _TMP:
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
