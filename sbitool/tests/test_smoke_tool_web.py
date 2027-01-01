#!/usr/bin/env python3
"""Smoke test of block 51: the application's frame (specs/SPEC.md block 51,
"Test", checks T51*).

Two parts, as the entry asks, each SKIP with its reason when its tool is
absent:
  (1) with `node`: the unit checks sbitool/web/tests/*.test.mjs -- the codec
      against arrays the Python server.encode produced (written here to a
      temporary file), the data layer's states with fake fetches, the
      runtime's holes, sc-if, sc-for and diff on a minimal DOM stand-in
      (sbitool/web/tests/dom_stub.mjs, written for this: no package is
      installed);
  (2) with headless Chrome: the shell against block 50's server on fake
      engines (defined here), driven by sbitool/web/tests/browser_check.mjs,
      through the harness's puppeteer-core when its node_modules is found,
      else through the DevTools protocol over node's own WebSocket (the
      driver used is printed).
Before them, static checks of the files (T51a). Every comparison of an array
is bit for bit (the hex of its bytes); every other value is a string, a
status or a JSON value.

Checks
    test_t51a_files      the files of the entry; JS, CSS and HTML pure ASCII
                         with LF; shared/ equal to the prototypes' sources;
                         each font beside its licence; no URL of another host;
                         the server sends the files (JS as JavaScript)
    test_t51b_node       part 1: codec.test.mjs (cases from server.encode),
                         data.test.mjs, runtime.test.mjs
    test_t51c_browser    part 2: the token leaves the address bar and the
                         calls carry it; the three routes; a call's typed
                         arrays equal to the engine's; a refusal; a job shows
                         "Computing" and then its result; a busy call retried
                         after the job; the palettes (one screenshot each) and
                         the layer change and survive a reload; no error on
                         the console; no request to another host; no Chrome
                         left

Run
    PYTHONDONTWRITEBYTECODE=1 python3 sbitool/tests/test_smoke_tool_web.py [check ...]
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full
        message of every failure. Exit 1 if any check failed, errored or
        is still TODO. The suite takes no lock of its own (block 75): Chrome runs
        under `flock $SBITOOL_TEST_LOCK` only when that variable names a file and
        SBITOOL_TEST_LOCK_HELD is not set.
    Environment: SBITOOL_WEB_DRIVER=cdp forces the DevTools-protocol driver;
    SBITOOL_WEB_NODE_MODULES=<dir> names a node_modules holding
    puppeteer-core; SBITOOL_CHROME=<path> names Chrome.

Pure ASCII, LF only.
"""

import collections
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

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

from sbitool import server as S        # noqa: E402

SEED = 20261201  # every random number of this file derives from it
TOKEN = "t0ken-of-the-web-test_" + "x" * 21
WEB = os.path.join(_REPO, "sbitool", "web")
TESTS = os.path.join(WEB, "tests")
PROTO = os.path.join(_REPO, "docs", "tool", "prototype", "frames")
NODE_TIMEOUT_S = 120       # a unit file takes well under a second
BROWSER_TIMEOUT_S = 300    # the browser run takes ~15 s; the lock may make it wait for others
_TMP = []

FILES = ["index.html", "runtime.js", "api.js", "data.js", "shell.js", "shell.css",
         # block 96
         "host/kit_host.js", "host/records.js", "host/figures.js", "host/folders.js",
         "host/address.js"]              # block G0
SHARED = {"palettes.json": "shared", "panels.json": "shared", "arrangements.json": "shared",
          "meta_labels.json": "shared", "names.json": "shared", "explain.json": "texts"}
FONTS = {"lato-latin-400-normal.woff2": "LICENSE-Lato.txt",
         "lato-latin-700-normal.woff2": "LICENSE-Lato.txt",
         "lora-latin-400-normal.woff2": "LICENSE-Lora.txt",
         "lora-latin-500-normal.woff2": "LICENSE-Lora.txt",
         "lora-latin-600-normal.woff2": "LICENSE-Lora.txt",
         "jetbrains-mono-latin-400-normal.woff2": "LICENSE-JetBrainsMono.txt"}
# the harness's installed node_modules (docs/tool/prototype/render/README.md: it is run from
# /home/claude/work/proto/render); the docs copy holds none unless `npm install` was run there
PUPPETEER_DIRS = [os.path.join(_REPO, "docs", "tool", "prototype", "render", "node_modules"),
                  "/home/claude/work/proto/render/node_modules"]


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)


def _node():
    return shutil.which("node")


def _chrome():
    env = os.environ.get("SBITOOL_CHROME")
    if env:
        return env if os.path.exists(env) else None
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        p = shutil.which(name)
        if p:
            return p
    return None


def _puppeteer_dir():
    if os.environ.get("SBITOOL_WEB_DRIVER") == "cdp":
        return None
    env = os.environ.get("SBITOOL_WEB_NODE_MODULES")
    for d in ([env] if env else []) + PUPPETEER_DIRS:
        if os.path.exists(os.path.join(d, "puppeteer-core", "package.json")):
            return d
    return None


def _heavy(cmd):
    """`cmd`, wrapped in `flock <file>` only when the environment variable
    SBITOOL_TEST_LOCK names a lock file (a machine's lock for heavy work) and
    SBITOOL_TEST_LOCK_HELD is not set (when it is, the caller already holds
    the lock, and taking it again would wait on the caller forever). Without
    SBITOOL_TEST_LOCK, no lock: the package's suites never take a lock of
    their own (block 75, F3). As before, no lock either when `flock` is not
    on the PATH."""
    lock = os.environ.get("SBITOOL_TEST_LOCK")
    if not lock or os.environ.get("SBITOOL_TEST_LOCK_HELD") or not shutil.which("flock"):
        return list(cmd)
    return ["flock", lock] + list(cmd)


# ------------------------------------------------------------------ checks

def test_t51a_files():
    for name in FILES:
        assert os.path.isfile(os.path.join(WEB, name)), "missing web/%s" % name
    sources = [os.path.join(WEB, n) for n in FILES]
    sources += [os.path.join(TESTS, n) for n in sorted(os.listdir(TESTS)) if n.endswith(".mjs")]
    sources.append(os.path.abspath(__file__))
    for path in sources:
        raw = open(path, "rb").read()
        assert b"\r" not in raw, "CR in %s" % path
        bad = [i for i, b in enumerate(raw) if b > 127]
        assert not bad, "non-ASCII byte in %s at %d" % (path, bad[0])
    # shared/: the prototypes' files as they are
    for name, where in SHARED.items():
        mine = open(os.path.join(WEB, "shared", name), "rb").read()
        theirs = open(os.path.join(PROTO, where, name), "rb").read()
        assert mine == theirs, "web/shared/%s differs from docs/tool/prototype/frames/%s/%s" % (name, where, name)
        json.loads(mine.decode("utf-8"))
    # fonts: each beside its licence, an OFL; nothing else in the folder
    fonts = os.path.join(WEB, "fonts")
    listed = set(FONTS) | set(FONTS.values())
    assert set(os.listdir(fonts)) == listed, sorted(set(os.listdir(fonts)) ^ listed)
    for font, lic in FONTS.items():
        assert open(os.path.join(fonts, font), "rb").read(4) == b"wOF2", font
        assert "SIL Open Font License, Version 1.1" in open(os.path.join(fonts, lic)).read(), lic
    css = open(os.path.join(WEB, "shell.css")).read()
    for font in FONTS:
        assert "url(fonts/%s)" % font in css, "shell.css does not use %s" % font
    # no URL of another host (the SVG namespace name is not a request)
    allowed = {"http://www.w3.org/2000/svg"}
    for path in sources[:len(FILES)]:      # the files a page loads (the tests name a foreign URL on purpose)
        for url in re.findall(r"""(?:https?:)?//[A-Za-z0-9.-]+\.[A-Za-z]{2,}[^\s'")]*""", open(path).read()):
            assert url in allowed, "%s names %s" % (path, url)
    # the server sends them
    app = S.create_app({"session": None, "workbench": None}, TOKEN)
    c = app.test_client()
    r = c.get("/")
    assert r.status_code == 200 and b'src="/web/shell.js"' in r.get_data()
    r.close()
    mimes = {}
    for name in FILES[1:] + ["shared/palettes.json", "fonts/lato-latin-400-normal.woff2"]:
        r = c.get("/web/" + name)
        assert r.status_code == 200, name
        mimes[name] = r.mimetype
        r.close()
    for name in [n for n in FILES if n.endswith(".js")]:
        assert mimes[name] in ("text/javascript", "application/javascript"), (name, mimes[name])
    assert mimes["shell.css"] == "text/css", mimes["shell.css"]
    commit = subprocess.run(["git", "-C", _REPO, "log", "-1", "--format=%h", "--",
                             os.path.join(PROTO, "shared", "palettes.json")],
                            capture_output=True, text=True).stdout.strip() or "?"
    print("[T51a] %d files; %d sources ASCII + LF; shared/ x%d equal to the prototypes' (palettes.json "
          "at %s); %d fonts with their OFL licences, all used by shell.css; no foreign URL; served, "
          "JS as %s" % (len(FILES), len(sources), len(SHARED), commit, len(FONTS),
                        mimes["runtime.js"]))


def _codec_cases():
    rng = np.random.default_rng(SEED)
    cases = []

    def arr(name, a, cls, as_dtype, path=None, wrap=None):
        enc = S.encode(a if wrap is None else wrap(a))
        e = enc
        for k in path or []:
            e = e[k]
        assert isinstance(e, dict) and e.get("__ndarray__") is True, name
        cases.append({"name": name, "encoded": enc, "path": path,
                      "array": {"cls": cls, "shape": list(a.shape),
                                "hex": np.ascontiguousarray(a).astype(as_dtype).tobytes().hex()}})

    f4 = rng.standard_normal((3, 400)).astype(np.float32)
    f4[0, 1], f4[2, 5] = np.nan, np.inf
    arr("float32 3x400 (NaN, inf kept)", f4, "Float32Array", "<f4")
    f8 = rng.standard_normal(1000)
    f8[3] = -np.inf
    arr("float64 1000", f8, "Float64Array", "<f8")
    i8 = rng.integers(-2**52, 2**52, size=130, dtype=np.int64)
    i8[0], i8[1] = 2**53, -2**53          # the largest magnitudes a float64 holds exactly
    arr("int64 130 up to 2^53", i8, "Float64Array", "<f8")
    arr("uint32 to <i8", np.arange(70, dtype=np.uint32) * 60000000, "Float64Array", "<f8")
    b = rng.random((50, 2)) < 0.5
    arr("bool 50x2", b, "Uint8Array", np.uint8)
    arr("nested in a dict and a list", f8[:100].copy(), "Float64Array", "<f8", path=["a", "b", 1],
        wrap=lambda a: {"a": {"b": [1, a]}})
    # a small float array that holds an infinity travels in the exact form (SPEC 93.6, corrected 2026-12-22)
    arr("float64 2x2 with +inf, -inf and NaN: exact", np.array([[1.0, np.nan], [np.inf, -np.inf]]),
        "Float64Array", "<f8")
    big = np.arange(65, dtype=np.int64)
    big[10] = 2**53 + 1
    cases.append({"name": "int64 beyond 2^53 refused", "encoded": S.encode(big),
                  "refused": "an integer array holds"})
    bad = S.encode(f8)
    cases.append({"name": "unknown dtype refused", "encoded": dict(bad, dtype="<f2"),
                  "refused": "an encoded array of dtype"})
    cases.append({"name": "short bytes refused", "encoded": dict(bad, shape=[1001]),
                  "refused": "an encoded array of shape"})
    value = {1: (np.int64(2), {"x": [float("nan"), np.uint8(7)]}), "small": np.array([[1.0, np.nan], [2.0, 4.0]]),
             "k": None, "t": True}
    cases.append({"name": "inline values (NaN to null, int keys, tuples)", "encoded": S.encode(value),
                  "expected": {"1": [2, {"x": [None, 7]}], "k": None, "small": [[1.0, None], [2.0, 4.0]],
                               "t": True}})
    return cases


def _run_node(path, *args):
    r = subprocess.run([_node(), path] + list(args), capture_output=True, text=True,
                       timeout=NODE_TIMEOUT_S, cwd=_REPO)
    lines = [ln for ln in r.stdout.splitlines() if ln.strip()]
    return r.returncode, lines, r.stderr


def test_t51b_node():
    if not _node():
        raise unittest.SkipTest("node is not installed: the unit checks of sbitool/web/tests need it")
    d = _tmpdir("codec")
    cases = _codec_cases()
    path = os.path.join(d, "cases.json")
    with open(path, "w") as fh:
        json.dump(cases, fh, allow_nan=False)
    # block 51's own three files, by name: other blocks keep their unit checks in this folder
    # too (block 72's draw.test.mjs), each run by its own suite [amended 2026-12-01, SPEC block 72]
    files = ["codec.test.mjs", "data.test.mjs", "runtime.test.mjs"]
    missing = [n for n in files if not os.path.isfile(os.path.join(TESTS, n))]
    assert not missing, missing
    summary, failures = [], []
    for name in files:
        code, lines, err = _run_node(os.path.join(TESTS, name), *([path] if name.startswith("codec") else []))
        passed = [ln for ln in lines if ln.startswith("PASS ")]
        bad = [ln for ln in lines if not ln.startswith("PASS ")]
        if code != 0 or bad or not passed:
            failures.append("%s exit %d:\n%s\n%s" % (name, code, "\n".join(bad or lines), err[-2000:]))
        summary.append("%s %d" % (name.split(".")[0], len(passed)))
        for ln in lines:
            print("    " + ln)
    assert not failures, "\n".join(failures)
    n_codec = int(summary[0].split()[1])
    assert n_codec == len(cases), (n_codec, len(cases))
    print("[T51b] node %s: PASS lines per file: %s (codec: %d cases from server.encode)"
          % (subprocess.run([_node(), "--version"], capture_output=True, text=True).stdout.strip(),
             ", ".join(summary), len(cases)))


# ------------------------------------------------------------------ part 2: the browser

class FakeSession:
    """A session engine's stand-in for the browser check: arrays of the four
    wire dtypes, a refusal, a quick call, and a long call (`windows`) that
    reports progress and returns only once the driver writes its release
    file."""

    def __init__(self):
        rng = np.random.default_rng(SEED + 1)
        self.big = rng.standard_normal(1000).astype(np.float32)
        self.big[7] = np.nan
        self.ints = rng.integers(-2**52, 2**52, size=100, dtype=np.int64)
        self.mask = rng.random(100) < 0.5
        self.trace = rng.standard_normal(200)
        self.calls = collections.Counter()
        self.lock = threading.Lock()

    def _count(self, name):
        with self.lock:
            self.calls[name] += 1

    def describe(self):
        self._count("describe")
        return {"name": "culture_01", "big": self.big, "ints": self.ints, "mask": self.mask,
                "small": np.array([1.0, np.nan]), "rates": {12: 1.0, 7: 2.0}}

    def spikes(self, t0=None, t1=None):
        self._count("spikes")
        if t0 is not None and t1 is not None and t1 <= t0:
            raise ValueError("the span [%s, %s) is empty" % (t0, t1))
        return {0: [0.1]}

    def statistics(self):
        self._count("statistics")
        return {"n": 7}

    def windows(self, release, progress=None):
        self._count("windows")
        progress({"stage": "cut", "done": 0, "total": 3})
        t_end, i = time.time() + BROWSER_TIMEOUT_S, 0
        while not os.path.exists(release):
            if time.time() > t_end:
                raise RuntimeError("the release file never came")
            time.sleep(0.02)
            i += 1
            if i % 10 == 0:
                progress({"stage": "cut", "done": min(i // 10, 2), "total": 3})
        progress({"stage": "write", "done": 3, "total": 3})
        return {"n": 3, "trace": self.trace}


def _leftovers(marker):
    if os.name == "nt":                # no `ps` there
        import psutil
        found = [(p.pid, " ".join(p.info["cmdline"] or [])) for p in psutil.process_iter(["cmdline"])]
        return ["%d %s" % q for q in found if marker in q[1]]
    r = subprocess.run(["ps", "-eo", "pid,args"], capture_output=True, text=True)
    return [ln.strip() for ln in r.stdout.splitlines() if marker in ln and "ps -eo" not in ln]


def test_t51c_browser():
    if not _node():
        raise unittest.SkipTest("node is not installed: the browser driver is a node script")
    chrome = _chrome()
    if not chrome:
        raise unittest.SkipTest("no Chrome or Chromium found (set SBITOOL_CHROME)")
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    work = _tmpdir("web")
    shots = tempfile.mkdtemp(prefix="sbitool_web_shots_")     # kept: its path is printed
    profile = os.path.join(work, "chrome-profile")
    os.makedirs(profile)
    release = os.path.join(work, "release")
    out = os.path.join(work, "observed.json")
    sess = FakeSession()
    app = S.create_app({"session": sess, "workbench": None}, TOKEN)
    server, base = S.serve(app, "127.0.0.1", 0)
    t = threading.Thread(target=server.serve_forever, name="web-test-server")
    t.start()
    pdir = _puppeteer_dir()
    cfg = {"base": base, "token": TOKEN, "outdir": shots, "release": release, "out": out,
           "chrome": chrome, "userDataDir": profile, "puppeteerDir": pdir}
    cfg_path = os.path.join(work, "config.json")
    with open(cfg_path, "w") as fh:
        json.dump(cfg, fh)
    try:
        r = subprocess.run(_heavy([_node(), os.path.join(TESTS, "browser_check.mjs"), cfg_path]),
                           capture_output=True, text=True, timeout=BROWSER_TIMEOUT_S, cwd=work)
    finally:
        with open(release, "a"):
            pass                       # a job still waiting ends
        server.shutdown()
        server.server_close()
        t.join(30)
    left = _leftovers(profile)
    assert not left, "processes left: %s" % left
    assert os.path.exists(out), "the driver wrote nothing: exit %d\n%s" % (r.returncode, r.stderr[-3000:])
    obs = json.load(open(out))
    assert r.returncode == 0 and "error" not in obs, "driver failed (%s): %s\n%s" % (
        obs.get("driver"), obs.get("error"), r.stderr[-2000:])

    # the token leaves the address bar; every call carries it
    assert "token" not in obs["load"]["href"] and obs["load"]["href"].endswith("/#/session"), obs["load"]
    assert obs["load"]["stored"] == TOKEN
    api = [q for q in obs["requests"] if "/api/" in q["url"]]
    assert len(api) >= 10, len(api)
    assert all(q["headers"].get("x-sbitool-token") == TOKEN for q in api), \
        [q["url"] for q in api if q["headers"].get("x-sbitool-token") != TOKEN]
    # the three routes (no workbench open)
    rt = obs["routes"]
    assert rt["workbench"]["brand"] == "Preprocessing workbench" and rt["analysis"]["brand"] == "Data analysis"
    for name in ("workbench", "analysis"):
        assert rt[name]["closed"] and rt[name]["closed"].startswith("No workbench is open"), rt[name]
        assert rt[name]["page"] is None, rt[name]
    assert rt["session"] == {"brand": "Session", "closed": None, "page": "session", "link": None}, rt["session"]
    assert rt["workbench"]["link"] == "Data analysis" and rt["analysis"]["link"] == "Preprocessing workbench"
    # a call's arrays, bit for bit
    c = obs["call"]
    assert c["big"] == {"cls": "Float32Array", "shape": [1000], "hex": sess.big.tobytes().hex()}, c["big"]["cls"]
    assert c["ints"] == {"cls": "Float64Array", "shape": [100],
                         "hex": sess.ints.astype("<f8").tobytes().hex()}, c["ints"]["cls"]
    assert c["mask"] == {"cls": "Uint8Array", "shape": [100],
                         "hex": sess.mask.astype(np.uint8).tobytes().hex()}, c["mask"]["cls"]
    assert c["small"] == [1.0, None] and c["keys"] == ["7", "12"] and c["name"] == "culture_01", c
    assert obs["refusal"] == {"status": 400, "error": "the span [2, 1) is empty", "busy": False,
                              "job": None}, obs["refusal"]
    # the job: "Computing", then its result; the busy call retried after it
    j = obs["job"]
    assert j["waitingText"] == "Computing", j["waitingText"]
    assert j["during"] == {"job": "Computing", "call": "Computing", "mark": True}, j["during"]
    assert j["statistics"] == [409, 200], j["statistics"]
    assert j["after"]["job"] == "job 3 200" and j["after"]["call"] == "stats 7", j["after"]
    assert j["after"]["progress"].startswith("progress ") and j["after"]["progress"].endswith(" write"), j["after"]
    assert j["after"]["trace"] == {"cls": "Float64Array", "shape": [200], "hex": sess.trace.tobytes().hex()}
    assert sess.calls["windows"] == 1 and sess.calls["statistics"] == 1, dict(sess.calls)
    assert j["after"]["requests"] == 3, j["after"]["requests"]   # job, call refused, call retried
    # the palettes and the layer, kept through a reload
    pals = json.load(open(os.path.join(WEB, "shared", "palettes.json")))
    assert obs["palettes"]["order"] == pals["order"], obs["palettes"]["order"]
    for name in pals["order"]:
        v = obs["palettes"]["values"][name]
        assert v["ground"].upper() == pals["palettes"][name]["ground"].upper() and v["stored"] == name, (name, v)
    last = pals["order"][-1]
    assert obs["chosen"] == {"layer": "expert", "palette": last, "motion": "paused"}, obs["chosen"]
    rl = obs["reload"]
    assert "token" not in rl["href"] and "pal-" + last in rl["html"].split(), rl
    assert (rl["layer"], rl["pressedLayer"], rl["pressedPalette"]) == ("expert", "expert", last), rl
    assert rl["pause"] == "Resume motion" and rl["explain"] == "false", rl
    assert rl["engines"] == {"workbench": False, "session": True}, rl["engines"]
    assert all(n >= 1 for n in obs["fonts"]), obs["fonts"]
    # no error on the console, except the browser's own network line for the two refusals provoked
    # on purpose (the 409 "busy" and the 400 of the empty span): Chrome logs every HTTP error status
    expected = {("409", "/api/call/session/statistics"), ("400", "/api/call/session/spikes")}
    problems = []
    for m in obs["console"]:
        if m["type"] not in ("error", "pageerror", "assert", "warning", "warn"):
            continue
        st = re.search(r"Failed to load resource: the server responded with a status of (\d+)", m["text"])
        path = m.get("url", "")[len(base):]
        if not (st and (st.group(1), path) in expected):
            problems.append(m)
    assert not problems, problems
    assert obs["app"]["errors"] == [] and obs["app"]["warnings"] == [] and obs["app"]["missing"] == [], obs["app"]
    assert not obs["failed"], obs["failed"]
    foreign = [q["url"] for q in obs["requests"] if not (q["url"].startswith(base + "/")
                                                          or q["url"].startswith("data:"))]
    assert not foreign, foreign
    for p in obs["shots"]:
        assert os.path.getsize(p) > 5000, p
    n_net = sum(1 for m in obs["console"] if "Failed to load resource" in m["text"])
    print("[T51c] driver: %s; %d requests, all to %s, %d /api/ with the token; routes: workbench and "
          "analysis 'not open', session's page; describe: float32 x1000, int64 x100 as float64, bool "
          "x100 bit for bit; a job 'Computing' then its float64 x200 bit for bit; statistics 409 busy "
          "then 200 after the job (engine called once); %d palettes and the expert layer kept "
          "through a reload; console: %d messages, %d of them the browser's line for the 409 and the 400 "
          "provoked; no process left"
          % (obs["driver"], len(obs["requests"]), base, len(api), len(pals["order"]),
             len(obs["console"]), n_net))
    print("[T51c] screenshots in %s:" % shots)
    for p in obs["shots"]:
        print("    " + p)


CHECKS = [("test_t51a_files", test_t51a_files),
          ("test_t51b_node", test_t51b_node),
          ("test_t51c_browser", test_t51c_browser)]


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
