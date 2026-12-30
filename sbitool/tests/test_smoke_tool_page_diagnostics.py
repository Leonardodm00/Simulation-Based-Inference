#!/usr/bin/env python3
"""Smoke test of block 100: the Network diagnostics page of the application (specs/SPEC.md block 100,
section 0.5; checks T100*). The page is the frame's own layout (docs/tool/prototype/frames/diagnostics)
built by build_pages.py with the adapter sbitool/web/pages/src/diagnostics/adapt.js; the records are
written by the real engine (block G3: the page of the two views, Settings and Results) on the cases of test_smoke_tool_diagnostics.py: a synthetic evaluation of
known calibration (exact, overconfident, shifted, and one with two windows per network), whose bundle
is duck-typed, and block 41's fixture, a real bundle of two small networks.

Every comparison of a number on the page with its record is exact; no tolerance is used.

Checks
    test_t100a_build     the committed page is what its sources give; nothing of the frame's data in it
    test_t100b_frame     the frame's own check on the frame built here from data made here
    test_t100c_contract  step ids, names, needs, the settings of each step and every parameter's row are the
                         engine's; the three stages hold the twelve steps; no error of the host
    test_t100d_values    every value of the page equals results.read's, with the arrays as lists, in
                         base64 and by reference; the training record, the search, the model's card;
                         the drawings and texts before a run, after each step and without the arrays
                         (T100e); the fixes of the engine's problems, applied, take them away (T100f)
    test_t100h_kit       the kit's own checks (the seam, what pages need, the step a card fills, the two
                         views) on the page with its adapter's values (diagnostics_kit_check.mjs)
    test_t100g_browser   in headless Chrome on the real server: a new project opens in Settings; the first
                         stage's button loads the evaluation (cancelled, reloaded meanwhile, loaded); a
                         setting changed; each stage run and its results opened; the overconfident case
                         flagged; every preset; numbers read back; a reload; one parameter out of date, put
                         back, run again; a refusal and its fix; the tour; pictures exported; palettes and
                         sizes of both views with the audit; then the real bundle: the held-out set computed
                         from a bank, the engine's refusal and its fix, the encoder's stage as a job for the
                         cluster, whose tasks this suite runs with the job's own command; the drawing time
                         of the heaviest panels on made-up values of real size (measured, not judged)

Run
    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 SBIX_CLONE=<clone> SBITOOL_TEST_LOCK=/tmp/heavy.lock \\
        python3 sbitool/tests/test_smoke_tool_page_diagnostics.py [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then the full message of every failure. Exit 1 if
        any check failed or errored. SBITOOL_PAGE_KEEP=<dir> keeps the browser's pictures.
        REC_FIXTURE=<a kept fixture> reuses block 41's.

Not run here: a real evaluation of real size, a real cluster, a browser other than Chrome.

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
    with open(os.path.join(FRAME, "diagnostics.tours.json"), encoding="ascii") as f:
        frame = [t for t in json.load(f)["tours"] if t["id"] == "read"]     # the other tour switches the frame's example
    assert tours["tours"] == frame and len(frame[0]["steps"]) == 10, "make_tours.py --page"
    with open(os.path.join(FRAME, "diag_layout.js"), encoding="ascii") as f:
        layout = BP.strip(f.read(), "diag_layout.js")
    for s in frame[0]["steps"]:                 # what a tour does, waits for and opens is something of the page
        for k in ("action", "expect"):
            assert k not in s or re.search(r"\b%s: function" % s[k], layout), s[k]
        assert s["open"]["phase"] in ("settings", "results") and "{ id: '%s'" % s["open"].get(
            "preset", "overview") in layout, s["open"]
    assert [s["action"] for s in frame[0]["steps"] if "action" in s] == ["loadSet", "runNpe", "runEnc"]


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
    lay = got["layout"]
    want = [[s.id, s.name, [n for _lay, n in s.needs]] for s in D.STEPS]
    assert lay["steps"] == want, lay["steps"]
    # as many draws as the loaded set holds: M networks, PER draws of each
    rows = T.params_for_kit("diagnostics", {"heldout_arrays": {"n_post": TD.M_ * TD.PER}})
    assert sorted(q[:2] for q in lay["params"]) == sorted([q["id"], q["key"]] for q in rows)
    page = dict((q["id"], q) for q in got["recorded"]["params"])
    for q in rows:                              # every row is the configuration's
        for k in ("key", "kind", "range", "step", "stepOnly", "default", "unit"):
            assert page[q["id"]].get(k) == q[k], (q["id"], k, page[q["id"]].get(k), q[k])
        assert "fixed" not in page[q["id"]], q["id"]
        assert not q["options"] or [o["v"] for o in page[q["id"]]["options"]] == [o["v"] for o in q["options"]], q["id"]
    # a step's settings are the keys its computation reads; what the engine's step does not read is not offered in it
    ids = dict((q["key"], q["id"]) for q in rows)
    assert [[s.id, sorted(ids[k] for k in s.keys)] for s in D.STEPS] == [[q[0], sorted(q[1])] for q in lay["held"]], lay["held"]
    assert [q[0] for q in lay["held"] if q[2]] == ["heldout"]
    assert lay["stages"] == [["data", "Held-out set", STEPS[:1], None, "npe"], ["npe", "NPE", STEPS[1:8], "calibration", "enc"],
                             ["enc", "Encoder", STEPS[8:], "encoder", None]], lay["stages"]
    assert got["errors"] == [], got["errors"]


def test_t100h_kit():
    """The kit's own checks on the real page with its adapter's values, every step recorded."""
    prj, _folder = _case("mixed")
    _run_all(prj)
    work = TD._tmpdir("kit")
    path = os.path.join(work, "recorded.json")
    with open(path, "w") as f:
        json.dump(_adapted(prj, say=False)["recorded"], f)
    r = _node([os.path.join(WEB, "tests", "diagnostics_kit_check.mjs"), PAGE, path,
               os.path.join(FRAMES, "shared", "kit", "kit_check.js")], heavy=True, timeout=1800)
    m = re.search(r"host (\d+), pageNeeds (\d+), stepCard (\d+), views (\d+)\nALL PASS (\d+) of \5 checks", r.stdout)
    assert r.returncode == 0 and m and int(m.group(3)) > 5 and int(m.group(4)) > 500, r.stdout[-4000:] + r.stderr[-2000:]
    print("[T100h] %s" % m.group(0).replace("\n", "; "))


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
def _cluster_file(prj, hold):
    """The cluster of the project (this computer's folders) and what stands in for it: once the driver has written the folder
    of a job into hold/job, every task of it is run by the job's own command, then hold/job-done says so. -> (thread, said)"""
    from sbitool import jobs as J
    src = prj.describe(list_sources=False)
    J.save_cluster(prj, {
        "schema": J.CLUSTER_SCHEMA, "name": "here", "sbi_dir": _REPO, "sbix_dir": os.environ.get("SBIX_CLONE"), "env": "sbi_env",
        "queue": "q", "max_running": 2, "roadmap_stage": None,
        "resources": dict((k, {"ncpus": 2, "mem": "4gb", "walltime": "01:00:00", "rounds": 1}) for k in J.KINDS),
        "paths": {"model": src["model"]["path"], "recordings": {},
                  "simulations": dict((q["label"], q["path"]) for q in src["sources"]["simulations"])}})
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
                r = subprocess.run([sys.executable, "-m", "sbitool", "steps", "task", "--job", folder, "--stage", st["name"],
                                    "--task", str(k)], cwd=_REPO, capture_output=True, text=True,
                                   env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
                said.append((st["name"], r.returncode, (r.stdout + r.stderr)[-1500:]))
        said.append(plan)
        open(os.path.join(hold, "job-done"), "w").close()
    t = threading.Thread(target=run)
    t.start()
    return t, said


def _utc_ms(record):
    t = datetime.datetime.strptime(record["timing"]["finished_utc"], "%Y-%m-%dT%H:%M:%SZ")
    return int(t.replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)


def _drive(prj, samples, second):
    """diagnostics_check.mjs on the real server over `prj`, then over the project `second` (or None): (what it saw, the
    server's address, what the cluster's stand-in did)."""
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
    with open(os.path.join(WEB, "pages", "src", "diagnostics", "tours.json")) as f:
        tours = [[t["id"], [q["target"] for q in t["steps"]]] for t in json.load(f)["tours"]]
    cluster, said = _cluster_file(second, hold) if second else (None, [])
    with mock.patch.object(D, "_read_sim", held), _Server(prj, 1000) as srv:
        cfg = {"base": srv.base, "token": TOKEN, "outdir": shots, "out": out, "chrome": TW._chrome(),
               "userDataDir": os.path.join(work, "profile"), "puppeteerDir": TW._puppeteer_dir(),
               "samples": samples, "hold": hold, "tours": tours,
               "second": second and second.folder, "cluster": hold,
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
            open(os.path.join(hold, "stop"), "w").close()
            if cluster:
                cluster.join(300)
        base = srv.base
    assert os.path.exists(out), r.stderr[-3000:]
    with open(out) as f:
        obs = json.load(f)
    assert r.returncode == 0 and "error" not in obs, "%s\nconsole: %s\n%s" % (
        obs.get("error"), obs["console"][-8:], obs.get("appErrors"))
    return obs, base, said, tours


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
        second = TD._fixture_project("t100g_fix", c["bundles"][name][0], os.path.dirname(c["view"].sim_glob))
    except (unittest.SkipTest, ImportError) as exc:
        print("[T100g] the real bundle NOT run: %s" % exc)
    obs, base, said, tours = _drive(prj, folder, second)
    s = obs["steps"]
    # a new project: Settings; the first stage's button is the card's, the two others wait for it
    # (the refusal stands on every stage: G3's finding 3, the engine's problem names no step yet)
    q = s["empty"]
    assert q["errors"] == [] and (q["hash"], q["view"]) == ("#/diagnostics", "settings") and [
        "No held-out arrays", "refuse", "load the evaluation or give a held-out bank"] in q["problems"], q
    assert q["stages"]["data"]["main"] == "Load the evaluation" and not q["stages"]["data"]["locked"] and q["main"] == [
        "Load the evaluation"] and all(q["stages"][k]["locked"] and "Load the evaluation, or compute it" in q["stages"][k][
            "state"] for k in ("npe", "enc")), q["stages"]
    assert list(q["circles"]) == STEPS and all(v[0] == "rest" for v in q["circles"].values()), q["circles"]
    q = s["emptyStep"]                          # no source of simulations in this project: nothing to compute it from
    assert "nothing yet" in q["text"] and ["cardbtn-heldout-compute", True] in q["buttons"], q
    q = s["emptyResults"]
    assert (q["hash"], q["view"]) == ("#/diagnostics/results", "results") and "nothing yet" in q["card"] and q["cardButtons"] == [
        "Change in Settings"] and all("Load the evaluation, or compute it from simulations." in p for p in q["pictures"]) \
        and q["pictures"], q
    # the action on the step that no run can start: shown as that step's run, with its Cancel, after a reload too
    for k, step in (("filling", "fillingStep"), ("reloadedFilling", "reloadedStep")):
        q = s[k]
        assert q["stages"]["data"]["main"] == "Cancel" and q["circles"]["heldout"][0] == "run" and q["results"] == [] and all(
            q["stages"][w]["locked"] and "It is being filled now." in q["stages"][w]["state"] for w in ("npe", "enc")), (k, q)
        assert all(off for _b, off in s[step]["buttons"]) and s[step]["buttons"], (step, s[step])
    q = s["cancelled"]
    assert q["results"] == [] and q["stages"]["data"]["main"] == "Load the evaluation" and q["stages"]["npe"]["locked"], q
    q = s["filled"]
    assert q["stages"]["data"]["main"] == "Done" and q["main"] == ["Run NPE"] and not q["stages"]["npe"]["locked"] \
        and not q["stages"]["enc"]["locked"] and q["circles"]["heldout"][0] == "done" and "400 networks" in q["circles"][
            "heldout"][1] and ["No replicate pairs", "advice", "one row per simulated network"] in q["problems"], q
    assert "400, one window each" in s["filledStep"]["text"] and "evaluation" in s["filledStep"]["text"] and [
        "cardbtn-heldout-load", False] in s["filledStep"]["buttons"], s["filledStep"]
    q = s["set"]
    assert (q["row"]["value"], q["row"]["err"], q["file"], q["after"]) == ("12", None, 12, None), q
    # stage by stage: its steps alone; then its results, in the view and the preset that it leads to
    npe, enc = STEPS[1:8], STEPS[8:]
    assert s["ranNpe"] == dict.fromkeys(npe, "done") and s["npe"]["main"] == ["Open the results"] and all(
        s["npe"]["circles"][k][0] == "done" for k in npe) and all(s["npe"]["circles"][k][0] == "rest" for k in enc), s["npe"]
    q = s["npeResults"]
    assert (q["hash"], q["view"], q["preset"]) == ("#/diagnostics/results", "results", "calibration") and q["cardButtons"] == [
        "Change in Settings"] and "omputed" in q["withs"][1] and "ot run" in q["withs"][2] and q["bar"]["tour"] == "guide-line" \
        and "Go to Encoder" in q["bar"]["buttons"], q
    assert len(s["flags"]) == 3 and all("lagged" in x[1] for x in s["flags"]), s["flags"]
    assert "below the diagonal" in s["why"] and "too narrow" in s["info"], (s["why"], s["info"])
    assert s["ranEnc"] == dict(dict.fromkeys(enc, "done"), replicate="not_run") and s["enc"]["main"] == ["Open the results"], s["enc"]
    # G3's finding 2, carried to an engine block: a loaded evaluation has the engine's route "hpc" (diagnostics.load_evaluation),
    # so the words are these for a folder of this computer too; they are the present text, not the wanted one
    def made(withs):
        return len(withs) == 3 and all(re.match(r"%s today at \d\d:\d\d, %s\." % x, w) for x, w in zip(
            (("Held-out set: Loaded", "from a job on the cluster"), ("NPE: Computed", "on this computer"),
             ("Encoder: Computed", "on this computer")), withs))
    assert (s["encResults"]["view"], s["encResults"]["preset"]) == ("results", "encoder") and made(
        s["encResults"]["withs"]), s["encResults"]
    # every panel is in a preset; every one is drawn but the replicate check, which one window per network cannot serve
    with open(os.path.join(FRAME, "diag_layout.js"), encoding="ascii") as f:
        presets = re.findall(r"\{ id: '([\w-]+)', title: '[^']+',(?: min: \d,)? arrangement:", f.read())
    assert list(s["presets"]) == presets and len(presets) == 6, list(s["presets"])
    for k, q in s["presets"].items():
        none = [p for p in q["pictures"] if "No replicate pairs: one row per simulated network." in p]
        assert q["preset"] == k and len(none) == (k == "encoder-all") and not [
            p for p in q["pictures"] if "Nothing to draw" in p or "ot run" in p], (k, q)
    assert "par_2" in s["focus"] and "par_2" not in s["unfocused"], (s["focus"], s["unfocused"])
    prj = PR.open(prj.folder)
    want, got = _wanted(prj), s["values"]       # sbc was run again with 16 bins since: its counts are T100d's
    for a, b in ((got["ens"], want["coverage"]["ens"]), (got["ecp"], want["tarp"]["random"]["ecp"]),
                 (got["q50"], want["recovery"]["q50"]["v"]), (got["logq"], want["logprob"]["ens"]),
                 (got["share"], want["spectrum"]["ev"]), (got["scores"], want["embedding"]["scores"]),
                 (got["theta"], want["heldout"]["theta"]["v"]), (got["eig"], want["info"]["eig"]),
                 (got["contraction"], want["contraction"]["c"]), (got["p"], [o["p"] for o in want["local"]["obs"]])):
        assert a == b and len(a), (len(a), len(b))
    assert "A test" in s["model"] and "Network 5" in s["model"], s["model"][:300]
    # after a reload: the same view and pictures, what they were computed with from the records
    a, b = s["before"], s["again"]
    assert (b["hash"], b["view"]) == ("#/diagnostics/results", "results") and len(b["pictures"]) == 4 and sorted(
        a["pictures"]) == sorted(b["pictures"]) and sorted(a["results"]) == sorted(b["results"]), (a, b)
    assert made(b["withs"]), b["withs"]

    def clock(ran, stage):                      # the end of the newest record of a stage, as the page writes it
        return time.strftime("%H:%M", time.localtime(max(ran[k][1] for k in stage if k in ran) / 1000.0))
    stages = (STEPS[:1], npe, enc)
    assert b["times"] == [clock(s["ran"], g) for g in stages], (b["times"], s["ran"])
    q = s["looked"]                             # the NPE's results were looked at, the encoder's checks not run
    assert q["times"] == [clock(q["ran"], g) for g in stages[:2]] + [None] and q["timesBefore"][0] == q["times"][0], q
    assert q["before"] == q["back"] == ["Run encoder"], q
    # G3b's finding, the HOST's: what was looked at (`opened`) is told to the host in `view`, which keeps it in this tab's memory
    # (kit_host.js newStore), so a reload of the browser loses it and "Open the results" is the main button again. Wanted, once
    # the host keeps it: ["Run encoder"], as after the front page
    assert q["reloaded"] == ["Open the results"], q
    assert set(s["ran"]) == set(STEPS[:-1])
    for k in STEPS[:-1]:
        rec = R.read(prj, "diagnostics", None, k)
        assert s["ran"][k][0] == rec["route"] == ("hpc" if k == "heldout" else "local") and (k == "sbc" or s["ran"][k][1] == _utc_ms(rec)), (k, s["ran"][k])
    # one setting: its own step alone
    assert [k for k, v in s["stale"].items() if v == "stale"] == ["sbc"] and s["staleBoard"]["main"] == ["Run again"] \
        and s["staleBoard"]["stages"]["npe"]["main"] == "Run again" and s["staleBoard"]["circles"]["sbc"][0] == "stale", s["staleBoard"]
    q = s["staleBar"]
    assert q["tour"] == "changed-bar" and q["text"] == "1 setting changed" and "Put the settings back" in q["buttons"] and (
        s["putBack"] is None or s["putBack"]["tour"] != "changed-bar"), (q, s["putBack"])
    assert s["bins"] == 16 and want["sbc"]["B"] == 16
    assert "prevents the run" in s["splitText"] and "cannot be written" not in s["splitText"], s["splitText"]
    assert "cannot be written" in s["splitCluster"] and "prevents the run" not in s["splitCluster"], s["splitCluster"]
    assert "the evaluation holds the report split only" in s["splitText"] and "Use the test split" in s["splitText"], s["splitText"]
    assert s["splitFixed"] == "test" and [p for p in s["split"]["problems"] if p[1] == "refuse"], s["split"]["problems"]
    assert [[t, len(x)] for t, x in s["tours"]] == [[t, len(x)] for t, x in tours] and all(ok for _t, x in s["tours"] for ok in x), s["tours"]
    x = s["export"]
    assert x["state"] == "done" and x["figures"] and len(x["sent"]) + len(x["missing"]) == len(x["figures"]), x
    assert all(m["name"].endswith("replicate") for m in x["missing"]), x["missing"]
    for name, v in x["sent"].items():
        assert v["w"] == 1920 and v["colours"] > 20, (name, v)
        for k, dg in v["drawn"].items():
            assert dg == R.digest(prj, "diagnostics", None, k.split(":")[1]), (name, k)
    bad = [(n["name"], f) for n in s["looks"] for f in n["findings"] or [] if f["severity"] in ("high", "medium")]
    assert len(s["looks"]) == 24 and not bad, bad
    if second:
        q, info = s["bankStep"], R.read(PR.open(second.folder), "diagnostics", None, "heldout")["summary"]
        assert "sims" in q["text"] and ["cardbtn-heldout-compute", False] in q["buttons"] and "Windows per network" in q["text"], q
        q = s["computed"]
        assert "sims" in q["circles"]["heldout"][1] and q["stages"]["data"]["main"] == "Done" and [
            p for p in q["problems"] if p[:2] == ["Draws per observation", "refuse"]], q
        assert "simulations" in s["computedCard"] and "sims" in s["computedCard"] and "Windows per network" in s["computedCard"], s["computedCard"]
        assert len(s["fix"]) == 1 and s["fix"][0]["label"] in s["drawsText"] and T.read(
            PR.open(second.folder))[D.K_DRAWS] == s["fix"][0]["patch"]["draws"], (s["fix"], s["drawsText"])
        # 8 networks for 10 parameters: the information spectrum is left out with the engine's reason, the rest runs
        assert s["smallNpe"] == dict.fromkeys(npe, "done"), s["smallNpe"]
        q, plan = s["cluster"], said[-1]
        assert len(said) > 2 and [x[1] for x in said[:-1]] == [0] * (len(said) - 1), said[:-1]
        assert (plan["layout"], plan["steps"], plan["heldout"]) == ("diagnostics", [k for k in enc if k != "info"], None) and \
            os.path.basename(q["folder"]) == plan["id"] and q["before"]["main"] == "Write the job" and q["loaded"][
                "main"] == "Open the results" and "from a job on the cluster" in q["loaded"]["state"], (plan["steps"], q)
        for k in STEPS:
            rec = R.read(PR.open(second.folder), "diagnostics", None, k)
            assert (rec is None) == (k == "info") and (rec is None or rec["route"] == ("hpc" if k in plan["steps"] else "local")), k
        q = s["small"]["circles"]
        assert all(q[k][0] == ("rest" if k == "info" else "done") for k in STEPS), q
        assert any("Too few held-out networks: %d simulated networks for 10 parameters." % info["N"] in p
                   for p in s["smallResults"]["pictures"]), s["smallResults"]["pictures"]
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
