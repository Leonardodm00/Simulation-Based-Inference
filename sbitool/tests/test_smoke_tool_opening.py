#!/usr/bin/env python3
"""Smoke test of block 97: the opening in the application and the front page's
state (specs/SPEC.md block 97, T97a to T97i; T97j is the frame's own pictures
before and after, reported by the block and not run here).

Checks
    test_t97a_built       web/opening.js and web/shared/logo.json equal their
                          sources (gen_loading.app_files); one script: the
                          frame's generator and the built file hold the same
                          opening.js; ASCII, LF, no URL; the logo's data are
                          what gen3.py inlines in Main.dc.html (MAIN_LOGO_CACHE,
                          else the check of logo.json is SKIPPED in words: the
                          data take minutes to compute); front_model.js's step
                          ids are the engines', its names and lines gen3.py's
    test_t97b_node        opening.test.mjs (T97b to T97g), front_model.test.mjs
                          (T97h)
    test_t97i_browser     opening_check.mjs in headless Chrome: one canvas from
                          the first frame to the page in use; no request off
                          127.0.0.1; the opening ends within END_S with the
                          processor as it is and slowed RATES times; the times
                          of its frames in the three phases, and what the waves
                          cost a run (P14), are reported as measured

Tolerances, stated before running: END_S = 18 s (the entry's), from Opening.mount
to the page in use; the flight planned at full speed and not at 1/4 and 1/6
(PLAN_BUDGET_MS = 1200, the orchestrator's). Everything else
is equality, or reported and not judged.

Run
    PYTHONDONTWRITEBYTECODE=1 SBITOOL_TEST_LOCK=/tmp/heavy.lock python3 sbitool/tests/test_smoke_tool_opening.py [check ...]
        The lock is taken around node and Chrome only when SBITOOL_TEST_LOCK
        names a file and SBITOOL_TEST_LOCK_HELD is not set.

Pure ASCII, LF only.
"""

import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time
import traceback
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

from sbitool.tests import test_smoke_tool_web as T51        # noqa: E402  (node, Chrome, the lock)

WEB = os.path.join(_REPO, "sbitool", "web")
TESTS = os.path.join(WEB, "tests")
PROTO = os.path.join(_REPO, "docs", "tool", "prototype")
LOADING = os.path.join(PROTO, "frames", "loading")
END_S = 18.0
PLAN_BUDGET_MS = 1200
RATES = [1, 4, 6]
TIMEOUT_S = 1500       # the lock may make it wait for others


def _read(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


def test_t97a_built():
    files = [os.path.join(WEB, n) for n in ("opening.js", "front_model.js", "shared/logo.json")]
    files += [os.path.join(TESTS, n) for n in ("opening.test.mjs", "opening_check.mjs", "front_model.test.mjs")]
    files += [os.path.join(LOADING, n) for n in ("opening.js", "gen_loading.py")] + [os.path.abspath(__file__)]
    for path in files:
        raw = open(path, "rb").read()
        assert b"\r" not in raw and all(b < 128 for b in raw), path
    for path in files[:3]:
        assert not re.search(r"https?://", _read(path)), path
    sys.path.insert(0, LOADING)
    import gen_loading
    built = _read(os.path.join(WEB, "opening.js"))
    assert built.endswith(gen_loading.waves_script() + gen_loading.opening_script()), "web/opening.js is not built from its sources"
    waves = _read(os.path.join(LOADING, "waves.js")).split("if (typeof module")[0]
    assert waves in built and _read(os.path.join(LOADING, "opening.js")).split("if (typeof module")[0] in built
    gen3 = _read(os.path.join(PROTO, "viewer", "gen3.py"))
    assert "opening_script()" in gen3 and "Opening.mount(" in gen3 and "Waves.mount(" not in gen3 and "_lgNet(D, t) {" not in gen3, \
        "the frame does not run the one script"
    said = "SKIPPED (MAIN_LOGO_CACHE names no file)"
    if os.path.exists(os.environ.get("MAIN_LOGO_CACHE") or gen_loading.CACHE):
        assert gen_loading.app_files()["shared/logo.json"] == _read(os.path.join(WEB, "shared", "logo.json")), "logo.json differs"
        assert gen_loading.app_files()["opening.js"] == built
        said = "equal to what gen3.py inlines"
    # the front page's state: the engines' steps, the frame's words
    from sbitool import diagnostics, embeddings, posteriors, processing
    if T51._node():
        r = subprocess.run([T51._node(), "--input-type=module", "-e",
                            "import * as F from %s; console.log(JSON.stringify([F.PROC, F.RESULTS, F.LINES]))"
                            % json.dumps(pathlib.Path(WEB, "front_model.js").as_uri())], capture_output=True, text=True)
        proc, res, lines = json.loads(r.stdout)
        ids = {q[1]: q[2] for q in res}
        have = [s.id for s in processing.LAYOUT.steps]
        assert all(s in have for q in proc for s in q[1])
        assert ids["diagnostics"] == [s.id for s in diagnostics.LAYOUT.steps]
        assert ids["embeddings"] == [s.id for s in embeddings.LAYOUT.steps]
        assert ids["posteriors"] == [s for s in posteriors.RECORDING_STEPS if s != "ppc"]
        for q in proc + res:
            assert "'%s'" % q[0] in gen3, q[0]
        for k, v in lines.items():
            assert k == "run" or v in gen3, v
    print("[T97a] built files equal their sources; logo.json %s; %d files ASCII, LF; the front model's "
          "%d layouts' steps are the engines', its names and lines the frame's" % (said, len(files), len(ids)))


def test_t97b_node():
    if not T51._node():
        raise unittest.SkipTest("node is not installed")
    n = 0
    for name in ("opening.test.mjs", "front_model.test.mjs"):
        r = subprocess.run(T51._heavy([T51._node(), os.path.join(TESTS, name)]), capture_output=True, text=True, timeout=TIMEOUT_S)
        lines = [ln for ln in r.stdout.splitlines() if ln.strip()]
        for ln in lines:
            print("    " + ln)
        assert r.returncode == 0 and lines and all(ln.startswith("PASS ") for ln in lines), r.stdout + r.stderr[-2000:]
        n += len(lines)
    print("[T97b-h] %d checks" % n)


def test_t97i_browser():
    if not T51._node() or not T51._chrome():
        raise unittest.SkipTest("node or Chrome not found")
    pdir = T51._puppeteer_dir()
    if not pdir:
        raise unittest.SkipTest("puppeteer-core not found (SBITOOL_WEB_NODE_MODULES)")
    work = T51._tmpdir("opening")
    shots = tempfile.mkdtemp(prefix="sbitool_opening_shots_")
    cfg = {"out": os.path.join(work, "obs.json"), "outdir": shots, "chrome": T51._chrome(),
           "userDataDir": os.path.join(work, "profile"), "puppeteerDir": pdir, "rates": RATES}
    os.makedirs(cfg["userDataDir"])
    path = os.path.join(work, "config.json")
    with open(path, "w") as fh:
        json.dump(cfg, fh)
    r = subprocess.run(T51._heavy([T51._node(), os.path.join(TESTS, "opening_check.mjs"), path]),
                       capture_output=True, text=True, timeout=TIMEOUT_S)
    assert os.path.exists(cfg["out"]), r.stderr[-3000:]
    obs = json.load(open(cfg["out"]))
    assert "error" not in obs, obs["error"]
    assert not T51._leftovers(cfg["userDataDir"]), "Chrome left running"
    foreign = [u for u in obs["requests"] if not u.startswith(obs["base"] + "/") and not u.startswith("data:")]
    assert not foreign and not obs["errors"], (foreign, obs["errors"])
    f = lambda p: "%.1f / %.1f ms (n %d)" % (p["median"], p["p95"], p["n"]) if p["n"] else "none"
    for q in obs["runs"]:
        assert q["one"] and q["mark"] == "abcdefgh" and q["why"] in ("end", "slow"), q
        assert q["u"][-1] == 1 and q["u"] == sorted(q["u"]), q["u"]
        p = q["perf"]
        print("[T97i] processor / %d: ended \"%s\" after %.2f s (the clock's end %.2f s); probe %d ms, estimate %d ms, plan %s; frames, median / p95: "
              "logo %s, flight %s%s; one drawing of the waves %s" % (q["rate"], q["why"], q["ms"] / 1000, q["clock"], p["probe_ms"], p["estimate_ms"],
              "%d ms" % p["plan_ms"] if p["plan_ms"] is not None else "not made",
              f(p["logo"]), f(p["flight"]), " (cross-fade)" if p["fade"] else "", f(p["waves"])))
    assert obs["missing"]["why"] == "none" and obs["missing"]["ms"] < 3500, obs["missing"]
    rest, busy = obs["rest"], obs["busy"]
    print("[T97i] at rest: the page's frames %s; one drawing of the waves %s" % (f(rest["page"]), f(rest["waves"])))
    print("[T97i] P14: a computation on all %d processors: waves moving %s ms, covered %s ms, paused %s ms (%d drawings of the waves meanwhile)"
          % (busy["processors"], [round(v) for v in busy["moving"]], [round(v) for v in busy["covered"]],
             [round(v) for v in busy["paused"]], busy["frames"]))
    print("[T97i] pictures in %s" % shots)
    for q in obs["probes"]:
        print("[T97i] %s, processor / %d: probe %d ms, estimate %d ms, plan %d ms, estimate / plan %.2f"
              % (q["size"], q["rate"], q["probe"], q["estimate"], q["plan"], q["estimate"] / q["plan"]))
        assert (q["estimate"] > PLAN_BUDGET_MS) == (q["rate"] > 1), "the wrong path at this speed: %s" % q
    assert busy["seen"] == {"same": True, "asked": 0, "moved": True}, busy["seen"]
    # the entry's limit, from the page's call to the page in use: the planning, which comes before the clock, included
    late = ["processor / %d: %.2f s, the planning %s ms" % (q["rate"], q["ms"] / 1000, q["perf"]["plan_ms"])
            for q in obs["runs"] if q["ms"] / 1000 > END_S]
    assert not late, "the opening took more than %g s (%s)" % (END_S, "; ".join(late))


CHECKS = [("test_t97a_built", test_t97a_built), ("test_t97b_node", test_t97b_node), ("test_t97i_browser", test_t97i_browser)]


def main():
    rows, only = [], set(sys.argv[1:])
    try:
        for name, fn in CHECKS:
            if only and name not in only:
                continue
            t = time.time()
            try:
                fn()
                rows.append((name, "PASS", time.time() - t, ""))
            except unittest.SkipTest as exc:
                rows.append((name, "SKIP", time.time() - t, str(exc)))
            except Exception:  # noqa: BLE001  (every failure is reported)
                rows.append((name, "FAIL", time.time() - t, traceback.format_exc()))
    finally:
        T51._cleanup()
    for name, res, dt, why in rows:
        print("%-22s %-5s %6.1f s  %s" % (name, res, dt, why if res == "SKIP" else ""))
    for name, res, dt, why in rows:
        if res == "FAIL":
            print("\n%s\n%s" % (name, why))
    return 1 if any(r[1] == "FAIL" for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
