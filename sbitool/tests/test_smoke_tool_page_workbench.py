#!/usr/bin/env python3
"""Smoke test of block 53: the preprocessing workbench page (specs/SPEC.md,
"Blocks 52 and 53: the two working layouts on recordings", "Test", and
"Block 53: the preprocessing workbench").

Block 50's REAL server on a REAL block 68 Workbench over a temporary folder
of two small raw recordings (planted spikes and bursts on a probe of two rows,
the second shorter) and one spike-train recording -- the fixture of block
68's suite (test_smoke_tool_workbench._fixture), imported, not copied. One
engine reads one kind of file (its adapter's reader), so the spike-train
recording is served by a second Workbench over the same folder, as block 68's
own suite does. Headless Chrome drives the page (sbitool/web/tests/
workbench_check.mjs, through the render harness's puppeteer-core when its
node_modules is found, else the DevTools protocol), one PHASE at a time; after
each phase the server is idle and the SAME engine is called directly here, so
that a number read from the page is compared with the engine's answer to the
same call. Each part SKIPs with its reason when node, Chrome, SpikeInterface
or the Sbi-extractor's checkout (SBIX_CLONE) is absent.

Checks
    test_t53a_files    the page, its generator and parts (sbitool/web/pages/src/
                       workbench/), its check and the route: pure ASCII with LF;
                       the generator gives the committed page byte for byte;
                       the format's parts (<x-dc>, helmet style only, one
                       data-dc-script whose logic has no "{{" and no closing
                       script tag); no URL of another host; ROUTES' workbench
                       entry names the page; the server sends it
    test_t53b_rest     the settings and a whole detection made in Python; the
                       page mounts with no console error, no runtime error, no
                       missing hole and no request off 127.0.0.1; the four
                       presets at 1440 x 900, 1280 x 800 and 1100 x 760: every
                       panel of the preset drawn (no blank canvas, none in
                       error), the compliance panel hidden without a reference,
                       no text over text, no text clipped, no canvas word over
                       another or outside its canvas (the rule is stated in the
                       check's header); three panels' numbers equal the
                       engine's for the same call (the map's value per
                       electrode, the box plots' n per statistic, the windows'
                       count); the four layers show and hide what the contract's
                       layers say; the four palettes; an "i" shows its text
    test_t53c_work     a fresh engine, nothing detected: the live preview (a
                       detect job on the span in view); a band-pass and a
                       reference set in the page change the raw view and, after
                       the preview, the spikes found; a band below 100 Hz
                       refused with the engine's own line beside the control,
                       which returns to the value in force; "Computing" over the
                       last drawing while a detection runs; excluding an
                       electrode by a click on the probe, the span, Raster |
                       Raw traces, the map's statistic, comparing two cultures
                       and the arrangement each change the page and the
                       requests; "Apply to the whole recording" ends with the
                       whole detection in force and saved; the Configuration
                       block equals Workbench.configuration(); the Compliance
                       page in its three states with a sidecar file written
                       here (and a path that cannot be read: the engine's line)
    test_t53d_trains   a spike-train recording: no Raw traces view, no Apply,
                       no raw-signal settings, the Metadata page's line; every
                       panel drawn

Run
    SBIX_CLONE=<the Sbi-extractor's checkout> PYTHONDONTWRITEBYTECODE=1 \\
        python3 sbitool/tests/test_smoke_tool_page_workbench.py [check ...]
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full
        message of every failure. Exit 1 if any check failed, errored or is
        still TODO. Chrome runs under `flock /tmp/heavy.lock`; the screenshots
        are kept in a temporary folder whose path is printed.
    Environment: SBITOOL_WEB_DRIVER=cdp forces the DevTools-protocol driver;
    SBITOOL_WEB_NODE_MODULES=<dir> names a node_modules holding
    puppeteer-core; SBITOOL_CHROME=<path> names Chrome.

Pure ASCII, LF only.
"""

import copy
import json
import logging
import os
import re
import subprocess
import sys
import tempfile
import threading
import traceback
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

from sbitool import server as S                                   # noqa: E402
from sbitool.tests import test_smoke_tool_web as T51              # noqa: E402
from sbitool.tests import test_smoke_tool_workbench as T68        # noqa: E402

TOKEN = "t0ken-of-the-workbench-page_" + "y" * 16
WEB = os.path.join(_REPO, "sbitool", "web")
PAGE = os.path.join(WEB, "pages", "workbench.dc.html")
CHECK = os.path.join(WEB, "tests", "workbench_check.mjs")
SRC = os.path.join(WEB, "pages", "src", "workbench")
SIZES = [[1440, 900], [1280, 800], [1100, 760]]
PRESETS = ("Signal", "Activity", "Windows", "Everything")
PHASE_TIMEOUT_S = 1800     # a phase takes one to three minutes; the lock may make it wait for others
EXCLUDE = 3                # the electrode the work phase excludes by a click on the probe
SPAN_END = 3.0             # the span's new end in the work phase [s]
SIDECAR = {"w_size": 0.02, "W": 30, "T_win": 0.6, "latent_spec": {"n_e": 3}}
_SHOTS = []


def _need_browser():
    if not T51._node():
        raise unittest.SkipTest("node is not installed: the browser driver is a node script")
    if not T51._chrome():
        raise unittest.SkipTest("no Chrome or Chromium found (set SBITOOL_CHROME)")
    T68._need()


def _shots():
    if not _SHOTS:
        _SHOTS.append(tempfile.mkdtemp(prefix="sbitool_page_workbench_shots_"))
    return _SHOTS[0]


def _engine(kind):
    from sbitool import workbench as WB
    f = T68._fixture()
    if kind == "raw":
        return WB.Workbench(f["folder"], "spikeinterface", pattern="rec_*", options=dict(f["raw_opt"]))
    return WB.Workbench(f["folder"], "spikeinterface", pattern="trains_*.npz",
                        options=copy.deepcopy(f["srt_opt"]))


def _phase(phase, wb, extra=None):
    """Serves wb on a real socket, runs one phase of the browser check, stops the server; returns
    the observations. The engine is idle when this returns."""
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    work = T51._tmpdir("pagewb")
    profile = os.path.join(work, "chrome-profile")
    os.makedirs(profile)
    out = os.path.join(work, "observed.json")
    app = S.create_app({"workbench": wb, "session": None}, TOKEN)
    server, base = S.serve(app, "127.0.0.1", 0)
    t = threading.Thread(target=server.serve_forever, name="page-workbench-server")
    t.start()
    cfg = {"phase": phase, "base": base, "token": TOKEN, "outdir": _shots(), "out": out,
           "chrome": T51._chrome(), "userDataDir": profile, "puppeteerDir": T51._puppeteer_dir(),
           "sizes": SIZES}
    cfg.update(extra or {})
    cfg_path = os.path.join(work, "config.json")
    with open(cfg_path, "w") as fh:
        json.dump(cfg, fh)
    try:
        r = subprocess.run(T51._heavy([T51._node(), CHECK, cfg_path]), capture_output=True,
                           text=True, timeout=PHASE_TIMEOUT_S, cwd=work)
    finally:
        server.shutdown()
        server.server_close()
        t.join(60)
    left = T51._leftovers(profile)
    assert not left, "processes left: %s" % left
    assert os.path.exists(out), "the driver wrote nothing: exit %d\n%s" % (r.returncode, r.stderr[-3000:])
    obs = json.load(open(out))
    assert r.returncode == 0 and "error" not in obs, "driver failed (%s): %s\n%s" % (
        obs.get("driver"), obs.get("error"), r.stderr[-2000:])
    obs["base"] = base
    return obs


def _clean_console(obs):
    """No error on the console, except the browser's own line for an HTTP refusal of the engine
    (400, a refusal the page shows as its line) or the server's 409 "busy" (retried): Chrome logs
    every HTTP error status. Returns the network lines allowed."""
    problems, allowed = [], []
    for m in obs["console"]:
        if m["type"] not in ("error", "pageerror", "assert", "warning", "warn"):
            continue
        if m["text"].startswith("Canvas2D: Multiple readback operations using getImageData"):
            continue      # the check's own audit reads the canvases' pixels back (getImageData), not the page
        st = re.search(r"Failed to load resource: the server responded with a status of (\d+)", m["text"])
        path = m.get("url", "")[len(obs["base"]):]
        if st and st.group(1) in ("400", "409") and (path.startswith("/api/call/workbench/")
                                                       or path.startswith("/api/jobs")):
            allowed.append((st.group(1), path))
        else:
            problems.append(m)
    assert not problems, problems
    assert obs["app"]["errors"] == [] and obs["app"]["missing"] == [], obs["app"]
    assert not [w for w in obs["app"]["warnings"] if "helmet" not in w], obs["app"]["warnings"]
    foreign = [q["url"] for q in obs["requests"]
               if not (q["url"].startswith(obs["base"] + "/") or q["url"].startswith("data:"))]
    assert not foreign, foreign
    assert not obs["failed"], obs["failed"]
    return allowed


def _calls(reqs, method):
    """The bodies of the calls (or jobs) of `method` among the requests observed."""
    out = []
    for q in reqs:
        if q["path"] == "/api/call/workbench/" + method:
            out.append(q["body"])
        elif q["path"] == "/api/jobs" and q["body"] and q["body"].get("method") == method:
            out.append(q["body"].get("args"))
    return out


def _enc(x):
    return json.loads(json.dumps(S.encode(x)))


def _audit_clean(a, where):
    assert not a["overlaps"], (where, "text over text", a["overlaps"][:6])
    assert not a["clips"], (where, "text clipped", a["clips"][:6])
    assert not a["canvas"], (where, "canvas words", a["canvas"][:6])
    assert not a["blank"], (where, "blank canvas", a["blank"])


def _panel(st, pid):
    return [p for p in st["panels"] if p["id"] == pid]


# ------------------------------------------------------------------ checks

def test_t53a_files():
    srcs = [os.path.join(SRC, n) for n in ("gen_workbench.py", "workbench_markup.html", "workbench_logic.js")]
    for path in [PAGE, CHECK, __file__] + srcs:
        raw = open(path, "rb").read()
        assert all(b < 128 for b in raw), "%s is not pure ASCII" % path
        assert b"\r" not in raw, "%s has CR line endings" % path
    src = open(PAGE).read()
    assert src.startswith("<x-dc><helmet><style>") and src.count("</x-dc>") == 1, "the format's shape"
    helmet = src[src.index("<helmet>"):src.index("</helmet>")]
    assert "<script" not in helmet and "<link" not in helmet, "the helmet holds style only"
    m = re.search(r"<script type=\"text/x-dc\" data-dc-script data-props='([^']*)'>\n(.*)\n</script>\n$", src, re.S)
    assert m, "one data-dc-script after </x-dc>"
    json.loads(m.group(1))
    logic = m.group(2)
    assert "{{" not in logic and "</script" not in logic and "class Component extends DCLogic" in logic
    for path in (PAGE, CHECK):
        hosts = re.findall(r"(?:https?:)?//([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})", open(path).read())
        assert not hosts, (path, hosts)
    import importlib.util
    spec = importlib.util.spec_from_file_location("gen_workbench", srcs[0])
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    assert gen.build() == src, "the generator does not give the committed page byte for byte"
    for path in srcs:
        assert "/home/" not in open(path).read() and "/tmp/" not in open(path).read(), path
    shell = open(os.path.join(WEB, "shell.js")).read()
    assert "{ id: 'workbench', engine: 'workbench', name: 'Preprocessing workbench', link: 'analysis', " \
           "page: '/web/pages/workbench.dc.html'," in shell
    app = S.create_app({"workbench": None, "session": None}, TOKEN)
    r = app.test_client().get("/web/pages/workbench.dc.html")
    assert r.status_code == 200 and r.data.decode() == src, r.status_code
    print("[T53a] the page %d bytes, its logic %d lines; check %d bytes; the route names the page; served"
          % (len(src), logic.count("\n") + 1, os.path.getsize(CHECK)))


def test_t53b_rest():
    _need_browser()
    wb = _engine("raw")
    T68._clear_store()
    wb.open("rec_A")
    T68._settings_on(wb)                     # the band-pass and the reference by row, 2 x 3 regions, W 25
    wb.detect()                              # the whole recording: every panel has its data
    obs = _phase("rest", wb)
    allowed = _clean_console(obs)
    st = obs["steps"]
    assert st["mounted"] and st["layer0"] == "guided", st.get("mounted")
    reg = json.load(open(os.path.join(WEB, "shared", "panels.json")))["presets"]["bench"]
    for sz in SIZES:
        for p in PRESETS:
            k = "%dx%d:%s" % (sz[0], sz[1], p)
            o = st["presets"][k]
            assert o["idle"], k
            want = sorted(v for v in reg[p]["slots"].values() if v != "checks")
            got = sorted(q["id"] for q in o["panels"])
            assert got == want, (k, got, want)
            assert all(q["state"] == "ready" for q in o["panels"]), (k, o["panels"])
            for q in o["panels"]:
                assert q["w"] > 50 and q["h"] > 50, (k, q)
                assert o["drawn"].get(q["id"], {}).get("fn"), (k, q["id"], o["drawn"].get(q["id"]))
            _audit_clean(o["audit"], k)
            assert o["audit"]["canvases"] >= len(want), (k, o["audit"]["canvases"])
    # three panels' numbers against the engine's same calls
    m = re.match(r"([0-9.]+)\D+([0-9.]+) s", st["numbers"]["span"])
    t0, t1 = float(m.group(1)), float(m.group(2))
    ev = st["numbers"]["everything"]
    mp = wb.map("rate_hz", t0, t1, px_per_pitch=8, smooth_um=0.0)
    grid = mp["grid"]
    n_cmp = 0
    for c in ev["map"]["cells"]:
        r, cc = grid["cell"][int(c["e"])] if int(c["e"]) in grid["cell"] else grid["cell"][str(c["e"])]
        assert c["M"] == int(mp["M"][r][cc]), c
        if c["M"] == 1:
            assert c["v"] == float(mp["V"][r][cc]), (c, float(mp["V"][r][cc]))   # one float64, carried as JSON
            n_cmp += 1
    stats = [b["stat"] for b in ev["stats"]["boxes"]]
    bx = wb.boxes(stats, names=["rec_A"], t0=t0, t1=t1)
    for b in ev["stats"]["boxes"]:
        row = bx["stats"][b["stat"]]["rows"][0]
        want_n = row["box"]["n"] if row["box"] else 0
        assert b["rows"][0]["n"] == want_n, (b["stat"], b["rows"][0]["n"], want_n)
        if row["box"]:
            for q in ("q1", "med", "q3"):
                assert b["rows"][0]["X"] is not None
    wbands = wb.window_bands()
    assert st["numbers"]["windows"]["raster"]["windows"] == wbands["n"], (st["numbers"]["windows"]["raster"], wbands["n"])
    # the layers
    L = st["layers"]
    assert L["guided"]["editable"] == 0 and L["standard"]["editable"] == 0 and L["expert"]["editable"] == 0
    assert L["author"]["editable"] > 5, L["author"]["editable"]
    assert "detect_method" not in L["guided"]["settings"] and "detect_method" in L["standard"]["settings"]
    assert "grid_width" not in L["standard"]["settings"] and "grid_width" in L["expert"]["settings"]
    assert L["guided"]["metaLib"] == 0 and L["standard"]["metaLib"] == 0 and L["expert"]["metaLib"] > 0
    assert not L["standard"]["statePipe"] and L["expert"]["statePipe"] and L["author"]["statePipe"]
    assert L["guided"]["stateArgs"] == 0 and L["standard"]["stateArgs"] > 0
    assert L["guided"]["toolRows"] == 0 and L["standard"]["toolRows"] > 0
    assert not L["standard"]["arrJson"] and L["expert"]["arrJson"]
    assert len(L["guided"]["mapStats"]) < len(L["standard"]["mapStats"]) < len(L["expert"]["mapStats"])
    for k, o in L.items():
        _audit_clean(o["audit"], "layer " + k)
    # the palettes
    pals = json.load(open(os.path.join(WEB, "shared", "palettes.json")))["order"]
    assert sorted(st["palettes"]) == sorted(pals)
    for p, o in st["palettes"].items():
        assert "pal-" + p in o["html"].split() and not o["blank"] and o["canvases"] >= 2, (p, o)
    assert st["explain"]["card"] and "Bin width" in st["explain"]["card"], st["explain"]
    print("[T53b] driver %s; %d requests, all to 127.0.0.1; %d presets x %d sizes, every panel drawn, "
          "audit clean; the map's %d analysed values, %d box plots' n and %d windows equal to the engine's; "
          "4 layers, 4 palettes; the console's network lines allowed: %s"
          % (obs["driver"], len(obs["requests"]), len(PRESETS), len(SIZES), n_cmp, len(stats),
             wbands["n"], sorted(set(allowed))))


def test_t53c_work():
    _need_browser()
    T68._clear_store()
    wb = _engine("raw")
    side = os.path.join(T51._tmpdir("pagewb_sidecar"), "shard_0000.json")
    with open(side, "w") as fh:
        json.dump(SIDECAR, fh)
    obs = _phase("work", wb, {"exclude": EXCLUDE, "spanEnd": SPAN_END, "other": "rec_B", "sidecar": side})
    _clean_console(obs)
    st = obs["steps"]
    assert st["mounted"]
    # the live preview: a detection of the span, then a band-pass and a reference set in the page
    pre = st["preproc"]
    sets = _calls(pre["requests"], "set_settings")
    assert sets[0]["changes"]["preprocessing"][0]["name"] == "bandpass_filter", sets
    assert sets[-1]["changes"]["preprocessing"][-1] == {"name": "common_reference",
                                                       "params": {"operator": "average", "by": "probe_row"}}, sets
    dets = _calls(pre["requests"], "detect")
    assert dets and all("t0" in d and "t1" in d for d in dets), dets
    assert _calls(pre["requests"], "raw_view"), "the raw view is asked again"
    b_raw, a_raw = st["before"]["wb"]["panels"]["raster"], pre["after"]["wb"]["panels"]["raster"]
    assert b_raw["fn"] == "raw" and a_raw["fn"] == "raw"
    assert a_raw["scale"] != b_raw["scale"], (b_raw["scale"], a_raw["scale"])
    assert b_raw["dots"] == 0 and a_raw["dots"] > 0, (b_raw["dots"], a_raw["dots"])
    assert "Band-pass 300" in pre["chain"] and "Reference: average per probe row" in pre["chain"], pre["chain"]
    # the refused band
    rf = st["refused"]
    try:   # the same call the page made: the typed number travels as the JSON number 50
        wb.set_settings({"preprocessing": [{"name": "bandpass_filter", "params": {"freq_min": 50, "freq_max": 3000.0, "filter_order": 2}},
                                           {"name": "common_reference", "params": {"operator": "average", "by": "probe_row"}}]})
        raise AssertionError("the engine accepts a band below 100 Hz")
    except ValueError as exc:
        line = str(exc).split("\n")[0]
    assert rf["line"] == line, (rf["line"], line)
    assert float(rf["value"]) == 300.0 and rf["shown"].startswith("300"), rf
    # "Computing" over the last drawing while the detection runs
    dur = st["during"]
    assert dur, "no panel was seen computing"
    assert any("Computing" in p["words"] and p["varied"] > 50 for p in dur), dur
    # excluding an electrode by a click on the probe
    ex = st["exclude"]
    assert ex["point"], ex
    assert {"changes": {"excluded": [EXCLUDE]}} in _calls(ex["requests"], "set_settings"), ex["requests"]
    mc = [c for c in ex["after"]["wb"]["panels"]["map"]["cells"] if int(c["e"]) == EXCLUDE][0]
    assert mc["M"] == 0 and mc["v"] is None, mc
    assert ex["after"]["wb"]["panels"]["probe"]["status"][str(EXCLUDE)] == "hand"
    # the span
    sp = st["span"]
    spk = _calls(sp["requests"], "spikes")
    assert {"t0": 0.0, "t1": SPAN_END} in spk or {"t0": 0, "t1": SPAN_END} in spk, spk
    assert sp["after"]["wb"]["panels"]["raster"]["view"][1] == SPAN_END
    # Raster | Raw traces
    assert _calls(st["viewRaw"]["requests"], "raw_view") and st["viewRaw"]["after"]["wb"]["panels"]["raster"]["fn"] == "raw"
    assert st["viewRaster"]["after"]["wb"]["panels"]["raster"]["fn"] == "raster"
    # the map's statistic
    ms = _calls(st["mapStat"]["requests"], "map")
    assert ms and ms[-1]["stat"] == "n", ms
    # two cultures compared
    cp = st["compare"]
    assert {"name": "rec_B"} in _calls(cp["requests"], "open")
    assert any(d.get("name") == "rec_B" for d in _calls(cp["requests"], "detect")), cp["requests"]
    bxs = _calls(cp["requests"], "boxes")
    assert bxs and bxs[-1]["names"] == ["rec_A", "rec_B"], bxs
    rows = cp["after"]["wb"]["panels"]["stats"]["boxes"][0]["rows"]
    assert [r["recording"] for r in rows] == ["rec_A", "rec_B"], rows
    assert "rec_B 0" in cp["caption"] and "2.5 s" in cp["caption"], cp["caption"]
    want_b = wb.boxes([b["stat"] for b in cp["after"]["wb"]["panels"]["stats"]["boxes"]], names=["rec_A", "rec_B"],
                      t0=0.0, t1=SPAN_END)
    for b in cp["after"]["wb"]["panels"]["stats"]["boxes"]:
        for i, r in enumerate(b["rows"]):
            bb = want_b["stats"][b["stat"]]["rows"][i]["box"]
            assert r["n"] == (bb["n"] if bb else 0), (b["stat"], r, bb)
    # the arrangement
    ar = st["arrange"]
    got = sorted(p["id"] for p in ar["after"]["panels"])
    assert json.loads(ar["stored"])["arrangement"] == "side-two", ar["stored"]
    assert got != sorted(p["id"] for p in cp["after"]["panels"]) and len(got) == 3, got
    # Apply to the whole recording
    ap = st["apply"]
    assert {} in _calls(ap["requests"], "detect"), ap["requests"]
    assert ap["state"] == "In force: the whole recording, saved", ap["state"]
    assert wb.describe()["detected"]["scope"] == "whole"
    assert wb.state()["steps"][0] == dict(wb.state()["steps"][0], name="detection", scope="whole", saved=True)
    # the configuration block
    assert json.loads(st["config"]["text"]) == _enc(wb.configuration()), st["config"]["text"]
    assert st["config"]["copied"] and json.loads(st["config"]["copied"]) == _enc(wb.configuration())
    # the compliance in its three states
    c = st["comply"]
    assert c["none"]["state"] == "none" and c["none"]["title"] == "No simulated data given: nothing is checked"
    assert c["none"]["mark"] == c["none"]["title"] and not c["none"]["panel"]
    want = wb.compliance(sidecar_path=side)
    assert c["known"]["state"] == "known" and want["state"] == "known"
    assert [r[0] for r in c["known"]["rows"]] == [r["name"] for r in want["rows"]], c["known"]["rows"]
    assert [r[-1] for r in c["known"]["rows"]] == [r["outcome"] for r in want["rows"]], c["known"]["rows"]
    assert c["known"]["title"] == ("Compliant with the simulated data" if want["ok"] else "Not compliant with the simulated data")
    assert c["known"]["panel"], "the compliance panel is shown in state (iii) (Everything)"
    try:
        wb.compliance(sidecar_path=side + ".missing")
        raise AssertionError("a missing sidecar is read")
    except ValueError as exc:
        assert c["bad"]["err"] == str(exc).split("\n")[0], (c["bad"]["err"], str(exc))
    assert c["off"]["state"] == "off" and c["off"]["title"] == "Not part of this workflow" and c["off"]["mark"] is None
    assert "Detection" in st["state"]["text"] and "Band-pass" in st["state"]["text"]
    print("[T53c] driver %s; %d requests; preview detections %d, the raw scale %.4g -> %.4g, spikes in view "
          "%d -> %d; refused: %r; computing over the last drawing on %s; excluded %d; span to %.1f s; "
          "compared rec_A and rec_B; arrangement side-two kept; whole detection saved; configuration and "
          "compliance (%d rows) equal to the engine's"
          % (obs["driver"], len(obs["requests"]), len(dets), b_raw["scale"], a_raw["scale"], b_raw["dots"],
             a_raw["dots"], rf["line"], [p["id"] for p in dur], EXCLUDE, SPAN_END, len(want["rows"])))


def test_t53d_trains():
    _need_browser()
    wb = _engine("trains")
    wb.open("trains_C")
    wb.set_settings({"extraction": dict(T68.EXTRACTION), "W": 25})   # regions the 8 electrodes can form
    obs = _phase("trains", wb)
    _clean_console(obs)
    st = obs["steps"]
    assert st["mounted"]
    r = st["rest"]
    assert not r["viewSwitch"] and not r["apply"], r
    assert "group-raw" not in r["groups"] and "group-det" not in r["groups"], r["groups"]
    assert st["meta"] == "No SpikeInterface object exists for a recording that arrives as spike trains.", st["meta"]
    panels = r["state"]["panels"]
    assert panels and all(p["state"] == "ready" for p in panels), panels
    _audit_clean(r["audit"], "trains")
    print("[T53d] driver %s; a spike-train recording: %s drawn, no raw view, no Apply"
          % (obs["driver"], sorted(p["id"] for p in panels)))


CHECKS = [("test_t53a_files", test_t53a_files),
          ("test_t53b_rest", test_t53b_rest),
          ("test_t53c_work", test_t53c_work),
          ("test_t53d_trains", test_t53d_trains)]


def main():
    want = sys.argv[1:]
    unknown = [w for w in want if w not in dict(CHECKS)]
    if unknown:
        print("unknown check(s): %s" % unknown)
        return 2
    rows, details = [], []
    try:
        for name, fn in CHECKS:
            if want and name not in want:
                continue
            try:
                fn()
                rows.append((name, "PASS", ""))
            except unittest.SkipTest as exc:
                rows.append((name, "SKIP", str(exc)))
            except NotImplementedError as exc:
                rows.append((name, "TODO", str(exc)))
            except AssertionError as exc:
                rows.append((name, "FAIL", str(exc)[:120]))
                details.append((name, traceback.format_exc()))
            except Exception as exc:                       # noqa: BLE001 -- the table reports it
                rows.append((name, "ERROR", "%s: %s" % (type(exc).__name__, str(exc)[:110])))
                details.append((name, traceback.format_exc()))
    finally:
        T68._cleanup()
        T51._cleanup()
    # the package's table (block 57 reads it), then each message as a `== name: RESULT`
    # section [amended 2026-12-01: the second tester's F3]
    print()
    print("| check | result | seconds |")
    print("|---|---|---|")
    for name, st, msg in rows:
        print("| %s | %s | nan |" % (name, st))   # the checks are not timed one by one
    for name, st, msg in rows:
        if msg:
            print("\n== %s: %s\n%s" % (name, st, msg))
    for name, tb in details:
        print("\n--- %s\n%s" % (name, tb))
    if _SHOTS:
        print("\nscreenshots: %s" % _SHOTS[0])
    bad = [r for r in rows if r[1] in ("FAIL", "ERROR", "TODO")]
    print("\n%d of %d checks pass" % (sum(1 for r in rows if r[1] == "PASS"), len(rows)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
