#!/usr/bin/env python3
"""Smoke test of block 86a: the sequence the engines share
(sbitool/stepping.py; specs/SPEC.md, "Blocks 86 to 90, section 0", P2).

A fake layout of two steps ("a" First, "b" Second, which needs a) on a real
project (block 80) with one recording of a few bytes, and a second fake layout
whose step needs a step of the first one. Every comparison is exact: no
tolerance is used.

Checks
    test_order            the calls of run in the entry's order; the record's fields;
                          the arrays a needed step hands over; the return value
    test_unknown_step     the exact refusal; an unknown route; nothing written
    test_needs            a needed step not run, then stale: the exact refusal lines
    test_cancel           before, inside and after compute: no record, the older
                          record's bytes untouched, the step named
    test_digests_before   compute changes the recording, then the needed record: the
                          new record keeps the digests from before and is stale
    test_params           params laid over the file's configuration, normalised,
                          recorded as at the start; the file unchanged; refusals; context
    test_context_keys     a context binds only the keys of the layout that runs: another
                          layout's value out of its range does not refuse, its own does
    test_params_first     a file value outside the context's range, replaced by params, runs;
                          not replaced, refused; an unreadable file refused in any case
    test_states           a changed key of a makes b stale (upstream); of b, only b
    test_route            route "hpc" recorded
    test_raises           a compute that raises leaves no record, and an older one as it was
    test_other_layout     a need of another layout: names in the refusal, staleness
                          followed, a missing upstream entry refused

Run
    PYTHONDONTWRITEBYTECODE=1 python3 sbitool/tests/test_smoke_tool_stepping.py [check ...]
        Prints a PASS / FAIL / ERROR table, then the full message of every
        failure. Exit 1 if any check failed or errored.

Pure ASCII, LF only.
"""

import os
import shutil
import sys
import tempfile
import time
import traceback

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np

from sbitool import progress as PG
from sbitool import project as P
from sbitool import results as R
from sbitool import stepping as S
from sbitool import toolconfig as T
from sbitool import problems as PB
from sbitool.problems import Refusal

_TMP = []
SUBJ = "batch1/well_A1"
KA = "processing.extraction.detection.detect_threshold"     # default 5.0
KB = "processing.bursts.min_spikes"                         # default 3
KD = "dynamics.pca.n_components"                            # default 3
WHAT_CANCEL = "Nothing of this step was recorded; the steps before it stay done."


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)


def _write(path, content):
    with open(path, "wb") as f:
        f.write(content)


def _setup(tag):
    """A real project whose source "batch1" holds the recording "well_A1"."""
    top = _tmpdir(tag)
    data = os.path.join(top, "data")
    os.makedirs(data)
    rec = os.path.join(data, "well_A1.dat")
    _write(rec, b"\x01\x02" * 50)
    prj = P.create(top, "prj")
    prj.add_source("recordings", data, label="batch1", adapter="spikeinterface",
                   pattern="*.dat", options={"reader": "binary"})
    assert [e["subject"] for e in prj.recordings()] == [SUBJ]
    return prj, rec


def _inputs(project, subject):
    path = next(e["path"] for e in project.recordings() if e["subject"] == subject)
    return {"source": R.digest_source(project, path)}


def _compute_a(ctx):
    return {"x": np.arange(4) * ctx.params[KA]}, {"thr": ctx.params[KA]}, ()


def _compute_b(ctx):
    x = ctx.need("processing", "a")["arrays"]["x"]
    return {"y": x + ctx.params[KB]}, {"n": int(x.size)}, ()


def _layout(a=_compute_a, b=_compute_b, inputs=_inputs):
    return S.Layout("processing", "Processing",
                    (S.Step("a", "First", (), (KA,)),
                     S.Step("b", "Second", (("processing", "a"),), (KB,))),
                    inputs, {"a": a, "b": b}, lambda project, subject, cfg: {})


def _raised(cls, fn, name=None, line=None, what=None):
    try:
        fn()
    except cls as exc:
        assert type(exc) is cls, type(exc)
        for got, want in ((exc.name, name), (exc.line, line), (exc.what, what)):
            assert want is None or got == want, "%r, expected %r" % (got, want)
        return exc
    raise AssertionError("not refused (expected %s: %s)" % (cls.__name__, line))


def _snapshot(folder):
    """{relative path: bytes, or None for a folder}, the digests' memo left out."""
    out = {}
    for dp, dn, fn in os.walk(folder):
        for d in dn:
            out[os.path.relpath(os.path.join(dp, d), folder) + "/"] = None
        for f in fn:
            if f != R.DIGEST_MEMO:
                with open(os.path.join(dp, f), "rb") as h:
                    out[os.path.relpath(os.path.join(dp, f), folder)] = h.read()
    return out


def _states(layout, prj, cfg=None):
    return {k: v["state"] for k, v in S.states(layout, prj, SUBJ, cfg).items()}


def test_order():
    prj, rec = _setup("order")
    log, seen = [], []

    def compute_b(ctx):
        log.append("compute")
        assert (ctx.project, ctx.subject, ctx.step) == (prj, SUBJ, "b")
        assert ctx.params == {KB: 3} and set(ctx.cfg) == set(T.keys())
        assert ctx.record_dir == R.record_dir(prj, "processing", SUBJ)
        rep = PG.Reporter("Second", ["units"], callback=ctx.progress, min_interval_s=0)
        rep.start("units", total=2)
        for _ in range(2):
            ctx.check()
            rep.update(advance=1)
        rep.finish()
        os.makedirs(os.path.join(ctx.record_dir, "figures"), exist_ok=True)
        fig = os.path.join(ctx.record_dir, "figures", "f.txt")
        _write(fig, b"f")
        arrays, summary, _ = _compute_b(ctx)
        return arrays, summary, [fig]

    def cancel():
        log.append("cancel")
        return False

    lay = _layout(b=compute_b)
    assert _states(lay, prj) == {"a": "not_run", "b": "not_run"}
    ra = S.run(lay, prj, SUBJ, "a")
    # b: every call of the sequence recorded, in the order it happens
    spied = [(S.toolconfig, "read"), (R, "state"), (R, "digest"), (S, "_now_utc"), (R, "write"),
             (R, "read_record")]
    kept, depth = [getattr(m, n) for m, n in spied], [0]

    def spy(name, fn):
        def call(*args, **kwargs):
            if depth[0] == 0 or name == "write":     # not the calls inside another one
                log.append(name)
            depth[0] += 1
            try:
                return fn(*args, **kwargs)
            finally:
                depth[0] -= 1
        return call
    try:
        for (m, n), fn in zip(spied, kept):
            setattr(m, n, spy(n, fn))
        rb = S.run(lay, prj, SUBJ, "b", progress=seen.append, cancel=cancel)
    finally:
        for (m, n), fn in zip(spied, kept):
            setattr(m, n, fn)
    # "read_record" after "compute": ctx.need (results.read calls it)
    assert log == ["read", "state", "digest", "_now_utc", "cancel", "compute", "cancel",
                   "cancel", "read_record", "cancel", "_now_utc", "write", "read_record"], log
    assert [q["done"] for q in seen] == [0, 1, 2, 2] and set(seen[0]) == set(PG.RECORD_KEYS)
    assert "arrays" not in rb and rb == R.read_record(prj, "processing", SUBJ, "b")
    assert rb["params"] == {KB: 3} and rb["inputs"] == {"source": R.digest_file(rec)}
    assert rb["needs"] == {"processing:a": ra["digest"]} and ra["needs"] == {}
    assert rb["route"] == "local" and rb["summary"] == {"n": 4}
    assert rb["outputs"]["files"] == ["figures/f.txt"]
    t = rb["timing"]
    assert t["started_utc"] <= t["finished_utc"] and t["elapsed_s"] >= 0
    y = R.read(prj, "processing", SUBJ, "b")["arrays"]["y"]
    assert np.array_equal(y, np.arange(4) * 5.0 + 3)
    assert _states(lay, prj) == {"a": "done", "b": "done"}


def test_unknown_step():
    prj, _ = _setup("unknown")
    before = _snapshot(prj.folder)
    lay = _layout()
    _raised(S.StepRefused, lambda: S.run(lay, prj, SUBJ, "zz"), "Unknown step",
            "zz is not a step of Processing")
    _raised(S.StepRefused, lambda: S.run(lay, prj, SUBJ, "a", route="cluster"), "Unknown route")
    assert _snapshot(prj.folder) == before


def test_needs():
    prj, _ = _setup("needs")
    calls = []

    def compute_b(ctx):
        calls.append(1)
        return _compute_b(ctx)
    lay = _layout(b=compute_b)
    before = _snapshot(prj.folder)
    exc = _raised(S.StepRefused, lambda: S.run(lay, prj, SUBJ, "b"), "Second",
                  "Processing, First: not run", "Run that step first.")
    assert exc.as_problem()["severity"] == "refuse"
    assert _snapshot(prj.folder) == before and not calls
    S.run(lay, prj, SUBJ, "a")
    S.run(lay, prj, SUBJ, "b")
    T.set_value(prj, KA, 6)
    before = _snapshot(prj.folder)
    _raised(S.StepRefused, lambda: S.run(lay, prj, SUBJ, "b"), "Second",
            "Processing, First: stale (%s: ran with 5.0, now 6.0)" % KA, "Run that step first.")
    assert _snapshot(prj.folder) == before and len(calls) == 1


def test_cancel():
    prj, _ = _setup("cancel")
    calls, stop, how = [], [False], ["ctx"]
    assert S.Cancelled is PB.Cancelled and S.CANCELLED_WHAT is PB.CANCELLED_WHAT
    assert S.CANCELLED_WHAT == WHAT_CANCEL

    def compute_a(ctx):
        calls.append("in")
        if stop[0] == "inside":
            stop[0] = True
            line = "First: cancelled"
            if how[0] == "ctx":
                _raised(S.Cancelled, ctx.check, "Cancelled", line, WHAT_CANCEL)
                ctx.check()
            S.check(ctx.cancel)         # another line: run gives the step's
            raise AssertionError("check did not raise")
        stop[0] = stop[0] == "after"
        calls.append("out")
        return _compute_a(ctx)
    lay = _layout(a=compute_a)

    def go(when):
        del calls[:]
        stop[0] = when
        exc = _raised(S.Cancelled, lambda: S.run(lay, prj, SUBJ, "a", params={KA: 7},
                                                 cancel=lambda: stop[0] is True),
                      "Cancelled", "First: cancelled", WHAT_CANCEL)
        assert isinstance(exc, Refusal)
        return list(calls)
    order = ((True, []), ("inside", ["in"]), ("after", ["in", "out"]))
    before = _snapshot(prj.folder)
    for when, want in order:                       # no record before
        assert go(when) == want, when
        assert _snapshot(prj.folder) == before, when
    how[0] = "plain"
    assert go("inside") == ["in"]
    stop[0] = False
    S.run(lay, prj, SUBJ, "a", cancel=lambda: stop[0] is True)
    before = _snapshot(prj.folder)
    for when, want in order:                       # an older record
        assert go(when) == want, when
        assert _snapshot(prj.folder) == before, when
    assert _states(lay, prj)["a"] == "done"
    S.check(None)
    S.check(lambda: False)
    _raised(S.Cancelled, lambda: S.check(lambda: True), "Cancelled", "Step: cancelled")
    _raised(S.Cancelled, lambda: S.check(lambda: True, "Map"), "Cancelled", "Map: cancelled")

    def partial(ctx):                   # a step that keeps finished parts: its own `what` stays
        raise PB.Cancelled("chains: stopped", "The finished chains are kept.")
    _raised(S.Cancelled, lambda: S.run(_layout(a=partial), prj, SUBJ, "a"), "Cancelled",
            "First: cancelled", "The finished chains are kept.")


def test_digests_before():
    prj, rec = _setup("digests")
    old = R.digest_file(rec)

    def compute_a(ctx):
        _write(rec, b"\x03" * 333)
        return _compute_a(ctx)
    r = S.run(_layout(a=compute_a), prj, SUBJ, "a")
    new = R.digest_file(rec)
    assert old != new and r["inputs"] == {"source": old}, r["inputs"]
    st = S.states(_layout(), prj, SUBJ)["a"]
    assert st == {"state": "stale", "reasons": ["source: the recording changed"]}, st
    # the needed record rewritten while b computes
    ra = S.run(_layout(), prj, SUBJ, "a")

    def compute_b(ctx):
        out = _compute_b(ctx)
        time.sleep(1.1)      # so that the new record differs even in its whole seconds
        S.run(_layout(), prj, SUBJ, "a")
        return out
    rb = S.run(_layout(b=compute_b), prj, SUBJ, "b")
    now = R.digest(prj, "processing", SUBJ, "a")
    assert now != ra["digest"] and rb["needs"] == {"processing:a": ra["digest"]}
    st = S.states(_layout(), prj, SUBJ)
    assert st["a"]["state"] == "done", st
    assert st["b"] == {"state": "stale", "reasons": ["processing:a ran again after it"]}, st


def test_params():
    prj, _ = _setup("params")
    T.set_value(prj, KA, 6.0)
    T.set_value(prj, KB, 4)
    before = _snapshot(os.path.join(prj.folder, "config"))
    cfg = S.config(prj, {KA: 8})
    assert cfg[KA] == 8.0 and type(cfg[KA]) is float and cfg[KB] == 4
    assert S.config(prj) == T.read(prj)

    def compute_a(ctx):
        out = _compute_a(ctx)
        ctx.params[KA] = ctx.cfg[KA] = 99.0        # the record keeps the values at the start
        return out
    lay = _layout(a=compute_a)
    r = S.run(lay, prj, SUBJ, "a", params={KA: 8})
    assert r["params"] == {KA: 8.0} and r["summary"] == {"thr": 8.0}
    assert S.states(lay, prj, SUBJ)["a"]["reasons"] == ["%s: ran with 8.0, now 6.0" % KA]
    assert _states(lay, prj, S.config(prj, {KA: 8}))["a"] == "done"
    assert _snapshot(os.path.join(prj.folder, "config")) == before
    # refusals as toolconfig raises them
    whole = _snapshot(prj.folder)
    exc = _raised(T.ConfigRefused, lambda: S.run(lay, prj, SUBJ, "a", params={KA: 99}),
                  "Configuration", "%s: 99 is outside 2 to 15" % KA)
    assert exc.key == KA and [q["key"] for q in exc.problems] == [KA]
    _raised(T.ConfigRefused, lambda: S.config(prj, {"nope": 1}))
    _raised(T.ConfigRefused, lambda: S.config(prj, {KA: "five"}))
    # the context reaches validation
    k = "diagnostics.draws.per_observation"
    ha = {"heldout_arrays": {"n_post": 1000}}
    _raised(T.ConfigRefused, lambda: S.config(prj, {k: 500}, {"heldout_arrays": {"n_post": 200}}),
            line="%s: 500 is outside 50 to 200" % k)
    assert S.config(prj, {k: 500}, ha)[k] == 500
    _raised(T.ConfigRefused, lambda: S.config(prj, {"dynamics.span.start_s": 31},
                                              {"T_rec": 30.0}))
    assert _snapshot(prj.folder) == whole


def test_context_keys():
    """D-307 (6): a context binds the keys of the layout that runs, and no other."""
    prj, _ = _setup("ctxkeys")
    own, foreign, ctx = "dynamics.span.start_s", "inference.span.end_s", {"T_rec": 20.0}
    lay = S.Layout("dynamics", "Neuronal dynamics",
                   (S.Step("a", "First", (), (own,)),
                    S.Step("b", "Second", (("dynamics", "a"),), (KD,))), _inputs,
                   {"a": lambda c: ({}, {}, ()), "b": lambda c: ({}, {}, ())}, None)
    assert S.layout_keys(lay) == {own, KD}
    bad_own, bad_foreign = "%s: 25 is outside 0 to 20" % own, "%s: 30 is outside 0 to 20" % foreign

    def st(**kw):
        return {k: v["state"] for k, v in S.states(lay, prj, SUBJ, **kw).items()}
    T.set_value(prj, foreign, 30.0)
    for s in ("a", "b"):
        S.run(lay, prj, SUBJ, s, context=ctx)
        S.run(lay, prj, SUBJ, s, params={KD: 3}, context=ctx)
    assert st(context=ctx) == st() == {"a": "done", "b": "done"}
    assert S.config(prj, context=ctx, keys=[own])[foreign] == 30.0
    # without `keys`: every key is held to the context, as before
    for params in (None, {KD: 3}):
        _raised(T.ConfigRefused, lambda: S.config(prj, params, ctx), line=bad_foreign)
    # foreign values given as params: held to what a read without the context checks
    assert S.config(prj, {foreign: 40}, ctx, [own])[foreign] == 40.0
    _raised(T.ConfigRefused, lambda: S.config(prj, {KA: 99}, ctx, [own]),
            line="%s: 99 is outside 2 to 15" % KA)
    # the layout's own key: refused, also for the step that does not use it
    before = _snapshot(prj.folder)
    for s in ("a", "b"):
        _raised(T.ConfigRefused, lambda: S.run(lay, prj, SUBJ, s, params={own: 25}, context=ctx),
                line=bad_own)
    assert _snapshot(prj.folder) == before
    T.set_value(prj, own, 25.0)
    for s in ("a", "b"):
        exc = _raised(T.ConfigRefused, lambda: S.run(lay, prj, SUBJ, s, context=ctx),
                      line=bad_own)
        assert [q["key"] for q in exc.problems] == [own]
    _raised(T.ConfigRefused, lambda: st(context=ctx), line=bad_own)
    assert st() == {"a": "stale", "b": "stale"}         # no context: readable, and judged


def test_params_first():
    """params replace the file's values BEFORE the context judges the result."""
    prj, _ = _setup("pfirst")
    k, k2 = "diagnostics.draws.per_observation", "diagnostics.sbc.bins"
    ctx = {"heldout_arrays": {"n_post": 40}}
    lay = S.Layout("diagnostics", "Network diagnostics", (S.Step("a", "First", (), (k, k2)),),
                   lambda p, s: {}, {"a": lambda c: ({}, {"S": c.params[k]}, ())}, None)
    line = "%s: 100 is outside 40 to 40" % k            # the file's value: the default, 100

    def go(params=None):
        return S.run(lay, prj, None, "a", params=params, context=ctx)
    r = go({k: 40})
    assert r["params"][k] == 40 and r["summary"] == {"S": 40}
    assert S.config(prj, {k: 40}, ctx)[k] == 40         # every key held to the context
    assert T.read(prj)[k] == 100
    # the converse: nothing replaces it, or params give another key or a bad value
    _raised(T.ConfigRefused, go, line=line)
    _raised(T.ConfigRefused, lambda: go({k2: 12}), line=line)
    _raised(T.ConfigRefused, lambda: S.config(prj, {k2: 12}, ctx), line=line)
    _raised(T.ConfigRefused, lambda: go({k: 50}), line="%s: 50 is outside 40 to 40" % k)
    # the context's defaults are completed as before
    bs = {"bundle_sample": {"n_post": 300, "seed": 7, "M": 5}}
    for keys in (None, [k2]):
        cfg = S.config(prj, {k2: 12}, bs, keys)
        assert (cfg["inference.n_post"], cfg["inference.seed"], cfg[k2]) == (300, 7, 12)
    # a file that is unreadable by itself is refused, whatever params hold
    path = T.write(prj, dict(T.read(prj), **{k2: 12}))
    with open(path) as f:
        text = f.read()
    assert '"sbc.bins": 12' in text
    _write(path, text.replace('"sbc.bins": 12', '"sbc.bins": 99').encode("ascii"))
    for params in (None, {k: 40}, {k: 40, k2: 12}):
        _raised(T.ConfigRefused, lambda: go(params), "Configuration file",
                "%s: 99 is outside 5 to 40" % k2)


def test_states():
    prj, _ = _setup("states")
    lay = _layout()
    S.run(lay, prj, SUBJ, "a")
    S.run(lay, prj, SUBJ, "b")
    up = S.own_upstream(lay, prj, SUBJ, S.config(prj))
    src = _inputs(prj, SUBJ)
    assert up == {("processing", "a"): {"params_now": {KA: 5.0}, "inputs_now": src, "needs": ()},
                  ("processing", "b"): {"params_now": {KB: 3}, "inputs_now": src,
                                        "needs": (("processing", "a"),)}}, up
    T.set_value(prj, KA, 6)
    st = S.states(lay, prj, SUBJ)
    assert st["a"] == {"state": "stale", "reasons": ["%s: ran with 5.0, now 6.0" % KA]}, st
    assert st["b"] == {"state": "stale", "reasons": ["processing:a is stale"]}, st
    T.set_value(prj, KA, 5)
    assert _states(lay, prj) == {"a": "done", "b": "done"}
    T.set_value(prj, KB, 5)
    assert _states(lay, prj) == {"a": "done", "b": "stale"}


def test_te1_by_recording():
    """block E1: of a by_recording key a step's params are its own recording's list; another
    recording's list is no cause; one added, changed or removed is; every other key as before."""
    prj, _ = _setup("te1")
    K, other, seen = T.EXCLUDED_HERE, "batch1/well_B2", []

    def compute(ctx):
        seen.append((ctx.params, ctx.cfg[K]))
        return {}, {}, ()
    lay = S.Layout("processing", "Processing", (S.Step("a", "First", (), (KA, K)),), _inputs,
                   {"a": compute}, None)
    step, cfg = lay.steps[0], dict(T.defaults(), **{K: {SUBJ: [4]}})
    assert S.step_params(step, cfg) == {KA: 5.0, K: {SUBJ: [4]}}
    assert S.step_params(step, cfg, other) == {KA: 5.0, K: []}
    mine = S.step_params(step, cfg, SUBJ)
    mine[K].append(5)
    assert cfg[K] == {SUBJ: [4]}, "step_params gave the configuration's own list"
    S.run(lay, prj, SUBJ, "a")
    assert R.read_record(prj, "processing", SUBJ, "a")["params"] == {KA: 5.0, K: []}
    for value, want in (({other: [1]}, "done"), ({SUBJ: [4], other: [1]}, "stale")):
        T.set_value(prj, K, value)
        assert _states(lay, prj) == {"a": want}, value
    S.run(lay, prj, SUBJ, "a")
    assert seen[-1] == ({KA: 5.0, K: [4]}, {SUBJ: [4], other: [1]}), seen[-1]
    for value, want in (({SUBJ: [4]}, "done"), ({SUBJ: [4, 5]}, "stale"), ({}, "stale")):
        T.set_value(prj, K, value)
        assert _states(lay, prj) == {"a": want}, value
    assert S.states(lay, prj, SUBJ)["a"]["reasons"] == ["%s: ran with [4], now []" % K]


def test_route():
    prj, _ = _setup("route")
    assert S.run(_layout(), prj, SUBJ, "a", route="hpc")["route"] == "hpc"
    assert R.read_record(prj, "processing", SUBJ, "a")["route"] == "hpc"
    assert _states(_layout(), prj)["a"] == "done"


def test_raises():
    prj, _ = _setup("raises")

    def boom(ctx):
        raise RuntimeError("boom")
    before = _snapshot(prj.folder)
    _raises_boom(lambda: S.run(_layout(a=boom), prj, SUBJ, "a"))
    assert _snapshot(prj.folder) == before
    assert _states(_layout(), prj)["a"] == "not_run"
    S.run(_layout(), prj, SUBJ, "a")
    before = _snapshot(prj.folder)
    _raises_boom(lambda: S.run(_layout(a=boom), prj, SUBJ, "a"))
    assert _snapshot(prj.folder) == before
    assert _states(_layout(), prj)["a"] == "done"


def _raises_boom(fn):
    try:
        fn()
    except RuntimeError as exc:
        assert str(exc) == "boom"
        return
    raise AssertionError("the exception of compute did not pass")


def test_other_layout():
    prj, _ = _setup("other")
    proc = _layout()

    def compute_d(ctx):
        return {"z": ctx.need("processing", "b")["arrays"]["y"]}, {}, ()

    def dyn(**changes):
        lay = S.Layout("dynamics", "Neuronal dynamics",
                       (S.Step("d", "Third", (("processing", "b"),), (KD,)),), _inputs,
                       {"d": compute_d}, lambda p, s, cfg: S.own_upstream(proc, p, s, cfg))
        return lay._replace(**changes)
    named = dyn(need_names={("processing", "b"): ("Processing", "Second")})
    _raised(S.StepRefused, lambda: S.run(named, prj, SUBJ, "d"), "Third",
            "Processing, Second: not run")
    _raised(S.StepRefused, lambda: S.run(dyn(), prj, SUBJ, "d"), "Third",
            "processing, b: not run")          # without need_names: the ids
    S.run(proc, prj, SUBJ, "a")
    rb = S.run(proc, prj, SUBJ, "b")
    r = S.run(named, prj, SUBJ, "d")
    assert r["needs"] == {"processing:b": rb["digest"]}
    assert set(S.states(named, prj, SUBJ)) == {"d"} and _states(named, prj)["d"] == "done"
    T.set_value(prj, KA, 6)                     # two steps up, in the other layout
    assert _states(named, prj)["d"] == "stale"
    _raised(S.StepRefused, lambda: S.run(named, prj, SUBJ, "d"), "Third",
            "Processing, Second: stale (processing:a is stale)")
    try:
        S.states(dyn(upstream=None), prj, SUBJ)
        raise AssertionError("a needed step without an upstream entry was accepted")
    except ValueError as exc:
        assert "processing:b" in str(exc), exc
    # a need of the model's layout is read with subject None
    R.write(prj, "diagnostics", None, "heldout", {"h": np.ones(2)}, {}, {}, {}, {}, "local",
            {"started_utc": "2026-12-22T10:00:00Z", "finished_utc": "2026-12-22T10:00:00Z",
             "elapsed_s": 0.0})
    emb = S.Layout("embeddings", "Embeddings",
                   (S.Step("e", "Fourth", (("diagnostics", "heldout"),), ()),), _inputs,
                   {"e": lambda ctx: (ctx.need("diagnostics", "heldout")["arrays"], {}, ())},
                   lambda p, s, cfg: {("diagnostics", "heldout"):
                                      {"params_now": {}, "inputs_now": {}, "needs": ()}})
    r = S.run(emb, prj, SUBJ, "e")
    assert r["needs"] == {"diagnostics:heldout": R.digest(prj, "diagnostics", None, "heldout")}
    assert _states(emb, prj)["e"] == "done"


CHECKS = [(f.__name__, f) for f in
          (test_order, test_unknown_step, test_needs, test_cancel, test_digests_before,
           test_params, test_context_keys, test_params_first,
           test_states, test_te1_by_recording, test_route, test_raises, test_other_layout)]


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
