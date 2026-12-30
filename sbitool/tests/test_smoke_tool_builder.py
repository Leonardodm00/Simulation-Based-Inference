#!/usr/bin/env python3
"""Smoke test of block 95: the model builder's engine (sbitool/builder.py;
specs/SPEC.md block 95, checks T95*, and wave S's rulings).

The expected values come from the pipeline's own functions called directly,
each case in a process of its own (_reference: apply_overrides changes the
module's table in place), and from the frame's space.js, arch.js and
counts.json through node. Every comparison is exact, texts character by
character and counts as integers, but for the default ranges of space.js,
compared to 1e-12 as the frame's own check does.

Checks
    test_t95a_defaults      the ranges by shape; the code's refusals; without a shape
    test_t95b_verdicts      the shipped searches; each refusal in the code's words; the form
    test_t95c_order         the in-place change shown on the pipeline's module, and that no
                            call sees another's: in a row, from 8 threads, through the server
    test_t95d_page          space.js against the engine: six shapes, the cases of space_check.py
    test_t95e_architecture  block 41's fixture (two real bundles); arch.js's counts against
                            the networks' own, at D = 4 and at D = p
    test_t95f_search        save, read, what is refused, what is written
    test_t95g_pipeline      a complete configuration from a base; what is refused
    test_t95h_process       a process of its own: no torch, no skopt, `config` as it was, no
                            bytecode in hpc/; the global generators
    test_t95j_both_terms    a search that can try both terms at once: the trainer's own refusal
    test_t95i_server        the six methods, also during a run, and what they refuse

Run
    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 flock /tmp/heavy.lock \\
        python3 sbitool/tests/test_smoke_tool_builder.py [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then the full message of
        every failure. Exit 1 if any check failed or errored. T95d and the
        counts of T95e SKIP without node; REC_FIXTURE=<a kept fixture> reuses
        it (T95e).

Not run here: a real model's bundle; a configuration used on the cluster.

Pure ASCII, LF only.
"""

import ast
import copy
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import types
import unittest
import unittest.mock as mock
from concurrent.futures import ThreadPoolExecutor

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np  # noqa: E402

from sbitool import builder as B  # noqa: E402
from sbitool import project as P  # noqa: E402
from sbitool import results as R  # noqa: E402

FRAME = os.path.join(_REPO, "docs", "tool", "prototype", "builder")
PROJECTS = os.path.join(_REPO, "hpc", "pipeline", "projects")
SHAPES = ((23, 64, 23), (14, 64, 14), (4, 8, 4), (50, 16, 50), (10, 64, 10), (100, 128, 100))
TOL = 1e-12
THREADS = 8
D_COUNTS = (4, 10, 14, 23)      # the parameters at which arch.js's counts are compared
FREES = {"head_pool_ops": [0, 1]}
_TMP, _CLEAN = [], []


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for fn in _CLEAN:
        fn()
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)


def _new(tag):
    return P.create(_tmpdir(tag), "prj")


def _bytes(path):
    with open(path, "rb") as f:
        return f.read()


def _json(path):
    return json.loads(_bytes(path))


def _shipped(name):
    return os.path.join(PROJECTS, name, name + ".json")


def _snapshot(folder):
    out = {}
    for d, _dirs, files in os.walk(folder):
        for f in files:
            p = os.path.join(d, f)
            out[os.path.relpath(p, folder)] = R.digest_file(p)
    return out


def _strip(v):
    """A configuration without its notes (written here, not the pipeline's)."""
    if isinstance(v, dict):
        return {k: _strip(x) for k, x in v.items() if not k.startswith("_")}
    return [_strip(x) for x in v] if isinstance(v, list) else v


def _block_of(path):
    """The builder's block of a shipped configuration."""
    d = _strip(_json(path))
    keys = B.SEARCH_KEYS + (("campaign", "arm") if d["searches"] is None else ())
    return {"searches": d["searches"], "search": {k: d["search"][k] for k in keys}}


def _block(overrides=None, campaign="S-A1", shape=(23, 64, 23), campaigns=None, **search):
    s = {"shape_anchors": dict(zip(("p", "embedding_dim", "d_theta"), shape)),
         "space_overrides": {} if overrides is None else overrides,
         "flow": {"conditioner_hidden_layers": 2, "num_bins": 10}, "n_initial_points": 50,
         "gp_rounds": 20, "trials_per_round": 10}
    if campaigns is None:
        s.update(campaign=campaign, arm="A1")
    s.update(search)
    return {"searches": None if campaigns is None else
            [{"name": c, "campaign": c, "max_cores": None} for c in campaigns], "search": s}


def _refused(fn, name=None, line=None, key=None):
    try:
        fn()
    except B.BuilderRefused as exc:
        for got, want in ((exc.name, name), (exc.line, line), (exc.key, key)):
            assert want is None or got == want, (got, want)
        return exc
    raise AssertionError("not refused")


# ------------------------------------------------------------------ the pipeline, directly
_CHILD = r"""
import json, multiprocessing, sys
sys.dont_write_bytecode = True
root = sys.argv[1]
sys.path[:0] = [root + "/hpc/joint/stage4", root + "/hpc/pipeline"]
import config as C
import joint_space as JS

def one(case):
    if "arm" in case:
        import npe_tune_joint as T
        try:
            return {"arm": T.arm_for_config(case["arm"])}
        except ValueError as e:
            return {"why": str(e)}
    out = {"values": [m for m in (C._check_value(k, dict(C.SCHEMA)[k], v)
                                  for k, v in case.get("values", [])) if m]}
    if "validate" in case:
        out["validate"] = C.validate(C._strip_docs(case["validate"]))
    if "shape" not in case:
        return out
    try:
        spec = JS.default_joint_space(*case["shape"])
        out["ranges"] = {a: list(spec.range_of(a)) for a in JS.JOINT_KNOB_ORDER}
        JS.apply_overrides(spec, case["overrides"])
    except Exception as e:
        out["error"] = e.args[0]
        return out
    out["free"] = {n: list(c.free()) for n, c in JS.CAMPAIGNS.items()}
    out["problems"] = ["%s: %s: %s" % (n, a, m) for n in case["campaigns"]
                       for a, m in JS.override_problems(spec, n)]
    return out

if __name__ == "__main__":
    ctx = multiprocessing.get_context("fork")
    with ctx.Pool(1, maxtasksperchild=1) as pool:      # each case in a process of its own
        print(json.dumps(pool.map(one, json.load(sys.stdin), chunksize=1)))
"""


def _reference(cases):
    r = subprocess.run([sys.executable, "-c", _CHILD, _REPO], input=json.dumps(cases), text=True,
                       capture_output=True, timeout=300)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout)


def _direct(block):
    """The pipeline's lines on a block, by its functions called directly."""
    s, one = block["search"], block["searches"] is None
    values = [["searches", block["searches"]]]
    for k in (("campaign", "arm") if one else ()) + B.SEARCH_KEYS:
        inner = {"shape_anchors": ("p", "d_theta", "embedding_dim"),
                 "flow": ("conditioner_hidden_layers", "num_bins")}.get(k)
        values += [["search.%s.%s" % (k, i), s[k][i]] for i in inner] if inner else \
            [["search." + k, s[k]]]
    r = _reference([{"values": values}])[0]
    if r["values"]:
        return r["values"]
    sa = s["shape_anchors"]
    r = _reference([{"shape": [sa["p"], sa["embedding_dim"], sa["d_theta"]],
                     "overrides": s["space_overrides"], "campaigns": [s["campaign"]] if one else
                     [q["campaign"] for q in block["searches"]]}])[0]
    return [r["error"]] if "error" in r else r["problems"]


def _node(script, data):
    if shutil.which("node") is None:
        raise unittest.SkipTest("node is not on this machine")
    r = subprocess.run(["node", "-e", "const IN = JSON.parse(require('fs').readFileSync(0, 'utf8'))"
                        "; const DIR = IN.dir;" + script], text=True, capture_output=True,
                       input=json.dumps({"dir": FRAME, "data": data}), timeout=300)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout)


# ------------------------------------------------------------------ the checks
def test_t95a_defaults():
    prj = _new("t95a")

    def at(p, E, d):
        return B.space(prj, {"p": p, "embedding_dim": E, "d_theta": d})
    s = at(23, 64, 23)
    assert s["ranges"]["hidden_features"] == [64, 512] and \
        s["ranges"]["n_posterior_draws"] == [92, 400], s["ranges"]
    assert at(14, 64, 14)["ranges"]["n_posterior_draws"] == [56, 400]
    assert at(100, 64, 100)["ranges"]["n_posterior_draws"] == [400, 400]
    assert len(s["order"]) == 24 and sorted(sum(s["blocks"].values(), [])) == sorted(s["order"])
    assert set(s) == {"shape", "order", "blocks", "ranges", "provenance", "campaigns", "fixed",
                      "inactive", "source"} and json.dumps(s, allow_nan=False)
    assert s["fixed"]["num_bins"] == 10 and s["inactive"]["margin"] == 0.2
    for rel, sha in s["source"].items():
        assert R.digest_file(os.path.join(_REPO, rel)) == sha
    ref = _reference([{"shape": list(x), "overrides": {}, "campaigns": []}
                      for x in SHAPES + ((23, 64, 101),)])
    for x, r in zip(SHAPES, ref):
        got = at(*x)
        assert got["ranges"] == r["ranges"] and {n: c["free"] for n, c in
                                                 got["campaigns"].items()} == r["free"], x
    exc = _refused(lambda: at(23, 64, 101), "Search ranges", ref[-1]["error"],
                   "search.shape_anchors.d_theta")
    assert "4 * d_theta = 404" in exc.line and "upper bound 400" in exc.line
    want = _reference([{"values": [["search.shape_anchors.p", 0],
                                   ["search.shape_anchors.d_theta", "x"]]}])[0]["values"]
    exc = _refused(lambda: at(0, 64, "x"))
    assert [p["line"] for p in exc.problems] == want and len(want) == 2
    _refused(lambda: B.space(prj, {"p": 3}), line="search.shape_anchors.d_theta: missing")
    # without a shape: the saved search's, else the model's p, else a refusal
    _refused(lambda: B.space(prj), "No model", "the project has no model")
    man = {"p": 14}
    with mock.patch.object(B, "_bundle", lambda _p: types.SimpleNamespace(manifest=man)):
        assert B.space(prj)["shape"] == {"p": 14, "embedding_dim": 64, "d_theta": 14}
        B.save_search(prj, _block(shape=(10, 32, 10)))
        assert B.space(prj)["shape"] == {"p": 10, "embedding_dim": 32, "d_theta": 10}
    print("[T95a] %d shapes equal default_joint_space's; [64, 512], [92, 400]; 404 above 400 "
          "refused in the code's words" % len(SHAPES))


def test_t95b_verdicts():
    prj, n = _new("t95b"), 0
    for name in ("giulia", "linddup"):
        assert B.validate_search(prj, _block_of(_shipped(name))) == [], name
    ov = "search.space_overrides"
    cases = [(_block({"margin": [0.3, 0.6]}, "S-A2"), ov + ".margin"),
             (_block(flow={"conditioner_hidden_layers": 2, "num_bins": 8}), "search.flow.num_bins"),
             (_block({"block_family": [7]}), ov + ".block_family"),
             (_block({"nope": [0, 1]}), ov + ".nope"),
             (_block({"margin": [0.6, 0.3]}), ov + ".margin"),
             (_block({"lr": [1e-4, 1e-3], "dsn_on": [0, 1]}), ov + ".dsn_on"),
             (_block({"lr": [0.001]}), ov + ".lr"),
             (_block({"margin": ["a", "b"]}), ov + ".margin"),
             (_block([1]), ov), (_block({"Bad-Name": [1, 2]}), ov + ".Bad-Name"),
             (_block(shape=(23, 64, 101)), "search.shape_anchors.d_theta"),
             (_block(gp_rounds=0), "search.gp_rounds"), (_block(arm="A25"), "search.arm"),
             (_block(campaign="S-XX"), "search.campaign"),
             (_block({"n_posterior_draws": [50, 400]}, "S-A5-only"), ov + ".n_posterior_draws")]
    for block, key in cases:
        got, want = B.validate_search(prj, block), _direct(block)
        assert [p["line"] for p in got] == want and len(got) == 1, (got, want)
        p = got[0]
        assert p["key"] == key and p["name"] == "Search ranges" and p["severity"] == "refuse" \
            and p["what"] == "The pipeline refuses this configuration.", p
        n += 1
    assert "the replay writes 0.2 when dsn_on = 0" in B.validate_search(prj, cases[0][0])[0]["line"]
    # a list of searches: each campaign's own problems, in its order
    block = _block({"margin": [0.3, 0.6]}, campaigns=("S-A1", "S-A2", "S-A2-only"))
    got = [p["line"] for p in B.validate_search(prj, block)]
    assert got == _direct(block) and [x.split(":")[0] for x in got] == ["S-A2", "S-A2-only"], got
    # a refused value does not hide what the space says
    block = _block({"margin": [0.3, 0.6]}, "S-A2", gp_rounds=0)
    assert [p["key"] for p in B.validate_search(prj, block)] == ["search.gp_rounds",
                                                                ov + ".margin"]
    # the form, before anything else
    good = _block()
    forms = [(None, "the search: must be an object"), ({"searches": None}, "search: missing"),
             (dict(good, x=1), "x: unknown"), (dict(good, search=3), "search: must be an object"),
             (_block(max_concurrent_trials=3), "search.max_concurrent_trials: unknown"),
             (_block(flow={"num_bins": 10}), "search.flow.conditioner_hidden_layers: missing"),
             (dict(good, searches=_block(campaigns=("S-A1",))["searches"], search=dict(
                 {k: v for k, v in good["search"].items() if k != "arm"})),
              "search.campaign: unknown"),
             ({"searches": None, "search": {k: v for k, v in good["search"].items()
                                            if k != "arm"}}, "search.arm: missing")]
    for block, line in forms:
        got = B.validate_search(prj, block)
        assert [p["line"] for p in got] == [line] and got[0]["severity"] == "refuse", (got, line)
    # a pipeline without block 62's check says so
    real = B._load

    def older(rel):
        m = real(rel)
        if rel == B.JOINT_SPACE:
            del m.override_problems
        return m
    with mock.patch.object(B, "_load", older):
        got = B.validate_search(prj, good)
    assert [(p["severity"], p["line"]) for p in got] == [
        ("report", "the tuner's own check is not in this copy of the pipeline")]
    print("[T95b] 2 shipped searches accepted; %d refusals and 2 lists word for word as the "
          "pipeline's functions; %d wrong forms" % (n, len(forms)))


def test_t95j_both_terms():
    prj = _new("t95j")
    why = _reference([{"arm": {"dsn_on": 1, "rep_on": 1}}])[0]["why"]
    assert "no Stage 3 arm trains both" in why
    single = ("S-A1", "S-A2", "S-A5", "S-A2-only", "S-A5-only")
    for ov in ({}, FREES, {"margin": [0.1, 0.9]}):
        for c in single:
            assert B.validate_search(prj, _block(ov, c)) == [], (ov, c)
        assert B.validate_search(prj, _block(ov, campaigns=single)) == []
        for block, line, key in (
                (_block(ov, "S-A25"), "search.campaign: S-A25", "search.campaign"),
                (_block(ov, campaigns=("S-A1", "S-A25")), "searches: S-A25", "searches")):
            got = B.validate_search(prj, block)
            assert got == [{"severity": "refuse", "name": "Both terms in one trial", "what": why,
                            "line": line + ": a trial can have both terms on (dsn_on = rep_on = 1)",
                            "key": key}], got
            assert _refused(lambda: B.save_search(prj, block)).what == why
    assert B.read_search(prj) is None
    # a list names the search, not its campaign
    block = _block(campaigns=("S-A25",))
    block["searches"][0]["name"] = "mine"
    assert B.validate_search(prj, block)[0]["line"].startswith("searches: mine: ")
    # a file edited by hand into it: write_pipeline refuses too
    B.save_search(prj, _block())
    path = os.path.join(prj.folder, "config", "search.json")
    d = _json(path)
    d["block"] = _block(campaign="S-A25")
    with open(path, "w") as f:
        json.dump(d, f)
    assert _refused(lambda: B.write_pipeline(prj, _shipped("giulia"))).what == why
    assert not os.path.exists(os.path.join(prj.folder, "config", "pipeline.json"))
    camps = B.space(prj, {"p": 23, "embedding_dim": 64, "d_theta": 23})["campaigns"]
    assert {n: (c["runnable"], c["why"]) for n, c in camps.items()} == dict(
        {n: (True, None) for n in single}, **{"S-A25": (False, why)})
    # the switches decide, not the name; and an arm that trains both would be believed
    with B._pipeline() as (JS, _C):
        spec = JS.default_joint_space(23, 64, 23)
        both = dict(JS.CAMPAIGNS["S-A2-only"].pinned, rep_on=1)
        JS.CAMPAIGNS["S-A1"] = JS.Campaign("S-A1", both)
        JS.CAMPAIGNS["S-A25"] = JS.Campaign("S-A25", dict(both, dsn_on=0))
        assert B._not_runnable(JS, spec, "S-A1") == why
        assert B._not_runnable(JS, spec, "S-A25") is None
    real = B._load
    with mock.patch.object(B, "_load", lambda rel: types.SimpleNamespace(
            arm_for_config=lambda cfg: "A25") if rel == B.TUNER else real(rel)):
        assert B.validate_search(prj, _block(campaign="S-A25")) == []
    print("[T95j] both terms in one trial: refused alone, in a list, at the save and at "
          "write_pipeline in arm_for_config's words; %d campaigns accepted" % len(single))


def test_t95c_order():
    prj = _new("t95c")
    freeing, plain = _block(FREES), _block()
    # the pitfall, on one module object of the pipeline: a later plain space is not plain
    with B._pipeline() as (JS, _C):
        first = JS.free_axes("S-A1")
        JS.default_joint_space(23, 64, 23, overrides=FREES)
        JS.default_joint_space(23, 64, 23)
        after = JS.free_axes("S-A1")
    assert len(first) == 12 and len(after) == 13 and set(after) - set(first) == {"head_pool_ops"}
    # the engine: the plain space after the freeing one is a new process's
    want = _reference([{"shape": [23, 64, 23], "overrides": {}, "campaigns": []}])[0]["free"]

    def free():
        return {n: c["free"] for n, c in B.space(prj, plain["search"]["shape_anchors"])[
            "campaigns"].items()}
    assert free() == want
    # one value holds an axis: margin held at 0.5 in every campaign is a problem of S-A2's
    # replay only if another call's hold is seen; the reverse order too
    seen = []
    real = B._space_problems

    def spy(JS, block, searches):
        assert JS.free_axes("S-A1") == first, "another call's overrides are in this table"
        out = real(JS, block, searches)
        seen.append((json.dumps(block, sort_keys=True), {c: JS.free_axes(c) for c in JS.CAMPAIGNS}))
        return out
    blocks = [freeing, plain, _block({"margin": [0.5, 0.5]}, "S-A2"), _block(
        {"margin": [0.3, 0.6]}, "S-A2"), _block({"head_pool_ops": [0]}), plain, freeing]
    lines = [_direct(b) for b in blocks]
    ref = _reference([{"shape": [23, 64, 23], "overrides": b["search"]["space_overrides"],
                       "campaigns": []} for b in blocks])
    with mock.patch.object(B, "_space_problems", spy):
        for order in (blocks, blocks[::-1]):
            for b in order:
                assert [p["line"] for p in B.validate_search(prj, b)] == lines[blocks.index(b)]
                assert free() == want
        jobs = blocks * 6
        random.Random(95).shuffle(jobs)

        def one(b):
            return [p["line"] for p in B.validate_search(prj, b)], free()
        with ThreadPoolExecutor(THREADS) as pool:
            got = list(pool.map(one, jobs))
    assert got == [(lines[blocks.index(b)], want) for b in jobs]
    by = {json.dumps(b, sort_keys=True): r["free"] for b, r in zip(blocks, ref)}
    assert len(seen) == 2 * len(blocks) + len(jobs)
    for text, table in seen:
        assert {n: list(a) for n, a in table.items()} == by[text], text
    # through the server, from threads
    app = _app(prj)
    barrier = threading.Barrier(THREADS)

    def ask(i):
        c = app()
        barrier.wait(60)
        b = blocks[i % len(blocks)]
        return b, [[p["line"] for p in c.call("builder", "validate_search", ranges=b)],
                   {n: x["free"] for n, x in c.call("builder", "space", shape=plain["search"][
                       "shape_anchors"])["campaigns"].items()}]
    with ThreadPoolExecutor(THREADS) as pool:
        for b, got in pool.map(ask, range(THREADS)):
            assert got == [lines[blocks.index(b)], want]
    print("[T95c] on one module S-A1 has 12 free axes, 13 after another search's space; the "
          "engine: %d calls in both orders, %d from %d threads, %d through the server, each as in "
          "a process of its own" % (2 * len(blocks), len(jobs), THREADS, THREADS))


def _plain_numbers(v):
    """The numbers as the page writes them: 2.0 is sent as 2."""
    if isinstance(v, dict):
        return {k: _plain_numbers(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_plain_numbers(x) for x in v]
    return int(v) if isinstance(v, float) and v.is_integer() else v


def _frame_cases():
    """The list `cases` of the frame's space_check.py."""
    tree = ast.parse(_bytes(os.path.join(FRAME, "space_check.py")))
    return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                and getattr(n.targets[0], "id", None) == "cases")


def test_t95d_page():
    prj, cases = _new("t95d"), _plain_numbers(_frame_cases())
    shapes = [dict(zip(("p", "embedding_dim", "d_theta"), x)) for x in SHAPES]
    js = _node("""
      const S = require(DIR + '/space.js')(), shape = {p: 23, embedding_dim: 64, d_theta: 23};
      const names = Object.keys(S.campaigns()), frees = c => Object.fromEntries(names.map(n => [n, S.free(c[n])]));
      console.log(JSON.stringify({
        names, order: S.ORDER, canon: S.CANON, blocks: Object.fromEntries(S.AXES.map(a => [a.key, a.block])),
        pinned: Object.fromEntries(names.map(n => [n, S.campaigns()[n].pinned])),
        shapes: IN.data.shapes.map(s => ({ranges: S.defaults(s).ranges, problems: S.defaults(s).problems, free: frees(S.campaigns())})),
        cases: IN.data.cases.map(ov => {
          const schema = S.schema(ov);
          if (schema) return {lines: [schema]};
          const r = S.applyOverrides(S.defaults(shape).ranges, ov, S.campaigns());
          if (r.errors.length) return {lines: [r.errors[0]]};
          return {lines: S.invariants(r.ranges, r.camps, names, shape).map(q => q.text), free: frees(r.camps)};
        })}));""", {"shapes": shapes, "cases": cases})
    for shape, j in zip(shapes, js["shapes"]):
        s = B.space(prj, shape)
        assert j["problems"] == [] and s["order"] == js["order"]
        assert j["free"] == {n: c["free"] for n, c in s["campaigns"].items()}
        for a, r in s["ranges"].items():
            assert len(r) == len(j["ranges"][a]) and all(
                x == y if isinstance(x, str) else abs(x - y) <= TOL
                for x, y in zip(r, j["ranges"][a])), (shape, a, r, j["ranges"][a])
    assert js["pinned"] == {n: c["pinned"] for n, c in s["campaigns"].items()}
    assert js["canon"] == s["inactive"]
    assert js["blocks"] == {a: b for b, axes in s["blocks"].items() for a in axes}
    ref = _reference([{"shape": [23, 64, 23], "overrides": ov, "campaigns": []}
                      if isinstance(ov, dict) and all(isinstance(v, list) for v in ov.values())
                      else {} for ov in cases])
    refused = 0
    for ov, j, r in zip(cases, js["cases"], ref):
        # the page's port has no rule on both terms (T95j): that problem is left out here
        got = [p["line"] for p in B.validate_search(prj, _block(ov, campaigns=js["names"]))
               if p["name"] == "Search ranges"]
        assert got == j["lines"], (ov, got, j["lines"])
        refused += bool(got)
        if "free" in j:
            assert j["free"] == r["free"], ov
    print("[T95d] space.js = the engine: %d shapes (ranges, free and held axes), %d overrides on "
          "%d campaigns, %d of them refused in the same words" % (
              len(shapes), len(cases), len(js["names"]), refused))


def _numel(m):
    return sum(q.numel() for q in m.parameters())


def _real_counts(hp, D, W, T):
    """(encoder, flow): the parameters of the networks the code builds."""
    torch, arch = T
    from sbitool import model
    model._builders()
    import backbone
    with torch.device("meta"):          # counted, never allocated
        enc = _numel(backbone.build_backbone(backbone.BackboneConfig(
            depth_exponent=hp["d"], width_multiplier=hp["wm"], block_family=hp["fam"],
            embedding_size=hp["E"], head_fusion=bool(hp["fus"]),
            head_pool_ops=("mean", "max", "std") if hp["pool"] else ("mean",))))
    # the flow sees of the encoder E only: built on the smallest one
    a = dict(arch, embedding_size=hp["E"], depth_exponent=3, width_multiplier=1.5, block_family=0,
             head_fusion=0, head_pool_ops=0, num_transforms=hp["K"], hidden_features=hp["hf"],
             hidden_layers=hp["hl"] or None, num_bins=hp.get("bins", 10))
    small = _numel(backbone.build_backbone(backbone.BackboneConfig(
        depth_exponent=3, width_multiplier=1.5, block_family=0, embedding_size=hp["E"],
        head_fusion=False, head_pool_ops=("mean",))))
    return enc, _numel(model.build(a, D, W)) - small


def test_t95e_architecture():
    from sbitool.tests import test_smoke_tool_bundle as T41
    _CLEAN.append(T41._cleanup)
    ctx = T41._ctx()                    # SKIP without the training environment
    import torch
    from sbitool import bundle, model
    prj, asked, real = _new("t95e"), [], []
    _refused(lambda: B.architecture(prj), "No model", "the project has no model", "model")
    for path, _card in ctx["bundles"].values():
        prj.set_model(path)
        a, b = B.architecture(prj), bundle.read(path)
        man, arch = b.manifest, b.manifest["architecture"]
        assert a["model"] == {"name": man["name"], "sha256": R.digest_file(path)}
        assert a["backbone"] == "dsn" and a["parameters"] == man["parameters"]
        assert a["hp"] == {
            "d": arch["depth_exponent"], "wm": arch["width_multiplier"],
            "fam": arch["block_family"], "E": arch["embedding_size"], "fus": arch["head_fusion"],
            "pool": arch["head_pool_ops"], "drop": arch["dropout"], "K": arch["num_transforms"],
            "hf": arch["hidden_features"], "hl": arch["hidden_layers"], "bins": arch["num_bins"],
            "M": man["M"], "D": man["p"], "W": man["W"]}
        assert a["z_score"] == {"theta": arch["z_score_theta"], "x": arch["z_score_x"]}
        s = b.training()["search"]
        cfg = {t["trial_id"]: t["config"] for t in s["trials"]}[s["chosen"]]
        assert a["chosen"] == cfg and cfg["lr"] > 0
        assert a["objective"] == {"arm": man["arm"], "dsn_on": cfg["dsn_on"],
                                  "rep_on": cfg["rep_on"]}
        assert json.dumps(a, allow_nan=False)
        assert B.space(prj)["shape"] == {"p": man["p"], "embedding_dim": 64, "d_theta": man["p"]}
        # the whole network of the bundle, against the page's two counts
        n = _numel(model.build(arch, man["p"], man["W"]))
        enc, flow = _real_counts(a["hp"], man["p"], man["W"], (torch, arch))
        assert enc + flow == n, (enc, flow, n)
        asked.append(a["hp"])
        real.append((enc, flow))
    # what a model file may lack: hidden layers left to the library, no search, another encoder
    fake = types.SimpleNamespace(sha256="0" * 64, training=lambda: None, manifest=dict(
        man, architecture=dict(arch, hidden_layers=None)))
    with mock.patch.object(bundle, "read", lambda _p: fake):
        a = B.architecture(prj)
        assert a["hp"]["hl"] == 0 and a["chosen"] is None and a["objective"] == {
            "arm": man["arm"], "dsn_on": None, "rep_on": None}
        fake.manifest["architecture"]["backbone"] = "fixed-stats"
        a = B.architecture(prj)
        assert a["hp"] is None and a["backbone"] == "fixed-stats"
    bad = os.path.join(_tmpdir("bad"), "x.sbibundle")
    shutil.copy(__file__, bad)
    prj.set_model(bad)
    _refused(lambda: B.architecture(prj), "The model file")
    # arch.js: the frame's 8 models at D = 4 (its own check) and at D = p
    rows = _json(os.path.join(FRAME, "counts.json"))
    for r in rows:
        for D in D_COUNTS:
            hp = dict(r, hl=r["hl"] or 0, D=D)
            enc, flow = _real_counts(hp, D, 256, (torch, arch))
            assert enc == r["enc"] and (D != 4 or flow == r["flow"]), (hp, enc, flow)
            asked.append(hp)
            real.append((enc, flow))
    assert (299160, 83408) in real
    js = _node("""const arch = require(DIR + '/arch.js');
      console.log(JSON.stringify(IN.data.map(h => { const a = arch(h); return [a.enc, a.flow.params, a.flow.D]; })));""",
               asked)
    diff = [(hp, "arch.js", j[:2], "the code", list(n)) for hp, j, n in zip(asked, js, real)
            if tuple(j[:2]) != n or j[2] != hp["D"]]
    assert not diff, "%d of %d counts differ: %s" % (len(diff), len(js), diff[:4])
    first = rows[0]
    print("[T95e] 2 bundles (p = %d): every hyper-parameter the manifest's, the page's counts the "
          "networks'; the frame's 8 models at D = %s: %d encoder and flow counts equal (d %d, "
          "m %.1f: %s)" % (man["p"], ", ".join(map(str, D_COUNTS)), len(asked) - 2, first["d"],
                           first["wm"], "; ".join("D %d: %d + %d" % ((D,) + n) for D, n in zip(
                               D_COUNTS, real[2:]))))


def test_t95f_search():
    prj = _new("t95f")
    path = os.path.join(prj.folder, "config", "search.json")
    before, hpc = _snapshot(prj.folder), _snapshot(os.path.join(_REPO, "hpc"))
    assert B.read_search(prj) is None
    blocks = [_block_of(_shipped("giulia")), _block_of(_shipped("linddup"))]
    for block in blocks:
        got = B.save_search(prj, block)
        assert got == B.read_search(prj) == B.read_search(P.open(prj.folder))
        assert got["block"] == block and got["pipeline"] is None and P.CREATED_RE.fullmatch(
            got["saved_utc"]) and set(got) == {"block", "saved_utc", "pipeline",
                                               "pipeline_current", "pipeline_written_utc"}
        assert got["pipeline_current"] is got["pipeline_written_utc"] is None
        data = _bytes(path)
        assert data.isascii() and b"\r" not in data and json.loads(data)["schema"] == \
            "sbitool_search/1"
    for bad, n in ((_block({"margin": [0.3, 0.6]}, campaigns=("S-A2", "S-A2-only")), 2),
                   (_block(gp_rounds=0, n_initial_points=0), 2), ({"searches": None}, 1),
                   (_block({"lr": [float("nan"), 1.0]}), 1)):
        exc = _refused(lambda: B.save_search(prj, bad), "Search ranges")
        assert exc.problems == B.validate_search(prj, bad) and len(exc.problems) == n
        assert exc.line == exc.problems[0]["line"] and _bytes(path) == data
    after = _snapshot(prj.folder)
    assert {k for k in after if after[k] != before.get(k)} == {"config/search.json"} \
        and set(before) < set(after) and os.listdir(os.path.dirname(path)) == ["search.json"]
    assert _snapshot(os.path.join(_REPO, "hpc")) == hpc
    # a file that cannot be read is refused by its reason, and never written over
    good = json.loads(data)
    for text, why in (("{", None), ("[]", "not an object"), ('{"a": 1, "a": 2}',
                      "the key 'a' is written twice"), (json.dumps(dict(good, schema="x/2")),
                      "schema 'x/2', not 'sbitool_search/1'"),
                      (json.dumps(dict(good, more=1)), "more: unknown"),
                      (json.dumps(dict(good, pipeline={"base": "x"})), "pipeline.base_sha256: "
                       "missing"), (json.dumps(dict(good, block={"search": {}})),
                                    "searches: missing"), ('{"a": NaN}', "NaN is not a JSON "
                                                           "number")):
        with open(path, "w") as f:
            f.write(text)
        for fn in (lambda: B.read_search(prj), lambda: B.save_search(prj, blocks[0]),
                   lambda: B.space(prj), lambda: B.write_pipeline(prj, _shipped("giulia"))):
            exc = _refused(fn, "Search ranges", why and "config/search.json: " + why)
            assert exc.line.startswith("config/search.json: ")
        assert _bytes(path) == text.encode()
    print("[T95f] 2 searches round trip; 4 refused, the file bit for bit; 8 damaged files refused "
          "and left; one file written")


def _diff(a, b, at=""):
    """The dotted names at which two JSON values differ (notes included)."""
    if isinstance(a, dict) and isinstance(b, dict):
        return [x for k in dict.fromkeys(list(a) + list(b))
                for x in (_diff(a[k], b[k], at + k + ".") if k in a and k in b else [at + k])]
    return [] if a == b and type(a) is type(b) else [at[:-1]]


def test_t95g_pipeline():
    giulia, linddup = _shipped("giulia"), _shipped("linddup")
    prj, folder = _new("t95g"), _tmpdir("base")
    out = os.path.join(prj.folder, "config", "pipeline.json")
    hpc = _snapshot(os.path.join(_REPO, "hpc"))
    _refused(lambda: B.write_pipeline(prj, giulia), "Pipeline configuration", "no search is saved")
    one = _block({"depth_exponent": [3, 5], "margin": [0.1, 0.9]}, "S-A2-only", arm="A2",
                 gp_rounds=7)
    B.save_search(prj, one)
    before, saved = _snapshot(prj.folder), B.read_search(prj)
    got = B.write_pipeline(prj, giulia)
    base, new = _json(giulia), _json(out)
    keys = {"search.campaign", "search.arm", "search.space_overrides", "search.gp_rounds"}
    assert set(got) == {"path", "changed", "notes"} and got["path"] == out
    assert {c["key"] for c in got["changed"]} == keys, got["changed"]
    for c in got["changed"]:
        k = c["key"].split(".")[1]
        assert c["old"] == base["search"][k] and c["new"] == one["search"][k] == new["search"][k]
    assert set(_diff(base, new)) == {
        "search.campaign", "search.arm", "search.gp_rounds", "search.space_overrides.margin",
        "search.space_overrides.embedding_size", "search.space_overrides.head_pool_ops"}
    assert [n["key"] for n in got["notes"]] == [
        "search._campaign", "search._space_overrides", "search._gp_rounds"]
    assert all(n["text"] == base["search"][n["key"].split(".")[1]] for n in got["notes"])
    # the pipeline's loader and its whole check accept it, and it is what was recorded
    with B._pipeline() as (_JS, C):
        cfg = C.load_config(out)
    assert cfg.get("search.gp_rounds") == 7 and cfg.sha256 == R.digest_file(out)
    assert _reference([{"validate": new}])[0]["validate"] == []
    s = B.read_search(prj)
    assert P.CREATED_RE.fullmatch(s["pipeline_written_utc"])
    assert s == dict(saved, pipeline={"base": giulia, "base_sha256": R.digest_file(giulia),
                                      "sha256": R.digest_file(out)}, pipeline_current=True,
                     pipeline_written_utc=s["pipeline_written_utc"])
    # another search saved: the file is of the one before; written again, or saved back: current
    assert B.save_search(prj, dict(one, search=dict(one["search"], gp_rounds=8)))[
        "pipeline_current"] is False
    assert B.read_search(prj)["pipeline_written_utc"] == s["pipeline_written_utc"]
    B.write_pipeline(prj, giulia)
    assert B.read_search(prj)["pipeline_current"] is True
    assert B.save_search(prj, one)["pipeline_current"] is False
    B.write_pipeline(prj, giulia)
    assert B.save_search(prj, one)["pipeline_current"] is True
    os.rename(out, out + ".away")
    assert B.read_search(prj)["pipeline_current"] is False
    os.rename(out + ".away", out)
    after = _snapshot(prj.folder)
    assert {k for k in after if after[k] != before.get(k)} == {"config/search.json",
                                                              "config/pipeline.json"}
    assert sorted(os.listdir(os.path.dirname(out))) == ["pipeline.json", "search.json"]
    # written again, from the other base: a list there, one search here, and the reverse
    got = B.write_pipeline(prj, linddup)
    new = _json(out)
    assert new["searches"] is None and new["search"]["campaign"] == "S-A2-only"
    assert {c["key"]: c["old"] for c in got["changed"]}["search.campaign"] is None
    three = _block_of(linddup)
    B.save_search(prj, three)
    assert B.read_search(prj)["pipeline"]["base"] == linddup       # still the file it wrote
    held = _bytes(out)                  # its core caps are above the other project's cap
    exc = _refused(lambda: B.write_pipeline(prj, giulia), "Pipeline configuration", key="searches")
    assert "max_cores 440 exceeds" in exc.line and _bytes(out) == held
    for q in three["searches"]:
        q["max_cores"] = None
    B.save_search(prj, three)
    got = B.write_pipeline(prj, giulia)
    new = _json(out)
    assert "campaign" not in new["search"] and "arm" not in new["search"] and new["search"][
        "_campaign"] == base["search"]["_campaign"]
    assert new["searches"] == three["searches"]
    assert {c["key"]: c["new"] for c in got["changed"]}["search.arm"] is None
    assert _strip(new) == dict(_strip(base), searches=new["searches"], search=dict(
        {k: v for k, v in _strip(base)["search"].items() if k not in ("campaign", "arm")},
        **three["search"]))
    B.save_search(prj, _block_of(linddup))
    # the linddup project from its own file: nothing changes, not a byte of meaning
    got = B.write_pipeline(prj, linddup)
    assert got["changed"] == got["notes"] == [] and _json(out) == _json(linddup)

    # what is refused: nothing is written
    def base_file(name, edit=None, text=None):
        d = copy.deepcopy(base)
        if edit:
            edit(d)
        p = os.path.join(folder, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(json.dumps(d) if text is None else text)
        return p
    B.save_search(prj, one)
    state = _snapshot(prj.folder)

    n = []

    def refused(path, line=None, key="base_path"):
        exc = _refused(lambda: B.write_pipeline(prj, path), "Pipeline configuration", line, key)
        assert _snapshot(prj.folder) == state
        n.append(line)
        return exc
    ask = "Base: "
    for p in (None, "", 3, "giulia.json", os.path.relpath(giulia)):
        refused(p, ask + "not an absolute path")
    refused("/etc/passwd", ask + "not a .json file")
    refused(folder + "/none.json", ask + "%s/none.json does not exist" % folder)
    for name, text in (("a.json", '{"a": "\u00e9"}'), ("b.json", "{"), ("c.json", '{"a": NaN}'),
                       ("d.json", '{"_n": "x", "_n": "y"}')):
        p = base_file(name, text=text)
        refused(p, ask + "%s cannot be read" % p)
    refused(base_file("e.json", text="[]"), ask + "%s/e.json is not an object" % folder)
    refused(_shipped("synth"), ask + "a synthetic data set's configuration")

    def less(d):
        del d["best_fit"]["epochs"], d["search"]["trial"]["mem"]
    p = base_file("less.json", less)
    exc = refused(p, key=None)
    assert [x["line"] for x in exc.problems] == _reference([{"validate": _json(p)}])[0]["validate"]
    assert {x["key"] for x in exc.problems} == {"best_fit.epochs", "search.trial.mem"}
    p = base_file("more.json", lambda d: d.update(extra=1))
    assert refused(p, key="extra").line == _reference([{"validate": _json(p)}])[0]["validate"][0]
    p = base_file("notours.json", lambda d: d.update(kind="other"))
    assert refused(p, key="kind").line == _reference([{"validate": _json(p)}])[0]["validate"][0]

    # a base wrong only in what is replaced serves
    def wrong(d):
        d["search"]["flow"] = {"_note": "kept", "num_bins": 8, "stranger": 1}
        d["search"]["gp_rounds"] = 0
    got = B.write_pipeline(prj, base_file("wrong.json", wrong))
    assert _json(out)["search"]["flow"] == dict(one["search"]["flow"], _note="kept")
    assert {"search.flow.num_bins", "search.flow.stranger"} < {c["key"] for c in got["changed"]}
    # the rules between a list of searches and the job sizes need the whole configuration
    many = _block(campaigns=("S-A1", "S-A2-only"))
    many["searches"][0]["max_cores"] = 1
    many["searches"][1]["name"] = "S-A1"
    assert B.validate_search(prj, many) == []
    B.save_search(prj, many)
    state = _snapshot(prj.folder)
    exc = refused(giulia, key="searches")
    d = dict(copy.deepcopy(base), searches=many["searches"], search=dict(
        {k: v for k, v in base["search"].items() if k not in ("campaign", "arm")},
        **many["search"]))
    assert [x["line"] for x in exc.problems] == _reference([{"validate": d}])[0]["validate"] \
        and len(exc.problems) == 2, exc.problems
    # a search.json edited by hand into a search the tuner refuses
    B.save_search(prj, one)
    sp = os.path.join(prj.folder, "config", "search.json")
    good = _bytes(sp)
    d = json.loads(good)
    d["block"]["search"].update(campaign="S-A2", space_overrides={"margin": [0.3, 0.6]})
    with open(sp, "w") as f:
        json.dump(d, f)
    exc = _refused(lambda: B.write_pipeline(prj, giulia), "Search ranges")
    assert exc.line == _direct(d["block"])[0]
    with open(sp, "wb") as f:
        f.write(good)
    # a pipeline.json changed by hand: kept; as its own base its other keys are kept
    d = _json(out)
    d["search"]["gp_seed"] = 12345
    with open(out, "w") as f:
        json.dump(d, f)
    state = _snapshot(prj.folder)
    exc = refused(giulia, "config/pipeline.json was changed since the tool wrote it")
    assert exc.what == "Move it, or name it as the base."
    B.write_pipeline(prj, out)
    assert _json(out)["search"]["gp_seed"] == 12345 and _json(out)["search"]["gp_rounds"] == 7
    B.write_pipeline(prj, giulia)       # the tool's own again
    prj2 = _new("t95g2")                # a file the tool never wrote
    B.save_search(prj2, one)
    shutil.copy(giulia, os.path.join(prj2.folder, "config", "pipeline.json"))
    _refused(lambda: B.write_pipeline(prj2, giulia), "Pipeline configuration",
             "config/pipeline.json was changed since the tool wrote it")
    assert _snapshot(os.path.join(_REPO, "hpc")) == hpc, "hpc/ was changed"
    assert _json(giulia) == base
    # notes inside a list of searches follow their search
    old = {"searches": [{"name": "A", "_n": "a", "campaign": "x"}, {"name": "B"}], "search": {}}
    assert B._merged(old, {"searches": [{"name": "A", "campaign": "y"}], "search": {}}) == {
        "searches": [{"name": "A", "_n": "a", "campaign": "y"}], "search": {}}
    print("[T95g] giulia and linddup as bases, one search and lists, each accepted by the "
          "pipeline's load_config; every note kept, only the search's keys differ; hpc/ and the "
          "bases byte for byte; %d calls refused, nothing written" % len(n))


_ALONE = r"""
import json, os, sys, types
sys.path.insert(0, sys.argv[1])
sentinel = types.ModuleType("config")
sys.modules["config"] = sentinel
from sbitool import builder as B
from sbitool import project as P
had = {m for m in ("torch", "skopt", "sbi") if m in sys.modules}
import numpy as np
state = np.random.get_state()
prj = P.create(sys.argv[2], "prj")
base = json.load(open(sys.argv[3]))
block = {"searches": None, "search": {k: base["search"][k] for k in B.SEARCH_KEYS + ("campaign", "arm")}}
B.space(prj, block["search"]["shape_anchors"])
assert B.validate_search(prj, dict(block, search=dict(block["search"], campaign="S-A25")))[0]["key"] == "search.campaign"
B.save_search(prj, block)
B.write_pipeline(prj, sys.argv[3])
assert sys.modules["config"] is sentinel
assert os.path.join(sys.argv[1], "hpc", "pipeline") not in sys.path
assert not [m for m in sys.modules if m.startswith("_sbitool_builder")]
assert not sys.dont_write_bytecode
assert all(np.array_equal(a, b) for a, b in zip(state, np.random.get_state()))
print(json.dumps([sorted(had), sorted(m for m in ("torch", "skopt", "sbi") if m in sys.modules)]))
"""


def test_t95h_process():
    hpc, cache = os.path.join(_REPO, "hpc"), _tmpdir("pycache")
    before = _snapshot(hpc)
    env = dict(os.environ, PYTHONPYCACHEPREFIX=cache)       # where any bytecode would go
    env.pop("PYTHONDONTWRITEBYTECODE", None)
    r = subprocess.run([sys.executable, "-c", _ALONE, _REPO, _tmpdir("alone"),
                        _shipped("giulia")], capture_output=True, text=True, env=env, timeout=300)
    assert r.returncode == 0, r.stderr[-2000:]
    had, has = json.loads(r.stdout)
    assert had == has == [], (had, has)
    written = [os.path.join(d, f) for d, _s, fs in os.walk(cache) for f in fs]
    assert any("builder" in f for f in written) and not [f for f in written if "/hpc/" in f]
    assert _snapshot(hpc) == before
    # in this process, beside torch
    try:
        import torch
    except ImportError as exc:
        raise unittest.SkipTest("no torch: its generator is not looked at (%s)" % exc)
    prj = _new("t95h")
    config, a, b = sys.modules.get("config"), torch.get_rng_state(), np.random.get_state()
    B.save_search(prj, _block_of(_shipped("linddup")))
    B.space(prj)
    B.write_pipeline(prj, _shipped("linddup"))
    assert sys.modules.get("config") is config and torch.equal(a, torch.get_rng_state())
    assert all(np.array_equal(x, y) for x, y in zip(b, np.random.get_state()))
    print("[T95h] alone: neither torch, sbi nor skopt imported, `config` the caller's, no "
          "bytecode of hpc/; both global generators as they were")


def _app(prj, factory=None):
    """() -> a client of one server over the project (block 93's test client)."""
    from sbitool import server as S
    from sbitool.tests import test_smoke_tool_server_project as T93
    app = S.create_app({}, T93.TOKEN, port=T93.PORT, project=prj, factory=factory)
    return lambda: T93.Client(app)


def test_t95i_server():
    from sbitool import server_project as SP
    from sbitool.tests import test_smoke_tool_server_project as T93
    _CLEAN.append(T93._cleanup)
    assert SP.ACCESS["builder"] == {
        "architecture": "read", "space": "read", "validate_search": "read", "read_search": "read",
        "save_search": "write", "write_pipeline": "write"}
    prj, giulia = T93._project("t95i"), _shipped("giulia")
    block, man = _block_of(giulia), {
        "name": "m", "arm": "A1", "M": 2, "p": 5, "W": 128, "parameters": {"names": list("abcde")},
        "architecture": dict({k: 1 for k in B.HP_KEYS.values()}, backbone="dsn",
                             z_score_theta="none", z_score_x="none")}
    factory, fakes = T93._faked("embeddings")
    c = _app(prj, factory)()
    path = os.path.join(prj.folder, "config", "search.json")

    def six():
        """Every method once, and its refusal."""
        T93._problem(c.call("builder", "architecture", 400), "No model",
                     "the project has no model")
        T93._problem(c.call("builder", "space", 400), "No model")
        assert c.call("builder", "read_search") is None
        T93._problem(c.call("builder", "write_pipeline", 400, base_path=giulia),
                     "Pipeline configuration", "no search is saved")
        sa = {"p": 23, "embedding_dim": 64, "d_theta": 23}
        assert c.call("builder", "space", shape=sa) == B.space(prj, sa)
        bad = _block({"margin": [0.3, 0.6]}, campaigns=("S-A2", "S-A2-only"))
        want = B.validate_search(prj, bad)
        assert c.call("builder", "validate_search", ranges=bad) == want and len(want) == 2
        e = c.call("builder", "save_search", 400, block=bad)
        assert e["problems"] == want and T93._problem(e)["line"] == want[0]["line"]
        assert not os.path.exists(path)
        got = c.call("builder", "save_search", block=block)
        assert got == c.call("builder", "read_search") == B.read_search(prj)
        assert got["block"] == block and c.call("builder", "validate_search", ranges=block) == []
        assert c.call("builder", "space")["shape"] == sa
        r = c.call("builder", "write_pipeline", base_path=giulia)
        assert r["changed"] == [] and _json(r["path"]) == _json(giulia)
        T93._problem(c.call("builder", "write_pipeline", 400, base_path=_shipped("synth")),
                     "Pipeline configuration", key="base_path")
        with mock.patch.object(B, "_bundle", lambda _p: types.SimpleNamespace(
                manifest=man, sha256="0" * 64, training=lambda: None)):
            a = c.call("builder", "architecture")
        assert a["hp"]["D"] == 5 and a["hp"]["W"] == 128 and a["chosen"] is None
        for f in ("search.json", "pipeline.json"):
            os.remove(os.path.join(os.path.dirname(path), f))
    six()
    fakes["embeddings"].gate("load")
    a = c.job("embeddings", "run", subject=T93.SUBJ, step="load")
    assert fakes["embeddings"].started["load"].wait(T93.WAIT_S)
    t0 = time.time()
    six()
    dt = time.time() - t0
    assert c.look(a)["state"] == "running" and dt < T93.WAIT_S, dt
    fakes["embeddings"].go["load"].set()
    assert c.wait(a)["state"] == "done"
    for m in SP.ACCESS["builder"]:      # none is a job
        assert c.job("builder", m, 400)["problem"], m
    T93._problem(c.call("builder", "save_search", 400), "The request")
    print("[T95i] six methods answered and refused as the engine does, before and during a run "
          "(%.1f s)" % dt)


CHECKS = [(k, v) for k, v in list(globals().items()) if k.startswith("test_t95")]


def main():
    rows, bad, t0 = [], 0, time.time()
    only = set(sys.argv[1:])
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
                rows.append((name, "FAIL", traceback.format_exc()[-3000:], time.time() - t1))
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
