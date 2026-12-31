"""Smoke test of the Posteriors page (specs/SPEC.md block 101, checks T101*; section "Blocks 98 to 102", 0.5; block G4: the
two views, Settings and Results).

    test_t101a_build      the built page is what its sources give, holds none of the frame's data, generators or example
    test_t101b_frame      the frame's data, page and check run again: ALL PASS
    test_t101c_contract   steps, needs and names are the engine's, the rows the configuration's; no error of the host
    test_t101d_adapter    every value on the page equals its record bit for bit, on three forms of transport; pairs in both
                          orders; a node of one window; an unresolved pair; draws not usable; a gate without a band
    test_t101e_panels     every panel in the four layers, step by step from an empty project, and with each array away
    test_t101h_choice     every level's node: chosen, its records on the page, a node that is gone or refused
    test_t101f_problems   the engine's problems with the layout's fixes, each taken
    test_t101i_regions    a subregion left out of ONE recording, from the frame's tools to the file, the run and the record; the
                          time shown as the span; every subregion left out; the probe with and without Detection's record; a
                          record made before block E2
    test_t101j_kit        the kit's own checks (the seam, what pages need, the two views) on the page with its adapter's values
    test_t101k_cluster    the stage Evaluation written as a job, run by the job's own command, loaded; the predictive check refused
                          on both routes
    test_t101l_first      a project in which nothing has run, Processing's Detection neither: the first stage runs from its button
                          and is then done, and Evaluation can run
    test_t101o_set        three regions chosen: every averaged value the engine's, the marginals' means numpy's from the three
                          records; one node; a pair withheld on the common grid; a reload with the set; none chosen
    test_t101p_member     one of three regions put out of date: no average, the stage run again computes that one alone
    test_t101q_set_job    the job of a set of regions, written, run by its own command, loaded
    test_t101r_set_browser  headless Chrome: three regions ticked, run ('S2, 2 of 3' while it runs), averaged, one shown, a
                          reload, one of them out of date and run again
    test_t101m_reload     what was looked at stays so across a reload
    test_t101n_later      a stretch after the present span's end taken as the span
    test_t101g_browser    headless Chrome, the real server, a real project (the suites' small case): Settings and Results, stage
                          by stage

The project is test_smoke_tool_posteriors.ctx()'s: two recordings of 2 subregions x 2 windows, p = 10, the tests' real
networks; its short settings are in the project's configuration. The node's steps run on that suite's stand-in density.
Run: python3 -m sbitool.tests.test_smoke_tool_page_posteriors [check ...]   (the browser under /tmp/heavy.lock with
SBITOOL_TEST_LOCK, as the other suites; SBITOOL_PAGE_KEEP keeps the pictures). ASCII, LF."""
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
import types
import unittest
from unittest import mock

_REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np  # noqa: E402

from sbitool import jobs as J  # noqa: E402
from sbitool import nodes as N  # noqa: E402
from sbitool import panels as PN  # noqa: E402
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
BROWSER_TIMEOUT_S = 1800
PAGE_STEPS = ("windows", "gate", "draws", "summaries", "local", "node", "sample", "structure", "cond", "ccorr", "ppc")   # the frame's order
_TMP, _DONE = [], {}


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
    # this recording's list, declared (the host would find it by its row's kind and its equal id: no behaviour differs without it)
    assert "perRecording: { left_out_here: '%s' }" % PO.K_LEFT_OUT in text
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
    assert n == [35, 30] and "view-example" not in kept and "culture" not in kept and "example" not in kept, (n, kept)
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
    assert tuple(s["id"] for s in o["steps"]) == PAGE_STEPS and set(PAGE_STEPS) == {s.id for s in PO.STEPS}
    for s in PO.STEPS:
        needs = [n for lay, n in s.needs if lay == "posteriors"]
        # the engine sees the members' draws through the node's inputs, and asks `cond` for the node's draws only when its point
        # is one of them; the page says both as needs (SPEC, blocks 101 and V3)
        needs = {"node": ["draws"], "cond": ["node", "sample"]}.get(s.id, needs)
        assert (page[s.id]["name"], page[s.id]["needs"]) == (s.name, needs), page[s.id]
    rows, listed = {q["key"]: q["id"] for q in T.params_for_kit("inference")}, {q["key"]: q["id"] for q in o["rows"]}
    assert {k: v for k, v in rows.items() if v} == listed and len(listed) == 18, (rows, listed)
    # every row has its control (the host names a row without one by its key); left_out_here is this recording's list
    assert not [q for q in o["rows"] if q["name"] == q["key"]] and listed[PO.K_LEFT_OUT] == "left_out_here", o["rows"]
    man, d = TP.ctx().b.manifest, o["data"]
    assert [(p["name"], p["range"]) for p in d["model"]["parameters"]] == list(zip(
        man["parameters"]["names"], man["parameters"]["bounds"])) and len(d["model"]["parameters"]) == P_
    assert (d["M"], d["W"], d["n_sub"], d["batch_rows"]) == (man["M"], man["W"], man["extraction"]["n_subsets"], man["sample"]["batch_rows"])
    assert d["gate"] == {k: man["gate"][k] for k in ("alpha", "n_null", "n_rank", "level")}, d["gate"]
    assert [q["id"] for q in d["subjects"]] == [SUBJ, OTHER] and o["T"] == d["T"] == TP.PO.read(
        TP.ctx().prj, SUBJ, "windows")["summary"]["T_rec"], (o["T"], d["T"])
    # nothing has run: the local calibration says what it lacks, the predictive check that it is not built
    assert "Held-out" in d["localWhy"] and "not run" in d["localWhy"] and page["local"]["unavailable"] == d["localWhy"], page["local"]
    assert d["probe"] is None and o["held"]["t"].startswith("Not available yet"), (d["probe"], o["held"])
    assert page["ppc"]["unavailable"].startswith("Not available yet") and not [s for s in ORDER if s != "local" and page[s]["unavailable"]]
    _evaluation(prj)
    o, _g = _node(prj, "values")
    assert o["data"]["localWhy"] is None and o["choice"] == WELL and o["answers"][0] == WELL and o["errors"] == []
    print("[T101c] 11 steps, 18 rows, no error of the host")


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
    assert v["subregions"] == [{"index": q["index"], "center": q["center"], "members": q["members"], "state": q["state"],
                                "n": q["n_windows"]} for q in s["subregions"]] and (v["nSpan"], v["excluded"]) == (s["n_span"], s["excluded"]), v["subregions"]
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
    assert [c[k] for k in ("point", "draw", "G", "nBad", "nPairs", "gridNeeded", "exceeds", "usable", "mixed", "reasons")] == [
        s[k] for k in ("point", "draw", "G", "n_unresolved", "n_pairs", "grid_needed", "grid_exceeds", "draws_usable", "mixed", "reasons")]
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
    assert np.array_equal(got, want, equal_nan=True) and [v[k] for k in ("N", "unresolved", "usable", "mixed", "reasons")] == [
        s[k] for k in ("N", "unresolved_share", "draws_usable", "mixed", "reasons")]
    return M


def _marks(o, cond, ccorr, reasons=()):
    """The mark of draws that do not mix, on the pictures of the conditionals and of their correlations: in the legend, in the
    status and first in the information, with every reason of the engine; or on neither."""
    for p, on in (("cond", cond), ("ccorr", ccorr)):
        status, info = o["state"][p][2:4], o["state"][p][4][0]
        assert ("draws do not mix" in o["legends"][p]) is on and info.startswith("The node\u2019s draws do not mix") is on, (p, o["legends"][p], info)
        assert (status[0] == "flag" and status[1].startswith("The draws cannot be used yet")) is on, (p, status)
        assert not on or all(q in info for q in reasons), (p, reasons, info)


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
    _marks(o, False, True)          # the best candidate is no draw: the engine gives no mark there
    told.append("the well")
    # the conditionals at a draw of that sample: they are there, and the engine's mark with its own sentence is on both pictures
    atdraw = _done("t101d5")
    _set(atdraw, {PO.K_POINT: "draw"})
    _runs(atdraw, ("cond",))
    o, _g = _node(atdraw, "values")
    M = _same_values(atdraw, o)
    assert M["cond"]["draws_usable"] is M["ccorr"]["draws_usable"] is False and M["cond"]["draw"] == o["results"]["cond"]["draw"]
    _marks(o, True, True, M["sample"]["reasons"])
    told.append("a draw that is not usable")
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
    _marks(o, False, False)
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
NEEDS = {"subs": ("windows",), "strip": ("windows",), "misspec": ("gate", "windows"), "marginals": ("structure",), "pairs": ("structure",), "corr": ("structure",), "cond": ("cond",), "ccorr": ("ccorr",),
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
    every(prj, [("The conditioning point may not be typical", {PO.K_POINT: "draw"}, 0, False)])
    tight = _done("t101f1")
    with mock.patch.object(TP.Cheap, "SD", 0.05):
        _runs(tight, NODE_STEPS)
    every(tight, [("The grid is too coarse", {}, 0, True)])
    flagged = _done("t101f2")
    _write(flagged, SUBJ, "gate", {"verdict": "above"})
    o, _g = _node(flagged, "values")
    assert ["advice", "Many windows are flagged"] == [q for q in o["problems"] if q[1].startswith("Many")][0][:2] and o["state"]["marginals"][2] == "flag", o["problems"]
    # a centre left out that is the centre of no subregion any more: the advice, and the button that removes it alone
    gone = _done("t101f4")
    c0 = PO.read(gone, SUBJ, "windows")["summary"]["subregions"][0]["center"]
    T.set_value(gone, PO.K_LEFT_OUT, {SUBJ: [c0, 77]})
    PO.run(gone, SUBJ, "windows")
    want, = [q for q in PO.problems(gone, SUBJ) if q["key"] == PO.K_LEFT_OUT]
    out, lines = _node(gone, "problems", problems=[{"name": want["name"], "set": {}, "fix": 0, "stays": False, "back": {}}])
    assert (out[0]["line"], out[0]["what"], out[0]["severity"]) == (want["line"], want["what"], "advice") and "77" in want["line"], out
    assert T.stored(gone)[PO.K_LEFT_OUT] == {SUBJ: [c0]}, T.stored(gone)
    told.append(lines[0].split(": ", 1)[1])
    lacks = _bare("t101f3")
    every(lacks, [(PO.NAME_NO_LOCAL, {}, None, True), ("Node", {}, None, True)])
    print("[T101f] %s" % "; ".join(told))


# ------------------------------------------------------------------ T101i
def _utc_ms(record):
    t = datetime.datetime.strptime(record["timing"]["finished_utc"], "%Y-%m-%dT%H:%M:%SZ")
    return int(t.replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)


def _ids(probe):
    return {q["id"]: [q["row"], q["col"]] for q in probe["list"]}


def _recording(prj, subject):
    """The recording of a subject, opened as the session opens it."""
    e = N.recordings(prj)[subject]
    from sbitool import session
    return session.Session(TP.ctx().model, e["path"], e["adapter"], e["options"])._recording


def _again(prj, without, **more):
    """The record `windows` written again, its summary without the fields `without` and with `more`."""
    r = R.read(prj, "posteriors", SUBJ, "windows")
    summary = dict({k: x for k, x in r["summary"].items() if k not in without}, **more)
    R.write(prj, "posteriors", SUBJ, "windows", r["arrays"], summary, r["params"], r["inputs"], r["needs"], "local", r["timing"])


def test_t101i_regions():
    """Blocks E2 and G4: the regions and the windows that are fed, and what is left out of ONE recording."""
    _need()
    prj, key = _done("t101i"), PO.K_LEFT_OUT
    s0 = PO.read(prj, SUBJ, "windows")["summary"]
    cen = [q["center"] for q in s0["subregions"]]
    T.set_value(prj, key, {OTHER: [cen[0]]})
    PO.run(prj, OTHER, "windows")
    before = {s: PO.read(prj, SUBJ, s) for s in REC_STEPS}
    o, lines = _node(prj, "own", other=OTHER, leave=1)
    ids = {q["key"]: q["id"] for q in T.params_for_kit("inference")}
    for s, rec in before.items():       # computed with: the record's own values, place and end
        want = {ids[k]: v for k, v in rec["params"].items() if ids.get(k) and v is not None}
        assert (o["ran"][s]["at"], o["ran"][s]["route"]) == (_utc_ms(rec), "local") and {k: o["ran"][s]["params"][k] for k in want} == want, (s, o["ran"][s], want)
    # the tool writes the list of centres of this recording alone; what rests on the windows is out of date
    assert o["file1"] == {OTHER: [cen[0]], SUBJ: [cen[1]]}, o["file1"]
    assert all(o["states1"][k] == "stale" for k in REC_STEPS) and o["bar"][0] == "1 setting changed", (o["states1"], o["bar"])
    # run again: the engine's record, on the panels
    rec = PO.read(prj, SUBJ, "windows")
    s, w = rec["summary"], rec["arrays"]
    assert o["ranSteps"] == ["windows"] and o["fail"] == {} and o["regions"] == [[q["index"], q["center"], q["state"], q["n_windows"]] for q in s["subregions"]]
    assert [q[2] for q in o["regions"]] == ["fed", "left_out"] and o["windows"] == ["%d-%d" % q for q in zip(w["subregion"].tolist(), w["window_idx"].tolist())]
    assert (o["nSpan"], o["strip"]["count"]) == (s["n_span"], "%d of %d windows" % (s["n"], s["n_span"])) and s["n"] < s["n_span"], o["strip"]
    assert o["subs"]["info"][0].startswith("1 of 2 subregions are fed: S1. Left out of the posterior: S2.") and "1 left out" in o["subs"]["legend"], o["subs"]
    # the other recording's own list: its tool empties it, the first one's stays
    q = o["other"]
    assert (q["list"], q["after"], q["center"], q["states"]["windows"]) == ([cen[0]], [], cen[0], "done"), q
    theirs = PN.grid(_recording(prj, OTHER))["cell"]
    assert _ids(q["probe"]) == {e: theirs[e] for e in _ids(q["probe"])} and set(_ids(q["probe"])) >= {
        e for x in PO.read(prj, OTHER, "windows")["summary"]["subregions"] for e in x["members"]}, q["probe"]
    assert _ids(o["backProbe"]) == {int(e): list(x) for e, x in PN.grid(_recording(prj, SUBJ))["cell"].items()}, o["backProbe"]
    assert o["file2"].get(SUBJ) == [cen[1]] == o["back"] and not o["file2"].get(OTHER), o["file2"]
    assert not (o["file3"] or {}).get(SUBJ), o["file3"]
    # discarded in Processing and excluded electrodes: Processing's, in the record and on the page; the index is that of before
    disc = _done("t101i1")
    T.set_value(disc, PO.K_DISCARDED, {SUBJ: [cen[0]]})
    PO.run(disc, SUBJ, "windows")
    v, _g = _node(disc, "values")
    W = v["results"]["windows"]
    assert [x["state"] for x in W["subregions"]] == ["discarded", "fed"] and {x["c"] for x in W["win"]} == {1} and "1 discarded in Processing" in v["legends"]["subs"], v["legends"]
    # the probe, three ways, each panels.grid's: of the record; of a record made before block E7 without Detection's (the file's own
    # grid, on the electrodes that the record names); of such a record with Detection's
    grid = PN.grid(_recording(prj, SUBJ))
    every = {int(e): list(c) for e, c in grid["cell"].items()}
    known = sorted({e for x in s0["subregions"] for e in x["members"]} | set(s0["excluded"]))
    assert set(known) < set(every), "no electrode outside the subregions: the three ways are not told apart"
    P = v["data"]["probe"]
    assert _ids(P) == every and (P["rows"], P["cols"]) == (grid["rows"], grid["cols"]) and v["data"]["probeWhy"] is None, (P, grid)
    assert v["state"]["subs"][0] and sorted(v["hits"]["subs"]) == sorted("e%d" % e for e in every), v["hits"]["subs"]
    _again(disc, ("probe", "probe_why_none"))
    v, _g = _node(disc, "values")
    P = v["data"]["probe"]
    assert _ids(P) == {e: every[e] for e in known} and P["cols"] == grid["cols"] and P["rows"] == 1 + max(every[e][0] for e in known), (P, grid)
    assert v["state"]["subs"][0] and sorted(v["hits"]["subs"]) == sorted("e%d" % e for e in known), v["hits"]["subs"]
    from sbitool import processing as PR
    for step in ("filt", "ref", "det"):
        PR.run(disc, SUBJ, step)
    v, _g = _node(disc, "values")
    P = v["data"]["probe"]
    assert _ids(P) == every and (P["rows"], P["cols"]) == (grid["rows"], grid["cols"]), (P, grid)
    # no place on a grid: the record says why, and that is what the page holds, also beside a record of Detection
    _again(disc, (), probe=None, probe_why_none="its positions are not a lattice")
    v, _g = _node(disc, "values")
    assert (v["data"]["probe"], v["data"]["probeWhy"]) == (None, "its positions are not a lattice") and not v["state"]["subs"][0] and "the probe" in v["state"]["subs"][1] and v["state"]["strip"][0], v["state"]["subs"]
    # a record of before block E2: no state, no count of the span: the two panels are empty and say what is missing
    old = _done("t101i2")
    _again(old, ("n_span", "excluded", "probe", "probe_why_none"), subregions=[{k: x[k] for k in ("index", "center", "members")} for x in s0["subregions"]])
    v, _g = _node(old, "values")
    assert all(not v["state"][p][0] and "the subregions" in v["state"][p][1] for p in ("subs", "strip")) and v["state"]["window1"][0], v["state"]
    # the time shown as the span: both ends in the file
    span = _done("t101i3")
    v, _g = _node(span, "span")
    assert v["file"] == [None if v["a"] == 0 and v["file"][0] is None else 0, v["b"]] and abs(v["b"] - (v["tw"] + 0.01)) <= 0.005 and v["again"], v
    assert v["states"]["windows"] == v["states"]["draws"] == "stale", v["states"]
    # a tool's write that the server refuses (here by a value put in its way): the last list back, a notice in Results until closed
    noted, put = _done("t101i6"), T.set_value

    def refuses(prj_, k, v, *a, **kw):
        return put(prj_, k, {SUBJ: [-1]} if k == key and isinstance(v, dict) else [-1] if k == key else v, *a, **kw)
    v, _g = _node(noted, "notice", patches=(mock.patch.object(T, "set_value", refuses),))
    assert (v["at"], v["back"]) == ([cen[0]], []) and not (v["file"] or {}).get(SUBJ) and v["shown"] and v["go"] == "Close" and v["closed"] and v["phase"] == "results" and v["text"].startswith("Configuration: ") and key in v["text"], v
    # nothing left: foreseen, at the stage Regions and windows alone, with the engine's words; its fix puts the subregions back
    none = _done("t101i4")
    v, _g = _node(none, "empty")
    want, = [q for q in PO.problems(none, SUBJ, {key: {SUBJ: cen}}) if q["name"] == "No subregion is left"]
    assert v["problem"] == {"line": want["line"], "what": want["what"], "step": "windows", "cause": "left_out_here", "severity": "refuse"} and want["key"] == key, (v["problem"], want)
    assert v["at"]["win"] == ["No subregion is left"] and all("No subregion is left" not in v["at"][g] for g in ("eval", "node", "ppc")), v["at"]
    assert v["why"].startswith("A problem prevents the run") and v["ran"] is False and v["after"][:2] == [0, "done"] and not (v["after"][2] or {}).get(SUBJ), v
    # where no record tells the partition the run answers, in the same words
    blind = _bare("t101i5")
    T.set_value(blind, key, {SUBJ: cen})
    v, _g = _node(blind, "refused")
    assert want["line"] in json.dumps(v["fail"]) and not v["has"], v
    print("[T101i] %s; every subregion left out: foreseen (%s)" % ("; ".join(ln.split("posteriors/", 1)[1] for ln in lines), want["line"]))


# ------------------------------------------------------------------ T101j
def test_t101j_kit():
    """The kit's own checks of the seam and of the two views on the real page, with its adapter's values."""
    _need()
    prj = _regions("t101j")
    with TP.three(), TP.cheap(), TP._means_differ():
        rec, _g = _node(prj, "record", specs=REGIONS3)
    d = _tmpdir("kit")
    with open(os.path.join(d, "recorded.json"), "w") as f:
        json.dump(rec, f)
    r = subprocess.run(TW._heavy([shutil.which("node"), os.path.join(TESTS, "posteriors_kit_check.mjs"), PAGE, f.name, KIT_CHECK]),
                       capture_output=True, text=True)
    m = re.search(r"host (\d+), pageNeeds (\d+), views (\d+)\nALL PASS (\d+) of \4 checks", r.stdout)
    assert r.returncode == 0 and m and int(m.group(3)) > 500, r.stdout[-3000:] + r.stderr[-2000:]
    print("[T101j] %s" % m.group(0).replace("\n", "; "))


# ------------------------------------------------------------------ T101k
def _cluster(prj, hold):
    """The project's cluster (this computer's folders) and what stands in for it: once the page has written the folder of a job
    into hold/job, every task of it is run by the job's own command, then hold/job-done says so. (thread, what was run)."""
    c, said = TP.ctx(), []
    J.save_cluster(prj, {
        "schema": J.CLUSTER_SCHEMA, "name": "here", "sbi_dir": _REPO, "sbix_dir": os.environ["SBIX_CLONE"], "env": "sbi_env",
        "queue": "q", "max_running": 2, "roadmap_stage": None,
        "resources": {k: {"ncpus": 2, "mem": "4gb", "walltime": "01:00:00", "rounds": 1} for k in J.KINDS},
        "paths": {"model": c.model, "simulations": {}, "recordings": {"b": c.data}}})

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
                r = subprocess.run([sys.executable, "-m", "sbitool", "steps", "task", "--job", folder, "--stage", st["name"], "--task", str(k)],
                                   cwd=_REPO, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
                said.append((st["name"], r.returncode, (r.stdout + r.stderr)[-1500:]))
        said.append(plan)
        with open(os.path.join(hold, "job-done"), "w"):
            pass
    t = threading.Thread(target=run)
    t.start()
    return t, said


def test_t101k_cluster():
    """One stage for the cluster through the page's host and the real server: written, every task of it run by the job's own
    command, loaded; and the predictive check, held: refused on both routes, said by its stage, with no error."""
    _need()
    if not os.environ.get("SBIX_CLONE"):
        raise unittest.SkipTest("SBIX_CLONE is not set")
    prj, hold, steps = _bare("t101k"), _tmpdir("cluster"), ["gate", "draws", "summaries"]
    _runs(prj, ("windows",))
    t, said = _cluster(prj, hold)
    try:
        o, lines = _node(prj, "cluster", steps=steps, hold=hold)
    finally:
        with open(os.path.join(hold, "stop"), "w"):
            pass
        t.join(300)
    plan = said[-1]
    assert [x[1] for x in said[:-1]] == [0] * (len(said) - 1) and len(said) > 1, said[:-1]
    assert (plan["layout"], sorted(plan["steps"]), plan["id"]) == ("posteriors", sorted(steps), o["job"]["id"]), plan
    assert all(o["states"][k] == "done" for k in ["windows"] + steps) and set(o["has"]) == {"windows", *steps} and o["line"] == "", o
    for k in ["windows"] + steps:
        rec = PO.read(prj, SUBJ, k)
        assert o["ran"][k] == [rec["route"], _utc_ms(rec)] and rec["route"] == ("local" if k == "windows" else "hpc"), (k, o["ran"][k])
    # held: the engine's refusal on this computer and for a job; the page's stage says it and offers no run
    for go in (lambda: PO.run(prj, SUBJ, "ppc"), lambda: PO.job_plan(prj, SUBJ, "ppc")):
        try:
            go()
            raise AssertionError("the predictive check was accepted")
        except PO.PosteriorsRefused as exc:
            assert "not available yet on either route" in exc.line, exc.line
    v, _g = _node(prj, "values")
    assert v["errors"] == [] and v["held"]["t"].startswith("Not available yet") and not v["state"]["ppc"][0] and v["state"]["ppc"][1].startswith("Not available yet"), (v["held"], v["state"]["ppc"])
    print("[T101k] %s: %d tasks; %s" % (lines[0], len(said) - 1, v["held"]["t"]))


# ------------------------------------------------------------------ T101l
def test_t101l_first():
    _need()
    o, lines = _node(_bare("t101l"), "first")
    assert o["stale"] is False and o["stage"].startswith("Computed") and not o["next"], o
    print("[T101l] %s" % lines[0])


# ------------------------------------------------------------------ T101o, T101p, T101q: several nodes of a level (block G4c)
HEARD_S = 10.0                                      # [s] the longest wait of T101r's stand-in for the driver
REGIONS3 = ["node:region:%s:%d" % (SUBJ, j) for j in range(3)]


def _spec_set(specs=REGIONS3):
    return {"level": "region", "names": [q[len("node:region:"):] for q in specs]}


def _regions(tag, steps=NODE_STEPS):
    """A project whose recording has three subregions (`TP.three`, to be entered by the caller beside `TP._means_differ`), the
    steps of the set of its three regions done on the stand-in density, the conditionals at a draw."""
    if "three" not in _DONE:
        prj = _bare("t101o")
        _set(prj, {PO.K_POINT: "draw", PO.K_KEEP: 100})
        with TP.three():
            _runs(prj, ("windows",))
        _evaluation(prj)
        _runs(prj, ("draws", "gate", "summaries", "local"))
        _DONE["three"] = prj
    prj = TP.clone_of(_DONE["three"], tag)
    with TP.three(), TP.cheap(), TP._means_differ():
        for s in steps:
            PO.run(prj, _spec_set(), s)
    return prj


def _same_average(prj, specs, o):
    """What the layout is given for the average, against the engine's `average` read here, bit for bit; and the marginals
    against numpy's mean of the three records."""
    A = {s: PO.read(prj, _spec_set(specs), s)["average"] for s in NODE_STEPS}
    recs = {s: [PO.read(prj, q, s)["arrays"] for q in specs] for s in NODE_STEPS}
    V, K = o["average"], len(specs)
    for s in NODE_STEPS:
        bad = A[s]["not_mixed"]["names"] if A[s]["not_mixed"] else []
        assert V[s]["avg"] is True and V[s]["nodes"] == list(specs) and [q[len("node:region:"):] for q in V[s]["unmixed"]] == bad, V[s]["unmixed"]
    q, v = A["structure"]["results"], V["structure"]
    f = np.stack([a["counts"] * a["counts"].shape[1] / a["counts"].sum(axis=1, keepdims=True) for a in recs["structure"]])
    _bits(v["hist"], f.mean(axis=0), "the mean of the three records' marginals")
    for k, name, where in (("mean", "", 0), ("min", "_lo", 0), ("max", "_hi", 0)):
        _bits(v["hist" + name], q["marginals"][k], "marginals " + k)
        _bits(v["mix"]["hist" + name], q["mix_marginals"][k], "mix " + k)
        _bits(v["r" + name], q["r"][k], "r " + k)
        for n in ("q05", "q50", "q95", "sd", "contraction"):
            _bits(v["S" + name][n], q[n][k], n + " " + k)
    _bits(v["r_sd"], q["r"]["sd"], "r sd")
    _bits(v["lim"], q["pairs"]["lim"], "the pairs' common limits")
    assert v["order"] == A["structure"]["order_contraction"].tolist() and v["aoe"] == A["structure"]["order_angular"].tolist()
    c, w = A["cond"]["results"], V["cond"]
    for k, name in (("knots", "grid"), ("mean", "one"), ("min", "one_lo"), ("max", "one_hi")):
        for a in range(P_):
            if name == "grid" or not c["one"]["withheld"][a]:
                _bits(w[name][a], c["one"][k][a], (name, a))
    _bits(w["grid2"], c["two"]["grid"], "the common grid")
    _bits(w["us"], np.stack([a["u_star"] for a in recs["cond"]]), "the conditioning points")
    assert w["withheld"] == c["one"]["withheld"].tolist() and [int(x) for x in w["n_unresolved"]] == c["one"]["n_unresolved"].tolist()
    held, lack = c["two"]["withheld"], c["two"]["n_unresolved"]
    assert (w["nBad"], w["nOff"], w["nPairs"]) == (held.sum(), (held & (lack == 0)).sum(), P_ * (P_ - 1) // 2)
    for i, (x, y) in enumerate(zip(*np.triu_indices(P_, 1))):
        for key, turned in (("%d,%d" % (x, y), False), ("%d,%d" % (y, x), True)):
            at32 = q["pairs"]["mean"][i].astype(np.float32).astype(np.float64)         # as the server sends the tables
            _bits(v["h2"][key], at32.T if turned else at32, ("pairs", key))
            assert w["withheld2"][key] is bool(held[i]) and w["n_unresolved2"][key] == lack[i], key
            if not held[i]:
                got, want = _floats(w["two"][key]), c["two"]["mean"][i].astype(np.float32).astype(np.float64)
                assert np.array_equal(got, want.T if turned else want), ("two", key)
    worst, u = A["sample"]["worst"], V["sample"]["worst"]
    for k in ("rhat", "ess"):
        _bits(u[k]["value"], worst[k]["value"], "worst " + k)
        assert u[k]["node"] == worst[k]["node"].tolist(), k
    C, u = A["ccorr"]["results"], V["ccorr"]
    for k, name in (("mean", "R"), ("min", "R_lo"), ("max", "R_hi"), ("sd", "R_sd")):
        assert np.array_equal(_floats(u[name]), C["Rc"][k], equal_nan=True), name
    assert np.array_equal(_floats(u["lacks"]), C["Rc"]["n_missing"]) and u["unresolved"] == float(C["unresolved_share"]["mean"]) and u["N"] == SHORT[PO.K_N]
    return A


def test_t101o_set():
    _need()
    prj, names = _regions("t101o1"), [q[len("node:region:"):] for q in REGIONS3]
    # the third region's own grid of one parameter made narrow: its pairs with the others are not resolved on the common grid
    r = PO.read(prj, REGIONS3[2], "cond")
    g = r["arrays"]["grid"].copy()
    g[4] = g[4].mean() + (g[4] - g[4].mean()) * 0.05
    narrow = TP.clone_of(prj, "t101o2")
    R.write(narrow, "posteriors", "node:" + N.resolve(narrow, REGIONS3[2])["id"], "cond", dict(r["arrays"], grid=g), r["summary"], r["params"], r["inputs"], r["needs"], "local", r["timing"])
    told = []
    for p, b64 in ((prj, S.B64_MAX), (narrow, 1000)):
        with TP.three(), TP.cheap(), TP._means_differ():
            o, lines = _node(p, "set", b64, specs=REGIONS3)
            A = _same_average(p, REGIONS3, o)
        assert o["host"] == {"choice": REGIONS3, "level": "region", "refused": None} and o["row"][0] == REGIONS3 and [q[1] for q in o["row"][1]] == ["S1", "S2", "S3"], (o["host"], o["row"])
        w = A["sample"]["worst"]
        assert o["line"].startswith("3 of 3 regions computed. Largest R-hat %.3f (S%d), smallest effective sample size %d (S%d)." % (
            w["rhat"]["value"].max(), w["rhat"]["node"][w["rhat"]["value"].argmax()] + 1, w["ess"]["value"].min(), w["ess"]["node"][w["ess"]["value"].argmin()] + 1)), o["line"]
        assert o["shown"] == {"level": {"v": "region"}, "nodes": {"v": REGIONS3}} and o["stale"] is o["stale1"] is False and all(
            (o["states"][s]["state"], o["states"][s]["line"]) == ("done", "3 of 3 nodes computed") for s in NODE_STEPS), o["states"]
        q = o["avgView"]
        assert all(q[k]["drawn"] and q[k]["none"] is None for k in ("marginals", "pairs", "corr", "cond", "ccorr", "sloppy")), {k: q[k]["none"] for k in q}
        assert all(q[k]["count"].startswith("average of 3 regions") for k in ("marginals", "pairs", "corr", "cond", "ccorr", "sloppy")) and "Shown per node" in q["sloppy"]["says"], q["marginals"]["count"]
        bad = A["structure"]["not_mixed"]
        words = "draws of %d of 3 nodes do not mix: %s" % (bad["count"], ", ".join("S%d" % (names.index(n) + 1) for n in bad["names"])) if bad else None
        assert all((words is not None and any(words in x for x in q[k]["legend"])) is (bad is not None) for k in ("marginals", "pairs", "corr", "cond", "ccorr")), (words, q["corr"]["legend"])
        # the engine's Problems of the average, as advice; the withheld pairs empty, each with its reason
        want = [(x["name"], x["line"]) for s in ("structure", "cond", "ccorr") for x in A[s]["problems"].values()]
        got = [(x[0], x[1]) for x in o["problems"] if x[0] in ("Some pairs have no average", "Not resolved in every node")]
        assert sorted(got) == sorted(want) and all(x[2] == "advice" for x in o["problems"] if x[0] in dict(want)), (got, want)
        held, lack = (A["cond"]["results"]["two"][k] for k in ("withheld", "n_unresolved"))
        off = {"cell:%d,%d" % (y, x) for i, (x, y) in enumerate(zip(*np.triu_indices(P_, 1))) if held[i] and not lack[i]}
        said = {h[0] for h in o["avgAll"]["cond"]["hits"] if "not resolved on the common grid" in (h[1] or "")}
        assert {frozenset(x[5:].split(",")) for x in said} == {frozenset(x[5:].split(",")) for x in off}, (said, off)
        assert (p is prj) or any("4" in x[5:].split(",") for x in off), off
        # one node: its own record's values, read by its own subject and only then
        q = o["oneView"]
        assert all(w == [False, True] for w in o["waits"]) and all(q[k]["drawn"] and q[k]["count"].startswith("S2") for k in ("marginals", "pairs", "corr", "cond", "ccorr")), (o["waits"], q["marginals"])
        for s, keys in (("structure", (("r", "r"), ("lam", "lambda"), ("priorVar", "prior_var"))), ("cond", (("u", "u_star"), ("grid", "grid"), ("one", "one"))), ("ccorr", (("R", "Rc"),))):
            a = PO.read(p, REGIONS3[1], s)["arrays"]
            for k, name in keys:
                assert np.array_equal(_floats(o["one"][s][k]), a[name].astype(np.float64), equal_nan=True), (s, k)
        # the page opened again in the same tab: the set, what the results were made with, the states
        assert o["again"] == {"choice": REGIONS3, "level": "region", "shown": {"level": {"v": "region"}, "nodes": {"v": REGIONS3}}, "stale": False, "done": [True] * 5, "avg": True}, o["again"]
        told.append("%d pairs withheld, %d of them on the common grid; not mixed: %s" % (held.sum(), len(off), bad["count"] if bad else 0))
    with TP.three(), TP.cheap(), TP._means_differ():
        v, _g = _node(prj, "none", specs=REGIONS3)
    assert v["choice"] == [] == v["value"] and v["level"] == "region" and len(v["problems"]) == 1 and v["problems"][0][1:3] == ["refuse", "node"] and v["problems"][0][3] > 0, v
    assert v["at"]["node"] == ["No node is chosen"] and v["at"]["win"] == v["at"]["eval"] == [] and v["errors"] == [] and v["back"] == [REGIONS3[0], False, True], v
    print("[T101o] %s" % "; ".join(told))


def test_t101p_member():
    _need()
    prj = _regions("t101p")
    ids = ["node:" + N.resolve(prj, q)["id"] for q in REGIONS3]
    r = PO.read(prj, REGIONS3[1], "node")
    R.write(prj, "posteriors", ids[1], "node", r["arrays"], r["summary"], dict(r["params"], **{PO.K_CANDIDATES: 3}), r["inputs"], r["needs"], "local", r["timing"])
    before = {s: [R.digest(prj, "posteriors", i, s) for i in ids] for s in NODE_STEPS}
    with TP.three(), TP.cheap(), TP._means_differ():
        o, lines = _node(prj, "member", specs=REGIONS3)
        after = {s: PO.state(prj, _spec_set(), s) for s in NODE_STEPS}
    assert (o["state"]["state"], o["state"]["done"], o["refused"]["name"], o["refused"]["line"]) == ("stale", 2, "Not every node is computed", "2 of 3 nodes computed"), (o["state"], o["refused"])
    q = o["view"]
    assert all(not q[k]["drawn"] and "2 of 3 nodes computed" in q[k]["none"] for k in ("marginals", "pairs", "corr", "cond", "ccorr")), {k: q[k]["none"] for k in q}
    assert all(o["one"][k]["drawn"] for k in ("marginals", "pairs", "corr", "cond", "ccorr")) and o["main"] == "Run again", (o["main"], o["bar"])
    # that node alone is computed again, named in the progress; the others' records are untouched
    now = {s: [R.digest(prj, "posteriors", i, s) for i in ids] for s in NODE_STEPS}
    assert all((now[s][0], now[s][2]) == (before[s][0], before[s][2]) and now[s][1] != before[s][1] for s in NODE_STEPS), (before, now)
    assert o["fail"] == {} and o["avg"] and not o["stale"] and all(v["state"] == "done" for v in after.values()) and all(o["after"][s]["line"] == "3 of 3 nodes computed" for s in NODE_STEPS), o["after"]
    assert all(x.startswith(("S2, 2 of 3", "It starts when")) for x in o["said"]), o["said"]      # (it may be over before it is looked at: T101r reads it)
    assert o["words"] == ["S2, 2 of 3: cut", "S1, window 3, 2 of 3: cut", "batch b, 2 of 3: cut", "mine, 2 of 3: cut"], o["words"]
    print("[T101p] %s" % "; ".join(lines))


def test_t101q_set_job():
    """One step of a set of the recording's two regions, one of them done: a task for the other alone (the job's own command, the
    tests' networks), loaded; the set is then done."""
    _need()
    if not os.environ.get("SBIX_CLONE"):
        raise unittest.SkipTest("SBIX_CLONE is not set")
    prj, hold, two = _bare("t101q"), _tmpdir("cluster"), REGIONS3[:2]
    _runs(prj, ("windows", "draws"))
    PO.run(prj, two[0], "node")
    first = R.digest(prj, "posteriors", "node:" + N.resolve(prj, two[0])["id"], "node")
    t, said = _cluster(prj, hold)
    try:
        o, lines = _node(prj, "cluster", steps=["node"], hold=hold, specs=two)
    finally:
        with open(os.path.join(hold, "stop"), "w"):
            pass
        t.join(300)
    plan = said[-1]
    assert [x[1] for x in said[:-1]] == [0] * (len(said) - 1) and [x[0] for x in said[:-1]].count("node") == 1, said[:-1]
    assert (o["states"]["node"], o["lineOf"]) == ("done", "2 of 2 nodes computed") and "node" in o["has"], o
    assert R.digest(prj, "posteriors", "node:" + N.resolve(prj, two[0])["id"], "node") == first and PO.read(prj, two[1], "node")["route"] == "hpc"
    print("[T101q] %s: %d tasks" % (lines[0], len(said) - 1))


# ------------------------------------------------------------------ T101g
# the refusals that Chrome writes in its console: the kept parts of a node, asked while its recording's draws are stale
EXPECTED = [{"status": 400, "path": "/api/call/posteriors/parts$", "why": "asked while what the parts rest on is stale"},
            {"status": 400, "path": "/api/call/config/set_value$", "why": "the later span's start, refused (T101n); counted in T101g"}]


def test_t101g_browser():
    _need()
    if not TW._chrome():
        raise unittest.SkipTest("no Chrome or Chromium found (set SBITOOL_CHROME)")
    if not TW._puppeteer_dir():
        raise unittest.SkipTest("puppeteer-core not found (SBITOOL_WEB_NODE_MODULES)")
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    prj, work = _bare("t101g"), _tmpdir("browser")
    _evaluation(prj)
    # Processing's Detection of both recordings, as a user has it: it gives their durations and every electrode's place
    from sbitool import processing as PR
    for subject in (SUBJ, OTHER):
        for step in ("filt", "ref", "det"):
            PR.run(prj, subject, step)
    with open(os.path.join(WEB, "pages", "src", "posteriors", "tours.json")) as f:
        tours = [[t["id"], [q["target"] for q in t["steps"]]] for t in json.load(f)["tours"]]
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
               "userDataDir": os.path.join(work, "profile"), "puppeteerDir": TW._puppeteer_dir(), "subject": SUBJ, "other": OTHER, "well": WELL, "bins": SHORT[PO.K_BINS],
               "id": "node:" + N.resolve(prj, WELL)["id"], "local": True, "tours": tours, "expected": EXPECTED, "audit": audit if os.path.isfile(audit) else None}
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
    # a new project: Settings, the later stages waiting, the predictive check held on both routes with no error
    b = s["bare"]
    assert b["at"] == {"hash": "#/posteriors", "view": "settings"} and b["errors"] == [] and b["digests"] == {} and b["marks"] == 0 and b["T"] > 0 and b["choice"] == WELL, b
    q = b["stages"]
    assert q["win"] == {"state": "Not run", "locked": False, "main": "Form the windows"} and q["eval"]["locked"] and q["node"]["locked"], q
    assert ["refuse", "Node", SUBJ + ": Posterior draws not run"] in b["problems"] and b["localWhy"] is None, b["problems"]
    assert q["ppc"]["state"].startswith("Not available yet") and b["ppc"]["hpc"]["state"] == q["ppc"]["state"] and b["ppc"]["off"] == [True, True] \
        and "Not available yet" in b["ppc"]["info"] and "Not available yet" in s["ppc"], (q["ppc"], b["ppc"])
    q = s["set"]
    assert q["row"]["value"] == "12" and q["row"]["err"] is None and q["file"] == 12, q
    # Form the windows; what the engine says of the regions; the way on
    q = s["win"]
    assert q["ran"] == {"windows": "done"} and q["stages"]["win"]["main"] == "Open the results" and not q["stages"]["eval"]["locked"], q
    assert q["at"] == {"hash": "#/posteriors/results", "view": "results"} and q["bar"]["tour"] == "guide-line" and any("valuation" in x for x in q["bar"]["buttons"]), (q["at"], q["bar"])
    first = q["look"]["regions"]
    assert [x[2:] for x in first] == [["fed", 2], ["fed", 2]] and q["look"]["fed"] == [4, 4] and "2 of 2 subregions are fed: S1, S2." in q["subs"] and "4 windows of" in q["strip"] and "2 fed" in q["legend"], q
    assert "omputed" in q["withs"][0] and "Not run" in q["withs"][1], q["withs"]
    # left out on the picture: this recording's list, out of date at once, the engine's record after the run; put back
    q = s["out"]
    assert q["file"] == {SUBJ: [first[1][1]]} and q["bar"]["tour"] == "changed-bar" and q["bar"]["text"] == "1 setting changed" and q["stage"]["main"] == "Run again", q
    assert q["again"] == {"windows": "done"} and [x[2:] for x in q["look"]["regions"]] == [["fed", 2], ["left_out", 0]] and q["look"]["fed"] == [2, 4], q["look"]["regions"]
    assert "Left out of the posterior: S2." in q["subs"] and "2 windows of" in q["strip"] and q["other"] == [] and q["mine"] == [first[1][1]] and not q["cleared"].get(SUBJ), q
    # the evaluation, then the node
    q = s["eval"]
    assert set(q["ran"]) == {"gate", "draws", "summaries", "local"} and set(q["ran"].values()) == {"done"} and not q["stages"]["node"]["locked"] and q["at"]["view"] == "results", q
    assert "windows stay within the band" in q["local"] and "lie beyond the null" in q["misspec"], (q["local"], q["misspec"])
    q = s["node"]
    assert q["ran"] == dict.fromkeys(NODE_STEPS, "done") and q["stages"]["node"]["main"] == "Open the results" and q["stages"]["ppc"]["state"].startswith("Not available yet"), q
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
    assert "Of A1:" in g["marginals"] and "cannot be used yet" in g["says"] and "parameters of A1 shown" in s["pairs"] and "at the best candidate" in s["cond"] and "5 conditioning draws" in s["ccorr"], (g["says"], s["cond"])
    assert "draws do not mix" not in s["marks"][0] and "draws do not mix" in s["marks"][1] and g["usable"] == [None, False], (s["marks"], g["usable"])
    # after a reload: the same view, the results, what each stage was computed with
    q = s["reloaded"]
    assert q["at"] == s["before"] == {"hash": "#/posteriors/results", "view": "results"} and q["digests"] == g["digests"] and q["choice"] == WELL and q["rc"] == g["rc"], (q["at"], s["before"])
    assert all(re.search(r"Computed today at \d\d:\d\d, on this computer", x) for x in q["withs"][:3]) and q["withs"] == g["withs"], (q["withs"], g["withs"])
    # what was looked at is not offered again when the page is left and opened again: with the node not run, its Run is the
    # filled button (after a reload: T101m); with everything computed it is the last stage's 'Open the results' (the kit's rule)
    h = _DONE["half"] = s["half"]
    assert h["before"] == h["back"] == [["node", "Run node"]] and h["at"]["view"] == "results", h
    assert all(re.search(r"Computed today at \d\d:\d\d, on this computer", x) for x in h["withs"][:2]) and "Not run" in h["withs"][2], h["withs"]
    assert s["looked"] == q["main"] == [["node", "Open the results"]], (s["looked"], q["main"])
    # the estimate: a line, no record, the other steps' lines untouched
    c = s["cost"]
    assert c["value"]["problem"] is None and c["value"]["value"]["seconds"] > 0 and "Expected on this computer: about" in c["line"] and "Expected" not in c["other"], c
    assert c["done"].startswith("Nothing is left to compute.") and c["digests"] == g["digests"], c
    # the node's choice, inside its step
    q = s["region"]
    assert (q["choice"], q["note"], q["level"], q["nodes"]) == ("node:region:%s:0" % SUBJ, "of S1 of A1", "region", 2) and set(q["digests"]) == set(REC_STEPS), q
    assert all(q["states"][k] == "not_run" for k in NODE_STEPS) and all(q["states"][k] == "done" for k in REC_STEPS), q["states"]
    q = s["regionRan"]
    nid = "node:region:%s:1" % SUBJ
    assert "Of S2 of A1:" in q["marginals"] and q["median"] == PO.read(prj, nid, "structure")["arrays"]["q50"].tolist() != g["median"] and q["used"] == "2 windows of 2", q
    assert q["ran"] == dict.fromkeys(NODE_STEPS, "done") and "Change in Settings" in q["card"], q["card"]
    assert s["selected"] == nid and s["window"]["note"] == "of window 2 of S1 of A1", "a click on a window chose the node"
    assert s["back"]["digests"] == g["digests"] and s["back"]["median"] == g["median"] and all(s["back"]["states"][k] == "done" for k in NODE_STEPS)
    # at a draw of draws that do not mix: computed, the engine's advice, its mark and its own sentence on both pictures
    q, why = s["draw"], rec["sample"]["summary"]["reasons"]
    assert q["point"] == ["draw", 3] and q["digests"]["sample"] == g["digests"]["sample"] and q["digests"]["cond"] != g["digests"]["cond"] and q["usable"] == [False, False], q["point"]
    assert "The conditioning point may not be typical" in q["advice"] and why[0] in q["advice"], q["advice"]
    assert all("draws do not mix" in x for x in q["marks"]) and all("draws do not mix" in x and why[0] in x for x in q["infos"]) and all(
        "cannot be used yet" in x for x in q["says"]), (q["marks"], q["infos"], q["says"])
    p = s["parts"]
    assert 0 < p["parts"]["done"] < 40 and p["line"].startswith("%d of 40 parts are kept" % p["parts"]["done"]), p
    # a tour step's target is on the page when the tour stands on it
    assert [[t, len(x)] for t, x in s["tours"]] == [[t, len(x)] for t, x in cfg["tours"]] and all(ok for _t, x in s["tours"] for ok in x), s["tours"]
    assert s["span"]["span_a"] == 0 and 0 < s["span"]["span_b"] < g["T"], s["span"]
    # a write of the tool that the server refuses is said in Results, until closed (whether it should be refused: T101n)
    q = s["later"]
    assert q["notice"] is None or ("is not after the start" in q["notice"] and q["closed"]), q
    assert sum(m["type"] == "error" and m["url"].endswith("/config/set_value") for m in obs["console"]) == (q["notice"] is not None), "another write was refused"
    x = s["picture"]
    assert {q["id"] for q in x["panels"]} >= {"subs", "strip", "misspec", "windows"} and x["missing"] == [] and set(x["sent"]) == {"misspec", "windows", "pairs", "cond"}, x
    assert all(v["w"] == 1920 and v["bytes"] > 5000 for v in x["sent"].values()), x["sent"]
    bad = [(v["name"], f) for v in s["looks"] for f in v["findings"] or [] if f["severity"] in ("high", "medium")]
    assert len(s["looks"]) == 42 and not bad, bad[:6]
    away = {q["url"] for q in obs["requests"] if not q["url"].startswith((base, "data:", "blob:"))}
    assert not away, away
    assert obs["unexpected"]["errors"] == [] and obs["appErrors"] == [], (obs["unexpected"]["errors"][:5], obs["appErrors"])
    t = s["times"]
    print("[T101g] %d pictures; drawing time at 900 x 520 on synthetic values (%d parameters, %d windows, a grid of %d), first and median of the next 3 [ms]: %s" % (
        len(obs["shots"]), t["p"], t["windows"], t["grid"], {k: [round(q) for q in v] for k, v in t["ms"].items()}))


# ------------------------------------------------------------------ T101r
def test_t101r_set_browser():
    """Several nodes of a level in the browser (block G4c), over the real server, on the stand-in density."""
    _need()
    if not TW._chrome():
        raise unittest.SkipTest("no Chrome or Chromium found (set SBITOOL_CHROME)")
    if not TW._puppeteer_dir():
        raise unittest.SkipTest("puppeteer-core not found (SBITOOL_WEB_NODE_MODULES)")
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    prj, work, hold = _regions("t101r", ()), _tmpdir("browser"), _tmpdir("set")
    shots = os.environ.get("SBITOOL_PAGE_KEEP") or os.path.join(work, "shots")
    for d in (shots, os.path.join(work, "profile")):
        os.makedirs(d, exist_ok=True)
    audit = os.path.join(_REPO, "docs", "tool", "prototype", "render", "audit.js")
    ids, kept = ["node:" + N.resolve(prj, q)["id"] for q in REGIONS3], {}

    def member():
        """When the driver says so: the record `node` of the second region written with another setting, as an older one."""
        while not os.path.exists(os.path.join(hold, "member")):
            if os.path.exists(os.path.join(hold, "stop")):
                return
            time.sleep(0.05)
        kept["average"] = PO.read(prj, _spec_set(), "structure")["average"]["results"]["marginals"]["mean"]
        kept["records"] = np.stack([a["counts"] * a["counts"].shape[1] / a["counts"].sum(axis=1, keepdims=True) for a in (
            PO.read(prj, q, "structure")["arrays"] for q in REGIONS3)])
        kept["digests"] = {s: [R.digest(prj, "posteriors", i, s) for i in ids] for s in NODE_STEPS}
        r = PO.read(prj, REGIONS3[1], "node")
        R.write(prj, "posteriors", ids[1], "node", r["arrays"], r["summary"], dict(r["params"], **{PO.K_CANDIDATES: 3}), r["inputs"], r["needs"], "local", r["timing"])
        with open(os.path.join(hold, "member-done"), "w"):
            pass
    slow = TP.Cheap.logq_windows

    def paced(self, U):                             # so that what a run says of itself can be read
        time.sleep(0.0004)
        # the one node run again is quicker than the page's poll (400 ms): it waits, at most HEARD_S, for the driver to read a word
        end = time.time() + HEARD_S
        while os.path.exists(os.path.join(hold, "member-done")) and not os.path.exists(os.path.join(hold, "heard")) and time.time() < end:
            time.sleep(0.02)
        return slow(self, U)
    with TP.three(), TP.cheap(), TP._means_differ(), mock.patch.object(TP.Cheap, "logq_windows", paced), mock.patch.object(S, "B64_MAX", 1000):
        app = S.create_app({}, TOKEN, project=prj)
        server, base = S.serve(app, "127.0.0.1", 0)
        th, by = threading.Thread(target=server.serve_forever), threading.Thread(target=member)
        th.start()
        by.start()
        cfg = {"base": base, "token": TOKEN, "outdir": shots, "out": os.path.join(shots, "observed_set.json"), "chrome": TW._chrome(),
               "userDataDir": os.path.join(work, "profile"), "puppeteerDir": TW._puppeteer_dir(), "subject": SUBJ, "set": hold, "expected": EXPECTED + [{"status": 400, "path": "/api/call/posteriors/states$", "why": "no node is ticked: the engine's refusal"}],
               "audit": audit if os.path.isfile(audit) else None}
        path = os.path.join(work, "config.json")
        with open(path, "w") as f:
            json.dump(cfg, f)
        try:
            r = subprocess.run(TW._heavy([shutil.which("node"), os.path.join(TESTS, "posteriors_check.mjs"), path]),
                               capture_output=True, text=True, timeout=None if os.environ.get("SBITOOL_TEST_LOCK") else BROWSER_TIMEOUT_S)
        finally:
            with open(os.path.join(hold, "stop"), "w"):
                pass
            app.extensions["sbitool"].desk.stop()
            server.shutdown()
            server.server_close()
            th.join(30)
            by.join(30)
    assert os.path.exists(cfg["out"]), "the driver wrote nothing: %s" % r.stderr[-3000:]
    with open(cfg["out"]) as f:
        obs = json.load(f)
    assert r.returncode == 0 and "error" not in obs, "%s\nconsole: %s\n%s" % (obs.get("error"), obs["console"][-8:], obs.get("appErrors"))
    s, of_node = obs["steps"], ("marginals", "pairs", "corr", "cond", "ccorr")
    # none ticked: the stage Node alone cannot run
    q = s["none"]
    assert q["off"] and q["problems"] == [["No node is chosen", "node"]] and q["win"]["main"] == "Open the results", q
    # the run says which node, and how many
    assert {x.split(":")[0] for x in s["said"]} >= {"S1, 1 of 3", "S2, 2 of 3", "S3, 3 of 3"}, s["said"]
    # the average: the mean of the three records, numpy's
    a = s["average"]
    assert a["view"] in (None, "average") and a["shown"] == {"level": {"v": "region"}, "nodes": {"v": REGIONS3}} or a["shown"]["nodes"]["v"] == REGIONS3, a["shown"]
    assert a["choice"] == REGIONS3 == a["average"]["nodes"] and a["average"]["hist"] == kept["records"].mean(axis=0).tolist() == kept["average"].tolist()
    assert all(a[k]["none"] is None and a[k]["count"].startswith("average of 3 regions") for k in of_node + ("sloppy",)) and not a["stale"] and "Change in Settings" in s["card"], a
    assert all(s["one"][k]["none"] is None and s["one"][k]["count"].startswith("S2") for k in of_node) and s["one"]["state"] == a["state"], s["one"]
    # a reload: the set, its average, its states
    q = s["reloaded"]
    assert (q["choice"], q["average"], q["shown"]["nodes"], q["stale"]) == (REGIONS3, a["average"], {"v": REGIONS3}, False) and all(q["states"][k] == "done" for k in NODE_STEPS), q["shown"]
    # one node out of date: no average of the other two; run again, it alone
    q = s["member"]
    assert q["average"] is None and q["refused"]["line"] == "2 of 3 nodes computed" and all("2 of 3 nodes computed" in q[k]["none"] for k in of_node) and q["stage"]["main"] == "Run again", q
    now = {k: [R.digest(prj, "posteriors", i, k) for i in ids] for k in NODE_STEPS}
    assert all([now[k][j] == kept["digests"][k][j] for j in range(3)] == [True, False, True] for k in NODE_STEPS), (now, kept["digests"])
    assert s["again"] and all(x.startswith("S2, 2 of 3") for x in s["again"]) and s["mended"]["average"]["nodes"] == REGIONS3 and not s["mended"]["stale"], s["again"]
    bad = [(v["name"], f) for v in s["looks"] for f in v["findings"] or [] if f["severity"] in ("high", "medium")]
    assert len(s["looks"]) == 8 and not bad, bad[:6]
    assert obs["unexpected"]["errors"] == [] and obs["appErrors"] == [], (obs["unexpected"]["errors"][:5], obs["appErrors"])
    print("[T101r] %d pictures; the run said: %s" % (len(obs["shots"]), " | ".join(s["said"][:6])))


# ------------------------------------------------------------------ T101m, T101n: strict, each waits for a file that is not this page's
def test_t101m_reload():
    """After a RELOAD what was looked at is not offered again (kit item 32); seen by T101g's driver. The host keeps the kit's view,
    `opened` in it, in the tab's memory only (block G4b's report)."""
    if "half" not in _DONE:
        raise unittest.SkipTest("it reads what test_t101g_browser saw")
    h = _DONE["half"]
    assert h["after"] == h["before"], "the filled button: %s before the reload, %s after" % (h["before"], h["after"])


def test_t101n_later():
    """The time shown as the span, a stretch that begins after the span's present end: both ends are taken. The frame's tool writes
    the start first, which the engine refuses (block G4b's report)."""
    _need()
    v, _g = _node(_done("t101n"), "later")
    assert v["said"] is None and v["page"] == v["file"] == v["asked"], v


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
