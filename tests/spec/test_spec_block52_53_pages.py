"""Spec tests for blocks 52 and 53 (the two working layouts), written from
their SPEC entries ("Blocks 52 and 53: common", and each block's "Settled at
the gate").

Oracles:
- the served page is the generator's output byte for byte (run here into a
  temporary file; the committed page is never written);
- every engine method a page names is in server.METHODS["workbench"], and
  the LONG methods (detect, raw_view) are sent through api.job;
- the page computes no statistic: no quantile, median, mean of data values,
  histogram or density code in the logic (presentation only, settled list);
- shell.ROUTES registers both pages; both are pure ASCII and LF;
- boundary through block 51's shared data layer (the common entry: "every
  number comes from the workbench engine"): after the engine's settings
  change while the other layout is shown, the analysis page, shown again,
  shows the engine's current answer, not one computed under the settings
  before (browser check, tests/spec/web/cross_page_check.mjs).

Run: SBIX_CLONE=<sbix> flock /tmp/heavy.lock python3 -m pytest -q tests/spec/test_spec_block52_53_pages.py
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import threading

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "sbitool", "tests"))
os.environ.setdefault("SBIX_CLONE", "/home/claude/sbix")
PAGES = os.path.join(REPO, "sbitool", "web", "pages")
SRC = {"analysis": os.path.join(PAGES, "src", "analysis", "logic.js"),
       "workbench": os.path.join(PAGES, "src", "workbench", "workbench_logic.js")}
GEN = {"analysis": os.path.join(PAGES, "src", "analysis", "gen.py"),
       "workbench": os.path.join(PAGES, "src", "workbench", "gen_workbench.py")}
METHOD_WORDS = ("recordings", "open", "describe", "metadata", "chain", "settings", "set_settings",
                "raw_view", "detect", "spikes", "statistics", "bursts", "isi", "kde", "histogram",
                "map", "boxes", "regions", "trace", "window_bands", "configuration", "compliance",
                "state", "status", "burst_sizes")


@pytest.mark.parametrize("name", ["analysis", "workbench"])
def test_generator_gives_committed_page(name, tmp_path):
    out = tmp_path / (name + ".dc.html")
    r = subprocess.run([sys.executable, GEN[name], str(out)], capture_output=True, text=True,
                       timeout=120, cwd=str(tmp_path))
    assert r.returncode == 0, r.stderr
    committed = open(os.path.join(PAGES, name + ".dc.html"), "rb").read()
    assert out.read_bytes() == committed
    assert all(b < 128 for b in committed) and b"\r" not in committed


def _engine_calls(name):
    """(method, how) for every engine call the page's logic writes literally."""
    src = open(SRC[name]).read()
    out = set()
    for m in re.finditer(r"\.(call|job)\(\s*(?:'workbench'|self\._eng\(\)|this\._eng\(\))\s*,\s*'([a-z_]+)'",
                         src):
        out.add((m.group(2), m.group(1)))
    for m in re.finditer(r"_(call|job)\(\s*'([a-z_]+)'", src):
        out.add((m.group(2), m.group(1)))
    for m in re.finditer(r"_get\(\s*'[a-z0-9_]+'\s*,\s*'([a-z_]+)'\s*,[^;]*?,\s*(true)\s*\)", src):
        out.add((m.group(1), "job"))
    for m in re.finditer(r"_get\(\s*'[a-z0-9_]+'\s*,\s*'([a-z_]+)'", src):
        out.add((m.group(1), "get"))
    return out, src


@pytest.mark.parametrize("name", ["analysis", "workbench"])
def test_page_methods_are_served(name):
    from sbitool import server as SV
    calls, src = _engine_calls(name)
    assert calls, "no engine call found: the pattern does not match the page"
    named = {m for m, _ in calls}
    assert named <= set(SV.METHODS["workbench"]), sorted(named - set(SV.METHODS["workbench"]))
    # LONG methods never through a plain call
    for m, how in calls:
        if m in SV.LONG["workbench"]:
            assert how != "call", (m, how)


def test_analysis_long_methods_by_job():
    src = open(SRC["analysis"]).read()
    for m in ("raw_view", "detect"):
        assert re.search(r"_job\(\s*'%s'" % m, src) or re.search(
            r"_get\(\s*'[a-z]+'\s*,\s*'%s'\s*,[^;]*?true\)" % m, src), m


@pytest.mark.parametrize("name", ["analysis", "workbench"])
def test_no_statistics_in_the_page(name):
    src = open(SRC[name]).read()
    # function-like uses only (the pages' texts name "median" and "gaussian_window_s"; the one
    # .reduce of the workbench page sums label widths: geometry, allowed)
    for pat in (r"quantile\s*\(", r"percentile\s*\(", r"\bstd\s*\(", r"variance\s*\(",
                r"\.sort\([^)]*\)\s*\[\s*Math\.floor", r"Math\.sqrt\s*\(", r"Math\.exp\s*\("):
        assert not re.search(pat, src), pat


def test_routes_register_both_pages():
    src = open(os.path.join(REPO, "sbitool", "web", "shell.js")).read()
    assert "page: '/web/pages/workbench.dc.html'" in src
    assert "page: '/web/pages/analysis.dc.html'" in src


# ------------------------------------------------------------------ browser: the shared data layer

def _fixture(folder):
    from spikeinterface.core import NumpySorting, NpzSortingExtractor
    rng = np.random.default_rng(52)
    fs, ns = 10000.0, 200000                       # 20 s
    trains = {}
    for e in range(16):                            # 4 x 4, rates 1..16 Hz
        n = int(20 * (1 + e))
        trains[e] = np.sort(rng.choice(np.arange(100, ns - 100), size=n, replace=False)).astype(np.int64)
    NpzSortingExtractor.write_sorting(NumpySorting.from_unit_dict([trains], sampling_frequency=fs),
                                      os.path.join(folder, "trains_A.npz"))
    pos = {str(e): [60.0 * (e % 4), 60.0 * (e // 4)] for e in range(16)}
    return {"reader": "npz", "n_samples": ns, "positions_um": pos}, trains


def test_analysis_page_after_settings_changed_elsewhere(tmp_path):
    pytest.importorskip("spikeinterface")
    import test_smoke_tool_web as TWEB
    if not (TWEB._node() and TWEB._chrome() and TWEB._puppeteer_dir()):
        pytest.skip("node, Chrome or puppeteer-core absent")
    from sbitool import server as SV, workbench as WB
    folder = tmp_path / "recs"
    folder.mkdir()
    opts, _trains = _fixture(str(folder))
    wb = WB.Workbench(str(folder), "spikeinterface", pattern="trains_*.npz", options=opts,
                      use_store=False)
    app = SV.create_app({"workbench": wb, "session": None}, "tok")
    server, base = SV.serve(app, "127.0.0.1", 0)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    out = tmp_path / "obs.json"
    cfg = {"base": base, "token": "tok", "chrome": TWEB._chrome(), "puppeteerDir": TWEB._puppeteer_dir(),
           "userDataDir": str(tmp_path / "prof"), "out": str(out), "shot": str(tmp_path / "second.png"),
           "changes": {"extraction": {"mfr_threshold_hz": 8.5}}}
    cp = tmp_path / "cfg.json"
    cp.write_text(json.dumps(cfg))
    try:
        r = subprocess.run([TWEB._node(), os.path.join(HERE, "web", "cross_page_check.mjs"), str(cp)],
                           capture_output=True, text=True, timeout=600)
    finally:
        server.shutdown()
        server.server_close()
    obs = json.loads(out.read_text())
    print(json.dumps(obs["steps"], indent=1)[:4000])
    assert "error" not in obs, obs.get("error")
    assert obs["steps"]["idle1"] and obs["steps"]["idle2"]
    st = obs["steps"]["engineStatus"]["result"]
    n_not_ok = sum(1 for v in st["status"].values() if v != "ok")
    assert n_not_ok == 8, st["counts"]          # rates 1..16 Hz, threshold 8.5: 8 below
    first, second = obs["steps"]["first"], obs["steps"]["second"]
    # the page, shown again, must ask the engine again for what the settings change made stale
    asked = [u for u in obs["steps"]["requestsAfterReturn"] if "/api/call/workbench/" in u]
    assert any(u.endswith("/status") or u.endswith("/map") for u in asked), \
        ("the analysis page made no status/map request after the settings changed; removed before %r, "
         "after %r; requests %r" % (first["removed"], second["removed"], asked))
