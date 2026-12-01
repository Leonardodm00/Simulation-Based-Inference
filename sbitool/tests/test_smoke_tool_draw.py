#!/usr/bin/env python3
"""Smoke test of block 72: the panels' drawings (specs/SPEC.md block 72,
"Test oracles", checks T72*).

The fixture: a seeded recording of 120 electrodes on a 12 x 10 grid (pitch
100 um, 30 s, network bursts every few seconds) and a shorter second one;
the return values of block 70's functions (spike_times, bursts, isi, grid,
map, boxes, statistics, trace, window_bands) and block 67's (kde,
view_from_samples on a synthetic voltage of the view) on them, encoded by
block 50's server.encode -- the data as the server gives it. trace and
window_bands need the Sbi-extractor's checkout (SBIX_DIR or SBIX_CLONE;
/home/claude/sbix is tried); without it T72b and T72c are SKIP.

Checks
    test_t72a_files      draw.js, the tests and the gallery pure ASCII with LF;
                         draw.js a classic script (no import, export or
                         module syntax), no URL of a host, no fetch,
                         XMLHttpRequest or WebSocket; every drawing function's
                         comment names the prototype function it ports;
                         index.html loads draw.js before the pages (shell.js)
    test_t72b_node       part 1: draw.test.mjs on a recording canvas context
                         (scales and ticks by hand; raster dots, bursts and
                         windows at the scale's pixels; raw lines' one scale;
                         the raw map's cells; box plots' quartiles, whiskers,
                         dots and offsets; the ISI rows' tallest bar; the
                         map's colour and alpha; hit regions), then every
                         panel drawn from the fixture decoded by api.js
    test_t72c_browser    part 2: the gallery (draw_gallery.html) in headless
                         Chrome in the four palettes: no console error, no
                         request to another host, every canvas drawn (not
                         blank), no text box over another text box and none
                         outside its canvas (the harness's G8 rule applied to
                         the boxes of every fillText, from the browser's own
                         text metrics), one screenshot per palette, no Chrome
                         left

Run
    SBIX_CLONE=<checkout> PYTHONDONTWRITEBYTECODE=1 python3 sbitool/tests/test_smoke_tool_draw.py [check ...]
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full
        message of every failure. Exit 1 if any check failed, errored or
        is still TODO. Chrome runs under `flock $SBITOOL_TEST_LOCK` only
        when that variable names a lock file and SBITOOL_TEST_LOCK_HELD is
        not set (test_smoke_tool_web._heavy); the screenshots are kept and
        their paths printed.

Pure ASCII, LF only.
"""

import functools
import http.server
import importlib.util
import json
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

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)
if not (os.environ.get("SBIX_DIR") or os.environ.get("SBIX_CLONE")) and os.path.isdir("/home/claude/sbix"):
    os.environ["SBIX_CLONE"] = "/home/claude/sbix"

from sbitool import server as S              # noqa: E402

# block 51's suite: its helpers to find node, Chrome and puppeteer, the lock and the leftover check
_spec = importlib.util.spec_from_file_location("_t51", os.path.join(_HERE, "test_smoke_tool_web.py"))
T51 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T51)

SEED = 20261201
WEB = os.path.join(_REPO, "sbitool", "web")
TESTS = os.path.join(WEB, "tests")
FILES = ["draw.js", "tests/draw.test.mjs", "tests/draw_gallery.html", "tests/draw_gallery.mjs"]
DRAWINGS = ["raster", "rawLines", "rawMap", "trace", "isiRows", "boxes", "density", "probe", "map",
            "legendRamp"]
NODE_TIMEOUT_S = 300
BROWSER_TIMEOUT_S = 600
VIEW = (4.0, 14.0)
PLOT_PX = 900 - 46 - 12        # the gallery's time canvases are 900 px wide; draw.js's margins 46 and 12
_TMP = []


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


# ------------------------------------------------------------------ the fixture

def _recording(name, T, rng, n_e=120, width=12):
    from sbitool.interfaces import Recording
    fs = 10000.0
    bursts = np.arange(1.3, T, 3.4) + rng.uniform(-0.3, 0.3, size=np.arange(1.3, T, 3.4).size)
    sp = {}
    for e in range(n_e):
        if e % 17 == 5:                                   # a few nearly silent electrodes
            t = rng.uniform(0, T, 1)
        else:
            rate = rng.uniform(0.3, 4.0)
            t = [rng.uniform(0, T, rng.poisson(rate * T))]
            for b in bursts:
                if rng.uniform() < 0.8:
                    t.append(b + np.sort(rng.exponential(0.04, rng.integers(3, 12))))
            t = np.concatenate(t)
        s = np.unique((np.clip(t, 0, T - 1e-4) * fs).astype(np.int64))
        sp[e] = s
    return Recording(name, sp, fs, int(T * fs), grid=(width, 0, 100.0))


def _voltage(rec, ids, v0, v1, rng):
    """A synthetic voltage of the view [uV]: noise of sd 5 and a -60 uV peak at each spike."""
    fs = rec.fs_raw_hz
    k0, k1 = int(v0 * fs), int(v1 * fs)
    x = rng.normal(0, 5.0, size=(k1 - k0, len(ids))).astype(np.float32)
    shape = np.array([-0.3, -1.0, -0.5, 0.2], dtype=np.float32) * 60
    for c, e in enumerate(ids):
        s = rec.spikes[e]
        s = s[(s >= k0) & (s < k1 - 4)] - k0
        for d, a in enumerate(shape):
            x[s + d, c] += a
    return x, k0


def _raw_view(rec, ids, rng):
    from sbitool import analysis as AN
    x, k0 = _voltage(rec, ids, VIEW[0], VIEW[1], rng)
    v = AN.view_from_samples(x, k0, rec.n_samples, rec.fs_raw_hz, VIEW[0], VIEW[1], PLOT_PX)
    noise = {e: 5.0 for e in ids}
    return {"electrodes": list(ids), "min": v[:, :, 0], "max": v[:, :, 1], "unit": "uV", "exact": True,
            "noise_level": noise, "threshold": {e: -5.0 * noise[e] for e in ids}}


def build_fixture(path):
    from sbitool import analysis as AN
    from sbitool import panels as PN
    rng = np.random.default_rng(SEED)
    rec = _recording("culture_01", 30.0, rng)
    rec2 = _recording("culture_02", 20.0, rng)
    st = PN.statistics(rec, 0.0, 30.0)
    below = [e for e, d in st.items() if d["rate_hz"] < 0.1]
    excluded = [13, 14, 61]
    left = set(below) | set(excluded)
    ext = PN.configuration(rec, {"extraction": {"electrodes_per_subset": 9, "n_subsets": 3,
                                                "mfr_threshold_hz": 0.1, "mfr_max_hz": None,
                                                "w_size_s": 0.02, "gaussian_window_s": 0.04},
                                 "detection": None})
    W = 128
    mp = PN.map(rec, {e: d["rate_hz"] for e, d in st.items()}, excluded=sorted(left), px_per_pitch=8)
    vals = [d["rate_hz"] for e, d in st.items() if e not in left]
    fx = {
        "view": list(VIEW), "duration": 30.0, "focus": 50, "excluded": excluded, "below": below,
        "spikes": PN.spike_times(rec), "bursts": PN.bursts(rec), "statistics": st,
        "isi": PN.isi(rec, [50, 51, 62, 5, 90, 101], 0.0, 30.0),
        "grid": PN.grid(rec), "map": mp, "map_ends": [min(vals), max(vals)],
        "kde": AN.kde([st[e]["rate_hz"] for e in st if e not in left]),
        "boxes": PN.boxes([rec, rec2], 0.0, 30.0, ["n", "rate_hz", "isi_cv", "mean_isi_s",
                                                   "burst_rate_per_min", "burst_spike_fraction",
                                                   "burst_count"], excluded={"culture_01": excluded}),
        "trace": PN.trace(rec, ext, excluded=excluded),
        "windows": PN.window_bands(30.0, 0.02, W),
        "raw_lines": _raw_view(rec, [50, 51, 52, 62, 63, 64, 5, 74], rng),
        "raw_map": _raw_view(rec, list(range(80)), rng),
        "raw_c": 25.0,
    }
    with open(path, "w") as fh:
        json.dump(S.encode(fx), fh, allow_nan=False)
    return fx


def _fixture_or_skip():
    path = os.path.join(_tmpdir("drawfx"), "fixture.json")
    try:
        fx = build_fixture(path)
    except Exception as exc:
        if "extractor" in str(exc).lower() or "SBIX" in str(exc):
            raise unittest.SkipTest("the Sbi-extractor's checkout is absent (set SBIX_DIR or SBIX_CLONE): %s"
                                    % exc)
        raise
    return path, fx


# ------------------------------------------------------------------ checks

def test_t72a_files():
    for name in FILES + ["index.html"]:
        b = open(os.path.join(WEB, name), "rb").read()
        assert b"\r" not in b, "%s has a CR" % name
        bad = [i for i, ch in enumerate(b) if ch > 127]
        assert not bad, "%s is not pure ASCII at byte %d" % (name, bad[0])
    src = open(os.path.join(WEB, "draw.js")).read()
    code = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    code = re.sub(r"//[^\n]*", "", code)
    assert not re.search(r"^\s*(import|export)\b", code, re.M), "draw.js has module syntax"
    for word in ("fetch(", "XMLHttpRequest", "WebSocket", "http://", "https://", "import(", "require("):
        assert word not in code, "draw.js holds %r" % word
    assert "root.SbiDraw = {" in src, "draw.js does not define window.SbiDraw"
    for fn in DRAWINGS:
        m = re.search(r"((?://[^\n]*\n\s*)+)function %s\(" % fn, src)
        assert m, "no comment above %s" % fn
        assert re.search(r"PORT of (an_draw|bench_draw)\.js", m.group(1)), \
            "the comment of %s names no prototype function" % fn
    html = open(os.path.join(WEB, "index.html")).read()
    i, j = html.find('src="/web/draw.js"'), html.find('src="/web/shell.js"')
    assert i >= 0 and j >= 0 and i < j, "index.html does not load draw.js before shell.js"
    assert re.search(r'<script src="/web/draw\.js"></script>', html), "draw.js must be a classic script"
    print("[T72a] %d files ASCII/LF; draw.js classic, no host, %d drawings name their prototype; "
          "index.html loads it before shell.js" % (len(FILES) + 1, len(DRAWINGS)))


def test_t72b_node():
    node = T51._node()
    if not node:
        raise unittest.SkipTest("node is not installed: the unit checks need it")
    path, fx = _fixture_or_skip()
    r = subprocess.run([node, os.path.join(TESTS, "draw.test.mjs"), path], capture_output=True, text=True,
                       timeout=NODE_TIMEOUT_S)
    lines = r.stdout.strip().splitlines()
    assert r.returncode == 0 and lines and lines[-1].endswith("checks pass") \
        and not any(ln.startswith("FAIL") for ln in lines), r.stdout[-4000:] + r.stderr[-2000:]
    n_spk = sum(int(v.size) for v in fx["spikes"].values())
    print("[T72b] node: %s (fixture: %d electrodes, %d spikes, %d windows, %d regions)"
          % (lines[-1], len(fx["spikes"]), n_spk, fx["windows"]["n"], len(fx["trace"]["regions"])))


class _Handler(http.server.SimpleHTTPRequestHandler):
    fixture = None

    def translate_path(self, path):
        p = path.split("?", 1)[0]
        if p == "/fixture.json":
            return self.fixture
        if p.startswith("/web/"):
            return os.path.join(WEB, *p[len("/web/"):].split("/"))
        return os.path.join(WEB, "__none__")

    def log_message(self, *a):
        pass


def test_t72c_browser():
    node, chrome = T51._node(), T51._chrome()
    if not node:
        raise unittest.SkipTest("node is not installed: the browser driver is a node script")
    if not chrome:
        raise unittest.SkipTest("no Chrome or Chromium found (set SBITOOL_CHROME)")
    path, _fx = _fixture_or_skip()
    work = _tmpdir("draw")
    shots = tempfile.mkdtemp(prefix="sbitool_draw_shots_")      # kept: its path is printed
    profile = os.path.join(work, "chrome-profile")
    os.makedirs(profile)
    out = os.path.join(work, "observed.json")
    handler = type("H", (_Handler,), {"fixture": path})
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    base = "http://127.0.0.1:%d" % httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, name="draw-gallery-server")
    t.start()
    pals = json.load(open(os.path.join(WEB, "shared", "palettes.json")))["order"]
    cfg = {"base": base, "palettes": pals, "outdir": shots, "out": out, "chrome": chrome,
           "userDataDir": profile, "puppeteerDir": T51._puppeteer_dir()}
    cfg_path = os.path.join(work, "config.json")
    with open(cfg_path, "w") as fh:
        json.dump(cfg, fh)
    try:
        r = subprocess.run(T51._heavy([node, os.path.join(TESTS, "draw_gallery.mjs"), cfg_path]),
                           capture_output=True, text=True, timeout=BROWSER_TIMEOUT_S, cwd=work)
    finally:
        httpd.shutdown()
        httpd.server_close()
        t.join(30)
    left = T51._leftovers(profile)
    assert not left, "processes left: %s" % left
    assert os.path.exists(out), "the driver wrote nothing: exit %d\n%s" % (r.returncode, r.stderr[-3000:])
    obs = json.load(open(out))
    assert r.returncode == 0 and "error" not in obs, "driver failed: %s\n%s" % (obs.get("error"), r.stderr[-2000:])
    problems = [m for m in obs["console"] if m["type"] in ("error", "pageerror", "assert", "warning", "warn")]
    assert not problems, problems
    assert not obs["failed"], obs["failed"]
    foreign = [u for u in obs["requests"] if not (u.startswith(base + "/") or u.startswith("data:"))]
    assert not foreign, foreign
    n_canvas = 0
    for p in pals:
        g = obs["pages"][p]
        assert g.get("done") and not g.get("errors"), (p, g.get("errors"))
        assert len(g["canvases"]) == 14, (p, len(g["canvases"]))
        for c in g["canvases"]:
            assert c["inkShare"] > 0.005, "%s %s is blank (%.4f)" % (p, c["id"], c["inkShare"])
            assert not c["overlaps"], "%s %s: text over text %s" % (p, c["id"], c["overlaps"][:5])
            assert not c["outside"], "%s %s: text outside the canvas %s" % (p, c["id"], c["outside"][:5])
            n_canvas += 1
    for s in obs["shots"]:
        assert os.path.getsize(s) > 20000, s
    one = obs["pages"][pals[0]]["canvases"]
    print("[T72c] driver: %s; %d palettes x 14 canvases = %d, none blank (least ink %.3f), %d text boxes "
          "per palette, no overlap, none outside; %d requests all to %s; console: %d messages, no error; "
          "no process left" % (obs["driver"], len(pals), n_canvas,
                               min(c["inkShare"] for g in obs["pages"].values() for c in g["canvases"]),
                               sum(c["texts"] for c in one), len(obs["requests"]), base, len(obs["console"])))
    print("[T72c] screenshots in %s:" % shots)
    for s in obs["shots"]:
        print("    " + s)


CHECKS = [("test_t72a_files", test_t72a_files),
          ("test_t72b_node", test_t72b_node),
          ("test_t72c_browser", test_t72c_browser)]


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
        for d in _TMP:
            shutil.rmtree(d, ignore_errors=True)
    # the package's table (block 57 reads its counts and its skips' reasons)
    print("| check | result | seconds |")
    print("|---|---|---|")
    for name, res, _msg, dt in rows:
        print("| %s | %s | %.1f |" % (name, res, dt))
    for name, res, msg, _dt in rows:
        if msg:
            print("\n== %s: %s\n%s" % (name, res, msg))
    print("\n%d of %d checks pass in %.0f s" % (sum(1 for r in rows if r[1] == "PASS"), len(rows),
                                               time.time() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
