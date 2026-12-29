"""Smoke test of block 101: the Posteriors page (specs/SPEC.md block 101, checks T101*; section "Blocks 98 to 102", 0.5).

    test_t101a_build      the built page is what its sources give, holds none of the frame's data, generators or example
    test_t101b_frame      the frame's data, page and check run again: ALL PASS
    test_t101c_contract   steps, needs and names are the engine's, the rows the configuration's; no error of the host
    test_t101d_adapter    every value on the page equals its record bit for bit, on three forms of transport; pairs in both
                          orders; a node of one window; an unresolved pair; draws not usable; a gate without a band
    test_t101e_panels     every panel in the four layers, step by step from an empty project, and with each array away
    test_t101h_choice     every level's node: chosen, its records on the page, a node that is gone or refused
    test_t101f_problems   the engine's problems with the layout's fixes, each taken
    test_t101g_browser    headless Chrome, the real server, a real project (the suites' small case)

The project is test_smoke_tool_posteriors.ctx()'s: two recordings of 2 subregions x 2 windows, p = 10, the tests' real
networks; its short settings are in the project's configuration. The node's steps run on that suite's stand-in density.
Run: python3 -m sbitool.tests.test_smoke_tool_page_posteriors [check ...]   (the browser under /tmp/heavy.lock with
SBITOOL_TEST_LOCK, as the other suites; SBITOOL_PAGE_KEEP keeps the pictures). ASCII, LF."""
import contextlib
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
import types
import unittest
from unittest import mock

_REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np  # noqa: E402

from sbitool import nodes as N  # noqa: E402
from sbitool import posteriors as PO  # noqa: E402
from sbitool import results as R  # noqa: E402
from sbitool import server as S  # noqa: E402
from sbitool import toolconfig as T  # noqa: E402
from sbitool.tests import test_smoke_tool_posteriors as TP  # noqa: E402
from sbitool.tests import test_smoke_tool_web as TW  # noqa: E402

WEB = os.path.join(_REPO, "sbitool", "web")
TESTS = os.path.join(WEB, "tests")
FRAMES = os.path.join(_REPO, "docs", "tool", "prototype", "frames")
FRAME = os.path.join(FRAMES, "posteriors")
KIT_CHECK = os.path.join(FRAMES, "shared", "kit", "kit_check.js")
PAGE = os.path.join(WEB, "pages", "posteriors.dc.html")
sys.path.insert(0, os.path.join(WEB, "pages", "src"))
import build_pages as BP  # noqa: E402

SUBJ, OTHER, WELL, SHORT = TP.A1, TP.A2, TP.WELL, TP.SHORT
REC_STEPS = ("windows", "draws", "gate", "summaries", "local")
NODE_STEPS = ("node", "sample", "structure", "cond", "ccorr")
ORDER = REC_STEPS + NODE_STEPS
P_ = 10
TOKEN = "t101"
B64_FORMS = (10 ** 9, S.B64_MAX, 1000)      # nothing by reference; as shipped; nearly all by reference
BROWSER_TIMEOUT_S = 1200
_TMP, _DONE = [], {}
LATER = {"left_out_here"}     # block E2 (2026-12-29): the row without a control yet; it comes with wave G


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _need():
    if not shutil.which("node"):
        raise unittest.SkipTest("node is not installed")
    TP.ctx()


def _set(prj, values):
    man = TP.ctx().b.manifest
    context = {"bundle_sample": {"n_post": man["sample"]["n_post"], "seed": man["sample"]["seed"], "M": man["M"]}}
    for k, v in values.items():
        T.set_value(prj, k, v, context=context if k.startswith("inference.n_post") else None)


def _bare(tag):
    """The project with the short settings and no record."""
    prj = TP.clone(tag)
    _set(prj, SHORT)
    shutil.rmtree(os.path.join(prj.folder, "results"))
    return prj


def _evaluation(prj):
    """Network diagnostics' held-out arrays and Expected coverage: what `local` rests on."""
    from sbitool import diagnostics as D
    ev = os.path.join(TP.ctx().T45._t41()._ctx()["out_root"], "samples")
    n_post = D.load_evaluation(prj, ev)["summary"]["n_post"]
    T.set_value(prj, D.K_DRAWS, n_post, context={"heldout_arrays": {"n_post": n_post}})
    T.set_value(prj, PO.K_LOCAL_K, 10)
    D.run(prj, None, "coverage")


def _runs(prj, steps=ORDER, subject=SUBJ, node=WELL, **over):
    """The recording's steps with the tests' networks, the node's on the stand-in density."""
    for s in steps:
        with TP.cheap() if s in NODE_STEPS else contextlib.nullcontext():
            PO.run(prj, node if s in NODE_STEPS else subject, s, over or None)


def _done(tag):
    """A copy of the project with every step done."""
    if "prj" not in _DONE:
        prj = _bare("t101")
        _evaluation(prj)
        _runs(prj)
        _DONE["prj"] = prj
    return TP.clone_of(_DONE["prj"], tag)


def _node(prj, mode, b64=S.B64_MAX, patches=(), **more):
    """posteriors_adapt.test.mjs over a real socket: (what it wrote, its PASS lines)."""
    from sbitool.tests import test_smoke_tool_server_project as TS
    d = _tmpdir("node")
    cfg = dict({"mode": mode, "token": TS.TOKEN, "page": PAGE, "kitCheck": KIT_CHECK, "subject": SUBJ, "node": None,
                "out": os.path.join(d, "out.json")}, **more)
    with contextlib.ExitStack() as st:
        for q in (mock.patch.object(S, "B64_MAX", b64),) + tuple(patches):
            st.enter_context(q)
        c = TS._open(prj, cls=TS.Socket)
        try:
            cfg["port"] = c.port
            with open(os.path.join(d, "config.json"), "w") as f:
                json.dump(cfg, f)
            r = subprocess.run([shutil.which("node"), os.path.join(TESTS, "posteriors_adapt.test.mjs"),
                                os.path.join(d, "config.json")], capture_output=True, text=True, timeout=600)
        finally:
            c.app.extensions["sbitool"].desk.stop()
            c.close()
    good = [ln for ln in r.stdout.splitlines() if ln.startswith("PASS ")]
    assert r.returncode == 0 and good and "FAIL" not in r.stdout, "%s: exit %d\n%s\n%s" % (
        mode, r.returncode, r.stdout[-3000:], r.stderr[-3000:])
    with open(cfg["out"]) as f:
        return json.load(f), good


def _floats(v):
    """What the page holds, as float64: hex of a typed array, or lists of them or of numbers."""
    if isinstance(v, dict):
        return np.frombuffer(bytes.fromhex(v["hex"]), dtype="<f8")
    return np.stack([_floats(q) for q in v]) if v and isinstance(v[0], (dict, list)) else np.array(
        [float(q) for q in v], dtype=np.float64)


def _bits(got, want, what):
    got, want = _floats(got), np.asarray(want, dtype=np.float64)
    assert got.shape == want.shape and got.tobytes() == want.astype("<f8").tobytes(), (what, got.shape, want.shape)


# ------------------------------------------------------------------ T101a
def test_t101a_build():
    text = BP.build("posteriors")
    with open(PAGE, encoding="utf8", newline="") as f:
        assert f.read() == text, "pages/posteriors.dc.html is not what its sources give: run build_pages.py posteriors"
    with mock.patch("builtins.print"):
        assert BP.main(["--check", "posteriors"]) == 0
    assert "@illustrative" not in text and ".dc.html" not in text
    for name in ("windowDraws", "mixture(", "cond2", "postCore", "nodeDraws", "FRAME_HOST = {", "problemsHere", "COSTS",
                 "placeholder_model", "g_AMPA", "DIV21", "illustrative generator"):
        assert name not in text, name
    lines = [ln[:40] for ln in text.splitlines() if "culture_0" in ln]
    assert all(ln.startswith(("var KIT_COLORS", "var KIT_PALS")) for ln in lines), lines
    with open(os.path.join(FRAME, "posteriors.tours.json")) as f, \
            open(os.path.join(WEB, "pages", "src", "posteriors", "tours.json")) as g:
        frame, page = json.load(f), json.load(g)
    n = [sum(len(t["steps"]) for t in q["tours"]) for q in (frame, page)]
    kept = json.dumps(page)
    assert n == [32, 28] and "view-example" not in kept and "culture" not in kept and "example" not in kept, (n, kept)
    with open(os.path.join(FRAME, "post_layout.js"), encoding="ascii") as f:
        layout = BP.strip(f.read(), "post_layout.js")
    for s in (s for t in page["tours"] for s in t["steps"]):
        for k in ("action", "expect"):
            assert k not in s or re.search(r"\b%s: function" % s[k], layout), s
    print("[T101a] %d bytes; tours of %d steps in the frame, %d on the page" % ((len(text),) + tuple(n)))


# ------------------------------------------------------------------ T101b
def test_t101b_frame():
    if not shutil.which("node"):
        raise unittest.SkipTest("node is not installed")
    try:
        import sbi  # noqa: F401
        import torch  # noqa: F401
    except ImportError as exc:
        raise unittest.SkipTest("%s is not installed" % exc.name)
    out = _tmpdir("frame")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    for cmd in (TW._heavy([sys.executable, "post_data.py", os.path.join(out, "data")]), [sys.executable, "gen_post.py", out],
                TW._heavy(["node", "--max-old-space-size=3000", "post_check.js", os.path.join(out, "Posteriors.dc.html")])):
        r = subprocess.run(cmd, cwd=FRAME, capture_output=True, text=True, env=env, timeout=None)
        assert r.returncode == 0, "%s\n%s\n%s" % (cmd, r.stdout[-2000:], r.stderr[-2000:])
    assert re.search(r"ALL PASS (\d+) of \1 checks", r.stdout), r.stdout[-500:]
    print("[T101b] %s" % r.stdout.strip().splitlines()[-1])


# ------------------------------------------------------------------ T101c
def test_t101c_contract():
    _need()
    prj = _bare("t101c")
    o, _g = _node(prj, "values")
    assert o["errors"] == [], o["errors"]
    page = {s["id"]: s for s in o["steps"]}
    assert [s["id"] for s in o["steps"]] == ["windows", "draws", "gate", "summaries", "local", "node", "sample", "structure",
                                             "cond", "ccorr", "ppc"]
    for s in PO.STEPS:
        needs = [n for lay, n in s.needs if lay == "posteriors"]
        # the engine sees the members' draws through the node's inputs; the page says it as a need (SPEC, block 101)
        assert (page[s.id]["name"], page[s.id]["needs"]) == (s.name, ["draws"] if s.id == "node" else needs), page[s.id]
    rows, listed = {q["key"]: q["id"] for q in T.params_for_kit("inference")}, {q["key"]: q["id"] for q in o["rows"]}
    assert {k: v for k, v in rows.items() if v not in LATER} == listed and len(listed) == 17 and len(rows) == 18, (rows, listed)
    man, d = TP.ctx().b.manifest, o["data"]
    assert [(p["name"], p["range"]) for p in d["model"]["parameters"]] == list(zip(
        man["parameters"]["names"], man["parameters"]["bounds"])) and len(d["model"]["parameters"]) == P_
    assert (d["M"], d["W"], d["n_sub"], d["batch_rows"]) == (man["M"], man["W"], man["extraction"]["n_subsets"], man["sample"]["batch_rows"])
    assert d["gate"] == {k: man["gate"][k] for k in ("alpha", "n_null", "n_rank", "level")}, d["gate"]
    assert [q["id"] for q in d["subjects"]] == [SUBJ, OTHER] and o["T"] == d["T"] == TP.PO.read(
        TP.ctx().prj, SUBJ, "windows")["summary"]["T_rec"], (o["T"], d["T"])
    # nothing has run: the local calibration says what it lacks, the predictive check that it is not built
    assert "Held-out" in d["localWhy"] and "not run" in d["localWhy"] and page["local"]["unavailable"] == d["localWhy"], page["local"]
    assert page["ppc"]["unavailable"].startswith("Not available yet") and not [s for s in ORDER if s != "local" and page[s]["unavailable"]]
    _evaluation(prj)
    o, _g = _node(prj, "values")
    assert o["data"]["localWhy"] is None and o["choice"] == WELL and o["answers"][0] == WELL and o["errors"] == []
    print("[T101c] 11 steps, 17 rows of 18, no error of the host")


# ------------------------------------------------------------------ T101d
def _same_values(prj, o, node=WELL, steps=ORDER):
    rec = {s: PO.read(prj, node if s in NODE_STEPS else SUBJ, s) for s in steps}
    V = o["results"]
    assert {s: V[s]["digest"] for s in V} == {s: R.digest(prj, "posteriors", "node:" + N.resolve(prj, node)["id"] if s in NODE_STEPS else SUBJ, s)
                                              for s in steps}, sorted(V)
    A, M = {k: v["arrays"] for k, v in rec.items()}, {k: v["summary"] for k, v in rec.items()}
    a, s, v = A["windows"], M["windows"], V["windows"]
    ids = ["%d-%d" % q for q in zip(a["subregion"].tolist(), a["window_idx"].tolist())]
    place = [{"w": w, "c": c, "k": k, "t0": t} for w, c, k, t in zip(ids, a["subregion"].tolist(), a["window_idx"].tolist(), a["t_start_s"].tolist())]
    assert v["win"] == place and (v["span"], v["clipped"], v["dt"], v["tw"], v["T"], v["nSub"]) == (
        s["span_s"], s["span_clipped"], 1 / s["fs_ifr_hz"], s["window_s"], s["T_rec"], s["n_sub"])
    _bits(v["x"], a["x"], "x")
    _bits(v["trace"], a["trace"], "trace")
    assert abs(np.mean(v["activity"]) - a["trace"].astype(np.float64).mean()) < 1e-6 or a["trace"].shape[1] % len(v["activity"])
    v, s = V["draws"], M["draws"]
    assert (v["nPost"], v["n"], v["win"]) == (s["n_post"], s["n"], place) and v["order"] == np.argsort(
        A["draws"]["mix_sd"], kind="stable").tolist()
    a, s, v = A["gate"], M["gate"], V["gate"]
    assert v["win"] == [dict(q, T=t, p=p, flag=bool(f)) for q, t, p, f in zip(place, a["gate_T"].tolist(), a["gate_p"].tolist(), a["gate_flag"].tolist())]
    assert [v[k] for k in ("tCrit", "nFlag", "n", "share", "verdict", "alpha", "level")] == [
        s[k] for k in ("T_crit", "n_flagged", "n", "share_flagged", "verdict", "alpha", "level")]
    assert v["size"] == (None if s["size_lo"] is None else {"lo": s["size_lo"], "hi": s["size_hi"]})
    _bits(v["nullT"], a["T_null"], "T_null")
    a, s, v = A["summaries"], M["summaries"], V["summaries"]
    for q in ("q05", "q50", "q95"):
        _bits([w[q] for w in v["perWin"]], a[q], q)
        _bits([w[q] for w in v["members"]], a["member_" + q], "member_" + q)
        _bits(v["S"][q], a["mix_" + q], "mix_" + q)
    assert [w["w"] for w in v["perWin"]] == ids and v["bins"] == s["bins"]
    _bits(v["spread"], a["member_spread"], "spread")
    c = a["mix_counts"]
    _bits(v["hist"], c * s["bins"] / c.sum(axis=1, keepdims=True), "the mixture's densities")
    if "local" in steps:
        a, s, v = A["local"], M["local"], V["local"]
        for k, name in (("grid", "alpha_grid"), ("lo", "lo"), ("hi", "hi"), ("curves", "curves"), ("p", "p_value")):
            _bits(v[k], a[name], name)
        assert v["w"] == ids and v["inside"] == a["inside"].tolist() and [v[k] for k in ("k", "N", "level")] == [s[k] for k in ("k", "N", "level")]
    a, s, v = A["node"], M["node"], V["node"]
    assert [v[k] for k in ("spec", "nUsed", "nWindows", "nFlagged")] == [s[k] for k in ("spec", "n_used", "n_windows", "n_flagged")]
    _bits(v["bestU"], a["best_u"], "best_u")
    s, v = M["sample"], V["sample"]
    assert [v[k] for k in ("S", "mixed", "reasons", "rhatMax", "essMin")] == [s[k] for k in ("S", "mixed", "reasons", "rhat_max", "ess_min")]
    a, s, v = A["structure"], M["structure"], V["structure"]
    for q in ("q05", "q50", "q95", "sd", "contraction"):
        _bits(v["S"][q], a[q], q)
    for k, name in (("lim", "lim"), ("r", "r"), ("order", "order_contraction"), ("aoe", "order_angular"), ("lam", "lambda"), ("priorVar", "prior_var")):
        _bits(v[k], a[name], name)
    _bits(v["vec"], a["V"].T, "vec(k) is the column k of V")
    _bits(v["hist"], a["counts"] * s["bins"] / s["S"], "densities")
    for q in ("q05", "q50", "q95"):
        _bits(v["mix"][q], a["mix_" + q], "mix " + q)
    assert (v["nDraws"], v["mixed"], v["reasons"]) == (s["S"], s["mixed"], s["reasons"])
    c, G = V["cond"], A["cond"]
    s = M["cond"]
    assert [c[k] for k in ("point", "draw", "G", "nBad", "nPairs", "gridNeeded", "mixed", "reasons")] == [
        s[k] for k in ("point", "draw", "G", "n_unresolved", "n_pairs", "grid_needed", "mixed", "reasons")]
    for k, name in (("u", "u_star"), ("grid", "grid"), ("one", "one")):
        _bits(c[k], G[name], name)
    assert c["bad"] == (G["narrow_one"] < s["narrow_min"]).tolist()
    for i, (x, y) in enumerate(zip(*np.triu_indices(P_, 1))):
        for got, want in ((v["h2"], a["pair_hist"][i]), (c["two"], G["two"][i])):
            _bits(got["%d,%d" % (x, y)], want, (x, y))
            _bits(got["%d,%d" % (y, x)], want.T, (y, x))
        assert c["badTwo"]["%d,%d" % (x, y)] == c["badTwo"]["%d,%d" % (y, x)] == bool(G["narrow_two"][i] < s["narrow_min"])
    assert any(not np.array_equal(h, h.T) for h in a["pair_hist"]), "no asymmetric pair: the order is not tested"
    v, s = V["ccorr"], M["ccorr"]
    got, want = _floats(v["R"]), A["ccorr"]["Rc"]
    assert np.array_equal(got, want, equal_nan=True) and [v[k] for k in ("N", "unresolved", "mixed")] == [s[k] for k in ("N", "unresolved_share", "mixed")]
    return M


def _write(prj, subject, step, summary):
    """A record written again with `summary` laid over its own."""
    r = PO.read(prj, subject, step)
    R.write(prj, "posteriors", subject, step, r["arrays"], dict(r["summary"], **summary), r["params"], r["inputs"], r["needs"], "local", r["timing"])


def test_t101d_adapter():
    _need()
    prj, told = _done("t101d"), []
    for b64 in B64_FORMS:
        o, _g = _node(prj, "values", b64)
        assert o["errors"] == [], o["errors"]
        M = _same_values(prj, o)
        assert all(v[0] and v[1] is None for k, v in o["state"].items() if k != "ppc"), o["state"]
        w = o["waiting"]
        assert b64 > 1000 or (b64 == 1000 and "draws" in w["draws"] and "u" in w["sample"] and not w["structure"]), w      # nothing that is not drawn is fetched
        assert o["marks"] == M["windows"]["n"]
    # the draws of a short sample are not usable: said first, by every panel of the node that rests on them
    assert M["sample"]["mixed"] is False
    for k in ("marginals", "pairs", "corr", "sloppy", "ccorr"):
        assert o["state"][k][2] == "flag" and o["state"][k][3].startswith("The draws cannot be used yet: " + M["sample"]["reasons"][0]), o["state"][k]
    assert "cannot be used" not in o["state"]["cond"][3], o["state"]["cond"]
    told.append("the well")
    # a chosen draw; a density narrower than the grid: no pair resolved, undefined correlations
    tight = _done("t101d1")
    _set(tight, {PO.K_POINT: "draw", PO.K_DRAW: 7})
    # a FIXTURE, not what the engine gives: since block E3 the grid follows the node's draws, so a narrower density no
    # longer leaves every pair unresolved; the engine runs here with its grid forced back to the prior's range, on which
    # SD 0.025 (0.05 over 4 windows) is less than half a step of 16 points
    with mock.patch.object(TP.Cheap, "SD", 0.05), mock.patch.object(PO, "_draws_limits", lambda a: np.tile([0.0, 1.0], (P_, 1))):
        _runs(tight, NODE_STEPS)
    o, _g = _node(tight, "values")
    M = _same_values(tight, o)
    assert M["cond"]["n_unresolved"] == M["cond"]["n_pairs"] and M["ccorr"]["unresolved_share"] == 1 and o["results"]["cond"]["draw"] == 7
    assert "resolves none of the" in o["state"]["ccorr"][4][0] and "45 of 45 pairs" in o["state"]["cond"][4][0], (o["state"]["ccorr"], o["state"]["cond"])
    told.append("no pair resolved")
    # a node of one window: exact draws, no R-hat, no spread between windows
    one = "node:window:%s:1:0" % SUBJ
    lone = _done("t101d2")
    _set(lone, {PO.K_CHAINS: 8})
    _runs(lone, NODE_STEPS, node=one)
    o, _g = _node(lone, "values", node=one)
    M = _same_values(lone, o, one)
    assert M["sample"]["method"] == "exact" and o["results"]["sample"]["rhatMax"] is None and o["results"]["sample"]["mixed"] is True
    assert o["state"]["marginals"][4][0].startswith("Of window 1 of S2 of A1:") and "cannot be used" not in o["state"]["marginals"][3], o["state"]["marginals"]
    told.append("one window")
    # a gate without a band, a critical value and a verdict
    bare = _done("t101d3")
    _write(bare, SUBJ, "gate", {"size_lo": None, "size_hi": None, "T_crit": None, "verdict": None})
    o, _g = _node(bare, "values")
    _same_values(bare, o)
    assert o["state"]["misspec"][0] and o["state"]["misspec"][2] == "ok" and "too small to say" in o["state"]["misspec"][3], o["state"]["misspec"]
    told.append("no band")
    # windows cut again with another span: the older records keep their own windows' names, the gate's have none left
    late = _done("t101d4")
    PO.run(late, SUBJ, "windows", {PO.K_START: M["windows"]["window_s"]})
    o, _g = _node(late, "values")
    V = o["results"]
    assert len(V["windows"]["win"]) == 2 and [w["w"] for w in V["summaries"]["perWin"]] == ["0-0", "0-1", "1-0", "1-1"] == [w["w"] for w in V["gate"]["win"]]
    assert o["state"]["misspec"][0] and o["state"]["misspec"][2] == "stale" and o["state"]["windows"][0], o["state"]
    told.append("another span")
    print("[T101d] 3 forms of transport; %s" % ", ".join(told))


# ------------------------------------------------------------------ T101e
NEEDS = {"misspec": ("gate", "windows"), "marginals": ("structure",), "pairs": ("structure",), "corr": ("structure",), "cond": ("cond",), "ccorr": ("ccorr",),
         "sloppy": ("structure",), "windows": ("summaries",), "window1": ("summaries",), "members": ("summaries",), "local": ("local",)}


def test_t101e_panels():
    _need()
    prj, told = _bare("t101e"), []
    _evaluation(prj)
    for k in range(len(ORDER) + 1):
        if k:
            _runs(prj, ORDER[k - 1:k])
        o, lines = _node(prj, "panels", 1000)
        told.append((ORDER[k - 1] if k else "nothing") + ": " + lines[-1].split(": ", 1)[1])
        for p, need in NEEDS.items():
            assert o[p][0] is all(s in ORDER[:k] for s in need), (k, p, o[p])
        assert not o["ppc"][0] and o["ppc"][1].startswith("Not available yet"), o["ppc"]
    print("[T101e] %s" % "; ".join(told[-2:]))


# ------------------------------------------------------------------ T101h
def test_t101h_choice():
    _need()
    prj = _done("t101h")
    N.save_hierarchy(prj, {"schema": N.HIERARCHY_SCHEMA, "default_level": "well", "levels": [
        {"name": "mine", "nodes": {"both": [SUBJ + ":0", OTHER]}}, {"name": "theirs", "nodes": {"x": [OTHER]}}]})
    region, window = "node:region:%s:1" % SUBJ, "node:window:%s:0:1" % SUBJ
    _runs(prj, ("windows", "draws"), OTHER)
    _runs(prj, ("node", "sample", "structure"), node=region)
    out, _l = _node(prj, "choice", picks=["node:region:", region, "node:window:", window, "node:batch:", "node:mine:", "node:theirs:", "node:none:x", "node:well:"])
    by = {q["pick"]: q for q in out}
    rec = {s: R.digest(prj, "posteriors", SUBJ, s) for s in REC_STEPS}
    for q in out:
        assert {k: v for k, v in q["digests"].items() if k in REC_STEPS} == rec and q["errors"] == [], q      # the recording's stay
    q = by["node:region:"]
    assert (q["choice"], q["level"], q["of"]) == ("node:region:%s:0" % SUBJ, "region", "of S1 of A1") and set(q["digests"]) == set(rec)
    assert q["which"] == [["node:region:%s:%d" % (SUBJ, c), "S%d" % (c + 1)] for c in (0, 1)], q["which"]
    q = by[region]
    nid = "node:" + N.resolve(prj, region)["id"]
    assert q["digests"] == dict(rec, **{s: R.digest(prj, "posteriors", nid, s) for s in ("node", "sample", "structure")}) and q["info"].startswith("Of S2 of A1:")
    assert (q["used"], q["refused"]) == ("2 windows of 2", None), q
    assert by["node:window:"]["choice"] == "node:window:%s:0:0" % SUBJ and len(by["node:window:"]["which"]) == 4 and by[window]["of"] == "of window 2 of S1 of A1"
    assert by["node:batch:"]["choice"] == "node:batch:b" and by["node:mine:"]["choice"] == "node:mine:both" and by["node:mine:"]["level"] == "mine"
    # a level without this recording, a level that is not there: refused in words, the node stays
    for k in ("node:theirs:", "node:none:x"):
        assert by[k]["choice"] == "node:mine:both" and by[k]["refused"], by[k]
    assert set(by["node:well:"]["digests"]) == set(ORDER) and by["node:well:"]["refused"] is None
    # a node of the recording by its regions before its windows are cut: refused, the page stands
    out, _l = _node(_bare("t101h2"), "choice", picks=["node:region:"])
    assert out[0]["choice"] == WELL and out[0]["refused"] and out[0]["errors"] == [], out
    print("[T101h] 9 choices; refused: %s; %s" % (by["node:theirs:"]["refused"], by["node:none:x"]["refused"]))


# ------------------------------------------------------------------ T101f
def test_t101f_problems():
    _need()
    base, told = dict({q["key"]: q["default"] for q in T.params_for_kit("inference") if q["id"]}, **SHORT), []

    def every(prj, cases, patches=()):
        spec = [{"name": n, "set": s, "fix": f, "stays": bool(st), "back": {k: base[k] for k in s}} for n, s, f, st in cases]
        out, lines = _node(prj, "problems", problems=spec, patches=patches)
        for (name, cfg, _f, _s), q in zip(cases, out):
            with contextlib.ExitStack() as st:
                for p in patches:
                    st.enter_context(p)
                p = [x for x in PO.problems(prj, SUBJ, cfg) + PO.problems(prj, WELL, cfg) if x["name"] == name][0]
            assert (q["line"], q["what"]) == (p["line"], p["what"]) and q["id"] == "%s:%s" % (name, p["key"] or "") and q["why"], (q, p)
            assert q["severity"] == ("refuse" if p["severity"] == "refuse" else "advice"), q
        told.extend(ln.split(": ", 1)[1] for ln in lines)
    prj = _done("t101f")
    _write(prj, "node:" + N.resolve(prj, WELL)["id"], "sample", {"draw_beats_best": True, "J_max_draw": 9.0, "J_best": 2.0})
    s = PO.read(prj, WELL, "sample")["summary"]
    every(prj, [("More conditioning draws than draws", {PO.K_N: s["S"] + 1}, 0, False),
                ("The draws cannot be used yet", {}, 0, True), ("A draw is better than the best vector", {}, 1, True),
                ("Processing differs from the model", {}, None, True)])
    tight = _done("t101f1")
    with mock.patch.object(TP.Cheap, "SD", 0.05):
        _runs(tight, NODE_STEPS)
    every(tight, [("The grid is too coarse", {}, 0, True)])
    flagged = _done("t101f2")
    _write(flagged, SUBJ, "gate", {"verdict": "above"})
    o, _g = _node(flagged, "values")
    assert ["advice", "Many windows are flagged"] == [q for q in o["problems"] if q[1].startswith("Many")][0][:2] and o["state"]["marginals"][2] == "flag", o["problems"]
    lacks = _bare("t101f3")
    every(lacks, [(PO.NAME_NO_LOCAL, {}, None, True), ("Node", {}, None, True)])
    print("[T101f] %s" % "; ".join(told))


# ------------------------------------------------------------------ T101g
# the refusals that Chrome writes in its console: the kept parts of a node, asked while its recording's draws are stale
EXPECTED = [{"status": 400, "path": "/api/call/posteriors/parts$", "why": "asked while what the parts rest on is stale"}]


def test_t101g_browser():
    _need()
    if not TW._chrome():
        raise unittest.SkipTest("no Chrome or Chromium found (set SBITOOL_CHROME)")
    if not TW._puppeteer_dir():
        raise unittest.SkipTest("puppeteer-core not found (SBITOOL_WEB_NODE_MODULES)")
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    prj, work = _bare("t101g"), _tmpdir("browser")
    _evaluation(prj)
    shots = os.environ.get("SBITOOL_PAGE_KEEP") or os.path.join(work, "shots")
    for d in (shots, os.path.join(work, "profile")):
        os.makedirs(d, exist_ok=True)
    audit = os.path.join(_REPO, "docs", "tool", "prototype", "render", "audit.js")
    slow = TP.Cheap.logq_windows

    def paced(self, U):                             # so that a run can be cancelled between two of its parts
        time.sleep(0.0004)
        return slow(self, U)
    models = PO._models

    # the stand-in density for the node's steps; the recording's keep the tests' networks (`cheap` patches them away)
    with mock.patch.multiple(TP.PS, NodeDensity=TP.Cheap, GROUP=2), mock.patch.object(PO, "_models", models), \
            mock.patch.object(TP.Cheap, "logq_windows", paced), mock.patch.object(S, "B64_MAX", 1000):
        app = S.create_app({}, TOKEN, project=prj)
        server, base = S.serve(app, "127.0.0.1", 0)
        th = threading.Thread(target=server.serve_forever)
        th.start()
        cfg = {"base": base, "token": TOKEN, "outdir": shots, "out": os.path.join(shots, "observed.json"), "chrome": TW._chrome(),
               "userDataDir": os.path.join(work, "profile"), "puppeteerDir": TW._puppeteer_dir(), "subject": SUBJ, "well": WELL,
               "id": "node:" + N.resolve(prj, WELL)["id"], "local": True, "expected": EXPECTED, "audit": audit if os.path.isfile(audit) else None}
        path = os.path.join(work, "config.json")
        with open(path, "w") as f:
            json.dump(cfg, f)
        try:
            r = subprocess.run(TW._heavy([shutil.which("node"), os.path.join(TESTS, "posteriors_check.mjs"), path]),
                               capture_output=True, text=True, timeout=None if os.environ.get("SBITOOL_TEST_LOCK") else BROWSER_TIMEOUT_S)
        finally:
            app.extensions["sbitool"].desk.stop()
            server.shutdown()
            server.server_close()
            th.join(30)
    assert os.path.exists(cfg["out"]), "the driver wrote nothing: %s" % r.stderr[-3000:]
    with open(cfg["out"]) as f:
        obs = json.load(f)
    assert r.returncode == 0 and "error" not in obs, "%s\nconsole: %s\n%s" % (obs.get("error"), obs["console"][-8:], obs.get("appErrors"))
    s = obs["steps"]
    # nothing has run: the node waits for this recording's own draws, and the host's rule keeps Run off (reported)
    b = s["bare"]
    assert b["errors"] == [] and b["digests"] == {} and b["marks"] == 0 and b["T"] == b["T"] > 0 and b["choice"] == WELL, b
    assert ["refuse", "Node", SUBJ + ": Posterior draws not run"] in b["problems"] and b["runOff"] is True and b["localWhy"] is None, b["problems"]
    assert b["ppc"].startswith("Not available yet") and "Not available yet" in s["ppc"], b["ppc"]
    # what the page showed after its run against the engine: the records that no later step of the driver replaced are read
    # again (the digests say that they are the same); the conditionals, replaced since, are computed again from the same draws
    g, rec = s["ran"], {k: PO.read(prj, WELL if k in NODE_STEPS else SUBJ, k) for k in ORDER}
    kept = [k for k in ORDER if R.digest(prj, "posteriors", cfg["id"] if k in NODE_STEPS else SUBJ, k) == g["digests"][k]]
    assert set(kept) >= set(REC_STEPS) | {"node", "sample", "structure"} and "cond" not in kept, kept
    _set(prj, {PO.K_POINT: "best", PO.K_N: SHORT[PO.K_N]})
    T.reset(prj, "inference.span.end_s")
    _runs(prj, ("cond", "ccorr"))
    rec.update({k: PO.read(prj, WELL, k) for k in ("cond", "ccorr")})
    A, n = {k: v["arrays"] for k, v in rec.items()}, rec["windows"]["summary"]["n"]
    assert set(g["digests"]) == set(ORDER) and g["marks"] == n and g["used"] == "%d windows of %d" % (n, n), g
    assert g["x0"] == A["windows"]["x"][0].tolist() and [q[1:] for q in g["gate"]] == [list(q) for q in zip(
        A["gate"]["gate_T"].tolist(), A["gate"]["gate_p"].tolist(), A["gate"]["gate_flag"].tolist())]
    assert (g["median"], g["r01"], g["best"], g["rc"]) == (A["structure"]["q50"].tolist(), A["structure"]["r"][0, 1], A["node"]["best_u"].tolist(), A["ccorr"]["Rc"][0, 1])
    assert g["h01"] == A["structure"]["pair_hist"][0].T.tolist() and g["two"] == A["cond"]["two"][0][3].tolist() and g["point"] == ["best", None]
    assert "Of A1:" in g["marginals"] and "cannot be used yet" in g["says"] and "parameters of A1 shown" in s["pairs"] and "at the best vector" in s["cond"] and "5 conditioning draws" in s["ccorr"], g["says"]
    assert "windows stay within the band" in s["local"], s["local"]
    # the estimate: a line, no record, the other steps' lines untouched
    c = s["cost"]
    assert c["value"]["problem"] is None and c["value"]["value"]["seconds"] > 0 and "Expected on this computer: about" in c["line"] and "Expected" not in c["other"], c
    assert c["done"].startswith("Nothing is left to compute.") and c["digests"] == g["digests"], c
    # the node's choice
    q = s["region"]
    assert (q["choice"], q["note"], q["level"], q["nodes"]) == ("node:region:%s:0" % SUBJ, "of S1 of A1", "region", 2) and set(q["digests"]) == set(REC_STEPS), q
    assert all(q["states"][k] == "not_run" for k in NODE_STEPS) and all(q["states"][k] == "done" for k in ("windows", "draws", "gate", "summaries")), q["states"]
    q = s["regionRan"]
    nid = "node:region:%s:1" % SUBJ
    assert "Of S2 of A1:" in q["marginals"] and q["median"] == PO.read(prj, nid, "structure")["arrays"]["q50"].tolist() != g["median"] and q["used"] == "2 windows of 2", q
    assert s["selected"] == nid and s["window"]["note"] == "of window 2 of S1 of A1", "a click on a window chose the node"
    assert s["back"]["digests"] == g["digests"] and s["back"]["median"] == g["median"] and all(s["back"]["states"][k] == "done" for k in NODE_STEPS)
    assert s["reloaded"]["digests"] == g["digests"] and s["reloaded"]["choice"] == WELL and s["reloaded"]["rc"] == g["rc"]
    assert s["draw"]["point"] == ["draw", 3] and s["draw"]["digests"]["sample"] == g["digests"]["sample"] and s["draw"]["digests"]["cond"] != g["digests"]["cond"]
    p = s["parts"]
    assert 0 < p["parts"]["done"] < 40 and p["line"].startswith("%d of 40 parts are kept" % p["parts"]["done"]), p
    assert s["span"]["span_a"] == 0 and 0 < s["span"]["span_b"] < g["T"], s["span"]
    x = s["picture"]
    assert {q["id"] for q in x["panels"]} >= {"misspec", "windows"} and x["missing"] == [] and set(x["sent"]) == {"misspec", "windows", "pairs", "cond"}, x
    assert all(v["w"] == 1920 and v["bytes"] > 5000 for v in x["sent"].values()), x["sent"]
    bad = [(v["name"], f) for v in s["looks"] for f in v["findings"] or [] if f["severity"] in ("high", "medium")]
    assert len(s["looks"]) == 24 and not bad, bad[:6]
    away = {q["url"] for q in obs["requests"] if not q["url"].startswith((base, "data:", "blob:"))}
    assert not away, away
    assert obs["unexpected"]["errors"] == [] and obs["appErrors"] == [], (obs["unexpected"]["errors"][:5], obs["appErrors"])
    t = s["times"]
    print("[T101g] %d pictures; drawing time at 900 x 520 on synthetic values (%d parameters, %d windows, a grid of %d), first and median of the next 3 [ms]: %s" % (
        len(obs["shots"]), t["p"], t["windows"], t["grid"], {k: [round(q) for q in v] for k, v in t["ms"].items()}))


CHECKS = [(k, v) for k, v in list(globals().items()) if k.startswith("test_t101")]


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
        for d in _TMP:
            shutil.rmtree(d, ignore_errors=True)
        TP._cleanup()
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
