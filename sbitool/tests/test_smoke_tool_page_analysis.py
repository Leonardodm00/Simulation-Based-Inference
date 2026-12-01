#!/usr/bin/env python3
"""Smoke test of block 52: the data-analysis layout (specs/SPEC.md blocks 52 and 74, the common entry of blocks 52
and 53, "Test"; checks T52*).

Fixture (built here in the way of block 68's suite, whose helpers for the browser and the lock are imported): a
temporary folder with two raw recordings saved by SpikeInterface ("rec_A" 6 s with gains, "rec_B" 4 s, the shorter,
without) on a probe of four rows of five contacts (pitch 60 um): noise, planted spikes at a rate that differs from
electrode to electrode, two silent electrodes (below the rate threshold), and planted bursts; and one spike-train
recording ("trains_C.npz", a sorting the library writes, the same device). Block 50's
REAL server (server.create_app, server.serve) on a REAL Workbench over it; headless Chrome driven by
sbitool/web/tests/analysis_check.mjs through the render harness's puppeteer-core (SKIP without node, Chrome,
puppeteer-core, spikeinterface or the extractor's checkout).
Settings: block 68's suite's (band-pass 300-3000 Hz order 2, an average reference by probe row, subsets of 3,
W 25). rec_B is detected beforehand; rec_A is not: the page's "Detect spikes" detects it. The engine's detect is
wrapped so that a call made while the driver's hold file exists waits for the driver's release file: a
detection can be seen running.

Checks
    test_t52a_files      the page equal byte for byte to what sbitool/web/pages/src/analysis/gen.py writes;
                         the page and the check: ASCII, LF, in the prototypes' format (runtime.parsePage, the logic
                         compiles), registered as the analysis route's page in shell.js (the one line), no URL of
                         another host; the server sends it
    test_t52b_raw        the page on the two raw recordings, in this order: not detected (the one action "Detect
                         spikes" in every panel but the probe); the detection held: every panel waits, "Computing";
                         detected: the legend's counts equal to the engine's status(); a detection of another
                         caller held while the span changes: the panels keep their previous drawing, dimmed under
                         "Computing", then redraw; the span (keys of the slider) sends the new span to the engine;
                         the map's statistic; Raster | Raw traces (a raw_view job of the raster's electrodes);
                         comparing two cultures (boxes over both, rec_B clipped, its span written); another
                         arrangement and my own (probe, map, ISI, summary, raster, spike train); excluding an
                         electrode and including it again; a refused burst setting (the engine's line, the control
                         restored); the four layers; every preset at 1440 x 900, 1280 x 800 and 1100 x 760 with
                         every canvas drawn and the audit empty; the four palettes. Numbers read from the page
                         against the engine called directly with the same arguments: the map's two ends and its
                         removed count, the legend's counts, the box plots' n, the whole well's n of N, the ISI
                         rows' n, the spike train's spikes and bursts, the bursts list's count, the summary's
                         medians and quartiles. No console error, no request off 127.0.0.1, no hole missing.
    test_t52c_trains     the page on the spike-train recording: no Raw traces view, no detection asked, every
                         panel of the preset drawn at the three sizes, the audit empty, Metadata saying that no
                         SpikeInterface object exists

The audit is the render harness's rule (README "The audit": text_overlap, clipped, canvas_text_overlap,
canvas_text_clipped, blank_canvas), re-implemented in analysis_check.mjs (its header says how): the harness runs
its own stand-in runtime on a built frame and cannot mount a page that talks to a server.

Run
    PYTHONDONTWRITEBYTECODE=1 SBIX_CLONE=/path/to/Sbi-extractor python3 sbitool/tests/test_smoke_tool_page_analysis.py [check ...]
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full message of every failure. Exit 1 if any
        check failed, errored or is still TODO. Chrome runs under `flock /tmp/heavy.lock`; the screenshots stay
        in a temporary folder whose path is printed.

Pure ASCII, LF only.
"""

import copy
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

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
for p in (_REPO, _HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402

import test_smoke_tool_web as TWEB  # noqa: E402  (block 51's helpers: node, Chrome, puppeteer, the lock)
import test_smoke_tool_workbench as TWB  # noqa: E402  (block 68's fixture)
from sbitool import server as S  # noqa: E402

TOKEN = "t0ken-of-the-analysis-test_" + "y" * 16
WEB = os.path.join(_REPO, "sbitool", "web")
PAGE = os.path.join(WEB, "pages", "analysis.dc.html")
CHECK = os.path.join(WEB, "tests", "analysis_check.mjs")
GEN_DIR = os.path.join(WEB, "pages", "src", "analysis")
SIZES = ["1440x900", "1280x800", "1100x760"]
TIMEOUT_S = 1800          # the browser run takes minutes; the lock may make it wait for other agents
_TMP = []


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)
    del _TMP[:]


SEED = 20261201  # every random number of this file derives from it
FS = 10000.0
ROWS, COLS, PITCH = 4, 5, 60.0
NC = ROWS * COLS
POS = np.array([[PITCH * (c % COLS), PITCH * (c // COLS)] for c in range(NC)])
DUR = {"rec_A": 6.0, "rec_B": 4.0}
GAIN = {"rec_A": 0.5, "rec_B": None}
SILENT = (7, 13)
SHAPE = np.array([-0.1, -0.5, -1.0, -0.5, -0.1]) * 12.0      # a trough of 12 noise levels
N_TRAINS = 60000
_FIX = {}


def _probe():
    import probeinterface
    probe = probeinterface.Probe(ndim=2, si_units="um")
    probe.set_contacts(positions=POS, shapes="circle", shape_params={"radius": 5})
    probe.set_device_channel_indices(np.arange(NC))
    return probe


def _trains(rng, n):
    """{channel: sorted spike samples}: a rate of 1 to 9 Hz by channel (the silent ones none), plus two bursts of
    five spikes 15 ms apart on every active channel; at least 3 ms between two spikes of one channel."""
    T = n / FS
    out = {}
    for c in range(NC):
        if c in SILENT:
            out[c] = np.zeros(0, dtype=np.int64)
            continue
        k = int(round((1.0 + 8.0 * ((c * 7) % NC) / NC) * T))
        s = set(int(x) for x in rng.integers(200, n - 200, size=k))
        for b in range(2):
            t0 = int((0.2 + 0.5 * b + 0.3 * rng.random()) * n)
            for j in range(5):
                s.add(t0 + j * 150)
        s = sorted(x for x in s if 200 <= x < n - 200)
        keep = [s[0]]
        for x in s[1:]:
            if x - keep[-1] >= 30:
                keep.append(x)
        out[c] = np.array(keep, dtype=np.int64)
    return out


def _fixture():
    if _FIX:
        return _FIX
    from spikeinterface.core import NumpyRecording, NumpySorting, NpzSortingExtractor
    rng = np.random.default_rng(SEED)
    folder = _tmpdir("an52_folder")
    for name in ("rec_A", "rec_B"):
        n = int(DUR[name] * FS)
        x = rng.normal(0.0, 1.0, size=(n, NC))
        for c, ss in _trains(rng, n).items():
            for s0 in ss:
                x[s0 - 2:s0 + 3, c] += SHAPE
        rec = NumpyRecording([x.astype(np.float32)], sampling_frequency=FS, channel_ids=np.arange(NC))
        if GAIN[name] is not None:
            rec.set_channel_gains(GAIN[name])
            rec.set_channel_offsets(0.0)
        rec.set_probe(_probe())
        rec.save(folder=os.path.join(folder, name), n_jobs=1, progress_bar=False, verbose=False)
    trains = _trains(rng, N_TRAINS)
    trains = {c: v for c, v in trains.items() if v.size}
    srt = NumpySorting.from_unit_dict([trains], sampling_frequency=FS)
    NpzSortingExtractor.write_sorting(srt, os.path.join(folder, "trains_C.npz"))
    _FIX.update(folder=folder)
    return _FIX


def _engine():
    from sbitool import workbench as WB
    return WB.Workbench(_fixture()["folder"], "spikeinterface", pattern="rec_*", options={"reader": "binaryfolder"})


def _trains_engine():
    from sbitool import workbench as WB
    opts = {"reader": "npz", "n_samples": N_TRAINS,
            "positions_um": {str(e): [float(POS[e][0]), float(POS[e][1])] for e in range(NC) if e not in SILENT}}
    return WB.Workbench(_fixture()["folder"], "spikeinterface", pattern="trains_*.npz", options=opts)


def _need_browser():
    if not TWEB._node():
        raise unittest.SkipTest("node is not installed: the browser driver is a node script")
    if not TWEB._chrome():
        raise unittest.SkipTest("no Chrome or Chromium found (set SBITOOL_CHROME)")
    pdir = TWEB._puppeteer_dir()
    if not pdir:
        raise unittest.SkipTest("puppeteer-core not found (the render harness's node_modules, or "
                                "SBITOOL_WEB_NODE_MODULES)")
    TWB._need()
    return pdir


# ------------------------------------------------------------------ the page's way of writing a number (its _fmt)

def _fmt(k, x):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "\u2014"
    if k in ("n", "burst_count"):
        return str(int(x))
    if k in ("rate_hz", "burst_rate_per_min"):
        return "%.0f" % x if x >= 100 else "%.1f" % x if x >= 10 else "%.2f" % x if x >= 1 else "%.3f" % x
    if k in ("isi_cv", "burst_spike_fraction"):
        return "%.2f" % x
    if k == "mean_isi_s":
        return "%.2f" % x if x >= 1 else "%.3f" % x
    return repr(float("%.3g" % x))


def _js_fixed(x, d):
    """JavaScript's toFixed for the values seen here (round half away from zero on the decimal string)."""
    return "%.*f" % (d, x)


# ------------------------------------------------------------------ checks

def test_t52a_files():
    for path in (PAGE, CHECK, os.path.abspath(__file__)):
        raw = open(path, "rb").read()
        assert b"\r" not in raw, "CR in %s" % path
        bad = [i for i, b in enumerate(raw) if b > 127]
        assert not bad, "non-ASCII byte in %s at %d" % (path, bad[0])
    src = open(PAGE).read()
    # the page is the generator's output, byte for byte (sbitool/web/pages/src/analysis/: gen.py and the logic it assembles)
    for name in sorted(os.listdir(GEN_DIR)):
        raw = open(os.path.join(GEN_DIR, name), "rb").read()
        assert b"\r" not in raw and all(b < 128 for b in raw), "not ASCII + LF: %s" % name
        assert b"/home/" not in raw, "a path of this machine in %s" % name
    out = os.path.join(_tmpdir("an52_gen"), "analysis.dc.html")
    r = subprocess.run([sys.executable, os.path.join(GEN_DIR, "gen.py"), out], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-2000:]
    assert open(out, "rb").read() == open(PAGE, "rb").read(), "the generator's output differs from the committed page"
    for url in re.findall(r"""(?:https?:)?//[A-Za-z0-9.-]+\.[A-Za-z]{2,}[^\s'")]*""", src):
        assert url == "http://www.w3.org/2000/svg", "the page names %s" % url
    shell = open(os.path.join(WEB, "shell.js")).read()
    line = [ln for ln in shell.splitlines() if "id: 'analysis'" in ln]
    assert len(line) == 1 and "page: '/web/pages/analysis.dc.html'" in line[0], line
    for other in ("workbench", "session"):
        ln = [x for x in shell.splitlines() if "id: '%s'" % other in x][0]
        assert "page: null" in ln or "/web/pages/" in ln, ln
    if TWEB._node():
        js = ("import(%s).then(function(m){var fs=require('fs');var p=m.parsePage(fs.readFileSync(%s,'utf8'));"
              "var C=new Function('DCLogic',p.script+';return Component')(m.DCLogic);"
              "console.log(JSON.stringify({ok:typeof C==='function',markup:p.markup.length,props:Object.keys(p.schema)}))})"
              ".catch(function(e){console.log(JSON.stringify({error:String(e)}));process.exitCode=1})"
              % (json.dumps("file://" + os.path.join(WEB, "runtime.js")), json.dumps(PAGE)))
        r = subprocess.run([TWEB._node(), "-e", js], capture_output=True, text=True, timeout=60)
        out = json.loads(r.stdout.strip().splitlines()[-1])
        assert out.get("ok") and out["markup"] > 1000, (out, r.stderr[-2000:])
        r2 = subprocess.run([TWEB._node(), "--check", CHECK], capture_output=True, text=True, timeout=60)
        assert r2.returncode == 0, r2.stderr
        parsed = "parsed by runtime.parsePage, its logic compiled (node)"
    else:
        parsed = "node absent: not parsed"
    app = S.create_app({"session": None, "workbench": None}, TOKEN)
    c = app.test_client()
    r = c.get("/web/pages/analysis.dc.html")
    assert r.status_code == 200 and r.get_data(as_text=True) == src
    r.close()
    print("[T52a] the page (%d bytes) equal byte for byte to its generator's output (src/analysis/); the page and "
          "its check: ASCII + LF, no foreign URL; %s; the analysis route's page in shell.js; served as it is"
          % (len(src), parsed))


class _Held:
    """The engine's detect, wrapped: the k-th call made while `hold` exists waits for releases[k]."""

    def __init__(self, wb, hold, releases):
        self.wb, self.hold, self.releases, self.k, self.orig = wb, hold, releases, 0, wb.detect
        self.calls = []
        wb.detect = self

    def __call__(self, t0=None, t1=None, name=None, progress=None):
        k, self.k = self.k, self.k + 1
        self.calls.append({"t0": t0, "t1": t1, "name": name})
        if os.path.exists(self.hold) and k < len(self.releases):
            t_end = time.time() + 600
            while not os.path.exists(self.releases[k]) and time.time() < t_end:
                time.sleep(0.05)
        return self.orig(t0=t0, t1=t1, name=name, progress=progress)


def _serve_and_drive(wb, scenario, pdir, extra=None):
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    work = _tmpdir("an52")
    shots = tempfile.mkdtemp(prefix="sbitool_analysis_shots_%s_" % scenario)     # kept: printed
    profile = os.path.join(work, "chrome-profile")
    os.makedirs(profile)
    out = os.path.join(work, "observed.json")
    app = S.create_app({"workbench": wb, "session": None}, TOKEN)
    server, base = S.serve(app, "127.0.0.1", 0)
    t = threading.Thread(target=server.serve_forever, name="analysis-test-server")
    t.start()
    cfg = {"base": base, "token": TOKEN, "outdir": shots, "out": out, "chrome": TWEB._chrome(), "userDataDir": profile,
           "puppeteerDir": pdir, "scenario": scenario, "sizes": SIZES}
    cfg.update(extra or {})
    cfg_path = os.path.join(work, "config.json")
    with open(cfg_path, "w") as fh:
        json.dump(cfg, fh)
    t0 = time.time()
    try:
        r = subprocess.run(TWEB._heavy([TWEB._node(), CHECK, cfg_path]), capture_output=True, text=True,
                           timeout=TIMEOUT_S, cwd=work)
    finally:
        for k in ("release", "release2"):
            if k in cfg:
                with open(cfg[k], "a"):
                    pass
        server.shutdown()
        server.server_close()
        t.join(30)
    left = TWEB._leftovers(profile)
    assert not left, "processes left: %s" % left
    assert os.path.exists(out), "the driver wrote nothing: exit %d\n%s" % (r.returncode, r.stderr[-3000:])
    obs = json.load(open(out))
    assert r.returncode == 0 and "error" not in obs, "driver failed: %s\n%s" % (obs.get("error"), r.stderr[-3000:])
    obs["_base"], obs["_shots"], obs["_seconds"] = base, shots, time.time() - t0
    return obs


def _common(obs, expected_net=()):
    """No console error (but the browser's own line for an HTTP refusal the scenario provokes), no request off
    127.0.0.1, no runtime error, no missing hole."""
    base = obs["_base"]
    problems = []
    for m in obs["console"]:
        if m["type"] not in ("error", "pageerror", "assert", "warning", "warn"):
            continue
        if m.get("url", "").startswith("pptr:"):
            continue                   # the driver's own evaluation (its audit reads the canvases' pixels)
        st = re.search(r"status of (\d+)", m["text"])
        if st and (st.group(1), m.get("url", "")[len(base):]) in expected_net:
            continue
        problems.append(m)
    assert not problems, problems[:5]
    foreign = [q["url"] for q in obs["requests"] if not (q["url"].startswith(base + "/") or q["url"].startswith("data:"))]
    assert not foreign, foreign[:5]
    assert not obs["failed"], obs["failed"][:5]


def _audit_ok(where, a, shown=None):
    assert not a["overlaps"], "%s: text over text %s" % (where, a["overlaps"][:5])
    assert not a["clipped"], "%s: clipped text %s" % (where, a["clipped"][:5])
    assert not a["canvasOverlaps"], "%s: canvas words over each other %s" % (where, a["canvasOverlaps"][:5])
    assert not a["canvasOut"], "%s: canvas words past the edge %s" % (where, a["canvasOut"][:5])
    if "canvases" in a:
        for c in a["canvases"]:
            if c["cv"] and c["w"] >= 40 and c["h"] >= 40:
                assert c["drawn"] > 0, "%s: blank canvas %s" % (where, c)
        if shown is not None:
            drawn = set(c["cv"] for c in a["canvases"] if c["cv"])
            for p in shown:
                q = p.replace("p-", "")
                if q in ("bursts", "summary"):
                    continue
                assert q in drawn, "%s: panel %s has no canvas drawn" % (where, q)


def _calls(obs_calls, method):
    return [c for c in obs_calls if c["method"] == method]


def test_t52b_raw():
    pdir = _need_browser()
    wb = _engine()
    wb.open("rec_B")
    TWB._settings_on(wb)
    wb.detect()
    wb.open("rec_A")
    work = _tmpdir("hold")
    hold, rel, rel2 = (os.path.join(work, n) for n in ("hold", "release", "release2"))
    held = _Held(wb, hold, [rel, rel2])
    obs = _serve_and_drive(wb, "raw", pdir, {"hold": hold, "release": rel, "release2": rel2, "other": "rec_B"})
    wb.detect = held.orig
    # the refusals the scenario provokes: the engine busy with the held detection (409, any call), the burst setting refused (400)
    busy = set(("409", q["url"][len(obs["_base"]):]) for q in obs["requests"] if "/api/call/" in q["url"])
    _common(obs, expected_net=busy | {("400", "/api/call/workbench/set_settings")})
    st = obs["steps"]
    fin = st["final"]
    assert fin["app"] == {"errors": [], "warnings": [], "missing": []}, fin["app"]
    T = float(wb.describe()["duration_s"])
    assert wb.describe()["name"] == "rec_A"

    # 1. not detected: the one action in every panel of the preset but the probe
    assert sorted(st["undetected"]["covers"]) == ["detect-map", "detect-raster", "detect-stats", "detect-trace"], st["undetected"]
    assert "not detected" in st["undetected"]["status"], st["undetected"]["status"]
    # the detection held: every panel waits; one word
    det = st["detecting"]
    waiting = sorted(k for k, v in det["panels"].items() if v["waiting"])
    assert waiting == ["map", "raster", "stats", "trace"], det["panels"]
    assert det["statusJob"] == "Computing" and det["shellWait"] == "Computing", det
    assert held.calls[0] == {"t0": None, "t1": None, "name": None}, held.calls
    d = st["detected"]
    assert not d["covers"] and "detection" in d["status"], d
    assert [c["method"] for c in d["calls"]].count("detect") == 1, d["calls"]
    # the legend's counts: the engine's status()
    stat = wb.status()
    assert stat["counts"]["below"] == len(SILENT), stat["counts"]
    want = ["%d analysed" % stat["counts"]["ok"], "%d excluded" % stat["counts"]["hand"], "%d below threshold" % stat["counts"]["below"]]
    assert d["legend"] == want, (d["legend"], want)

    # 2. another caller's detection held while the span changed: previous drawings, dimmed, "Computing"
    h = st["held"]
    prev = sorted(k for k, v in h["panels"].items() if v["waiting"] and v["previous"])
    assert set(["map", "raster", "stats"]) <= set(prev), h["panels"]
    assert h["statusJob"] == "Computing", h
    assert held.calls[1]["name"] == "rec_B", held.calls
    t1 = round(T - 1.0, 6)          # ten presses of the left arrow on the end handle, 0.1 s each
    assert st["span"]["span"] == "span 0.0\u2013%.1f s" % t1 and st["span"]["t1"] == "%g s" % t1, st["span"]
    spanned = [c for c in st["span"]["calls"] if c["args"].get("t1") == t1]
    assert set(c["method"] for c in spanned) >= {"statistics", "spikes", "map", "boxes"}, sorted(set(c["method"] for c in spanned))

    # 3. the map's statistic, its two ends and the removed count against the engine
    ms = st["mapStat"]
    mcall = [c for c in ms["calls"] if c["method"] == "map"]
    assert mcall and mcall[-1]["args"] == {"stat": "burst_rate_per_min", "t0": 0, "t1": t1, "px_per_pitch": 8, "smooth_um": 0}, mcall
    M = wb.map("burst_rate_per_min", 0.0, t1, px_per_pitch=8, smooth_um=0.0)
    V, Mk = np.asarray(M["V"]), np.asarray(M["M"])
    lo, hi = float(V[Mk == 1].min()), float(V[Mk == 1].max())
    assert ms["name"] == "Burst rate" and ms["lo"] == _fmt("burst_rate_per_min", lo) and ms["hi"] == _fmt("burst_rate_per_min", hi) + "\u00a0bursts/min", (ms, lo, hi)
    m0 = wb.map("rate_hz", 0.0, T, px_per_pitch=8, smooth_um=0.0)
    V0, M0 = np.asarray(m0["V"]), np.asarray(m0["M"])
    cells = m0["grid"]["cell"]
    removed0 = sum(1 for e, rc in cells.items() if M0[rc[0], rc[1]] != 1)
    assert d["mapLo"] == _fmt("rate_hz", float(V0[M0 == 1].min())) and d["mapHi"] == _fmt("rate_hz", float(V0[M0 == 1].max())) + "\u00a0Hz", d
    assert d["removed"] == "%d removed" % removed0, (d["removed"], removed0)

    # Raster | Raw traces: a raw_view job of the raster's electrodes over the time view
    rw = st["raw"]
    rv = _calls(rw["calls"], "raw_view")
    ok_ids = sorted(int(e) for e, s in wb.status()["status"].items() if s == "ok")
    assert rv and rv[-1]["args"]["electrodes"] == ok_ids and rv[-1]["args"]["t0"] == 0 and rv[-1]["args"]["t1"] == t1, rv
    assert rw["panel"]["info"]["mode"] == "lines" and rw["panel"]["info"]["rows"] == len(ok_ids), rw["panel"]

    # comparing two cultures: one boxes call over both, rec_B clipped, the n of every box
    cp = st["compare"]
    bx = [c for c in _calls(cp["calls"], "boxes") if c["args"].get("names") == ["rec_A", "rec_B"]]
    assert bx, _calls(cp["calls"], "boxes")
    a = bx[-1]["args"]
    B = wb.boxes(a["stats"], names=a["names"], t0=a["t0"], t1=a["t1"])
    assert B["spans"]["rec_B"] == [0.0, 4.0], B["spans"]
    ns = [row["box"]["n"] for s in a["stats"] for row in B["stats"][s]["rows"] if row["box"]]
    assert cp["panel"]["info"]["ns"] == ns, (cp["panel"]["info"]["ns"], ns)
    assert cp["spans"] == "rec_A\u00a00\u2013%g\u00a0s \u00b7 rec_B\u00a00\u20134\u00a0s" % t1, cp["spans"]

    # 4. the arrangement: my own -- the panels shown, their requests, their numbers
    ar = st["arranged"]
    assert sorted(ar["shown"]) == sorted(["p-probe", "p-map", "p-isi", "p-summary", "p-raster", "p-train"]), ar["shown"]
    assert _calls(ar["calls"], "isi"), [c["method"] for c in ar["calls"]]
    e = ar["panels"]["train"]["info"]["e"]
    S1 = wb.statistics(0.0, t1)
    assert ar["trainStats"] == "%d spikes \u00b7 %d bursts" % (S1[e]["n"], S1[e]["burst_count"]), (ar["trainStats"], e, S1[e])
    isi = wb.isi([e], 0.0, t1, window_ms=100.0, bin_ms=1.0)
    assert ar["panels"]["isi"]["info"]["rows"] == [{"e": e, "n": int(isi[e]["n_in_window"]), "max": int(np.max(isi[e]["counts"]))}], (ar["panels"]["isi"], isi[e]["n_in_window"])
    keys = ["rate_hz", "isi_cv", "mean_isi_s", "burst_rate_per_min", "burst_spike_fraction"]
    SB = wb.boxes(["rate_hz", "burst_rate_per_min"], names=["rec_A"], t0=0.0, t1=t1)   # guided: the layer-0 keys of Culture
    rows = []
    for k, name, unit in (("rate_hz", "Firing rate", "Hz"), ("burst_rate_per_min", "Burst rate", "bursts/min")):
        b = SB["stats"][k]["rows"][0]["box"]
        rows.append("%s%s (%s\u2013%s)%s \u00b7 n %d" % (name, _fmt(k, b["med"]), _fmt(k, b["q1"]), _fmt(k, b["q3"]), unit, b["n"]))
    assert ar["sum"] == rows, (ar["sum"], rows)
    del keys

    # 5. excluding the electrode picked: the setting sent, the legend from the engine, then included again
    ex = st["excluded"]
    picked = st["picked"]
    assert len(picked) == 1, (picked, st.get("pickDebug"))
    sc = _calls(ex["calls"], "set_settings")
    assert sc and sc[0]["args"] == {"changes": {"excluded": picked}}, sc
    assert "1 excluded" in ex["legend"], ex["legend"]
    assert st["included"]["legend"][1] == "0 excluded" and wb.settings()["excluded"] == [], (st["included"], wb.settings()["excluded"])

    # 6. a refused setting: the engine's line, the control back to the value in force
    rf = st["refused"]
    sc = _calls(rf["calls"], "set_settings")
    sent = dict(wb.settings()["bursts"], min_spikes=1)       # the five thresholds, one changed
    assert sc and sc[-1]["args"] == {"changes": {"bursts": sent}}, sc
    try:
        wb.set_settings({"bursts": sent})
        raise AssertionError("the engine accepted min_spikes 1")
    except ValueError as err:
        line = str(err)
    assert rf["err"] == line and rf["value"] == "3", (rf, line)
    assert wb.settings()["bursts"]["min_spikes"] == 3

    # 7. the layers
    L = st["layers"]
    assert L["guided"]["mapChips"] == ["Spike count [spikes]", "Firing rate [Hz]", "Burst rate [bursts/min]"], L["guided"]
    assert len(L["standard"]["mapChips"]) == 7 and L["standard"]["smooth"] and not L["guided"]["smooth"], L
    assert not L["guided"]["lib"] and not L["standard"]["lib"] and "sort_by_depth" in L["expert"]["lib"] and "sort_by_depth" in L["author"]["lib"], L
    assert not L["guided"]["json"] and not L["standard"]["json"] and L["expert"]["json"] and L["author"]["json"], L

    # 8. every preset at every size: drawn, audited; the numbers of the whole well and of the bursts list
    presets = {"Culture": ["p-map", "p-stats", "p-raster", "p-trace"], "Spikes": ["p-map", "p-well", "p-raster", "p-isi"],
               "Bursts": ["p-map", "p-stats", "p-raster", "p-bursts"]}
    for key, v in st["sizes"].items():
        m = key.split("_")[0]
        if m in presets:
            assert sorted(v["shown"]) == sorted(presets[m]), (key, v["shown"])
            _audit_ok(key, v["audit"], presets[m])
            assert not any(p["waiting"] for p in v["panels"].values()), (key, v["panels"])
        else:
            _audit_ok(key, v["audit"])
    sp = st["sizes"]["Spikes_1440x900"]
    W1 = wb.boxes(["rate_hz"], names=["rec_A"], t0=0.0, t1=t1)["stats"]["rate_hz"]["rows"][0]["box"]
    assert sp["well"] == "%d of %d electrodes" % (W1["n"], wb.status()["counts"]["ok"]), (sp["well"], W1["n"])
    bu = st["sizes"]["Bursts_1440x900"]
    fe = int(bu["bursts"].split("electrode ")[1])
    nb = len(wb.bursts(0.0, t1, [fe])[fe])
    assert bu["bursts"] == "%d bursts \u00b7 electrode %d" % (nb, fe), (bu["bursts"], nb)
    for pal, v in st["palettes"].items():
        assert "pal-" + pal in v["html"].split(), (pal, v["html"])
        assert all(c["drawn"] > 0 for c in v["canvases"] if c["cv"] and c["w"] >= 40), (pal, v["canvases"])
    for p in obs["shots"]:
        assert os.path.getsize(p) > 5000, p
    n_api = sum(1 for q in obs["requests"] if "/api/" in q["url"])
    print("[T52b] %s; %.0f s; %d requests, all to %s (%d /api/); %d engine calls logged by the page; detect held "
          "then done; map %s..%s (%d removed), legend %s; spans after the slider t1 = %g; compare ns %s; train e%d %s; "
          "ISI n %d; well %s; bursts %s; refusal: %s; %d audits, empty"
          % (obs["driver"], obs["_seconds"], len(obs["requests"]), obs["_base"], n_api, len(fin["calls"]),
             d["mapLo"], d["mapHi"], removed0, d["legend"], t1, ns, e, ar["trainStats"], isi[e]["n_in_window"], sp["well"],
             bu["bursts"], rf["err"], len(obs["audits"])))
    print("[T52b] screenshots in %s:" % obs["_shots"])
    for p in obs["shots"]:
        print("    " + p)


def test_t52c_trains():
    pdir = _need_browser()
    wb = _trains_engine()
    wb.open("trains_C")
    wb.set_settings({"extraction": dict(TWB.EXTRACTION), "W": 25})     # the extractor's 9 x 9 subsets need more electrodes
    obs = _serve_and_drive(wb, "trains", pdir)
    _common(obs)
    st = obs["steps"]
    tr = st["trains"]
    assert tr["viewChips"] == ["Raster"] and not tr["detect"], tr
    assert "No SpikeInterface object exists for a recording that arrives as spike trains." in tr["meta"], tr["meta"]
    for sz in SIZES:
        _audit_ok("trains_" + sz, st["trainsAudit_" + sz], ["p-map", "p-stats", "p-raster", "p-trace"])
    assert not _calls(st["calls"], "detect") and not _calls(st["calls"], "raw_view"), [c["method"] for c in st["calls"]]
    print("[T52c] %s; the spike-train recording %s: Raster only, no detection asked, the Culture preset drawn and "
          "audited at %s; screenshots in %s" % (obs["driver"], st["load"]["rec"], ", ".join(SIZES), obs["_shots"]))


CHECKS = [("test_t52a_files", test_t52a_files),
          ("test_t52b_raw", test_t52b_raw),
          ("test_t52c_trains", test_t52c_trains)]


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
                where = traceback.extract_tb(exc.__traceback__)[-1]
                rows.append((name, "FAIL", ("line %d: " % where.lineno) + str(exc)[:4000], time.time() - t1))
            except Exception:
                bad += 1
                rows.append((name, "ERROR", traceback.format_exc()[-4000:], time.time() - t1))
    finally:
        _cleanup()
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
