#!/usr/bin/env python3
"""Smoke test of the Embeddings page (specs/SPEC.md block 102, checks T102*; section 0.5 of blocks 98 to
102; since block G5 of wave G the page has two views, Settings with the stages Projections and Comparison,
and Results).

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
    test_t102c_contract  steps = the engine's LAYOUT; rows = config.params("embeddings"); no error; the two
                         stages hold every step and, through them, every row; the view at opening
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
    test_t102h_kit       the kit's own checks `host`, `pageNeeds` and `views` on the page with a record
    test_t102i_left_out  block E1, on a real small bundle and a real recording: the windows, the ids and
                         the numbers of a recording that leaves an electrode and a subregion out; the
                         advice on a centre that is none; another recording's list; every subregion
                         discarded: the stage fails with the engine's words
    test_t102j_cluster   the second stage as a job: written, run by `steps task`, loaded
    test_t102g_browser   headless Chrome (embeddings_check.mjs): both views, stage by stage

Run
    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 SBITOOL_TEST_LOCK=/tmp/heavy.lock \\
        python3 sbitool/tests/test_smoke_tool_page_embeddings.py [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then the full message of every failure. Exit 1
        if any check failed or errored. SBITOOL_PAGE_KEEP=<dir>: the browser's pictures are kept.

Not run here: a real bundle beyond the step `load` (T102i), records of real size through the engine (the drawing
time is measured on synthetic values of that size), a cluster (T102g and T102j run a job's tasks in this
process, by the entry its own command calls, because the toy's stand-ins live here), a browser other than Chrome.

Pure ASCII, LF only.
"""

import contextlib
import datetime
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


def _node(prj, mode, b64=S.B64_MAX, bundle=None, from_file=TE.toy_windows, toy=True, **more):
    """embeddings_adapt.test.mjs over a real socket: (what it wrote, its PASS lines)."""
    from sbitool.tests import test_smoke_tool_server_project as TS
    d = _tmpdir("node")
    cfg = dict({"mode": mode, "token": TS.TOKEN, "page": PAGE, "kitCheck": KIT_CHECK, "subject": SUBJ,
                "out": os.path.join(d, "out.json")}, **more)
    with _Toy(bundle, from_file) if toy else contextlib.nullcontext(), mock.patch.object(S, "B64_MAX", b64):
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
    sys.path.insert(0, FRAME)
    try:
        import make_tours
    finally:
        sys.path.remove(FRAME)
    assert os.path.dirname(os.path.abspath(make_tours.__file__)) == FRAME and page == make_tours.page_tours(), \
        "tours.json is not what make_tours.py --page writes"
    layout = BP.strip(open(os.path.join(FRAME, "emb_layout.js"), encoding="ascii").read(), "emb_layout.js")
    for q in (q for t in page["tours"] for q in t["steps"]):       # an action or a predicate that the build cut has no meaning
        for k in ("action", "expect"):
            assert k not in q or re.search(r"\b%s: function" % q[k], layout), q
    n = [sum(len(t["steps"]) for t in q["tours"]) for q in (frame, page)]
    kept = json.dumps(page)
    assert n == [21, 19] and "view-example" not in kept and "culture" not in kept and "example" not in kept, n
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
    # the two stages: every step in one of them, and through its step every row; the engine takes every step on both routes
    prj = _project("t102c2")
    q, _g = _node(prj, "stages")
    assert [(g["id"], g["name"], g["steps"], g["check"], g["next"]) for g in q["stages"]] == [
        ("load", "Projections", STEPS[:1], "space", "cmp"), ("cmp", "Comparison", STEPS[1:], "witness", None)], q["stages"]
    assert {p for s in STEPS for p in q["params"][s]} == set(rows.values()) and set(map(tuple, q["routes"].values())) == {("both", None)}, q
    keys = {v: k for k, v in rows.items()}
    assert {s.id: {k for k in s.keys if k.startswith(KE)} for s in E.LAYOUT.steps} == {s: {keys[p] for p in q["params"][s]} for s in STEPS}, q["params"]
    assert q["presets"]["space"] == ["rank", "map"] and q["presets"]["witness"] == ["witness", "nullmap"], q["presets"]
    assert q["opens"] == "settings" and q["before"][0] == "Not run", q
    _runs(prj, STEPS[:1])
    q, _g = _node(prj, "stages")
    assert q["opens"] == "results" and q["before"][0].startswith("Computed") and q["before"][1] == "Not run", q
    print("[T102c] 5 steps, 10 rows, no error of the host; 2 stages: %s" % q["before"])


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
    assert [v[k] for k in ("centres", "excluded", "excludedAbsent", "dropped", "dropAbsent")] == [
        s[k] for k in ("centres", "excluded", "excluded_absent", "dropped", "drop_absent")]
    assert sorted({w["c"] for w in v["win"]}) == s["subregion"]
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
    r["subregions"] = r["subregions"][:1]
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


# ------------------------------------------------------------------ T102h
def test_t102h_kit():
    """The kit's own checks of the seam and of the two views on the real page, with its adapter's values."""
    _need()
    prj = _project("t102h")
    _runs(prj)
    rec, _g = _node(prj, "record")
    d = _tmpdir("kit")
    with open(os.path.join(d, "recorded.json"), "w") as f:
        json.dump(rec, f)
    r = subprocess.run(TW._heavy([shutil.which("node"), os.path.join(TESTS, "host_kit_check.mjs"), PAGE, f.name, KIT_CHECK]),
                       capture_output=True, text=True)
    m = re.search(r"host (\d+), pageNeeds (\d+), views (\d+)\nALL PASS (\d+) of \4 checks", r.stdout)
    assert r.returncode == 0 and m and int(m.group(3)) > 400, r.stdout[-3000:] + r.stderr[-2000:]
    print("[T102h] %s" % m.group(0).replace("\n", "; "))


# ------------------------------------------------------------------ T102i
def test_t102i_left_out():
    """The exclusions of block E1 as this page meets them, with nothing stood in for: T90h's bundle and recording."""
    _need()
    from sbitool import _sources
    from sbitool import project as P
    from sbitool import windows as WIN
    from sbitool.recordings import ptrain
    from sbitool.tests import test_smoke_tool_infer as T45
    try:
        _sources.extractor_dir()
    except _sources.SourceError as exc:
        raise unittest.SkipTest("the Sbi-extractor's checkout is absent: %s" % exc)
    TE._T45.append(T45)
    side = T45._sim_sidecar()
    top = _tmpdir("t102i")
    data = os.path.join(top, "data")
    for k, name in enumerate(("rec", "two")):
        T45._ptrain_folder(os.path.join(data, name), np.random.default_rng(TE.SEED + k), T45._n_samples(side))
    ext = T45._extraction(side)
    options = {"fs_raw_hz": T45.FS, "grid_width": T45.GW, "index_base": T45.BASE, "pitch_um": T45.PITCH}
    prj = P.create(top, "prj")
    prj.add_source("recordings", data, label="b", adapter="ptrain", options=options)
    prj.set_model(T45._bundle_with_extraction(ext))
    for k, v in ((E.K_PERPLEXITY, 10), (E.K_TRUST, 2)):
        T.set_value(prj, k, v)
    subj, other, e = "b/rec", "b/two", T45.BASE + 1

    def page(mode="values", **more):
        return _node(prj, mode, toy=False, subject=subj, **dict({"more": {"path": {"sub": "all"}}}, **more))[0]

    def named(o, kept):
        """The path, its legend, its list and the list beside the map name and colour the subregions `kept` (indices before removal)."""
        assert o["path"] == [["S%d" % (j + 1), o["colours"][j], T45.N_PER] for j in kept] and len(set(o["colours"][:T45.NSUB])) == T45.NSUB, o["path"]
        assert o["pathLegend"][2:] == ["S%d" % (j + 1) for j in kept], o["pathLegend"]
        assert o["options"][0] == ["all", "All"] and [q[1] for q in o["options"][1:]] == ["S%d" % (j + 1) for j in kept], o["options"]
        assert [q.split(",")[0] for q in o["near"]] == ["S%d window %d" % (j + 1, k + 1) for j in kept for k in range(T45.N_PER)], o["near"]
        assert all(re.search(r"window \d+ of S(%s)\b" % "|".join(str(j + 1) for j in kept), n) for _i, n in o["map"]["names"]), o["map"]["names"]
    E.run(prj, subj, "load")
    o = page()
    whole = o["results"]["load"]
    # nothing set aside: the names, and not a word of it anywhere
    named(o, range(T45.NSUB))
    said = json.dumps([o["card"], o["state"], o["near"]])
    assert o["card"] == [] and not re.search(r"set aside|left out|iscarded|\d of \d+ subregions", said), said
    subs = WIN.subregions(ptrain.read(os.path.join(data, "rec"), **options), ext, exclude=[e])
    centers = [int(s.center) for s in subs]
    gone, none = centers[0], next(m for m in range(T45.BASE, T45.BASE + 100) if m not in centers and m != e)
    T.set_value(prj, E.K_EXCLUDED_HERE, {subj: [e], other: [e]})
    T.set_value(prj, E.K_DROPPED, {subj: [gone, none]})
    q = page("stages")
    assert q["before"][0].startswith("Out of date"), q["before"]        # the last result stays, and says it is an older one
    E.run(prj, subj, "load")
    o = page()
    rec, v = E.read(prj, subj, "load"), o["results"]["load"]
    s, a = rec["summary"], rec["arrays"]
    assert [v[k] for k in ("excluded", "excludedAbsent", "dropped", "dropAbsent")] == [[e], [], [gone], [none]] == [
        s[k] for k in ("excluded", "excluded_absent", "dropped", "drop_absent")], v
    assert v["n"] == s["n"] == len(v["win"]) == whole["n"] - T45.N_PER and [w["c"] for w in v["win"]] == a["subregion"].tolist()
    # the first one is discarded: the others keep the number and the colour they had; the card says it once, by count
    left = list(range(1, T45.NSUB))
    assert v["centres"] == s["centres"] == centers[1:] and s["subregion"] == left and sorted({w["c"] for w in v["win"]}) == left
    named(o, left)
    assert o["card"] == [["Windows", "%d of %d subregions, 1 electrode left out" % (T45.NSUB - 1, T45.NSUB)]], o["card"]
    names = "Discarded in Processing: S1; the others keep their numbers. Left out in Processing: 1 electrode."
    assert names in o["state"]["map"][4][0] and names in o["state"]["path"][4][0], o["state"]["map"]
    _bits(v["spaces"]["pca"]["real"], a["pca_real"], "the windows that are left")
    assert len(o["map"]["names"]) == s["n"] and "%d windows in %d subregion" % (s["n"], T45.NSUB - 1) in o["state"]["path"][4][0], o["state"]["path"]
    told = [p for p in o["problems"] if p[0] == "A discarded subregion no longer exists"]
    assert len(told) == 1 and str(none) in told[0][1] and told[0][2] == "advice", o["problems"]
    T.set_value(prj, E.K_DROPPED, {subj: [gone, none], other: centers[:1]})
    assert page("stages")["before"][0].startswith("Computed"), "another recording's list"
    # a record written before block E7: no centres, its subregions numbered by those that were left. Still computed; the card
    # has no total to give, and the numbers are that record's
    sold = {k: x for k, x in s.items() if k not in ("subregion", "centres")}
    R.write(prj, "embeddings", subj, "load", dict(a, subregion=a["subregion"] - 1), sold, rec["params"], rec["inputs"], rec["needs"], "local", rec["timing"])
    assert page("stages")["before"][0].startswith("Computed")
    q = page()
    assert q["errors"] == [] and q["results"]["load"]["centres"] is None and q["results"]["load"]["dropped"] == [gone], q["errors"]
    named(q, range(T45.NSUB - 1))
    assert q["card"] == [["Windows", "1 subregion discarded, 1 electrode left out"]], q["card"]
    old = q["state"]["map"][4][0]
    # every subregion discarded: refused by the engine at the run; the step fails with its words
    T.set_value(prj, E.K_DROPPED, {subj: centers})
    q = page("stages", run="load")
    assert "No subregion is left" in q["fail"]["load"] and "keep at least one" in q["fail"]["load"] and "ailed" in q["after"][0], q
    print("[T102i] %d of %d windows; %s; %s; %s" % (s["n"], whole["n"], o["card"], told[0][1], q["after"][0]))
    print("[T102i] a record from before block E7: %s" % old[old.index("Discarded in"):])


# ------------------------------------------------------------------ T102j
def _utc_ms(record):
    t = datetime.datetime.strptime(record["timing"]["finished_utc"], "%Y-%m-%dT%H:%M:%SZ")
    return int(t.replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)


def _cluster_file(prj, hold):
    """The project's cluster (this computer's folders), and what stands in for it: once a folder of a job is written into
    hold/job, every task of it is run by `steps.main(["task", ...])`, the entry of the job's own command, in this process: the
    toy's stand-ins (_Toy, which the caller holds) are here alone. Then hold/job-done says so."""
    from sbitool import jobs as J
    from sbitool import steps as ST
    J.save_cluster(prj, {
        "schema": J.CLUSTER_SCHEMA, "name": "here", "sbi_dir": _REPO, "sbix_dir": os.environ.get("SBIX_CLONE"), "env": "sbi_env",
        "queue": "q", "max_running": 2, "roadmap_stage": None,
        "resources": {k: {"ncpus": 2, "mem": "4gb", "walltime": "01:00:00", "rounds": 1} for k in J.KINDS},
        "paths": {"model": prj.describe(list_sources=False)["model"]["path"], "simulations": {}, "recordings": {"batch1": os.path.join(os.path.dirname(prj.folder), "data")}}})
    said = []

    def run():
        while not os.path.exists(os.path.join(hold, "job")):
            if os.path.exists(os.path.join(hold, "stop")):
                return
            time.sleep(0.1)
        time.sleep(0.2)
        with open(os.path.join(hold, "job")) as f:
            folder = f.read().strip()
        try:
            plan = J.read_plan(folder)
            for st in plan["stages"]:
                for k in range(len(st["tasks"])):
                    said.append((st["name"], ST.main(["task", "--job", folder, "--stage", st["name"], "--task", str(k)])))
            said.append(plan)
        except BaseException:           # told by the test, not by a thread's own print
            said.append(("raised", traceback.format_exc()[-3000:]))
        with open(os.path.join(hold, "job-done"), "w"):
            pass
    t = threading.Thread(target=run)
    t.start()
    return t, said


def test_t102j_cluster():
    """The stage Comparison for the cluster, through the page's host and the real server: written, run, loaded."""
    _need()
    if not os.environ.get("SBIX_CLONE"):
        raise unittest.SkipTest("SBIX_CLONE is not set")
    prj, hold, cmp_ = _project("t102j"), _tmpdir("cluster"), STEPS[1:]
    _runs(prj, STEPS[:1])
    with _Toy():
        t, said = _cluster_file(prj, hold)
        try:
            o, lines = _node(prj, "cluster", toy=False, steps=cmp_, hold=hold)
        finally:
            with open(os.path.join(hold, "stop"), "w"):
                pass
            t.join(300)
    plan = said[-1]
    assert [x[1] for x in said[:-1]] == [0] * (len(said) - 1) and len(said) > 1, said
    assert (plan["layout"], plan["subjects"], plan["steps"], plan["id"]) == ("embeddings", [SUBJ], cmp_, o["job"]["id"]), plan
    assert set(o["states"].values()) == {"done"} and sorted(o["has"]) == sorted(STEPS), o
    for k in STEPS:
        rec = E.read(prj, SUBJ, k)
        assert o["ran"][k] == [rec["route"], _utc_ms(rec)] and rec["route"] == ("hpc" if k in cmp_ else "local"), (k, o["ran"][k])
    assert "from a job on the cluster" in o["stage"] and "on this computer" in o["withs"][0], o
    print("[T102j] %s: %d tasks" % (lines[0], len(said) - 1))


# ------------------------------------------------------------------ T102g
def test_t102g_browser():
    _need()
    if not TW._chrome():
        raise unittest.SkipTest("no Chrome or Chromium found (set SBITOOL_CHROME)")
    if not TW._puppeteer_dir():
        raise unittest.SkipTest("puppeteer-core not found (SBITOOL_WEB_NODE_MODULES)")
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    prj, work, hold = _project("t102g"), _tmpdir("browser"), _tmpdir("cluster")
    shots = os.environ.get("SBITOOL_PAGE_KEEP") or os.path.join(work, "shots")
    for d in (shots, os.path.join(work, "profile")):
        os.makedirs(d, exist_ok=True)
    twin = _project("t102g2")                      # the same numbers from the engine alone
    _runs(twin)
    _runs(twin, subject=OTHER)
    audit = os.path.join(_REPO, "docs", "tool", "prototype", "render", "audit.js")
    with open(os.path.join(WEB, "pages", "src", "embeddings", "tours.json")) as f:
        tours = [[t["id"], [q["target"] for q in t["steps"]]] for t in json.load(f)["tours"]]
    with _Toy(), mock.patch.object(S, "B64_MAX", 1000):
        _runs(prj, ("load",))
        _heldout(prj)
        shutil.rmtree(R.record_dir(prj, "embeddings", SUBJ))       # the evaluation stays, the step has not run
        cluster, said = _cluster_file(prj, hold)
        app = S.create_app({}, TOKEN, project=prj)
        server, base = S.serve(app, "127.0.0.1", 0)
        th = threading.Thread(target=server.serve_forever)
        th.start()
        cfg = {"base": base, "token": TOKEN, "outdir": shots, "out": os.path.join(shots, "observed.json"), "chrome": TW._chrome(),
               "userDataDir": os.path.join(work, "profile"), "puppeteerDir": TW._puppeteer_dir(), "subject": SUBJ, "other": OTHER, "centre": 10,
               "audit": audit if os.path.isfile(audit) else None, "tours": tours, "cluster": hold}
        path = os.path.join(work, "config.json")
        with open(path, "w") as f:
            json.dump(cfg, f)
        try:
            r = subprocess.run(TW._heavy([shutil.which("node"), os.path.join(TESTS, "embeddings_check.mjs"), path]),
                               capture_output=True, text=True, timeout=None if os.environ.get("SBITOOL_TEST_LOCK") else BROWSER_TIMEOUT_S)
        finally:
            with open(os.path.join(hold, "stop"), "w"):
                pass
            app.extensions["sbitool"].desk.stop()
            server.shutdown()
            server.server_close()
            th.join(30)
            cluster.join(120)
        over, params = E.overlay(prj, SUBJ, OTHER), E.neighbour_parameters(prj, SUBJ)
    assert os.path.exists(cfg["out"]), "the driver wrote nothing: %s" % r.stderr[-3000:]
    with open(cfg["out"]) as f:
        obs = json.load(f)
    assert r.returncode == 0 and "error" not in obs, "%s\nconsole: %s\n%s" % (obs.get("error"), obs["console"][-8:], obs.get("appErrors"))
    s = obs["steps"]
    # a new project: Settings, the second stage locked
    q = s["opened"]
    assert (q["hash"], q["view"], q["errors"]) == ("#/embeddings", "settings", []) and q["load"] == {
        "state": "Not run", "locked": False, "main": "Run projections"} and q["cmp"]["locked"] and "Projections" in q["cmp"]["state"], q
    b = s["bare"]
    assert b["at"] == {"hash": "#/embeddings/results", "view": "results"} and b["look"]["load"] is None and b["look"]["marks"] == 0 and b["look"]["T"] == DURATION, b
    assert [p for p, _w in b["pending"]] == ["map", "path"] and all("run \u201cEmbeddings and projections\u201d" in w for _p, w in b["pending"]), b
    # a setting written, an advice of the engine and its fix
    q = s["set"]
    assert q["row"]["value"] == "3" and q["row"]["err"] is None and q["file"][E.K_NEIGHBOURS] == 3, q
    assert "fewer than 5 draws beyond the family-wise level" in s["advice"]["text"] and s["advice"]["main"] != "true", s["advice"]
    # each stage alone, then its results in its preset, and the way on
    q = s["first"]
    assert q["ran"] == {"load": "done"} and q["load"]["main"] == "Open the results" and q["cmp"] == {
        "state": "Not run", "locked": False, "main": "Run comparison"}, q
    q = q["results"]
    assert (q["hash"], q["view"]) == ("#/embeddings/results", "results") and q["panels"] == ["map", "rank"] and q["bar"]["tour"] == "guide-line" \
        and "Go to Comparison" in q["bar"]["buttons"] and "omputed" in q["withs"][0] and "Not run" in q["withs"][1], q
    assert s["first"]["looked"] == [["cmp", "Run comparison"]] and re.search(r"omputed today at \d\d:\d\d", s["first"]["lookedState"]["state"]), s["first"]
    print("[T102g] stage 1 looked at; the filled button after a reload of the tab: %s" % s["first"]["reloaded"])
    q = s["second"]
    assert q["ran"] == dict.fromkeys(STEPS[1:], "done") and q["cmp"]["main"] == "Open the results" and q["results"]["panels"] == ["witness", "nullmap"] \
        and q["results"]["bar"] is None and all("omputed" in x and "on this computer" in x for x in q["results"]["withs"]), q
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
    assert (s["reloadedAt"]["hash"], s["reloadedAt"]["view"]) == ("#/embeddings/results", "results") and all(
        re.search(r"omputed today at \d\d:\d\d, on this computer", x) for x in s["reloadedAt"]["withs"]), s["reloadedAt"]
    # a level that is refused: the row shows the value in force, at once and through what follows; its line names the one refused
    q = s["refusedRow"]
    assert [x["value"] for x in q] == ["0.1"] * 5 and "0.5" in q[0]["err"], q
    assert s["staleStage"]["main"] == "Run again" and s["staleStage"]["state"].startswith("Out of date") and s["staleBar"]["tour"] == "changed-bar" \
        and s["staleBar"]["text"] == "2 settings changed", (s["staleStage"], s["staleBar"])
    assert s["rerun"] == dict.fromkeys(STEPS[1:], "done") and s["again"]["bar"] is None, (s["rerun"], s["again"]["bar"])
    # the second recording: its own states, its own records; the first one's as they were
    q = s["second_rec"]
    assert q["before"] == {"load": "done", "test": "stale", "witness": "not_run", "nullmap": "not_run", "nbrs": "not_run"} and set(q["ran"].values()) == {"done"}, q
    with _Toy():
        E.run(twin, OTHER, "test", {E.K_ALPHA: 0.1, E.K_N_REF: 60})
    w = {k: E.read(twin, OTHER, k) for k in STEPS}
    assert q["look"]["subject"] == OTHER and set(q["look"]["digests"]) == set(STEPS)
    assert q["look"]["load"]["pca0"] == w["load"]["arrays"]["pca_real"][0].tolist()
    assert q["look"]["test"]["t"] == w["test"]["arrays"]["t"].tolist() and q["back"] == s["again"]["digests"], q["back"]
    # its second subregion set aside: the names and colours of the others, and the card, before and after
    q = s["aside"]
    was, now = q["before"], q["after"]
    assert was["paths"] == [["S%d" % (k + 1), c] for k, c in enumerate(was["colours"])] and was["dropped"] == [] and "subregion" not in (was["card"] or ""), was
    assert now["paths"] == [p for p in was["paths"] if p[0] != "S2"] and now["dropped"] == [10] and "8 of 9 subregions" in now["card"], now
    assert q["states"]["load"] == "stale" and "Discarded in Processing: S2; the others keep their numbers." in q["info"], (q["states"], q["info"])
    r2 = E.read(prj, OTHER, "load")["summary"]
    assert (now["dropped"], now["centres"]) == (r2["dropped"], r2["centres"]) == ([10], [0, 20, 30, 40, 50, 60, 70, 80])
    # a tour step's target is on the page when the tour stands on it
    assert [[t, len(x)] for t, x in s["tours"]] == [[t, len(x)] for t, x in tours] and all(ok for _t, x in s["tours"] for ok in x), s["tours"]
    # the comparison as a job: written, run, loaded
    q, plan = s["cluster"], said[-1]
    assert [x[1] for x in said[:-1]] == [0] * (len(said) - 1) and len(said) > 1, said
    assert (plan["layout"], plan["subjects"]) == ("embeddings", [SUBJ]) and set(plan["steps"]) == {"test", "witness", "nullmap"}, plan["steps"]
    assert os.path.basename(q["folder"]) == plan["id"] and q["loaded"]["main"] == "Open the results" and "from a job on the cluster" in q["loaded"]["state"], q
    assert q["routes"] == {k: "hpc" if k in plan["steps"] else "local" for k in STEPS} and "on this computer" in q["withs"][0], q
    assert q["written"] == [["cmp", "Load results"]], q["written"]
    now = E.read(prj, SUBJ, "test")
    assert now["route"] == "hpc" and now["summary"]["n_reference_used"] == 70
    with _Toy():                    # what the page showed after the second run, whose record the job has replaced
        E.run(twin, SUBJ, "test", {E.K_ALPHA: 0.1, E.K_N_REF: 60})
    now = E.read(twin, SUBJ, "test")
    assert now["summary"]["alpha"] == 0.1 and now["summary"]["n_reference_used"] == 60 and s["again"]["test"]["t"] == now["arrays"]["t"].tolist()
    assert s["again"]["digests"]["load"] == g["digests"]["load"] and s["again"]["digests"]["nbrs"] == g["digests"]["nbrs"] and s["again"]["digests"]["nullmap"] != g["digests"]["nullmap"]
    x = s["picture"]
    assert [p["id"] for p in x["panels"]] == ["map", "test", "rank", "path", "nbrs", "witness", "nullmap"] and x["missing"] == [], x
    assert set(x["sent"]) == {"test", "map", "nullmap"} and all(v["w"] == 1920 and v["bytes"] > 5000 for v in x["sent"].values()), x["sent"]
    assert "embeddings:witness" in x["sent"]["nullmap"]["drawn"], x["sent"]["nullmap"]
    bad = [(n["name"], f) for n in s["looks"] for f in n["findings"] or [] if f["severity"] in ("high", "medium")]
    assert len(s["looks"]) == 30 and not bad, bad[:6]
    away = {q["url"] for q in obs["requests"] if not q["url"].startswith((base, "data:", "blob:"))}
    assert not away, away
    # the browser's own line for an answer that is not 2xx: the overlay refused, the other layouts' pages
    # of a recording without Processing (the list of the pictures), the pages not built yet
    noise = [m for m in obs["console"] if m["type"] in ("error", "pageerror") and not (m["text"].startswith("Failed to load resource")
             and re.search(r"/api/call/embeddings/overlay$|/web/pages/\w+\.dc\.html$", m["url"]))]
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
