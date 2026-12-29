#!/usr/bin/env python3
"""Smoke test of block 54: the session's page (specs/SPEC.md block 54, its "Test"; sec. 2.8, "The layers of use"
and "Progress while something runs"; checks T54*).

Fixture: block 49's (sbitool/tests/test_smoke_tool_session.py `_case`, imported: a spike-train recording of 16
electrodes on a 4 x 4 grid, 29.8 s, and a bundle exported with an extraction at the bank's bin width; about two
minutes to build). Block 50's REAL server (server.create_app, server.serve) on a REAL Session over it; headless
Chrome driven by sbitool/web/tests/session_check.mjs through the render harness's puppeteer-core (SKIP without
node, Chrome, puppeteer-core, torch or the extractor's checkout). The Session's `infer` is wrapped so that a call
made while the driver's hold file exists stops at its first progress record until the driver's release file
appears: an inference can be seen running. The oracle is a SECOND Session on the same files, called directly.

Checks
    test_t54a_files      the page equal byte for byte to what sbitool/web/pages/src/session/gen_session.py writes;
                         the page, its sources, the check and this suite: ASCII, LF; no path of this machine in the
                         sources; no URL of another host; parsed by runtime.parsePage and its logic compiled (node);
                         registered as the session route's page in shell.js (the one line); served as it is
    test_t54b_drawings   the drawings this block adds to draw.js: draw.test.mjs (node; block 72's checks and this
                         block's) and the gallery's session panels (draw_gallery.html?session=1) in the four
                         palettes in headless Chrome: every canvas drawn, no text over text, none outside its canvas,
                         no error
    test_t54c_page       the page on the real session, in this order: mounts with no console error, no runtime
                         error, no hole missing and no request off 127.0.0.1; the windows of the span (a job) equal
                         Session.windows(); an inference held: its progress at the guided (a sentence, a bar, the
                         time), standard (also the stages and the counts) and expert (also the live numbers) layers,
                         the summary in the page's bar, "Computing" in the status row; then the result: each
                         parameter's pooled median and interval, the number of windows and the flagged share equal
                         to Session.infer's for the same call (numbers and their text); what sec. 2.8 lists for each
                         layer present and what it lists for a higher layer absent, step by step; the windows' list,
                         one window's posterior and gate and its per-network values equal to the engine's
                         (block 76); the command and what it does not express equal to reproduce(); the author's
                         commands and the card's text; a second inference held while the posterior is shown: its
                         panels wait under "Computing", then redraw; every step at 1440 x 900, 1280 x 800 and
                         1100 x 760 at the guided and author layers and two steps in the four palettes: no blank
                         canvas, no text over text, none clipped, no canvas word over another or past its edge
                         (screenshots saved); a span changed by the keyboard sends windows(t0, t1) and equals the
                         engine's; a span without a whole window: the engine's refusal line; excluding an electrode
                         sends set_excluded, asks the subregions again (equal to the engine's under that exclusion)
                         and drops the result

The audit is the render harness's rule (README "The audit"), re-implemented in session_check.mjs as in block 52's
analysis_check.mjs: the harness runs its own stand-in runtime and cannot mount a page that talks to a server.

Run
    PYTHONDONTWRITEBYTECODE=1 SBIX_CLONE=/path/to/Sbi-extractor python3 sbitool/tests/test_smoke_tool_page_session.py [check ...]
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full message of every failure. Exit 1 if any
        check failed, errored or is still TODO. The suite takes no lock itself (block 75, F3); on a shared machine
        run it under the machine's lock. The screenshots stay in a temporary folder whose path is printed.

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

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
for p in (_REPO, _HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import test_smoke_tool_web as TWEB  # noqa: E402  (block 51's helpers: node, Chrome, puppeteer, the lock)
from sbitool import server as S  # noqa: E402

TOKEN = "t0ken-of-the-session-test_" + "z" * 16
WEB = os.path.join(_REPO, "sbitool", "web")
PAGE = os.path.join(WEB, "pages", "session.dc.html")
CHECK = os.path.join(WEB, "tests", "session_check.mjs")
GEN_DIR = os.path.join(WEB, "pages", "src", "session")
SIZES = ["1440x900", "1280x800", "1100x760"]
TIMEOUT_S = 1800
_TMP = []


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)
    del _TMP[:]
    if "TS" in _MOD:
        _MOD["TS"]._cleanup()


_MOD = {}


def _ts():
    """Block 49's suite (its fixture), imported once."""
    if "TS" not in _MOD:
        try:
            import torch  # noqa: F401
        except ImportError:
            raise unittest.SkipTest("torch is not installed: the session's inference needs it")
        import test_smoke_tool_session as TS
        _MOD["TS"] = TS
    return _MOD["TS"]


def _need_browser():
    if not TWEB._node():
        raise unittest.SkipTest("node is not installed: the browser driver is a node script")
    if not TWEB._chrome():
        raise unittest.SkipTest("no Chrome or Chromium found (set SBITOOL_CHROME)")
    pdir = TWEB._puppeteer_dir()
    if not pdir:
        raise unittest.SkipTest("puppeteer-core not found (the render harness's node_modules, or "
                                "SBITOOL_WEB_NODE_MODULES)")
    return pdir


# ------------------------------------------------------------------ the page's ways of writing a number

def _f3(x):
    """The page's _f3: String(Number(x.toPrecision(3))) for the values seen here."""
    if x is None:
        return "\u2013"
    return _js_num(float("%.3g" % x))


def _f6(x):
    return _js_num(float("%.6g" % x))


def _js_num(v):
    """JavaScript's String() of a double in [1e-6, 1e21) (the values here), as Python writes it."""
    if v == int(v) and abs(v) < 1e21:
        return str(int(v))
    return repr(v)


# ------------------------------------------------------------------ the held inference

class _Held:
    """The session's infer, wrapped: a call made while `hold` exists removes it and, after its first progress
    record has been handed to the server, waits until the next release file of `releases` exists."""

    def __init__(self, sess, hold, releases):
        self.orig, self.hold, self.releases, self.k = sess.infer, hold, list(releases), 0
        self.calls = []
        sess.infer = self

    def __call__(self, progress=None, **kw):
        self.calls.append(dict(kw))
        rel = None
        if os.path.exists(self.hold) and self.k < len(self.releases):
            os.remove(self.hold)
            rel, self.k = self.releases[self.k], self.k + 1
        first = [True]

        def prog(rec):
            if progress is not None:
                progress(rec)
            if rel and first[0]:
                first[0] = False
                t_end = time.time() + 600
                while not os.path.exists(rel) and time.time() < t_end:
                    time.sleep(0.05)
        return self.orig(progress=prog, **kw)


def _serve_and_drive(engine, scenario, pdir, extra=None):
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    work = _tmpdir("s54")
    shots = tempfile.mkdtemp(prefix="sbitool_session_shots_%s_" % scenario)     # kept: printed
    profile = os.path.join(work, "chrome-profile")
    os.makedirs(profile)
    out = os.path.join(work, "observed.json")
    app = S.create_app({"session": engine, "workbench": None}, TOKEN)
    server, base = S.serve(app, "127.0.0.1", 0)
    t = threading.Thread(target=server.serve_forever, name="session-test-server")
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


def _common(obs):
    """No console error, no request off 127.0.0.1, no failed request."""
    base = obs["_base"]
    # the browser's own line for the server's 409 "busy" (a call made while a job runs; block 51's data layer retries
    # it when the job ends) is not an error of the page
    bad = [m for m in obs["console"] if m["type"] in ("error", "pageerror", "assert", "warning", "warn")
           and not m.get("url", "").startswith("pptr:")
           and not ("status of 409" in m["text"] and m.get("url", "").startswith(base + "/api/call/session/"))]
    assert not bad, bad[:5]
    foreign = [q["url"] for q in obs["requests"] if not (q["url"].startswith(base + "/") or q["url"].startswith("data:"))]
    assert not foreign, foreign[:5]
    assert not obs["failed"], obs["failed"][:5]


def _audit_ok(a):
    where = a["name"]
    assert not a["overlaps"], "%s: text over text %s" % (where, a["overlaps"][:5])
    assert not a["clipped"], "%s: clipped text %s" % (where, a["clipped"][:5])
    assert not a["canvasOverlaps"], "%s: canvas words over each other %s" % (where, a["canvasOverlaps"][:5])
    assert not a["canvasOut"], "%s: canvas words past the edge %s" % (where, a["canvasOut"][:5])
    for c in a["canvases"]:
        if c["w"] >= 40 and c["h"] >= 30:
            assert c["drawn"] > 0, "%s: blank canvas %s" % (where, c)


# ------------------------------------------------------------------ checks

def test_t54a_files():
    srcs = [os.path.join(GEN_DIR, n) for n in sorted(os.listdir(GEN_DIR))]
    for path in [PAGE, CHECK, os.path.abspath(__file__)] + srcs:
        raw = open(path, "rb").read()
        assert b"\r" not in raw, "CR in %s" % path
        bad = [i for i, b in enumerate(raw) if b > 127]
        assert not bad, "non-ASCII byte in %s at %d" % (path, bad[0])
    for path in srcs:
        assert b"/home/" not in open(path, "rb").read(), "a path of this machine in %s" % path
    out = os.path.join(_tmpdir("s54_gen"), "session.dc.html")
    r = subprocess.run([sys.executable, os.path.join(GEN_DIR, "gen_session.py"), out], capture_output=True, text=True,
                       timeout=120)
    assert r.returncode == 0, r.stderr[-2000:]
    assert open(out, "rb").read() == open(PAGE, "rb").read(), "the generator's output differs from the committed page"
    src = open(PAGE).read()
    for url in re.findall(r"""(?:https?:)?//[A-Za-z0-9.-]+\.[A-Za-z]{2,}[^\s'")]*""", src):
        raise AssertionError("the page names %s" % url)
    shell = open(os.path.join(WEB, "shell.js")).read()
    line = [ln for ln in shell.splitlines() if "id: 'session'" in ln]
    assert len(line) == 1 and "page: '/web/pages/session.dc.html'" in line[0], line
    if TWEB._node():
        js = ("import(%s).then(function(m){var fs=require('fs');var p=m.parsePage(fs.readFileSync(%s,'utf8'));"
              "var C=new Function('DCLogic',p.script+';return Component')(m.DCLogic);"
              "console.log(JSON.stringify({ok:typeof C==='function',markup:p.markup.length,props:Object.keys(p.schema)}))})"
              ".catch(function(e){console.log(JSON.stringify({error:String(e)}));process.exitCode=1})"
              % (json.dumps("file://" + os.path.join(WEB, "runtime.js")), json.dumps(PAGE)))
        r = subprocess.run([TWEB._node(), "-e", js], capture_output=True, text=True, timeout=60)
        o = json.loads(r.stdout.strip().splitlines()[-1])
        assert o.get("ok") and o["markup"] > 1000 and o["props"] == ["layer"], (o, r.stderr[-2000:])
        r2 = subprocess.run([TWEB._node(), "--check", CHECK], capture_output=True, text=True, timeout=60)
        assert r2.returncode == 0, r2.stderr
        parsed = "parsed by runtime.parsePage, its logic compiled (node)"
    else:
        parsed = "node absent: not parsed"
    app = S.create_app({"session": None, "workbench": None}, TOKEN)
    c = app.test_client()
    resp = c.get("/web/pages/session.dc.html")
    assert resp.status_code == 200 and resp.get_data(as_text=True) == src
    resp.close()
    print("[T54a] the page (%d bytes) equal byte for byte to its generator's output (src/session/, %d files); "
          "ASCII + LF, no path of this machine, no foreign URL; %s; the session route's page in shell.js; served as "
          "it is" % (len(src), len(srcs), parsed))


def test_t54b_drawings():
    node = TWEB._node()
    if not node:
        raise unittest.SkipTest("node is not installed: the drawings' checks need it")
    r = subprocess.run([node, os.path.join(WEB, "tests", "draw.test.mjs")], capture_output=True, text=True, timeout=300)
    lines = r.stdout.strip().splitlines()
    assert r.returncode == 0 and lines and lines[-1].endswith("checks pass") \
        and not any(ln.startswith("FAIL") for ln in lines), r.stdout[-4000:] + r.stderr[-2000:]
    mine = [ln for ln in lines if ln.startswith("PASS block 54")]
    assert len(mine) == 5, mine
    pdir = _need_browser()
    obs = _serve_and_drive(None, "gallery", pdir)
    _common(obs)
    n = 0
    for pal in ("forest", "teal", "rose", "olive"):
        g = obs["steps"]["gallery_" + pal]
        assert g["done"] and not g["errors"], (pal, g["errors"][:3])
        assert len(g["canvases"]) == 10, (pal, len(g["canvases"]))
        for cv in g["canvases"]:
            assert cv["inkShare"] > 0.001, (pal, cv["id"], cv["inkShare"])
            assert not cv["overlaps"], (pal, cv["id"], cv["overlaps"][:5])
            assert not cv["outside"], (pal, cv["id"], cv["outside"][:5])
            n += 1
    print("[T54b] node: %s (%d of them this block's); the gallery's session panels in four palettes: %d canvases, "
          "none blank, no text over text or outside; screenshots in %s" % (lines[-1], len(mine), n, obs["_shots"]))


def test_t54c_page():
    pdir = _need_browser()
    TS = _ts()
    # At the evaluation's number of torch threads, as T49f and T76c (D-325): the page's inference runs
    # in the server's worker thread, the oracle's in this one, which the fixture leaves at 1 thread; at
    # unequal numbers the last float32 digits differ, and the command names each session's own number.
    TS._at_evaluation_threads(lambda: _page(TS, pdir))()


def _page(TS, pdir):
    """The body of T54c: the page against a second session of this process, the oracle."""
    c = TS._case()
    page_sess = TS._session()
    oracle = TS._session()
    work = _tmpdir("s54_hold")
    hold, rel1, rel2 = (os.path.join(work, n) for n in ("hold", "release", "release2"))
    held = _Held(page_sess, hold, [rel1, rel2])
    subs = oracle.subregions()
    excl = subs[0]["members"][1] if subs[0]["members"][1] != subs[0]["center"] else subs[0]["members"][2]
    obs = _serve_and_drive(page_sess, "page", pdir, {"hold": hold, "release": rel1, "release2": rel2, "exclude": excl,
                                                       "keysLeft": 15})
    _common(obs)
    st = obs["steps"]
    assert st["errors"] == [] and st["missing"] == {}, (st["errors"][:3], st["missing"])
    assert st["load"]["steps"] == ["recording", "regions", "model", "inference", "posterior", "summary"], st["load"]
    assert st["load"]["rec"] == oracle.describe()["recording"]["name"], st["load"]
    calls = st["calls"]
    assert calls[0]["method"] == "describe" and calls[1]["method"] == "excluded" and calls[1]["args"] == {}, calls[:2]

    # the windows of the span (a job) equal the engine's
    W = oracle.windows()
    w = st["windows"]
    assert {k: w["diag"][k] for k in W} == W, (w["diag"], W)
    assert w["count"].startswith("%d windows of %s s" % (W["n"], _f6(oracle.describe()["window_s"]))), w["count"]
    assert any(q["method"] == "windows" and q["job"] and q["args"] == {} for q in w["calls"]), w["calls"]

    # the held inference: its progress at the layer's level
    pr = st["progress"]
    M = int(c["bundle"].manifest["M"])
    for L in ("guided", "standard", "expert"):
        assert pr[L]["sentence"] and pr[L]["time"] and pr[L]["mini"], (L, pr[L])
        assert pr[L]["busy"] == "Computing", (L, pr[L]["busy"])
    assert pr["guided"]["stages"] == [] and pr["guided"]["counts"] is None and not pr["guided"]["detail"], pr["guided"]
    assert len(pr["standard"]["stages"]) == M and pr["standard"]["stages"][0] == "member 1 of %d" % M, pr["standard"]
    assert pr["standard"]["counts"].startswith("Stage 1 of %d: member 1 of %d" % (M, M)) and not pr["standard"]["detail"], pr["standard"]
    assert pr["expert"]["detail"], pr["expert"]
    assert pr["postNone"] == "The inference is running.", pr["postNone"]
    assert pr["done"]["sentence"] == "Done" and pr["done"]["time"].startswith("finished in"), pr["done"]
    inf = [q for q in pr["calls"] if q["method"] == "infer"]
    assert len(inf) == 1 and inf[0]["job"] and inf[0]["args"] == {}, inf
    assert held.calls[0] == {}, held.calls

    # the headline equals Session.infer's for the same call
    R = oracle.infer()
    h = st["headline"]
    d = h["diag"]
    assert d["n"] == R["n"] and d["n_flagged"] == R["gate"]["n_flagged"] and d["share"] == R["gate"]["share_flagged"], d
    for got, want in zip(d["params"], R["parameters"]):
        assert got == {"name": want["name"], "q05": want["pooled"]["q05"], "q50": want["pooled"]["q50"],
                       "q95": want["pooled"]["q95"]}, (got, want)
    assert h["names"] == [p["name"] for p in R["parameters"]], h["names"]
    assert h["medians"] == [_f3(p["pooled"]["q50"]) for p in R["parameters"]], h["medians"]
    assert h["intervals"] == ["%s to %s" % (_f3(p["pooled"]["q05"]), _f3(p["pooled"]["q95"])) for p in R["parameters"]], h["intervals"]
    assert h["flagN"] == str(R["gate"]["n_flagged"]) and h["flagOf"] == "of %d windows" % R["n"], (h["flagN"], h["flagOf"])
    assert h["share"] == "share flagged " + _f3(R["gate"]["share_flagged"]), h["share"]
    for j in range(len(R["parameters"])):
        p = h["panels"]["post%d" % j]
        assert p["fn"] == "interval" and not p["waiting"] and p["summary"]["dots"] == R["n"], p
        assert p["summary"]["flags"] == sum(R["gate"]["flag"]), p

    # what each layer shows (sec. 2.8's inventory), and what it does not
    lay = st["layers"]
    seen = {L: set(m for s in v["marks"].values() for m in s) for L, v in lay.items()}
    assert lay["guided"]["steps"] == st["load"]["steps"], lay["guided"]["steps"]
    for L in ("standard", "expert", "author"):
        assert lay[L]["steps"] == ["recording", "regions", "model", "inference", "posterior", "windows", "summary"], (L, lay[L]["steps"])
    want = {
        "guided": {"probe", "raster", "single", "regions-table", "model-kv", "span-slider", "run-draws", "run-btn",
                   "example-window", "result", "result-gate", "sum-data", "sum-posterior"},
        "standard": {"extraction", "model-calib", "model-card", "see-windows", "win-device", "win-view", "win-posterior",
                     "wpost-gate", "pairs", "win-list"},
        "expert": {"model-file", "model-software", "model-training", "model-search", "run-seed-f", "run-batch-f",
                   "post-coordinate", "by-network", "command", "command-line"},
        "author": {"model-author", "author-commands", "card-body", "author-command"}}
    order = ["guided", "standard", "expert", "author"]
    for i, L in enumerate(order):
        need = set().union(*[want[x] for x in order[:i + 1]])
        higher = set().union(*[want[x] for x in order[i + 1:]]) if i < 3 else set()
        assert need <= seen[L], (L, sorted(need - seen[L]))
        assert not (higher & seen[L]), (L, sorted(higher & seen[L]))

    # the windows' list, one window's posterior and its networks (block 76)
    wl = st["winlist"]
    WP = oracle.window_posteriors()
    assert wl["diag"]["n"] == R["n"] and {k: wl["diag"][k] for k in ("subregion", "window_idx", "t_start_s")} == R["windows"], wl["diag"]
    assert {k: R["windows"][k] for k in R["windows"]} == {k: W[k] for k in ("subregion", "window_idx", "t_start_s")}
    rows = [[str(i + 1), str(R["windows"]["subregion"][i] + 1), str(R["windows"]["window_idx"][i] + 1),
             _f6(R["windows"]["t_start_s"][i]), _f3(R["gate"]["p"][i]), "flagged" if R["gate"]["flag"][i] else "no",
             _f3(float(WP["gate_T"][i]))] for i in range(R["n"])]
    assert wl["rows"] == rows, (wl["rows"], rows)
    P0, P1 = oracle.window_posterior(0), oracle.window_posterior(1)
    assert wl["wpost"]["row"] == 0 and wl["wpost"]["q50"] == [float(x) for x in P0["q50"]], (wl["wpost"], P0["q50"])
    assert wl["wpost"]["gate_p"] == float(P0["gate_p"]), wl["wpost"]
    assert wl["row1"]["wpost"]["q50"] == [float(x) for x in P1["q50"]], wl["row1"]
    mrows = [[str(m["member"] + 1), _f3(m["gate_t"]), _f3(m["gate_r"]), _f3(m["gate_p"]), str(m["n_draws"]),
              _f3(m["mean_logq_own"])] for m in P1["members"]]
    assert wl["members"] == mrows, (wl["members"], mrows)
    rp = oracle.reproduce()
    assert st["command"]["line"] == rp["line"], (st["command"]["line"], rp["line"])
    assert st["command"]["notExp"] == list(rp["not_expressed"]), (st["command"]["notExp"], rp["not_expressed"])
    md = oracle.model()
    au = st["author"]
    assert ("python3 -m sbitool bundle-check " + md["bundle"]["path"]) in au["cmds"] and au["cmd"] == rp["line"], au
    assert au["body"] == md["card"]["body"].strip(), au["body"]

    # the second inference: the posterior's panels wait under "Computing", then redraw
    wt = st["waiting"]
    assert all(wt["panels"]["post%d" % j]["waiting"] for j in range(len(R["parameters"]))), wt["panels"]
    assert wt["busy"] == "Computing" and wt["shell"] == "Computing" and wt["mini"], wt
    assert not any(v["waiting"] for v in wt["after"]["panels"].values()), wt["after"]["panels"]
    assert wt["after"]["headline"]["params"] == d["params"], wt["after"]["headline"]

    # the audits at three sizes and in four palettes
    n_aud = 0
    for a in obs["audits"]:
        _audit_ok(a)
        n_aud += 1
    pals = set(a["name"].split("_")[1] for a in obs["audits"] if a["name"].startswith("palette_"))
    assert pals == {"forest", "teal", "olive", "rose"}, pals
    sizes = set(a["name"].split("_")[2] for a in obs["audits"] if a["name"].startswith(("guided_", "author_")))
    assert sizes == set(SIZES), sizes

    # the span: sent, and its windows equal the engine's; a span without a whole window: the engine's line
    sp = st["span"]
    assert sp["t1"] == "26.8 s", sp["t1"]
    assert any(q["method"] == "windows" and q["job"] and q["args"] == {"t0": 0, "t1": 26.8} for q in sp["calls"]), sp["calls"]
    W2 = oracle.windows(0.0, 26.8)
    assert {k: sp["diag"][k] for k in W2} == W2, (sp["diag"], W2)
    rf = st["refusal"]
    assert rf["t1"] == "11.8 s" and rf["count"].startswith("No whole window"), rf
    from sbitool import session as SESS
    try:
        oracle.infer(t0=0.0, t1=11.8)
        raise AssertionError("the engine did not refuse a span without a whole window")
    except SESS.SessionError as exc:
        line = " ".join(str(exc).split())
    assert rf["line"] == line, (rf["line"], line)
    assert any(q["method"] == "infer" and q["args"] == {"t0": 0, "t1": 11.8} for q in rf["calls"]), rf["calls"]

    # excluding an electrode
    ex = st["exclude"]
    assert ex["sel"].startswith("Electrode %d selected." % excl), ex["sel"]
    sx = [q for q in ex["calls"] if q["method"] == "set_excluded"]
    assert sx and sx[0]["args"] == {"ids": [excl]}, ex["calls"]
    assert any(q["method"] == "subregions" for q in ex["calls"][ex["calls"].index(sx[0]):]), ex["calls"]
    o2 = TS._session()
    o2.set_excluded([excl])
    subs2 = o2.subregions()
    want_rows = [[str(q["index"] + 1), "el. %d" % q["center"], str(len(q["members"])), _f3(q["mean_mfr"]) + " Hz"] for q in subs2]
    assert ex["rows"] == want_rows, (ex["rows"], want_rows)
    assert ex["line"].endswith("Excluded electrodes: %d." % excl), ex["line"]
    assert ex["post"] == "The excluded electrodes changed since the inference: run it again.", ex["post"]
    print("[T54c] driver: %s; %d requests, all to 127.0.0.1; windows %d (job) equal to Session.windows; an inference "
          "held: progress at the guided, standard (%d stages) and expert layers, \"Computing\"; the headline of %d "
          "parameters, %d windows and %d flagged equal to Session.infer (numbers and text); the four layers' items "
          "present and the higher layers' absent on every step; the windows' list, two windows' posteriors and %d "
          "networks' values equal to the engine's; the command equal to reproduce(); a second inference: the "
          "posterior's panels waiting, then redrawn; %d audits clean (3 sizes, 4 palettes); the span 0-26.8 s sent "
          "and its %d windows equal; the refusal \"%s\"; electrode %d excluded: set_excluded sent, %d subregions "
          "equal to the engine's, the result dropped; screenshots in %s (%.0f s)"
          % (obs["driver"], len(obs["requests"]), W["n"], len(pr["standard"]["stages"]), len(R["parameters"]), R["n"],
             R["gate"]["n_flagged"], len(P1["members"]), n_aud, W2["n"], line, excl, len(subs2), obs["_shots"],
             obs["_seconds"]))


CHECKS = [("test_t54a_files", test_t54a_files), ("test_t54b_drawings", test_t54b_drawings),
          ("test_t54c_page", test_t54c_page)]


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
