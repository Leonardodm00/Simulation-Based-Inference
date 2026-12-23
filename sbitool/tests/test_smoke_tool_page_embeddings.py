#!/usr/bin/env python3
"""Smoke test of block 102: the Embeddings page (specs/SPEC.md block 102, checks T102*; section 0.5 of
blocks 98 to 102).

The model, the recordings' windows and the networks are the toy of block 90's suite
(test_smoke_tool_embeddings.toys: 9 subregions x 4 windows, embeddings of 16 dimensions, two
networks), whose three stand-ins replace the bundle, the networks and the cutting of a recording;
the model's description and the recording's duration, which the same files cannot give, have two
more here. The project, the configuration, the five steps, the records, the server and the page are
the real ones. No tolerance is used: numbers on the page equal the records' bit for bit.

Checks
    test_t102a_build     the committed page is what its sources give; no generator, no placeholder
                         name, no illustrative recording outside the kit's palettes; its tours
                         have no step on the example switch
    test_t102b_frame     the frame regenerated from its scripts, the script's numbers compared with
                         the pipeline's functions, and the frame's own check on it
    test_t102c_contract  steps = the engine's LAYOUT; rows = config.params("embeddings"); no error
    test_t102d_adapter   every value of the page against results.read, three transports: the toy,
                         where the two forms of the test lie on the two sides of the level and the
                         page's verdict is embeddings.verdict(summary); another recording on the
                         axes, refused before its step has run; the neighbours' parameters, absent
                         and there; the field's orientation; a recording of one window; no band
                         (a null of two), no slice fidelity, no share of the variance
    test_t102e_panels    every panel in the four layers and every dimension: before a run, after
                         each step; each array of the records away in turn
    test_t102f_problems  the engine's problems as Problems, with the layout's fixes; each fix
                         removes its problem
    test_t102g_browser   headless Chrome (embeddings_check.mjs)

Run
    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 SBITOOL_TEST_LOCK=/tmp/heavy.lock \\
        python3 sbitool/tests/test_smoke_tool_page_embeddings.py [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then the full message of every failure. Exit 1
        if any check failed or errored. SBITOOL_PAGE_KEEP=<dir>: the browser's pictures are kept.

Not run here: a real bundle, a real recording, records of real size through the engine (the drawing
time is measured on synthetic values of that size), the cluster, a browser other than Chrome.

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

from sbitool import diagnostics as DG  # noqa: E402
from sbitool import embeddings as E  # noqa: E402
from sbitool import processing as PR  # noqa: E402
from sbitool import results as R  # noqa: E402
from sbitool import server as S  # noqa: E402
from sbitool import toolconfig as T  # noqa: E402
from sbitool.tests import test_smoke_tool_embeddings as TE  # noqa: E402
from sbitool.tests import test_smoke_tool_web as TW  # noqa: E402

WEB = os.path.join(_REPO, "sbitool", "web")
TESTS = os.path.join(WEB, "tests")
FRAMES = os.path.join(_REPO, "docs", "tool", "prototype", "frames")
FRAME = os.path.join(FRAMES, "embeddings")
KIT_CHECK = os.path.join(FRAMES, "shared", "kit", "kit_check.js")
PAGE = os.path.join(WEB, "pages", "embeddings.dc.html")
sys.path.insert(0, os.path.join(WEB, "pages", "src"))
import build_pages as BP  # noqa: E402

SUBJ, OTHER, KE = TE.SUBJ, TE.OTHER, "embeddings."
STEPS = [s.id for s in E.LAYOUT.steps]
N, DURATION = TE.N_SUB * TE.N_WIN, 1.5
SMALL = {E.K_GRID: 16, E.K_DRAWS: 100}          # the grid and the null draws reduced
P_NAMES, BOUNDS = ["g_a", "tau_b", "w_c"], [[0.0, 2.0], [5.0, 50.0], [-1.0, 1.0]]
TOKEN = "t102"
B64_FORMS = (10 ** 9, S.B64_MAX, 1000)      # nothing by reference; as shipped; nearly all by reference
BROWSER_TIMEOUT_S = 900
_TMP = []


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _need():
    if not shutil.which("node"):
        raise unittest.SkipTest("node is not installed")
    try:
        import sklearn  # noqa: F401
        import torch  # noqa: F401
    except ImportError as exc:
        raise unittest.SkipTest("%s is not installed" % exc.name)


def _model(_project):
    """diagnostics.model of the toy, whose stand-in bundle has no card and no file format."""
    return {"bundle": {"name": "toy", "sha256": "0" * 64}, "check": [], "card": {"header": None, "body": ""},
            "manifest": {"name": "toy", "M": 2, "W": TE.D, "extraction": TE.EXTRACTION,
                         "parameters": {"names": P_NAMES, "units": ["nS", "ms", ""], "bounds": BOUNDS}}}


class _Toy:
    """TE.toys and the two more stand-ins."""

    def __init__(self, bundle=None, from_file=TE.toy_windows):
        self.parts = [TE.toys(bundle, from_file), mock.patch.object(DG, "model", _model),
                      mock.patch.object(PR.Processing, "metadata",
                                        lambda self, subject: {"recording": {"duration_s": DURATION}})]

    def __enter__(self):
        for p in self.parts:
            p.__enter__()

    def __exit__(self, *a):
        for p in reversed(self.parts):
            p.__exit__(None, None, None)


def _project(tag, small=True):
    prj, _mfile = TE.new_project(tag)
    for k, v in SMALL.items() if small else ():
        T.set_value(prj, k, v)
    return prj


def _node(prj, mode, b64=S.B64_MAX, bundle=None, from_file=TE.toy_windows, **more):
    """embeddings_adapt.test.mjs over a real socket: (what it wrote, its PASS lines)."""
    from sbitool.tests import test_smoke_tool_server_project as TS
    d = _tmpdir("node")
    cfg = dict({"mode": mode, "token": TS.TOKEN, "page": PAGE, "kitCheck": KIT_CHECK, "subject": SUBJ,
                "out": os.path.join(d, "out.json")}, **more)
    with _Toy(bundle, from_file), mock.patch.object(S, "B64_MAX", b64):
        c = TS._open(prj, cls=TS.Socket)
        try:
            cfg["port"] = c.port
            with open(os.path.join(d, "config.json"), "w") as f:
                json.dump(cfg, f)
            r = subprocess.run([shutil.which("node"), os.path.join(TESTS, "embeddings_adapt.test.mjs"),
                                os.path.join(d, "config.json")], capture_output=True, text=True, timeout=300)
        finally:
            c.app.extensions["sbitool"].desk.stop()
            c.close()
    good = [ln for ln in r.stdout.splitlines() if ln.startswith("PASS ")]
    assert r.returncode == 0 and good and "FAIL" not in r.stdout, "%s: exit %d\n%s\n%s" % (
        mode, r.returncode, r.stdout[-3000:], r.stderr[-3000:])
    with open(cfg["out"]) as f:
        return json.load(f), good


def _runs(prj, steps=STEPS, subject=SUBJ, bundle=None, from_file=TE.toy_windows):
    with _Toy(bundle, from_file):
        for s in steps:
            E.run(prj, subject, s)


def _floats(v):
    """What the page holds, as float64: hex of a typed array, or lists of them or of numbers."""
    if isinstance(v, dict):
        return np.frombuffer(bytes.fromhex(v["hex"]), dtype="<f8")
    return np.stack([_floats(q) for q in v]) if v and isinstance(v[0], (dict, list)) else np.array(
        [float(q) for q in v], dtype=np.float64)


def _bits(got, want, what):
    got, want = _floats(got).ravel(), np.asarray(want, dtype=np.float64).ravel()
    assert got.shape == want.shape and got.tobytes() == want.astype("<f8").tobytes(), (what, got.shape, want.shape)


# ------------------------------------------------------------------ T102a
def test_t102a_build():
    text = BP.build("embeddings")
    with open(PAGE, encoding="utf8", newline="") as f:
        assert f.read() == text, "pages/embeddings.dc.html is not what its sources give: run build_pages.py embeddings"
    with mock.patch("builtins.print"):
        assert BP.main(["--check", "embeddings"]) == 0
    assert "@illustrative" not in text and ".dc.html" not in text
    with open(os.path.join(FRAME, "emb_layout.js"), encoding="ascii") as f:
        layout = BP.strip(f.read(), "emb_layout.js")
    code = "\n".join(ln for ln in layout.splitlines() if not ln.lstrip().startswith("//"))
    for name in ("SIMS", "REST(", "OTHER(", "kmean", "jacobi", "effRank", "rankTable", "computeTest", "bandwidths(", "culture_0", "D.null_draws", "illustrative"):
        assert name not in code, name
    lines = [ln[:40] for ln in text.splitlines() if "culture_0" in ln]
    assert all(ln.startswith(("var KIT_COLORS", "var KIT_PALS")) for ln in lines), lines
    for name in ("jacobi", "D.null_draws", "placeholder_model", "g_AMPA"):
        assert name not in text, name
    with open(os.path.join(FRAME, "embeddings.tours.json")) as f, \
            open(os.path.join(WEB, "pages", "src", "embeddings", "tours.json")) as g:
        frame, page = json.load(f), json.load(g)
    n = [sum(len(t["steps"]) for t in q["tours"]) for q in (frame, page)]
    kept = json.dumps(page)
    assert n == [15, 13] and "view-example" not in kept and "culture" not in kept and "example" not in kept, n
    print("[T102a] %d bytes; tours of %d steps in the frame, %d on the page" % ((len(text),) + tuple(n)))


# ------------------------------------------------------------------ T102b
def test_t102b_frame():
    if not shutil.which("node"):
        raise unittest.SkipTest("node is not installed")
    out = _tmpdir("frame")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    for cmd in (TW._heavy([sys.executable, "emb_data.py", out, "--pipeline"]), [sys.executable, "gen_emb.py", out],
                TW._heavy(["node", "--max-old-space-size=3000", "emb_check.js", os.path.join(out, "Embeddings.dc.html")])):
        r = subprocess.run(cmd, cwd=FRAME, capture_output=True, text=True, env=env, timeout=None)
        assert r.returncode == 0, "%s\n%s\n%s" % (cmd, r.stdout[-2000:], r.stderr[-2000:])
        if "--pipeline" in cmd:
            assert r.stdout.count("equal to the pipeline's functions") == 8, r.stdout[-2000:]
    assert re.search(r"ALL PASS (\d+) of \1 checks", r.stdout), r.stdout[-500:]
    print("[T102b] %s" % r.stdout.strip().splitlines()[-1])


# ------------------------------------------------------------------ T102c
def test_t102c_contract():
    _need()
    o, _g = _node(_project("t102c"), "values")
    assert o["errors"] == [], o["errors"]
    assert [(s["id"], s["name"], s["needs"]) for s in o["steps"]] == [
        (s.id, s.name, [n for lay, n in s.needs if lay == "embeddings"]) for s in E.LAYOUT.steps], o["steps"]
    rows = {q["key"]: q["id"] for q in T.params_for_kit("embeddings")}
    assert {q["key"]: q["id"] for q in o["rows"]} == rows and len(rows) == 10, o["rows"]
    d = o["data"]
    assert d["subjects"] == [{"id": s, "name": n, "batch": "batch1"} for s, n in ((SUBJ, "well_A1"), (OTHER, "well_A2"))] or \
        [q["id"] for q in d["subjects"]] == [SUBJ, OTHER], d["subjects"]
    assert [(p["name"], p["unit"], p["range"]) for p in d["model"]["parameters"]] == list(zip(P_NAMES, ["nS", "ms", ""], BOUNDS))
    assert d["model"]["M"] == 2 and o["bar"] == ["conditional on the encoder of network 1 of 2"] and d["model"]["member"] == E.MEMBER
    assert o["T"] == d["duration"] == DURATION and d["windowS"] == TE.D * TE.EXTRACTION["w_size_s"]
    print("[T102c] 5 steps, 10 rows, no error of the host")


# ------------------------------------------------------------------ T102d
def _same_values(prj, o):
    rec = {s: E.read(prj, SUBJ, s) for s in STEPS}
    V = o["results"]
    assert {s: V[s]["digest"] for s in V} == {s: R.digest(prj, "embeddings", SUBJ, s) for s in STEPS}
    a, s, v = rec["load"]["arrays"], rec["load"]["summary"], V["load"]
    assert [(w["w"], w["c"], w["k"], w["t0"], w["t1"]) for w in v["win"]] == [
        (j, c, k, t, t + s["window_s"]) for j, (c, k, t) in enumerate(zip(a["subregion"].tolist(), a["window_idx"].tolist(), a["t_start_s"].tolist()))]
    for sp in ("pca", "contrast", "tsne"):
        for part in ("sim", "real"):
            _bits(v["spaces"][sp][part], a["%s_%s" % (sp, part)], sp + part)
    assert (v["spaces"]["pca"]["held"], v["spaces"]["contrast"]["held"], v["spaces"]["tsne"]["held"]) == (s["held_pca"], s["held_contrast"], None)
    assert v["trust"] == s["trust"] and [v[k] for k in ("T", "n", "d", "nSim", "rankSim", "rankReal")] == [
        s["T_rec"], s["n"], s["d"], s["N_ref"] + s["N_rank"] + s["N_null"], s["rank_sim"], s["rank_real"]]
    _bits(v["evSim"], a["share_sim"], "share_sim")
    if s["n"] > 1:
        _bits(v["evReal"], a["share_real"], "share_real")
    a, s, v = rec["test"]["arrays"], rec["test"]["summary"], V["test"]
    for k, name in (("t", "t"), ("p", "p"), ("nullT", "t_null")):
        _bits(v[k], a[name], k)
    assert v["flag"] == a["flag"].tolist()
    assert (v["pOneGroup"], v["pSubregionGroups"]) == (s["p_one"], s["p_group"]), "the two forms of the test"
    assert [v[k] for k in ("T", "crit", "kFlag", "alpha", "nRef", "nNull", "nSub")] == [
        s[k] for k in ("T", "crit", "k_flag", "alpha", "n_reference_used", "n_null_used", "R")]
    assert v["size"] == (None if s["size_lo"] is None else [s["size_lo"], s["size_hi"]]) and v["discrepant"] is None
    vd = E.verdict(s)
    assert o["data"]["verdict"] == {"form": {"p_one": "pOneGroup", "p_group": "pSubregionGroups"}[vd["from"]], "p": vd["p"], "alpha": vd["alpha"], "discrepant": vd["discrepant"]}, (o["data"]["verdict"], vd, o["live"]["verdict"])
    said = o["state"]["test"]
    assert said[3].startswith("Discrepant" if vd["discrepant"] else "No discrepancy found") and said[2] == ("flag" if vd["discrepant"] else "ok"), said
    W, M = rec["witness"], rec["nullmap"]
    for sp in E.SPACES:
        w, m, b, q = V["witness"]["sp"][sp], V["nullmap"]["sp"][sp], W["arrays"], W["summary"][sp]
        _bits(w["v"], b[sp + "_g"], sp + "_g")
        _bits(w["real"], b[sp + "_real"], sp + "_real")
        _bits(m["rel"], M["arrays"][sp + "_rel"], sp + "_rel")
        assert (w["rho"], w["scope"], w["faithful"], w["varFrac"]) == (q["rho"], q["scope"], q["faithful"], q["var_frac"])
        assert [m[k] for k in ("tNeg", "tPos", "nNeg", "nPos")] == [M["summary"][sp][k] for k in ("t_neg", "t_pos", "n_neg", "n_pos")]
        for u in (w, m):
            for lo, hi, ax in (("x0", "x1", "_x"), ("y0", "y1", "_y")):
                g = b[sp + ax]
                h = (g[1] - g[0]) / 2
                assert (u[lo], u[hi], u["n"]) == (g[0] - h, g[-1] + h, g.size)
    assert V["nullmap"]["from"] == V["witness"]["digest"]
    # the orientation: the field's largest cell lies where the engine's grid puts it, and nowhere near its mirror images
    F, b = o["field"], W["arrays"]
    v = _floats(F["v"]).reshape(F["ny"], F["nx"])
    iy, ix = np.unravel_index(np.argmax(v), v.shape)
    iy0, ix0 = np.unravel_index(np.argmax(b["pca_g"]), b["pca_g"].shape)
    x, y = F["x0"] + (ix + 0.5) * (F["x1"] - F["x0"]) / F["nx"], F["y0"] + (iy + 0.5) * (F["y1"] - F["y0"]) / F["ny"]
    hx, hy = np.diff(b["pca_x"])[0], np.diff(b["pca_y"])[0]
    assert abs(x - b["pca_x"][ix0]) < 1e-6 * hx and abs(y - b["pca_y"][iy0]) < 1e-6 * hy and not np.array_equal(v, v.T) and not np.array_equal(v, v[::-1])
    assert [q[2:] for q in F["pts"]] == b["pca_real"].tolist()
    a, v = rec["nbrs"]["arrays"], V["nbrs"]
    assert [[q[0] for q in w] for w in v["nn"]] == a["index"].tolist() and [[q[1] for q in w] for w in v["nn"]] == a["distance"].tolist()
    assert v["ref"] == rec["nbrs"]["summary"]["ref"] and v["theta"] is None
    return s


def _heldout(prj):
    """A record of the model's evaluation with the gate rows' parameters."""
    theta = np.random.default_rng(TE.SEED).uniform(size=(TE.N_REF + TE.N_RANK + TE.N_NULL, len(P_NAMES)))
    cut = np.split(theta, [TE.N_REF, TE.N_REF + TE.N_RANK])
    t = "2026-12-23T00:00:00Z"
    R.write(prj, "diagnostics", None, "heldout", dict(zip(("gate_theta_ref", "gate_theta_rank", "gate_theta_null"), cut)), {}, {},
            {"model": E.read(prj, SUBJ, "load")["inputs"]["model"]}, {}, "hpc", {"started_utc": t, "finished_utc": t, "elapsed_s": 0.0})


def _one_window(manifest, path, adapter, options):
    r = TE.toy_windows(manifest, path, adapter, options)
    r["windows"], r["ids"] = r["windows"][:1], {k: v[:1] for k, v in r["ids"].items()}
    return r


def test_t102d_adapter():
    _need()
    prj, told = _project("t102d"), []
    _runs(prj)
    pick = {"map": {"other": OTHER, "by": "flag"}}
    # another recording before its step has run, and no evaluation of the model
    o, _g = _node(prj, "values", more=pick)
    assert o["data"]["other"] is None and OTHER + ": not run" in o["live"]["other"][1], o["live"]
    assert "well_A2 is not shown: " + OTHER + ": not run" in o["state"]["map"][3], o["state"]["map"]
    assert o["data"]["theta"] is None and "need the model" in o["state"]["nbrs"][3], o["state"]["nbrs"]
    _heldout(prj)
    _runs(prj, ("load",), OTHER)
    o, _g = _node(prj, "values", more=pick)
    assert "well_A2, not tested" in o["map"]["groups"] and o["data"]["otherTest"] is None, o["map"]["groups"]
    _runs(prj, ("test",), OTHER)
    for b64 in B64_FORMS:
        o, _g = _node(prj, "values", b64, more=pick)
        assert o["errors"] == [], o["errors"]
        s = _same_values(prj, o)
        with _Toy():
            over, th = E.overlay(prj, SUBJ, OTHER), E.neighbour_parameters(prj, SUBJ)
        for sp in E.SPACES:
            _bits(o["data"]["other"][sp], over[sp], "overlay " + sp)
        _bits(o["data"]["theta"], th, "the neighbours' parameters")
        q = E.read(prj, OTHER, "test")
        assert o["data"]["otherTest"] == {"id": OTHER, "flag": q["arrays"]["flag"].tolist()}
        assert o["data"]["otherVerdict"] == {"id": OTHER, "discrepant": E.verdict(q["summary"])["discrepant"], "p": q["summary"]["p_one"]}
        assert len(o["map"]["names"]) == 2 * N and o["map"]["names"][N + 4][1].startswith("well_A2, window 5 of %d" % N) and all(
            v[0] and v[1] is None for v in o["state"].values()), o["state"]
        w = o["waiting"]
        assert ("z" in w["load"]) == ("pca_sim" in w["witness"]) == ("pca_z" in w["nullmap"]) == (b64 == 1000), w      # nothing that is not drawn is fetched
    # THE TWO FORMS on the two sides of the level: the verdict is the engine's
    assert s["p_group"] < s["alpha"] <= s["p_one"] and E.verdict(s)["discrepant"] is False, (s["p_one"], s["p_group"])
    assert o["state"]["test"][3].startswith("No discrepancy found: p = %.3f" % s["p_one"]), o["state"]["test"]
    told.append(("the two forms", round(s["p_one"], 3), round(s["p_group"], 3)))
    with mock.patch.object(E, "VERDICT_FROM", "p_group"):       # were the engine's constant the other one, the page would follow
        o, _g = _node(prj, "values")
        assert o["data"]["verdict"]["form"] == "pSubregionGroups" and o["state"]["test"][3].startswith("Discrepant") and o["state"]["test"][2] == "flag", o["state"]["test"]
    # a recording of one window
    one = _project("t102d1")
    _runs(one, from_file=_one_window)
    o, _g = _node(one, "values", from_file=_one_window)
    _same_values(one, o)
    assert o["results"]["load"]["rankReal"] is None and "one window has no covariance" in o["state"]["rank"][4][0] and o["state"]["rank"][0] and o["state"]["path"][0], o["state"]["rank"]
    told.append(("one window", o["results"]["load"]["n"]))
    # a null of two: no band; a slice fidelity and a share of the variance that are not defined
    few, tiny = _project("t102d2"), TE.toy_bundle((60, 4, 2))
    with mock.patch.object(E, "_finite", lambda x: None):
        _runs(few, bundle=tiny)
    o, _g = _node(few, "values", bundle=tiny)
    s = _same_values(few, o)
    assert s["size_lo"] is None and "the null is too small to say" in o["state"]["test"][3], o["state"]["test"]
    assert o["results"]["witness"]["sp"]["pca"]["rho"] is None and "slice fidelity not defined" in o["state"]["witness"][3] and "variance it holds is not defined" in o["state"]["witness"][3], o["state"]["witness"]
    assert o["results"]["test"]["nNull"] == 2 and not o["state"]["witness"][3].count("below 0.9")
    told.append(("no band, no fidelity", s["n_null_used"]))
    print("[T102d] 3 forms of transport: %s" % (told,))


# ------------------------------------------------------------------ T102e
def test_t102e_panels():
    _need()
    prj, told = _project("t102e"), {}
    first = "run \u201cEmbeddings and projections\u201d"
    for k in range(len(STEPS) + 1):
        if k:
            _runs(prj, STEPS[k - 1:k])
        o, lines = _node(prj, "panels", 1000)
        told["after " + STEPS[k - 1] if k else "before a run"] = [ln.split(": ", 1)[1] for ln in lines]
        for p, need in (("map", "load"), ("path", "load"), ("test", "test"), ("rank", "load"), ("nbrs", "nbrs"), ("witness", "witness"), ("nullmap", "nullmap")):
            done = STEPS.index(need) < k
            assert o[p][0] is done or o[p][0] == done, (k, p, o[p])
            if not done and p in ("map", "path"):
                assert first in o[p][1], (k, p, o[p])
    print("[T102e] %s" % told)


# ------------------------------------------------------------------ T102f
def test_t102f_problems():
    _need()
    base = {q["key"]: q["default"] for q in T.params_for_kit("embeddings")}
    told = []

    def every(tag, cases, bundle=None, first=()):
        prj = _project(tag, small=False)
        _runs(prj, first, bundle=bundle)
        out, lines = _node(prj, "problems", bundle=bundle, problems=[{"name": n, "set": s, "fix": f, "back": {k: base[k] for k in base}} for n, s, f in cases])
        for (name, cfg, _f), q in zip(cases, out):
            with _Toy(bundle):
                p = [x for x in E.problems(prj, SUBJ, cfg) if x["name"] == name][0]
            assert (q["line"], q["what"]) == (p["line"], p["what"]) and q["id"] == "%s:%s" % (name, p["key"] or ""), (q, p)
            assert q["severity"] == ("refuse" if p["severity"] == "refuse" else "advice"), q
        told.extend(ln.split(": ", 1)[1] for ln in lines)
    every("t102f", [("Small null for the level", {E.K_N_NULL: 50}, 0), ("Small null for the level", {E.K_ALPHA: 0.01}, 0), ("Few draws for the threshold", {E.K_DRAWS: 50}, 0),
                    ("Few draws for the threshold", {E.K_DRAWS: 400, E.K_LEVEL: 0.999}, 0), ("Processing differs from the model", {}, None)])
    every("t102f2", [("Perplexity too large", {E.K_PERPLEXITY: 50}, 0), ("Small null for the level", {}, 0)], bundle=TE.toy_bundle((6, 3, 60 - 23 - 9)))
    every("t102f3", [("Too many neighbours", {E.K_TRUST: 50}, 0), ("Too few simulations", {}, None)], bundle=TE.toy_bundle((20, 1, 2)), first=("load",))
    print("[T102f] %s" % "; ".join(told))


# ------------------------------------------------------------------ T102g
def test_t102g_browser():
    _need()
    if not TW._chrome():
        raise unittest.SkipTest("no Chrome or Chromium found (set SBITOOL_CHROME)")
    if not TW._puppeteer_dir():
        raise unittest.SkipTest("puppeteer-core not found (SBITOOL_WEB_NODE_MODULES)")
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    prj, work = _project("t102g"), _tmpdir("browser")
    shots = os.environ.get("SBITOOL_PAGE_KEEP") or os.path.join(work, "shots")
    for d in (shots, os.path.join(work, "profile")):
        os.makedirs(d, exist_ok=True)
    twin = _project("t102g2")                      # the same numbers from the engine alone
    _runs(twin)
    audit = os.path.join(_REPO, "docs", "tool", "prototype", "render", "audit.js")
    with _Toy(), mock.patch.object(S, "B64_MAX", 1000):
        _runs(prj, ("load",))
        _heldout(prj)
        shutil.rmtree(R.record_dir(prj, "embeddings", SUBJ))       # the evaluation stays, the step has not run
        app = S.create_app({}, TOKEN, project=prj)
        server, base = S.serve(app, "127.0.0.1", 0)
        th = threading.Thread(target=server.serve_forever)
        th.start()
        cfg = {"base": base, "token": TOKEN, "outdir": shots, "out": os.path.join(shots, "observed.json"), "chrome": TW._chrome(),
               "userDataDir": os.path.join(work, "profile"), "puppeteerDir": TW._puppeteer_dir(), "subject": SUBJ, "other": OTHER,
               "audit": audit if os.path.isfile(audit) else None}
        path = os.path.join(work, "config.json")
        with open(path, "w") as f:
            json.dump(cfg, f)
        try:
            r = subprocess.run(TW._heavy([shutil.which("node"), os.path.join(TESTS, "embeddings_check.mjs"), path]),
                               capture_output=True, text=True, timeout=None if os.environ.get("SBITOOL_TEST_LOCK") else BROWSER_TIMEOUT_S)
        finally:
            app.extensions["sbitool"].desk.stop()
            server.shutdown()
            server.server_close()
            th.join(30)
        over, params = E.overlay(prj, SUBJ, OTHER), E.neighbour_parameters(prj, SUBJ)
    assert os.path.exists(cfg["out"]), "the driver wrote nothing: %s" % r.stderr[-3000:]
    with open(cfg["out"]) as f:
        obs = json.load(f)
    assert r.returncode == 0 and "error" not in obs, "%s\nconsole: %s\n%s" % (obs.get("error"), obs["console"][-8:], obs.get("appErrors"))
    s = obs["steps"]
    b = s["bare"]
    assert b["errors"] == [] and b["look"]["load"] is None and b["look"]["marks"] == 0 and b["look"]["T"] == DURATION, b
    assert [p for p, _w in b["pending"]] == ["map", "path"] and all("run \u201cEmbeddings and projections\u201d" in w for _p, w in b["pending"]), b
    rec = {k: E.read(twin, SUBJ, k) for k in STEPS}
    g, A, M = s["ran"], {k: v["arrays"] for k, v in rec.items()}, {k: v["summary"] for k, v in rec.items()}
    assert g["load"] == {"pca0": A["load"]["pca_real"][0].tolist(), "tsne": TE.N_REF + TE.N_RANK + TE.N_NULL, "held": M["load"]["held_pca"], "rank": M["load"]["rank_sim"], "T": DURATION}, g["load"]
    assert g["test"] == {"t": A["test"]["t"].tolist(), "pOne": M["test"]["p_one"], "pSub": M["test"]["p_group"], "k": M["test"]["k_flag"]}, g["test"]
    assert g["verdict"]["discrepant"] == E.verdict(M["test"])["discrepant"] and g["verdict"]["p"] == M["test"]["p_one"]
    assert g["witness"] == {"v": A["witness"]["pca_g"].ravel().tolist(), "rho": M["witness"]["pca"]["rho"]}
    assert g["nullmap"] == {"rel": A["nullmap"]["pca_rel"].ravel().tolist(), "nNeg": M["nullmap"]["pca"]["n_neg"]}
    assert g["nbrs"]["ref"] == M["nbrs"]["ref"] and g["nbrs"]["nn"] == [list(q) for q in zip(A["nbrs"]["index"][0].tolist(), A["nbrs"]["distance"][0].tolist())]
    assert g["marks"] == N and "weak evidence" in g["says"] and "Second form, its 9 subregions as groups" in g["info"] and "weak evidence" in g["info"], (g["says"], g["info"])
    assert s["nbrs"]["theta"] == params[0].tolist() and "missing" not in s["nbrs"]["info"], s["nbrs"]["info"]
    assert "directions" in s["rank"] and "plane of their own" in s["witness"]["says"] and "No verdict is read" in s["witness"]["null"] and s["witness"]["dims"] == [2, 2], s["witness"]
    assert s["wheel"] == {"witness": True, "map": True}, s["wheel"]
    assert any("None" in q for q in s["list"]) and any("well_A2" in q for q in s["list"]) and not any("well_A1" in q for q in s["list"]), s["list"]
    assert OTHER + ": not run" in s["refused"], s["refused"]
    assert s["other"]["other"] == {"id": OTHER, "pca0": over["pca"][0].tolist(), "n": N} and "well_A2: " in s["other"]["info"] and "cannot place new windows" in s["other"]["tsne"], s["other"]
    assert s["path"] == [[["S1", 4]], [["S2", 4]], [["S%d" % (k + 1), 4] for k in range(9)]], s["path"]
    assert s["reloaded"]["digests"] == g["digests"] and s["reloaded"]["test"] == g["test"] and s["reloaded"]["verdict"] == g["verdict"]
    assert s["refusedRow"], "the refused level"
    now = E.read(prj, SUBJ, "test")
    assert now["summary"]["alpha"] == 0.1 and now["summary"]["n_reference_used"] == 60 and s["again"]["test"]["t"] == now["arrays"]["t"].tolist()
    assert s["again"]["digests"]["load"] == g["digests"]["load"] and s["again"]["digests"]["nbrs"] == g["digests"]["nbrs"] and s["again"]["digests"]["nullmap"] != g["digests"]["nullmap"]
    x = s["picture"]
    assert [p["id"] for p in x["panels"]] == ["map", "test", "rank", "path", "nbrs", "witness", "nullmap"] and x["missing"] == [], x
    assert set(x["sent"]) == {"test", "map", "nullmap"} and all(v["w"] == 1920 and v["bytes"] > 5000 for v in x["sent"].values()), x["sent"]
    assert "embeddings:witness" in x["sent"]["nullmap"]["drawn"], x["sent"]["nullmap"]
    bad = [(n["name"], f) for n in s["looks"] for f in n["findings"] or [] if f["severity"] in ("high", "medium")]
    assert len(s["looks"]) == 24 and not bad, bad[:6]
    away = {q["url"] for q in obs["requests"] if not q["url"].startswith((base, "data:", "blob:"))}
    assert not away, away
    # the browser's own line for an answer that is not 2xx: the overlay refused, the other layouts' pages
    # of a recording without Processing (the list of the pictures), the pages not built yet
    noise = [m for m in obs["console"] if m["type"] in ("error", "pageerror") and not (m["text"].startswith("Failed to load resource")
             and re.search(r"/api/call/embeddings/overlay$|/api/call/dynamics/overview$|/web/pages/\w+\.dc\.html$", m["url"]))]
    assert not noise and obs["appErrors"] == [], (noise[:5], obs["appErrors"])
    print("[T102g] %d pictures; drawing time at 900 x 520 on synthetic values (%d simulations, %d windows), first and median of the next 3 [ms]: %s" % (
        len(obs["shots"]), s["times"]["sims"], s["times"]["windows"], {k: [round(q) for q in v] for k, v in s["times"]["ms"].items()}))


CHECKS = [(k, v) for k, v in list(globals().items()) if k.startswith("test_t102")]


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
        for d in _TMP + TE._TMP:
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
