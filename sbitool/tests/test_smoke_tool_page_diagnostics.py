#!/usr/bin/env python3
"""Smoke test of block 100: the Network diagnostics page of the application (specs/SPEC.md block 100,
section 0.5; checks T100*). The page is the frame's own layout (docs/tool/prototype/frames/diagnostics)
built by build_pages.py with the adapter sbitool/web/pages/src/diagnostics/adapt.js; the records are
written by the real engine on the cases of test_smoke_tool_diagnostics.py: a synthetic evaluation of
known calibration (exact, overconfident, shifted, and one with two windows per network), whose bundle
is duck-typed, and block 41's fixture, a real bundle of two small networks.

Every comparison of a number on the page with its record is exact; no tolerance is used.

Checks
    test_t100a_build     the committed page is what its sources give; nothing of the frame's data in it
    test_t100b_frame     the frame's own check on the frame built here from data made here
    test_t100c_contract  step ids, names, needs and parameter rows are the engine's; no error of the host
    test_t100d_values    every value of the page equals results.read's, with the arrays as lists, in
                         base64 and by reference; the training record, the search, the model's card;
                         the drawings and texts before a run, after each step and without the arrays
                         (T100e); the fixes of the engine's problems, applied, take them away (T100f)
    test_t100g_browser   in headless Chrome on the real server: no held-out set; an evaluation loaded
                         through the folder dialog, cancelled, loaded; every step run; the overconfident
                         case flagged; numbers read back; a reload; one parameter changed; pictures
                         exported; palettes and sizes with the audit; then the real bundle: held-out
                         set computed from a bank, the engine's refusals and a fix; the drawing time
                         of the heaviest panels on made-up values of real size (measured, not judged)

Run
    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 SBIX_CLONE=<clone> SBITOOL_TEST_LOCK=/tmp/heavy.lock \\
        python3 sbitool/tests/test_smoke_tool_page_diagnostics.py [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then the full message of every failure. Exit 1 if
        any check failed or errored. SBITOOL_PAGE_KEEP=<dir> keeps the browser's pictures.
        REC_FIXTURE=<a kept fixture> reuses block 41's.

Not run here: a real evaluation of real size, the cluster, a browser other than Chrome.

Pure ASCII, LF only.
"""

import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback
import types
import unittest
import unittest.mock as mock

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np  # noqa: E402

from sbitool import diagnostics as D  # noqa: E402
from sbitool import project as PR  # noqa: E402
from sbitool import results as R  # noqa: E402
from sbitool import server as S  # noqa: E402
from sbitool import toolconfig as T  # noqa: E402
from sbitool.tests import test_smoke_tool_diagnostics as TD  # noqa: E402
from sbitool.tests import test_smoke_tool_web as TW  # noqa: E402

WEB = os.path.join(_REPO, "sbitool", "web")
FRAMES = os.path.join(_REPO, "docs", "tool", "prototype", "frames")
FRAME = os.path.join(FRAMES, "diagnostics")
PAGE = os.path.join(WEB, "pages", "diagnostics.dc.html")
sys.path.insert(0, os.path.join(WEB, "pages", "src"))
import build_pages as BP  # noqa: E402

TOKEN = "t0ken-of-the-diagnostics-page"
WAIT_S, BROWSER_TIMEOUT_S = 60.0, 900
STEPS = [s.id for s in D.STEPS]
_FAKES = {}                                     # {a project's folder: its duck-typed bundle}


def _node(args, heavy=False, timeout=600):
    if not shutil.which("node"):
        raise unittest.SkipTest("node is not installed")
    cmd = [shutil.which("node")] + args
    return subprocess.run(TW._heavy(cmd) if heavy else cmd, capture_output=True, text=True,
                          timeout=timeout, cwd=_REPO)


# ------------------------------------------------------------------ the cases
def _training():
    """A training record as block 48's: two networks, a missing loss, a search with a lost trial."""
    v = [9.0, 5.0, 3.5, 3.0, 2.9, 3.1, 3.3, 4.5, 4.6]
    m = {"seed": 0, "epoch": list(range(1, 10)), "npe": [x - 0.5 for x in v], "val_npe": v,
         "dsn": None, "rep": None}
    n = dict(m, seed=1, val_npe=[8.0, None, 3.25, 3.0, 2.75, 2.75, 2.8, 2.9, 3.0])
    trials = [{"trial_id": "t_%02d" % i, "status": "complete" if i != 3 else "failed",
               "nll": 4.0 - 0.1 * i if i != 3 else None, "config": {}} for i in range(9)]
    return {"members": [m, n], "search": {"campaign": "c", "n_trials": 9, "objective": "nll",
                                          "trials": trials, "chosen": "t_07"}}


def _fake(prj, bounds=True):
    """The duck-typed bundle of TD._project with what the page asks of a model."""
    b = prj.fake
    p = TD.P_
    man = dict(b.manifest, name="m", arm="A1", M=TD.M_, d_z=TD.D_Z, W=256,
               software={"torch": "2"}, parameters=dict(
                   b.manifest["parameters"],
                   bounds=[[-1.0 - k, 2.0 + k] for k in range(p)] if bounds else None,
                   units=["nS"] * p if bounds else ["1"] * p))
    tr = _training()
    return types.SimpleNamespace(manifest=man, card="", training=lambda: tr)


def _model(prj):
    """session.model_of's form for a duck-typed bundle."""
    b = _bundle(prj)
    if not isinstance(b, types.SimpleNamespace):
        from sbitool import session
        return session.model_of(b)
    head = {"title": "A test", "scientific_question": "TODO", "authors": [{"name": "N", "contact": "c"}],
            "limitations": "none known", "data": {"simulated_bank": {"location": "TODO"}}}
    return {"bundle": {"path": prj.folder + "/../m.sbibundle", "name": "m", "sha256": "ab" * 32,
                       "schema": "s", "size_bytes": 1}, "manifest": b.manifest,
            "card": {"header": head, "body": ""}, "evaluation": None, "training": b.training(),
            "check": [], "software": {"manifest": {}, "running": {}}}


def _bundle(prj):
    return _FAKES[prj.folder] if prj.folder in _FAKES else TD._REAL_BUNDLE(prj)


def _patched():
    """The engine with the duck-typed bundles; a real project's bundle is read as always."""
    return mock.patch.multiple(D, _bundle=_bundle, model=_model,
                               training=lambda prj: _bundle(prj).training())


def _case(name, bounds=True):
    """(project, samples folder) of a case of the engine's suite, its evaluation loaded."""
    prj, folder, _A = TD._case(name)
    _FAKES[prj.folder] = _fake(prj, bounds)
    return prj, folder


def _run_all(prj, skip=()):
    for s in STEPS[1:]:
        if s not in skip:
            D.run(prj, None, s)


class _Server:
    """The real server over a project, on 127.0.0.1; b64_max: the largest array sent in the record."""

    def __init__(self, prj, b64_max=None, **kw):
        logging.getLogger("werkzeug").setLevel(logging.ERROR)
        self.patches = [_patched()] + ([mock.patch.object(S, "B64_MAX", b64_max)] if b64_max else [])
        for p in self.patches:
            p.start()
        self.app = S.create_app({}, TOKEN, project=prj, **kw)
        self.server, self.base = S.serve(self.app, "127.0.0.1", 0)
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.app.extensions["sbitool"].desk.stop()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(WAIT_S)
        for p in reversed(self.patches):
            p.stop()


def _adapted(prj, b64_max=None, say=True):
    work = TD._tmpdir("page")
    cfg, out = os.path.join(work, "c.json"), os.path.join(work, "out.json")
    with _Server(prj, b64_max) as srv:
        with open(cfg, "w") as f:
            json.dump({"base": srv.base, "token": TOKEN, "page": PAGE, "out": out}, f)
        r = _node([os.path.join(WEB, "tests", "diagnostics_adapt.test.mjs"), cfg])
    lines = r.stdout.splitlines()
    if say:
        print("\n".join("    " + ln[:200] for ln in lines))
    assert r.returncode == 0 and lines and all(ln.startswith("PASS ") for ln in lines), \
        r.stdout[-4000:] + r.stderr[-3000:]
    with open(out) as f:
        return json.load(f)


# ------------------------------------------------------------------ T100a, T100b, T100c
def test_t100a_build():
    assert BP.main(["--check", "diagnostics"]) == 0, "build the page: build_pages.py diagnostics"
    with open(PAGE, encoding="utf8") as f:
        t = f.read()
    with open(os.path.join(FRAMES, "shared", "kit", "placeholder_model.json")) as f:
        names = [q["name"] for q in json.load(f)["parameters"]]
    for word in ["@illustrative", "SIM.", "binomPpf", "ecdfOn", "sbcOf", "caseOf", "byExample",
                 "diag_data", "Overconfident\'", "exOver", "bank_v2"]:
        assert word not in t, word
    colours = re.search(r"^var KIT_COLORS = .*;$", t, re.M).group(0)     # the kit's table: the host puts the project's in
    assert "culture_0" not in t.replace(colours, "")
    left = [n for n in names if re.search(r"['\"]%s['\"]" % re.escape(n), t)]
    assert not left, left
    with open(os.path.join(WEB, "pages", "src", "diagnostics", "tours.json"), encoding="ascii") as f:
        tours = json.load(f)
    steps = [s for q in tours["tours"] for s in q["steps"]]
    assert not [s for s in steps if "example" in s["target"]] and len(steps) >= 8
    with open(os.path.join(FRAME, "diag_layout.js"), encoding="ascii") as f:
        layout = BP.strip(f.read(), "diag_layout.js")
    for s in steps:                             # what a tour points at is something of the page
        kind, _, what = s["target"].partition("-")
        assert kind not in ("panel", "info", "status") or "id: '%s'" % what in layout, s["target"]
        assert s["target"] != "card-heldout" or "cards: [{ id: 'heldout'" in layout
        for k in ("action", "expect"):
            assert k not in s or re.search(r"\b%s: function" % s[k], layout), s[k]


def test_t100b_frame():
    out = TD._tmpdir("frame")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    for script in ("diag_data.py", "gen_diag.py"):
        r = subprocess.run([sys.executable, os.path.join(FRAME, script), out], capture_output=True,
                           text=True, env=env)
        assert r.returncode == 0, r.stderr[-3000:]
    r = _node(["--max-old-space-size=2500", os.path.join(FRAME, "diag_check.js"),
               os.path.join(out, "Diagnostics.dc.html"), os.path.join(out, "diag_raw.json")], heavy=True,
              timeout=3600)
    assert r.returncode == 0 and re.search(r"ALL PASS (\d+) of \1 checks", r.stdout), r.stdout[-3000:]
    print("[T100b] the frame's check: %s" % r.stdout.strip().splitlines()[-1])


def test_t100c_contract():
    prj, _folder = _case("mixed")
    got = _adapted(prj, say=False)
    want = [[s.id, s.name, [n for _lay, n in s.needs]] for s in D.STEPS]
    assert got["layout"]["steps"] == want, got["layout"]["steps"]
    rows = T.params_for_kit("diagnostics")
    assert sorted(q[:2] for q in got["layout"]["params"]) == sorted([q["id"], q["key"]] for q in rows)
    assert got["errors"] == [], got["errors"]


# ------------------------------------------------------------------ T100d
def _plain(v):
    """A number, array or list as diagnostics_adapt.test.mjs writes it."""
    if isinstance(v, np.ndarray):
        return [_plain(x) for x in v] if v.ndim else _plain(v.item())
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    if isinstance(v, (bool, np.bool_)):
        return bool(v)
    if isinstance(v, (float, np.floating)):
        v = float(v)
        return v if np.isfinite(v) else {np.inf: "Infinity", -np.inf: "-Infinity"}.get(v, "NaN")
    return int(v) if isinstance(v, np.integer) else v


def _matrix(a):
    a = np.asarray(a, dtype=np.float64)
    return {"shape": list(a.shape), "v": _plain(a.ravel())}


def _wanted(prj):
    """Each step's value on the page, from results.read alone."""
    rec = dict((s, R.read(prj, "diagnostics", None, s)) for s in STEPS)
    out = {}

    def put(step, fn):
        if rec[step] is not None:
            a, s = rec[step]["arrays"], rec[step]["summary"]
            out[step] = dict((k, v if isinstance(v, dict) else _plain(v)) for k, v in fn(a, s).items())
            out[step]["digest"] = R.digest(prj, "diagnostics", None, step)
    put("heldout", lambda a, s: {
        "source": s["source"], "label": s["label"], "heldoutBy": s["heldout_by"], "N": s["N"],
        "nDrawn": s["n_d"], "n": s["n"], "nPost": s["n_post"], "M": s["M"], "pairs": s["n_pairs"],
        "refused": s["refused_steps"],
        "theta": _matrix(a["theta"][a["calib"] & a["in_box"]])})
    put("coverage", lambda a, s: {
        "ens": a["curve"], "mem": a["curve_members"], "eps": s["eps"], "level": s["level"], "dev": s["dev"],
        "signed": s["signed"], "inside": s["inside"], "N": s["N"], "S": s["S"]})
    put("sbc", lambda a, s: {
        "per": [dict(q, steps=_plain([[i / 100, v] for i, v in enumerate(a["diff"][k])]),
                     counts=_plain(a["counts"][k])) for k, q in enumerate(s["per"])],
        "lo": a["lo"], "hi": a["hi"], "binProb": s["bin_prob"], "eps": s["eps"], "epsFam": s["eps_family"],
        "level": s["level"], "famLevel": s["family_level"], "nOut": s["n_out"], "nFam": s["n_family"],
        "N": s["N"], "S": s["S"], "B": s["bins"]})
    put("tarp", lambda a, s: dict(
        [(k, {"ecp": _plain(a["curve_" + k]), "dev": s[k]["dev"], "signed": s[k]["signed"],
              "inside": s[k]["inside"], "mode": s[k]["reference_mode"], "notes": s[k]["notes"]})
         for k in ("random", "x")], eps=s["eps"], level=s["level"], N=s["N"]))
    put("recovery", lambda a, s: dict(
        [(k, _matrix(a[k])) for k in ("q10", "q50", "q90", "theta")], inside=s["inside"], bias=s["bias"],
        rmse=s["rmse"], N=s["N"]))
    put("contraction", lambda a, s: dict([(k, a[k]) for k in ("c", "p10", "p90")], thr=s["thr"],
                                         n=s["n_informed"]))
    put("local", lambda a, s: {
        "grid": a["alpha_grid"], "lo": a["lo"], "hi": a["hi"], "k": s["k"], "level": s["level"],
        "classParameter": s["class_parameter"], "from": s["class_from"],
        "obs": [{"obs": int(o), "cls": j, "rhat": _plain(a["curves"][j]), "inside": s["inside"][j],
                 "p": float(a["p_value"][j])} for j, o in enumerate(a["picks"])]})
    put("logprob", lambda a, s: {"ens": a["ens"], "members": a["members"].T, "meanEns": s["mean_ens"],
                                 "meanMem": s["mean_members"], "nOut": s["n_out_of_box"],
                                 "nBad": s["n_nonfinite"]})
    put("spectrum", lambda a, s: {"ev": a["share"], "reff": s["r_eff"], "n": s["n"],
                                  "frac": s["variance_fraction"], "E": s["d_z"]})
    put("embedding", lambda a, s: {
        "scores": a["scores"], "held": s["held"], "cls": [s["classes"].index(c) for c in a["cls"]],
        "classes": s["classes"], "from": s["class_from"], "classParameter": s["class_parameter"],
        "ari": s["ari"], "sil": s["silhouette"], "heldout": rec["embedding"]["needs"]["diagnostics:heldout"]})
    put("info", lambda a, s: {"eig": a["eig"], "thr": s["thr"], "n": s["n_above"]})
    put("replicate", lambda a, s: {"counts": a["counts"], "edges": a["edges"], "median": s["median"],
                                   "pairs": s["n_pairs"], "nNonpositive": s["n_nonpositive"],
                                   "corrected": s["corrected"]})
    return out


def _same(got, want, at=""):
    if isinstance(want, dict):
        assert isinstance(got, dict) and set(got) == set(want), (at, sorted(got or {}), sorted(want))
        for k in want:
            _same(got[k], want[k], at + "." + k)
    elif isinstance(want, list):
        assert isinstance(got, list) and len(got) == len(want), (at, "lengths")
        for i, (a, b) in enumerate(zip(got, want)):
            _same(a, b, "%s[%d]" % (at, i))
    else:
        assert got == want and isinstance(got, bool) == isinstance(want, bool), (at, got, want)


def test_t100d_values():
    # two windows per network, every step; the arrays by reference as far as they can be, then in the record
    prj, _folder = _case("mixed")
    _run_all(prj)
    want = _wanted(prj)
    assert set(want) == set(STEPS)
    by_ref, inline = _adapted(prj, 1000), _adapted(prj, say=False)
    for got in (by_ref, inline):
        _same(got["values"], want)
    assert inline["asks"] == [None, {}], "the training is asked for only when there is a model: %r" % inline["asks"]
    assert by_ref["refs"] > inline["refs"], (by_ref["refs"], inline["refs"])
    # the bands are the engine's: S + 1 = 101 ranks in 10 bins, one bin more probable than the others
    assert len(set(want["sbc"]["binProb"])) == 2, want["sbc"]["binProb"]
    # the model, its training and its search
    d, man, tr = by_ref["data"], _FAKES[prj.folder].manifest, _training()
    assert [(q["name"], q["range"], q["unit"]) for q in d["model"]["parameters"]] == [
        ("par_%d" % k, [-1 - k, 2 + k], "nS") for k in range(TD.P_)] and d["embeddingDim"] == TD.D_Z
    assert [(m["epoch"], m["train"], m["val"], m["best"], m["stop"]) for m in d["training"]["members"]] == [
        (m["epoch"], m["npe"], m["val_npe"], b, 9) for m, b in zip(tr["members"], (5, 5))]
    assert d["search"] == {"rows": [{"id": q["trial_id"], "nll": q["nll"], "status": q["status"]}
                                    for q in tr["search"]["trials"]], "chosen": "t_07"}
    rows = dict((q["k"], q.get("v")) for q in by_ref["rows"])
    assert rows["Title"] == "A test" and rows["Scientific question"] == "TODO" and rows["File"].endswith(
        "m.sbibundle") and rows["Fields filled"] == "3 of 5; to fill: Scientific question, Data" and \
        rows["Trained on"] == "simulations, 5 networks, arm %s" % man["arm"], rows
    assert rows["Network 5"].startswith("mean held-out log q ")
    # what is said and flagged
    said = by_ref["drawn"]
    assert "network 1" in " ".join(said["curves/class"]["legend"]) and said["curves/class"]["status"][0] == "flag"
    assert "1 of 2" in said["curves/class"]["status"][1], said["curves/class"]["status"]
    assert "t_07" in said["trials/class"]["info"] and "1 without a loss" in said["trials/class"]["info"]
    assert " < alpha]" in said["local/class"]["info"] and "<= alpha" not in said["local/class"]["info"]
    assert all(q["ok"] for q in said.values()), [k for k, q in said.items() if not q["ok"]]
    # one window per network: no pairs, so no record of the replicate check; three verdicts of a known case
    over, _f = _case("narrow", bounds=False)
    _run_all(over, skip=("replicate",))
    got = _adapted(over, say=False)
    _same(got["values"], _wanted(over))
    for p in ("coverage", "sbcgrid", "tarp"):
        assert got["drawn"][p + "/class"]["status"][0] == "flag", (p, got["drawn"][p + "/class"]["status"])
    assert got["drawn"]["replicate/class"]["ok"] is False and got["data"]["model"]["parameters"][0]["range"] == [0, 1]
    assert got["data"]["model"]["parameters"][0]["unit"] == "0 to 1 scale"
    assert got["runList"] == list(STEPS[1:-1]), got["runList"]
    # 40 networks for 12 parameters, one window each: two steps are left out, each with the engine's reason
    few, _f = TD._project("t100_few", TD._sim(TD.SEED + 9, n_nets=40))
    _FAKES[few.folder] = _fake(few, True)
    _run_all(few, skip=("info", "replicate"))
    got = _adapted(few, say=False)
    _same(got["values"], _wanted(few))
    assert got["runList"] == [s for s in STEPS[1:] if s not in ("info", "replicate")], got["runList"]
    for step in ("info", "replicate"):
        try:
            D.run(few, None, step)
        except D.DiagnosticsRefused as exc:
            q = exc.as_problem()
            assert got["drawn"][step + "/class"]["status"] == ["needs", "%s: %s. %s" % (q["name"], q["line"], q["what"])], \
                got["drawn"][step + "/class"]["status"]
        else:
            raise AssertionError("%s ran" % step)
    # T100f: the fixes take their problems away
    for key, v, name in ((D.K_SBC_BINS, 40, "Few observations per bin"), (D.K_LOCAL_K, 100, "A wide neighbourhood")):
        T.set_value(prj, key, v)
    T.set_value(prj, D.K_SET, "calibration")
    try:
        got = _adapted(prj, say=False)
        ids = dict((q["id"], q["key"]) for q in T.params_for_kit("diagnostics"))
        names = [q["name"] for q in got["problems"]]
        assert {"Held-out set", "Few observations per bin", "A wide neighbourhood"} <= set(names), names
        fixed = 0
        for q in got["fixes"]:
            for f in q["fixes"]:
                for k, v in f["patch"].items():
                    T.set_value(prj, ids[k], v)
                    left = [p["name"] + ":" + (p["key"] or "") for p in D.problems(prj)]
                    assert q["id"] not in left, (q["id"], left)
                    fixed += 1
        assert fixed == 3, got["fixes"]
    finally:
        for key in (D.K_SBC_BINS, D.K_LOCAL_K, D.K_SET):
            T.reset(prj, key)
    print("[T100d] %d steps equal their records exactly, %d and %d arrays by reference" % (
        len(want), by_ref["refs"], inline["refs"]))


# ------------------------------------------------------------------ T100g
def _drive(prj, samples, second):
    """diagnostics_check.mjs on the real server over `prj`, then over the folder `second`; what it saw."""
    keep, work = os.environ.get("SBITOOL_PAGE_KEEP"), TD._tmpdir("browser")
    shots, hold = keep or os.path.join(work, "shots"), os.path.join(work, "hold")
    for d in (shots, hold, os.path.join(work, "profile")):
        os.makedirs(d, exist_ok=True)
    out, n, real = os.path.join(shots, "observed.json"), [0], D._read_sim

    def held(*a, **k):
        n[0] += 1
        if n[0] <= 2:
            i, end = n[0], time.time() + WAIT_S
            with open(os.path.join(hold, "inside-%d" % i), "w"):
                pass
            while not os.path.exists(os.path.join(hold, "go-%d" % i)):
                assert time.time() < end, "the driver never let load %d go on" % i
                time.sleep(0.02)
        return real(*a, **k)
    audit = os.path.join(_REPO, "docs", "tool", "prototype", "render", "audit.js")
    with mock.patch.object(D, "_read_sim", held), _Server(prj, 1000) as srv:
        cfg = {"base": srv.base, "token": TOKEN, "outdir": shots, "out": out, "chrome": TW._chrome(),
               "userDataDir": os.path.join(work, "profile"), "puppeteerDir": TW._puppeteer_dir(),
               "samples": samples, "hold": hold, "second": second,
               "audit": audit if os.path.isfile(audit) else None}
        path = os.path.join(work, "config.json")
        with open(path, "w") as f:
            json.dump(cfg, f)
        try:
            r = subprocess.run(TW._heavy([shutil.which("node"), os.path.join(
                WEB, "tests", "diagnostics_check.mjs"), path]), capture_output=True, text=True,
                timeout=None if os.environ.get("SBITOOL_TEST_LOCK") else BROWSER_TIMEOUT_S)
        finally:
            for i in (1, 2):
                open(os.path.join(hold, "go-%d" % i), "w").close()
        base = srv.base
    assert os.path.exists(out), r.stderr[-3000:]
    with open(out) as f:
        obs = json.load(f)
    assert r.returncode == 0 and "error" not in obs, "%s\nconsole: %s\n%s" % (
        obs.get("error"), obs["console"][-8:], obs.get("appErrors"))
    return obs, base


def test_t100g_browser():
    if not shutil.which("node"):
        raise unittest.SkipTest("node is not installed")
    if not TW._chrome() or not TW._puppeteer_dir():
        raise unittest.SkipTest("no Chrome, or no puppeteer-core")
    # the overconfident case, nothing loaded; then a project over a real bundle, when its environment is there
    A = TD._sim(TD.SEED, f=0.75)
    prj, folder = TD._project("t100g")
    prj.fake = TD._fake_bundle(TD._write_eval(folder, A))
    _FAKES[prj.folder] = _fake(prj)
    second = None
    try:
        T41 = TD._t41()
        c, name = T41._ctx(), T41.ENSEMBLES[0]
        second = TD._fixture_project("t100g_fix", c["bundles"][name][0], os.path.dirname(c["view"].sim_glob)).folder
    except (unittest.SkipTest, ImportError) as exc:
        print("[T100g] the real bundle NOT run: %s" % exc)
    obs, base = _drive(prj, folder, second)
    s = obs["steps"]
    # nothing yet: the engine's refusal, Run off, every step waits, the two buttons
    q = s["empty"]
    assert q["errors"] == [] and q["run"] and ["No held-out arrays", "refuse",
                                               "load the evaluation or give a held-out bank"] in q["problems"], q
    assert "nothing yet" in q["card"] and not q["load"] and all("kt-stoff" in x[1] for x in q["stepper"]) \
        and len(q["stepper"]) == 12, q
    # the action on the step no run can start: shown as that step's run, with its Cancel
    for k in ("filling", "reloaded"):
        q = s[k]
        assert q["cancel"] and q["run"] and [x[0] for x in q["stepper"]] == ["heldout"] and \
            "kt-st-running" in q["stepper"][0][1] and "kt-stoff" not in q["stepper"][0][1], (k, q)
    assert all("It is being filled now." in s[k] for k in ("fillingPanel", "reloadedPanel")), (s["fillingPanel"], s["reloadedPanel"])
    assert "It is being filled" not in s["emptyPanel"] and s["reloaded"]["load"] is True, (s["emptyPanel"], s["reloaded"])
    assert s["filling"]["load"] is True and not s["cancelled"]["cancel"] and s["cancelled"]["run"] \
        and "heldout" not in s["cancelled"]["results"], s["cancelled"]
    q = s["filled"]
    assert not q["run"] and "400, one window each" in q["card"] and "the model\u2019s evaluation" in q["card"] \
        and ["No replicate pairs", "advice", "one row per simulated network"] in q["problems"], q
    # run: every step but the replicate check, which one window per network cannot serve
    done = dict((x[0], x[1]) for x in s["ran"]["stepper"])
    assert all("kt-st-done" in done[k] for k in STEPS[:-1]) and "kt-stoff" in done["replicate"], done
    assert any("No replicate pairs: one row per simulated network." in x for x in s["preset_encoder-all"]), \
        s["preset_encoder-all"]
    assert all("Flagged" in x[1] or "flagged" in x[1] for x in s["flags"]) and len(s["flags"]) == 3, s["flags"]
    assert "below the diagonal" in s["why"], s["why"]
    prj = PR.open(prj.folder)
    want, got = _wanted(prj), s["values"]
    for a, b in ((got["ens"], want["coverage"]["ens"]), (got["ecp"], want["tarp"]["random"]["ecp"]),
                 (got["q50"], want["recovery"]["q50"]["v"]), (got["logq"], want["logprob"]["ens"]),
                 (got["share"], want["spectrum"]["ev"]), (got["scores"], want["embedding"]["scores"]),
                 (got["theta"], want["heldout"]["theta"]["v"]), (got["eig"], want["info"]["eig"]),
                 (got["p"], [o["p"] for o in want["local"]["obs"]])):
        assert a == b and len(a), (len(a), len(b))
    assert "A test" in s["model"] and "Network 5" in s["model"], s["model"][:300]
    assert s["stale"]["sbc"] == "stale" and [k for k, v in s["stale"].items() if v == "stale"] == ["sbc"]
    assert s["bins"] == 16 and want["sbc"]["B"] == 16
    assert s["split"]["run"] and "the evaluation holds the report split only" in s["splitText"] \
        and "Use the test split" in s["splitText"], s["splitText"]
    x = s["export"]
    assert x["state"] == "done" and x["figures"] and len(x["sent"]) + len(x["missing"]) == len(x["figures"]), x
    assert all(m["name"].endswith("replicate") for m in x["missing"]), x["missing"]
    for name, v in x["sent"].items():
        assert v["w"] == 1920 and v["colours"] > 20, (name, v)
        for k, dg in v["drawn"].items():
            assert dg == R.digest(prj, "diagnostics", None, k.split(":")[1]), (name, k)
    bad = [(n["name"], f) for n in s["looks"] for f in n["findings"] or [] if f["severity"] in ("high", "medium")]
    assert len(s["looks"]) == 6 and not bad, bad
    if second:
        assert "sims" in s["bank"]["card"] and not s["bank"]["load"], s["bank"]["card"]
        assert "simulations \u201csims\u201d" in s["computed"]["card"] and s["computed"]["run"], s["computed"]
        assert len(s["fix"]) == 1 and T.read(PR.open(second))[D.K_DRAWS] == s["fix"][0]["patch"]["draws"]
        done = dict((x[0], x[1]) for x in s["small"]["stepper"])
        # 8 networks for 10 parameters: the information spectrum is left out with the engine's reason, the rest runs
        assert all("kt-st-done" in done[k] for k in STEPS if k != "info") and "kt-stoff" in done["info"], done
        assert "Too few held-out networks: %d simulated networks for 10 parameters." % (
            R.read(PR.open(second), "diagnostics", None, "heldout")["summary"]["N"]) in s["smallInfo"], s["smallInfo"]
    away = {q["url"] for q in obs["requests"] if not q["url"].startswith((base, "data:", "blob:"))}
    assert not away, away
    bad = [m for m in obs["console"] if m["type"] in ("error", "pageerror") and "Failed to load resource" not in m["text"]]
    assert not bad and not obs["appErrors"], (bad[:5], obs["appErrors"])
    print("[T100g] %d pictures; %d figures exported; drawing times [ms]: %s; the real bundle: %s" % (
        len(obs["shots"]), len(x["sent"]), dict((k, round(v, 1)) for k, v in s["times"].items()),
        "run" if second else "NOT run"))


CHECKS = [(k, v) for k, v in list(globals().items()) if k.startswith("test_t100")]


def main():
    rows, bad, t0, only = [], 0, time.time(), set(sys.argv[1:])
    try:
        for name, fn in CHECKS:
            if only and name not in only:
                continue
            t1 = time.time()
            try:
                with _patched():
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
        TD._cleanup()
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
