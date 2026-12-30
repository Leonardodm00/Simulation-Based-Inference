#!/usr/bin/env python3
"""Smoke test of block 82: result records, staleness, the store inside the
project (specs/SPEC.md block 82, checks T82*).

Block 80's module is not used here: the project is a duck-typed stand-in
(`FakeProject`) with block 80's `path_for(folder, *parts, parents=False)`,
`describe(list_sources=False)` and `recordings()` as its SPEC entry states
them. The orchestrator re-runs the suite with the real Project at the merge.

A check that cannot run here raises unittest.SkipTest("<reason>"), so the
summary shows why.

Checks
    test_t82a_roundtrip      write / read: arrays bit for bit with dtypes; the JSON's
                             fields; ASCII; the npz is written before the JSON (a write
                             interrupted between the two leaves no readable record);
                             write's refusals
    test_t82b_chain          a -> b -> c and an unrelated d: changing a key of b makes b
                             and c stale, not a and d (mirror of kit check D-245.10)
    test_t82c_rerun          a needed step written again after its dependent: the
                             dependent is stale "ran again after it", also with identical
                             arrays (the timing differs, so the digest does)
    test_t82d_digests        a changed recording -> stale "source"; the same content at
                             another path -> the same digest_source (file and folder);
                             the memo is used on a second call
    test_t82e_load_folder    a folder written in another project with the same recording
                             content at another path is accepted and copied; another
                             recording's digest refused with the exact line; a damaged
                             npz refused; an unknown label refused
    test_t82f_damaged        truncated npz, JSON not parseable, wrong schema: misses;
                             entries lists them as damaged
    test_t82g_nothing_outside  a snapshot of the project's parent and of the copied
                             folder: only the project's folder changes
    test_t82h_cache          test_smoke_tool_cache.py's added check (default_root with a
                             project); that suite's other checks are run by that suite
    test_t82i_node           a node's records (subject "node:<id>", layout "posteriors"):
                             their place, write / read / digest / state / entries; malformed
                             ids refused; load_folder accepts one whose model and draws are
                             the project's (the folder's own draws loaded first), refuses the
                             others with the exact line (block 84a)
    test_t82j_only           load_folder's `only`: the records not named are not looked at,
                             so that a newer record here is not replaced by an older one of
                             the folder; without `only`, and with every name, as before
                             (block 91)

Run
    PYTHONDONTWRITEBYTECODE=1 python3 sbitool/tests/test_smoke_tool_results.py [check ...]
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full
        message of every failure. Exit 1 if any check failed, errored or
        is still TODO.

Pure ASCII, LF only.
"""

import hashlib
import json
import os
import shutil
import sys
import tempfile
import time
import traceback
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

SEED = 20261214  # every random number of this file derives from it
_TMP = []

import numpy as np


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)


FOLDERS = ("config", "processed", "analysis", "results", "exports", "jobs", "logs")


class FakeProject:
    """Block 80's Project as far as block 82 uses it (SPEC block 80):
    path_for, describe(list_sources=False), recordings(). Sources are
    spikeinterface-style file recordings listed by block 58's listing."""

    def __init__(self, parent, name):
        self.name = name
        self.folder = os.path.join(os.path.realpath(parent), name)
        os.makedirs(self.folder)
        for f in FOLDERS:
            os.makedirs(os.path.join(self.folder, f))
        self.sources = []          # [{"label", "path", "pattern"}]
        self.model = None

    def path_for(self, folder, *parts, parents=False):
        assert folder in FOLDERS, folder
        for p in parts:
            if (not isinstance(p, str) or not p or p in (".", "..") or "/" in p
                    or "\\" in p or "\0" in p or os.path.isabs(p)):
                raise ValueError("Path part: %r is not a single folder or file name" % (p,))
        out = os.path.join(self.folder, folder, *parts)
        real = os.path.realpath(out)
        if os.path.commonpath([real, os.path.realpath(self.folder)]) != \
                os.path.realpath(self.folder):
            raise ValueError("outside the project")
        if parents:
            os.makedirs(os.path.dirname(out), exist_ok=True)
        return out

    def add_source(self, label, path, pattern="*.bin"):
        self.sources.append({"label": label, "path": path, "pattern": pattern})

    def describe(self, list_sources=True):
        assert list_sources is False
        return {"sources": {"recordings": [{"label": s["label"], "path": s["path"],
                                            "adapter": "spikeinterface",
                                            "pattern": s["pattern"], "options": {}}
                                           for s in self.sources],
                            "simulations": []},
                "model": {"path": self.model, "found": bool(self.model)
                          and os.path.isfile(self.model)}}

    def recordings(self, label=None):
        from sbitool.recordings import listing
        out = []
        for s in self.sources:
            if label is not None and s["label"] != label:
                continue
            for e in listing.list_recordings(s["path"], "spikeinterface", s["pattern"],
                                             reader="npz"):
                e = dict(e, label=s["label"], subject="%s/%s" % (s["label"], e["name"]))
                out.append(e)
        return out


def _refused(fn, *words):
    from sbitool import results
    try:
        fn()
    except results.ResultsRefused as exc:
        msg = str(exc)
        for w in words:
            assert w in msg, "the refusal does not name %r: %s" % (w, msg)
        assert set(exc.as_problem()) == {"severity", "name", "line", "what", "key"}
        return exc
    raise AssertionError("not refused (expected ResultsRefused naming %s)" % (words,))


def _bitwise_equal(a, b):
    return (a.dtype == b.dtype and a.shape == b.shape
            and np.ascontiguousarray(a).tobytes() == np.ascontiguousarray(b).tobytes())


def _timing(i=0):
    return {"started_utc": "2026-12-14T10:00:%02dZ" % i,
            "finished_utc": "2026-12-14T10:01:%02dZ" % i, "elapsed_s": 60.0 + i}


def _recording(folder, name, content):
    os.makedirs(folder, exist_ok=True)
    p = os.path.join(folder, name + ".bin")
    with open(p, "wb") as f:
        f.write(content)
    return p


def _setup(tag, content=b"\x01\x02" * 50):
    """A project with one recordings source "batch1" holding "well_A1"."""
    top = _tmpdir(tag)
    data = os.path.join(top, "data")
    rec = _recording(data, "well_A1", content)
    prj = FakeProject(top, "prj")
    prj.add_source("batch1", data)
    return top, prj, rec


SUBJ = "batch1/well_A1"


def _put(prj, layout, step, params, needs_steps=(), subject=SUBJ, arrays=None, i=0,
         inputs=None):
    """write a record whose needs are the CURRENT digests of needs_steps."""
    from sbitool import results
    needs = {}
    for nl, ns in needs_steps:
        nsub = None if nl == "diagnostics" else subject
        needs["%s:%s" % (nl, ns)] = results.digest(prj, nl, nsub, ns)
    return results.write(prj, layout, subject, step,
                         {"x": np.arange(3)} if arrays is None else arrays,
                         {"n": 3}, params, inputs or {}, needs, "local", _timing(i))


def _arrays(rng):
    return {"spikes": np.sort(rng.integers(0, 10 ** 9, size=37)).astype(np.int64),
            "rates": rng.standard_normal((4, 5)),
            "f32": rng.standard_normal(7).astype(np.float32),
            "mask": rng.random(9) > 0.5,
            "empty": np.zeros((0, 2), dtype=np.int64),
            "scalar": np.array(np.pi),
            "strings": np.array(["a", "bc"]),
            "special": np.array([np.nan, np.inf, -0.0, 5e-324])}


def test_t82a_roundtrip():
    from sbitool import results
    rng = np.random.default_rng(SEED)
    top, prj, rec = _setup("t82a")
    arrs = _arrays(rng)
    src_d = results.digest_source(prj, rec)
    params = {"processing.detection.threshold": 5.0, "processing.channels": [1, 2]}
    jp = results.write(prj, "processing", SUBJ, "det", arrs, {"n_spikes": 37}, params,
                       {"source": src_d}, {}, "local", _timing())
    assert jp == os.path.join(prj.folder, "analysis", "batch1", "well_A1", "processing",
                              "det.json"), jp
    assert results.record_dir(prj, "processing", SUBJ) == os.path.dirname(jp)
    assert results.record_dir(prj, "posteriors", SUBJ) == os.path.join(
        prj.folder, "results", "posteriors", "batch1", "well_A1")
    assert results.record_dir(prj, "diagnostics", None) == os.path.join(
        prj.folder, "results", "diagnostics", "model")
    assert sorted(os.listdir(os.path.dirname(jp))) == ["det.json", "det.npz"]
    raw = open(jp, "rb").read()
    raw.decode("ascii")
    assert raw.endswith(b"\n")
    r = results.read(prj, "processing", SUBJ, "det")
    assert r is not None
    assert sorted(r["arrays"]) == sorted(arrs)
    for n in arrs:
        assert _bitwise_equal(arrs[n], r["arrays"][n]), n
    assert r["digest"] == hashlib.sha256(raw).hexdigest()
    assert r["schema"] == results.RECORD_SCHEMA and r["layout"] == "processing"
    assert r["subject"] == SUBJ and r["step"] == "det" and r["route"] == "local"
    assert r["params"] == params and r["inputs"] == {"source": src_d} and r["needs"] == {}
    assert r["summary"] == {"n_spikes": 37} and r["timing"] == _timing()
    assert set(r["software"]) >= {"python", "numpy", "scipy", "sbitool"}
    assert r["software_differs"] == []
    o = r["outputs"]
    assert o["npz"] == "det.npz" and o["files"] == []
    assert o["npz_sha256"] == hashlib.sha256(open(jp[:-5] + ".npz", "rb").read()).hexdigest()
    assert o["arrays"]["rates"] == {"shape": [4, 5], "dtype": "<f8"}, o["arrays"]
    rr = results.read_record(prj, "processing", SUBJ, "det")
    assert "arrays" not in rr and rr["digest"] == r["digest"]
    assert results.digest(prj, "processing", SUBJ, "det") == r["digest"]
    assert results.read(prj, "processing", SUBJ, "nope") is None
    # a record without arrays, with a further file; diagnostics per model
    d = results.record_dir(prj, "diagnostics", None)
    os.makedirs(d)
    with open(os.path.join(d, "plot.svg"), "w") as f:
        f.write("<svg/>")
    results.write(prj, "diagnostics", None, "sbc", {}, {"ok": True}, {}, {}, {}, "hpc",
                  _timing(), files=["plot.svg"])
    r2 = results.read(prj, "diagnostics", None, "sbc")
    assert r2["arrays"] == {} and r2["outputs"]["npz"] is None and r2["subject"] is None
    assert r2["outputs"]["files"] == ["plot.svg"] and r2["route"] == "hpc"
    # the npz before the JSON: a write interrupted between the two leaves no readable record
    calls = []
    real = results._write_atomic

    def broken(final, data):
        calls.append(os.path.basename(final))
        raise OSError("simulated interruption")
    results._write_atomic = broken
    try:
        try:
            results.write(prj, "processing", SUBJ, "det", {"x": np.ones(2)}, {}, params,
                          {"source": src_d}, {}, "local", _timing(1))
        except OSError:
            pass
        else:
            raise AssertionError("the patched JSON write did not fail")
    finally:
        results._write_atomic = real
    assert calls == ["det.json"], calls
    assert os.path.isfile(jp[:-5] + ".npz") and not os.path.exists(jp)
    with np.load(jp[:-5] + ".npz") as z:
        assert sorted(z.files) == ["x"], "the npz was not written before the JSON"
    assert results.read(prj, "processing", SUBJ, "det") is None, "a half-written record reads"
    assert results.state(prj, "processing", SUBJ, "det", {}, {}, [])["state"] == "not_run"
    leftovers = [n for n in os.listdir(os.path.dirname(jp)) if n.startswith(".tmp-")]
    assert leftovers == [], leftovers
    # refusals of write
    w = results.write
    _refused(lambda: w(prj, "bogus", SUBJ, "s", {}, {}, {}, {}, {}, "local", _timing()),
             "Layout")
    _refused(lambda: w(prj, "processing", None, "s", {}, {}, {}, {}, {}, "local", _timing()),
             "per recording")
    _refused(lambda: w(prj, "diagnostics", SUBJ, "s", {}, {}, {}, {}, {}, "local", _timing()),
             "per model")
    _refused(lambda: w(prj, "processing", "a/b/c", "s", {}, {}, {}, {}, {}, "local",
                       _timing()), "Subject")
    _refused(lambda: w(prj, "processing", SUBJ, "a:b", {}, {}, {}, {}, {}, "local",
                       _timing()), "Step")
    _refused(lambda: w(prj, "processing", SUBJ, "s", {}, {}, {}, {}, {}, "cluster",
                       _timing()), "Route")
    _refused(lambda: w(prj, "processing", SUBJ, "s", {}, {}, {"k": (1, 2)}, {}, {}, "local",
                       _timing()), "params")
    _refused(lambda: w(prj, "processing", SUBJ, "s", {}, {}, {"k": float("nan")}, {}, {},
                       "local", _timing()), "params")
    _refused(lambda: w(prj, "processing", SUBJ, "s", {}, {}, {}, {"source": "abc"}, {},
                       "local", _timing()), "sha256")
    _refused(lambda: w(prj, "processing", SUBJ, "s", {}, {}, {}, {}, {"det": "0" * 64},
                       "local", _timing()), "needs")
    _refused(lambda: w(prj, "processing", SUBJ, "s", {"o": np.array([1, "a"], dtype=object)},
                       {}, {}, {}, {}, "local", _timing()), "objects")
    _refused(lambda: w(prj, "processing", SUBJ, "s", {"file": np.ones(1)}, {}, {}, {}, {},
                       "local", _timing()), "file")
    _refused(lambda: w(prj, "processing", SUBJ, "s", {}, {}, {}, {}, {}, "local",
                       {"started_utc": "x"}), "Timing")
    _refused(lambda: w(prj, "processing", SUBJ, "s", {}, {}, {}, {}, {}, "local", _timing(),
                       files=["nope.txt"]), "does not exist")
    _refused(lambda: w(prj, "processing", SUBJ, "s", {}, {}, {}, {}, {}, "local", _timing(),
                       files=[rec]), "not inside")
    assert not os.path.exists(os.path.join(os.path.dirname(jp), "s.json"))
    print("[T82a] round trip of %d arrays bit for bit; the npz is written before the JSON; "
          "%d refusals" % (len(arrs), 15))


def test_t82b_chain():
    from sbitool import results
    top, prj, rec = _setup("t82b")
    pa, pb, pc, pd = {"p.a": 1}, {"p.b": 0.02}, {"p.c": "x"}, {"p.d": [1, 2]}
    _put(prj, "processing", "a", pa)
    _put(prj, "processing", "b", pb, [("processing", "a")])
    _put(prj, "embeddings", "c", pc, [("processing", "b")])
    _put(prj, "processing", "d", pd)
    chain = {("processing", "a"): {"params_now": pa, "inputs_now": {}, "needs": []},
             ("processing", "b"): {"params_now": pb, "inputs_now": {},
                                   "needs": [("processing", "a")]}}

    def st(layout, step, params, needs, upstream):
        return results.state(prj, layout, SUBJ, step, params, {}, needs, upstream=upstream)

    def all_states(pb_now):
        up = dict(chain)
        up[("processing", "b")] = dict(chain[("processing", "b")], params_now=pb_now)
        return {"a": st("processing", "a", pa, [], up),
                "b": st("processing", "b", pb_now, [("processing", "a")], up),
                "c": st("embeddings", "c", pc, [("processing", "b")], up),
                "d": st("processing", "d", pd, [], up)}
    s0 = all_states(pb)
    assert {k: v["state"] for k, v in s0.items()} == dict.fromkeys("abcd", "done"), s0
    s1 = all_states({"p.b": 0.05})
    got = {k: v["state"] for k, v in s1.items()}
    assert got == {"a": "done", "b": "stale", "c": "stale", "d": "done"}, s1
    assert s1["b"]["reasons"] == ["p.b: ran with 0.02, now 0.05"], s1["b"]
    assert s1["c"]["reasons"] == ["processing:b is stale"], s1["c"]
    # a key the record lacks is a cause; a key of the record no longer asked for is not
    s2 = st("processing", "a", {"p.a": 1, "p.new": True}, [], None)
    assert s2 == {"state": "stale", "reasons": ["p.new: not recorded, now true"]}, s2
    assert st("processing", "a", {}, [], None)["state"] == "done"
    # 1 and 1.0 differ (block 58's canonical form)
    s3 = st("processing", "a", {"p.a": 1.0}, [], None)
    assert s3["reasons"] == ["p.a: ran with 1, now 1.0"], s3
    # a not-run need; a need the record does not list
    s4 = st("processing", "d", pd, [("processing", "zz")], None)
    assert s4["reasons"] == ["processing:zz has not run"], s4
    s5 = st("processing", "d", pd, [("processing", "a")], None)
    assert s5["reasons"] == ["processing:a: not recorded as needed"], s5
    # without upstream, a needed step is judged from its files only (rules 1 and 4)
    s6 = st("embeddings", "c", pc, [("processing", "b")], None)
    assert s6["state"] == "done", s6
    # a cycle is refused
    _put(prj, "processing", "e", {}, [("processing", "a")])
    up = {("processing", "e"): {"params_now": {}, "inputs_now": {},
                                "needs": [("processing", "f")]},
          ("processing", "f"): {"params_now": {}, "inputs_now": {},
                                "needs": [("processing", "e")]}}
    _put(prj, "processing", "f", {})
    _refused(lambda: st("processing", "e", {}, [("processing", "f")], up), "cycle")
    print("[T82b] a -> b -> c, d: b's key changed -> %s; reasons c: %s"
          % (got, s1["c"]["reasons"]))


def test_te1_absent_key():
    """rule (2) for a key the record does not hold (block E1): no cause when its value now is the
    empty list, a cause for every other value; a list emptied since the run is one."""
    from sbitool import results
    top, prj, rec = _setup("te1")

    def st(now):
        return results.state(prj, "processing", SUBJ, "a", dict({"p.x": 1}, **now), {}, [])
    results.write(prj, "processing", SUBJ, "a", {}, {}, {"p.x": 1}, {}, {}, "local", _timing())
    assert st({}) == {"state": "done", "reasons": []}
    assert st({"p.e": [], "p.d": []}) == {"state": "done", "reasons": []}
    for v, text in (([6], "[6]"), ([[]], "[[]]"), (0, "0"), (0.0, "0.0"), (False, "false"),
                    ("", '""'), ("[]", '"[]"'), (None, "null"), ({}, "{}")):
        assert st({"p.e": v, "p.d": []}) == {
            "state": "stale", "reasons": ["p.e: not recorded, now %s" % text]}, v
    results.write(prj, "processing", SUBJ, "a", {}, {}, {"p.x": 1, "p.e": [6]}, {}, {}, "local",
                  _timing())
    assert st({"p.e": [6]})["state"] == "done"
    assert st({"p.e": []}) == {"state": "stale", "reasons": ["p.e: ran with [6], now []"]}


def test_t82c_rerun():
    from sbitool import results
    top, prj, rec = _setup("t82c")
    _put(prj, "processing", "a", {"k": 1}, i=0)
    _put(prj, "processing", "b", {}, [("processing", "a")], i=1)
    s = results.state(prj, "processing", SUBJ, "b", {}, {}, [("processing", "a")])
    assert s["state"] == "done", s
    d0 = results.digest(prj, "processing", SUBJ, "a")
    _put(prj, "processing", "a", {"k": 1}, i=2)     # identical arrays and params, new timing
    d1 = results.digest(prj, "processing", SUBJ, "a")
    assert d0 != d1, "re-running with another timing kept the digest"
    s = results.state(prj, "processing", SUBJ, "b", {}, {}, [("processing", "a")])
    assert s == {"state": "stale", "reasons": ["processing:a ran again after it"]}, s
    # the diagnostics need of a per-recording step: the model's record
    _put(prj, "diagnostics", "sbc", {}, subject=None)
    _put(prj, "posteriors", "draws", {}, [("diagnostics", "sbc")])
    s = results.state(prj, "posteriors", SUBJ, "draws", {}, {}, [("diagnostics", "sbc")])
    assert s["state"] == "done", s
    _put(prj, "diagnostics", "sbc", {}, subject=None, i=5)
    s = results.state(prj, "posteriors", SUBJ, "draws", {}, {}, [("diagnostics", "sbc")])
    assert s["reasons"] == ["diagnostics:sbc ran again after it"], s
    print("[T82c] a re-run with identical arrays: digest %s -> %s, the dependent stale "
          "(by design)" % (d0[:12], d1[:12]))


def test_t82d_digests():
    from sbitool import results
    top, prj, rec = _setup("t82d")
    d0 = results.digest_source(prj, rec)
    assert d0 == hashlib.sha256(open(rec, "rb").read()).hexdigest() == results.digest_file(rec)
    _put(prj, "processing", "det", {}, inputs={"source": d0})
    s = results.state(prj, "processing", SUBJ, "det", {}, {"source": d0}, [])
    assert s["state"] == "done", s
    with open(rec, "wb") as f:
        f.write(b"\x09" * 100)
    d1 = results.digest_source(prj, rec)
    assert d1 != d0
    s = results.state(prj, "processing", SUBJ, "det", {}, {"source": d1}, [])
    assert s == {"state": "stale", "reasons": ["source: the recording changed"]}, s
    s = results.state(prj, "processing", SUBJ, "det", {}, {"source": d0, "model": d0}, [])
    assert s["reasons"] == ["model: not recorded"], s
    # the same content elsewhere: the same digest (file)
    other = os.path.join(_tmpdir("t82d_o"), "copy.bin")
    shutil.copyfile(rec, other)
    assert results.digest_source(prj, other) == d1
    # folder form: same content at another path, other mtimes -> same digest
    fa = os.path.join(_tmpdir("t82d_fa"), "well_B2")
    for rel, data in (("ptrain_1.mat", b"a" * 10), ("sub/ptrain_2.mat", b"b" * 7),
                      ("ptrain_10.mat", b"c")):
        p = os.path.join(fa, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(data)
    fb = os.path.join(_tmpdir("t82d_fb"), "elsewhere")
    shutil.copytree(fa, fb)
    for root, _, fns in os.walk(fb):
        for fn in fns:
            os.utime(os.path.join(root, fn), ns=(1, 10 ** 9))
    da, db = results.digest_source(prj, fa), results.digest_source(prj, fb)
    assert da == db, (da, db)
    lines = "".join("%s\0%s\n" % (rel, hashlib.sha256(data).hexdigest())
                    for rel, data in sorted([("ptrain_1.mat", b"a" * 10),
                                             ("ptrain_10.mat", b"c"),
                                             ("sub/ptrain_2.mat", b"b" * 7)]))
    assert da == hashlib.sha256(lines.encode("ascii")).hexdigest(), "the folder digest's form"
    with open(os.path.join(fb, "sub", "ptrain_2.mat"), "wb") as f:
        f.write(b"B" * 7)
    assert results.digest_source(prj, fb) != da, "a changed file in a folder"
    # the memo: a second call does not hash
    memo = os.path.join(prj.folder, "results", results.DIGEST_MEMO)
    assert os.path.isfile(memo)
    real = results._hash_source

    def boom(path):
        raise AssertionError("hashed again: %s" % path)
    results._hash_source = boom
    try:
        assert results.digest_source(prj, rec) == d1
        assert results.digest_source(prj, fa) == da
    finally:
        results._hash_source = real
    # a change of size or mtime re-hashes
    with open(rec, "ab") as f:
        f.write(b"\x00")
    assert results.digest_source(prj, rec) != d1
    _refused(lambda: results.digest_source(prj, os.path.join(top, "absent.bin")), "Source")
    print("[T82d] file and folder digests equal across paths and mtimes; memo hit without "
          "hashing")


def _cluster_out(tag, content, labels=("batch1",), name="well_A1"):
    """A project-shaped folder as a job's --out holds it: a FakeProject whose
    recording (same name) lives at another path."""
    top = _tmpdir(tag)
    prj = FakeProject(top, "out")
    for lab in labels:
        data = os.path.join(top, "data_" + lab)
        _recording(data, name, content)
        prj.add_source(lab, data)
    return prj


def test_t82e_load_folder():
    from sbitool import results
    content = b"\x07\x08" * 64
    top, prj, rec = _setup("t82e", content)
    src = results.digest_source(prj, rec)
    # a model file in both
    model = os.path.join(top, "m.sbibundle")
    with open(model, "wb") as f:
        f.write(b"model")
    prj.model = model
    mdg = results.digest_file(model)
    out = _cluster_out("t82e_out", content)
    s_out = results.digest_source(out, os.path.join(os.path.dirname(out.folder),
                                                    "data_batch1", "well_A1.bin"))
    assert s_out == src
    rng = np.random.default_rng(SEED + 4)
    arrs = {"draws": rng.standard_normal((50, 3))}
    results.write(out, "posteriors", SUBJ, "draws", arrs, {"m": 50}, {"k": 2},
                  {"source": s_out, "model": mdg}, {}, "hpc", _timing())
    dd = results.record_dir(out, "processing", SUBJ)
    os.makedirs(dd)
    with open(os.path.join(dd, "fig.txt"), "w") as f:
        f.write("x")
    results.write(out, "processing", SUBJ, "det", {"s": np.arange(4)}, {}, {},
                  {"source": s_out}, {}, "hpc", _timing(), files=["fig.txt"])
    results.write(out, "diagnostics", None, "sbc", {"r": np.ones(3)}, {}, {}, {"model": mdg},
                  {}, "hpc", _timing())
    # a non-record JSON is ignored
    with open(os.path.join(out.folder, "results", "notes.json"), "w") as f:
        f.write("{}")
    before = _snapshot(out.folder)
    res = results.load_folder(prj, out.folder)
    assert res["refused"] == [], res["refused"]
    got = sorted((e["layout"], e["subject"], e["step"], e["replaced"]) for e in res["loaded"])
    assert got == [("diagnostics", None, "sbc", False), ("posteriors", SUBJ, "draws", False),
                   ("processing", SUBJ, "det", False)], got
    r = results.read(prj, "posteriors", SUBJ, "draws")
    assert r is not None and _bitwise_equal(r["arrays"]["draws"], arrs["draws"])
    assert r["route"] == "hpc"
    assert os.path.isfile(os.path.join(results.record_dir(prj, "processing", SUBJ), "fig.txt"))
    assert results.state(prj, "posteriors", SUBJ, "draws", {"k": 2},
                         {"source": src, "model": mdg}, [])["state"] == "done"
    assert _snapshot(out.folder) == before, "the copied folder was changed"
    res2 = results.load_folder(prj, out.folder)
    assert all(e["replaced"] for e in res2["loaded"]) and len(res2["loaded"]) == 3
    # another recording's digest: refused with the exact line
    out2 = _cluster_out("t82e_out2", b"other content")
    s2 = results.digest_source(out2, os.path.join(os.path.dirname(out2.folder),
                                                  "data_batch1", "well_A1.bin"))
    results.write(out2, "processing", SUBJ, "det", {"s": np.arange(9)}, {}, {},
                  {"source": s2}, {}, "hpc", _timing(3))
    res3 = results.load_folder(prj, out2.folder)
    assert res3["loaded"] == [] and len(res3["refused"]) == 1, res3
    ref = res3["refused"][0]
    assert ref["line"] == "computed on another recording", ref
    assert ref["what"] == "its source digest %s is not the project's %s" % (s2[:12], src[:12]), ref
    assert ref["name"] == "Load results" and ref["path"].endswith("det.json")
    assert results.read(prj, "processing", SUBJ, "det")["arrays"]["s"].shape == (4,), \
        "a refused record replaced the project's"
    # a damaged npz
    out3 = _cluster_out("t82e_out3", content)
    jp = results.write(out3, "processing", SUBJ, "det", {"s": np.arange(5)}, {}, {},
                       {"source": src}, {}, "hpc", _timing())
    with open(jp[:-5] + ".npz", "ab") as f:
        f.write(b"junk")
    res4 = results.load_folder(prj, out3.folder)
    assert res4["loaded"] == [] and res4["refused"][0]["line"] == "a damaged record", res4
    # an unknown label
    out4 = _cluster_out("t82e_out4", content, labels=("batch9",))
    results.write(out4, "processing", "batch9/well_A1", "det", {"s": np.arange(5)}, {}, {},
                  {"source": src}, {}, "hpc", _timing())
    res5 = results.load_folder(prj, out4.folder)
    assert res5["loaded"] == [] and res5["refused"][0]["line"] == "an unknown label", res5
    # another model
    out5 = _cluster_out("t82e_out5", content)
    results.write(out5, "diagnostics", None, "sbc", {}, {}, {}, {"model": "f" * 64}, {},
                  "hpc", _timing())
    res6 = results.load_folder(prj, out5.folder)
    assert res6["refused"][0]["line"] == "computed with another model", res6
    _refused(lambda: results.load_folder(prj, os.path.join(top, "absent")), "not a folder")
    print("[T82e] loaded %s; refused: %s / %s / %s / %s"
          % (got, ref["line"], res4["refused"][0]["line"], res5["refused"][0]["line"],
             res6["refused"][0]["line"]))


def test_t82f_damaged():
    from sbitool import results
    top, prj, rec = _setup("t82f")
    good = {}
    for step in ("t1", "t2", "t3", "t4", "t5"):
        jp = _put(prj, "embeddings", step, {})
        good[step] = jp
    jp = good["t1"]                     # a truncated npz
    blob = open(jp[:-5] + ".npz", "rb").read()
    open(jp[:-5] + ".npz", "wb").write(blob[:len(blob) // 2])
    open(good["t2"], "wb").write(b"{not json")                          # JSON not parseable
    rec2 = json.load(open(good["t3"]))
    rec2["schema"] = "sbitool_result/0"
    open(good["t3"], "w").write(json.dumps(rec2))                       # wrong schema
    os.remove(good["t4"][:-5] + ".npz")                                 # npz missing
    for step in ("t1", "t2", "t3", "t4"):
        assert results.read(prj, "embeddings", SUBJ, step) is None, step
        assert results.digest(prj, "embeddings", SUBJ, step) is None, step
        assert results.state(prj, "embeddings", SUBJ, step, {}, {}, [])["state"] == "not_run"
    assert results.read(prj, "embeddings", SUBJ, "t5") is not None
    es = results.entries(prj)
    by = {e["step"]: e for e in es}
    assert sorted(by) == ["t1", "t2", "t3", "t4", "t5"], es
    assert [by[s]["damaged"] for s in ("t1", "t2", "t3", "t4", "t5")] == \
        [True, True, True, True, False], es
    assert by["t5"]["valid"] and by["t5"]["reason"] is None and by["t5"]["subject"] == SUBJ
    assert results.entries(prj, "processing") == []
    print("[T82f] damaged: %s" % {s: by[s]["reason"] for s in ("t1", "t2", "t3", "t4")})


def _snapshot(root):
    snap = {}
    for dirpath, dirnames, filenames in os.walk(root):
        for n in dirnames + filenames:
            p = os.path.join(dirpath, n)
            st = os.lstat(p)
            snap[os.path.relpath(p, root)] = (st.st_size, st.st_mtime_ns,
                                              os.path.isdir(p))
    return snap


def test_t82g_nothing_outside():
    from sbitool import results
    content = b"\x05" * 80
    top, prj, rec = _setup("t82g", content)
    out = _cluster_out("t82g_out", content)
    src = results.digest_source(prj, rec)
    results.write(out, "embeddings", SUBJ, "emb", {"e": np.ones((3, 2))}, {}, {},
                  {"source": src}, {}, "hpc", _timing())
    before_top = {k: v for k, v in _snapshot(top).items() if not k.startswith("prj")}
    before_out = _snapshot(out.folder)
    before_top_names = sorted(os.listdir(top))
    # every operation of the module
    results.digest_source(prj, rec)
    results.write(prj, "processing", SUBJ, "det", {"x": np.arange(2)}, {}, {},
                  {"source": src}, {}, "local", _timing())
    results.read(prj, "processing", SUBJ, "det")
    results.state(prj, "processing", SUBJ, "det", {}, {"source": src}, [])
    results.entries(prj)
    res = results.load_folder(prj, out.folder)
    assert len(res["loaded"]) == 1, res
    after_top = {k: v for k, v in _snapshot(top).items() if not k.startswith("prj")}
    assert sorted(os.listdir(top)) == before_top_names
    assert after_top == before_top, set(after_top) ^ set(before_top)
    assert _snapshot(out.folder) == before_out, "the copied folder changed"
    print("[T82g] outside the project: %d paths unchanged; copied folder unchanged"
          % len(before_top))


def test_t82h_cache():
    sys.path.insert(0, _HERE)
    try:
        import test_smoke_tool_cache as tc
    finally:
        sys.path.remove(_HERE)
    tc.test_t82h_project_root()


NODE = "node:0123456789abcdef"


def test_t82i_node():
    from sbitool import results
    content = b"\x0a\x0b" * 40
    top, prj, rec = _setup("t82i", content)
    nid = NODE[len(results.NODE_PREFIX):]
    ndir = os.path.join(prj.folder, "results", "nodes", nid)
    assert results.record_dir(prj, "posteriors", NODE) == ndir
    assert not os.path.exists(ndir), "record_dir created the folder"
    # write, read, read_record, digest: as a recording's
    rng = np.random.default_rng(SEED + 9)
    arrs = _arrays(rng)
    jp = results.write(prj, "posteriors", NODE, "node", arrs, {"n_used": 3}, {"k": 1}, {}, {},
                       "local", _timing())
    assert jp == os.path.join(ndir, "node.json"), jp
    r = results.read(prj, "posteriors", NODE, "node")
    assert r["subject"] == NODE and json.load(open(jp))["subject"] == NODE
    assert all(_bitwise_equal(arrs[n], r["arrays"][n]) for n in arrs)
    assert results.read_record(prj, "posteriors", NODE, "node")["digest"] == r["digest"] == \
        results.digest(prj, "posteriors", NODE, "node") == results.digest_file(jp)
    # state: a needed step is the same node's, or the model's; an input's change
    _put(prj, "diagnostics", "sbc", {}, subject=None)
    needs = [("posteriors", "node"), ("diagnostics", "sbc")]
    name = "draws:" + "a" * 12
    _put(prj, "posteriors", "sample", {"c": 10}, needs, subject=NODE, inputs={name: "b" * 64})

    def st(inputs_now):
        return results.state(prj, "posteriors", NODE, "sample", {"c": 10}, inputs_now, needs)
    assert st({name: "b" * 64}) == {"state": "done", "reasons": []}, st({name: "b" * 64})
    assert st({name: "c" * 64})["reasons"] == [name + ": the input changed"]
    _put(prj, "posteriors", "node", {"k": 1}, subject=NODE, i=3)
    assert st({})["reasons"] == ["posteriors:node ran again after it"], st({})
    # another node and a recording have none of these records
    assert results.read(prj, "posteriors", "node:" + "f" * 16, "node") is None
    assert results.read(prj, "posteriors", SUBJ, "node") is None
    # listing: the recordings' records of the layout, then the nodes'; the parts' folder and a
    # folder that is no node's are not records
    _put(prj, "posteriors", "draws", {})
    for d in (os.path.join(ndir, "parts", "sample-" + "0" * 16),
              os.path.join(prj.folder, "results", "nodes", "NOT_A_NODE")):
        os.makedirs(d)
        with open(os.path.join(d, "x.json"), "w") as f:
            f.write("{}")
    es = results.entries(prj, "posteriors")
    assert [(e["subject"], e["step"], e["valid"]) for e in es] == \
        [(SUBJ, "draws", True), (NODE, "node", True), (NODE, "sample", True)], es
    assert [e["subject"] for e in results.entries(prj, "embeddings")] == []
    assert len(results.entries(prj)) == 4
    # refusals: another layout, a malformed id
    for lay in ("processing", "embeddings"):
        _refused(lambda: results.record_dir(prj, lay, NODE), "Subject", "<label>/<name>")
    _refused(lambda: results.record_dir(prj, "diagnostics", NODE), "per model")
    for bad in ("node:", "node:" + "0" * 15, "node:" + "0" * 17, "node:" + "A" * 16,
                "node:" + "g" * 16, NODE + "\n", "node:well:batch1"):
        _refused(lambda: results.record_dir(prj, "posteriors", bad), "node:<id>")
    _refused(lambda: results.record_dir(prj, "posteriors", nid), "<label>/<name>")

    # load_folder: a node of two recordings computed elsewhere
    top, prj, rec = _setup("t82i_p", content)
    prj2_data = os.path.join(top, "data")
    recB = _recording(prj2_data, "well_B1", b"other well")
    model = os.path.join(top, "m.sbibundle")
    with open(model, "wb") as f:
        f.write(b"model")
    prj.model = model
    mdg = results.digest_file(model)
    src = {"well_A1": results.digest_source(prj, rec), "well_B1": results.digest_source(prj, recB)}

    def folder(tag, draws=("well_A1", "well_B1"), model_digest=mdg, inputs=None):
        """A job's folder: the draws of `draws` and one node of both wells."""
        out = FakeProject(_tmpdir(tag), "out")
        ins = {} if model_digest is None else {"model": model_digest}
        for i, (nm, sd) in enumerate(sorted(src.items())):
            tmp = out if nm in draws else FakeProject(_tmpdir(tag + "_x"), "x")
            results.write(tmp, "posteriors", "batch1/" + nm, "draws",
                          {"draws": np.full((4, 2), float(i))}, {}, {}, {"source": sd}, {},
                          "hpc", _timing())
            rr = results.read_record(tmp, "posteriors", "batch1/" + nm, "draws")
            ins["draws:" + sd[:12]] = rr["outputs"]["npz_sha256"]
        if inputs is not None:
            ins = inputs(ins)
        nd = results.record_dir(out, "posteriors", NODE)
        os.makedirs(nd)
        with open(os.path.join(nd, "note.txt"), "w") as f:
            f.write("x")
        results.write(out, "posteriors", NODE, "node", {"best_u": np.arange(2.0)}, {}, {}, ins,
                      {}, "hpc", _timing(), files=["note.txt"])
        return out

    def refused(out, line, *words):
        n0 = _snapshot(results.record_dir(prj, "posteriors", NODE))
        res = results.load_folder(prj, out.folder)
        assert [e for e in res["loaded"] if e["subject"] == NODE] == [], res
        assert len(res["refused"]) == 1 and res["refused"][0]["line"] == line, res
        assert all(w in res["refused"][0]["what"] for w in words), res
        assert res["refused"][0]["path"].endswith(os.path.join("nodes", nid, "node.json"))
        assert _snapshot(results.record_dir(prj, "posteriors", NODE)) == n0
        return res

    nameA, nameB = ("draws:" + src[w][:12] for w in ("well_A1", "well_B1"))
    other = "computed on other windows"
    # well B's draws neither in the folder nor in the project
    res = refused(folder("t82i_a", draws=("well_A1",)), other, nameB)
    assert [e["subject"] for e in res["loaded"]] == ["batch1/well_A1"], res
    # both draws in the folder: loaded first, then the node
    out = folder("t82i_b")
    before = _snapshot(out.folder)
    res = results.load_folder(prj, out.folder)
    assert res["refused"] == [] and [(e["subject"], e["replaced"]) for e in res["loaded"]] == \
        [("batch1/well_A1", True), ("batch1/well_B1", False), (NODE, False)], res
    got = results.read(prj, "posteriors", NODE, "node")
    assert _bitwise_equal(got["arrays"]["best_u"], np.arange(2.0)) and got["route"] == "hpc"
    assert os.path.isfile(os.path.join(results.record_dir(prj, "posteriors", NODE), "note.txt"))
    assert _snapshot(out.folder) == before, "the copied folder was changed"
    # the draws only in the project: the node alone is accepted
    out = folder("t82i_c", draws=())
    res = results.load_folder(prj, out.folder)
    assert res["refused"] == [] and [(e["subject"], e["replaced"]) for e in res["loaded"]] == \
        [(NODE, True)], res
    # one draws digest that is not the project's; the right npz under another recording's digits;
    # a draws input whose name is not 12 hex digits
    refused(folder("t82i_d", (), inputs=lambda d: dict(d, **{nameB: "e" * 64})), other, nameB)
    refused(folder("t82i_e", (), inputs=lambda d: dict(d, **{nameA: d[nameB]})), other, nameA)
    refused(folder("t82i_f", (), inputs=lambda d: dict(d, **{"draws:": d[nameA]})), other)
    # another model; no model digest
    refused(folder("t82i_g", (), model_digest="f" * 64), "computed with another model")
    refused(folder("t82i_h", (), model_digest=None), "no model digest")
    # a recording that changed since: its digits are no longer a recording's of the project
    with open(recB, "ab") as f:
        f.write(b"!")
    refused(folder("t82i_i", ()), other, nameB)
    print("[T82i] node records under results/nodes/<id>/; a node of two recordings loaded after "
          "its draws; 7 folders refused")


def test_t82j_only():
    from sbitool import results
    content = b"\x0c" * 60
    top, prj, rec = _setup("t82j", content)
    src = results.digest_source(prj, rec)
    out = _cluster_out("t82j_out", content)
    for i, step in enumerate(("filt", "ref", "det")):
        results.write(out, "processing", SUBJ, step, {"x": np.full(3, i)}, {}, {},
                      {"source": src if step != "ref" else "e" * 64}, {}, "hpc", _timing())
    rel = {s: "analysis/%s/processing/%s.json" % (SUBJ, s) for s in ("filt", "ref", "det")}
    for r in rel.values():
        assert os.path.isfile(os.path.join(out.folder, r)), r
    # a newer record here, and an older one in the folder
    results.write(prj, "processing", SUBJ, "filt", {"x": np.full(3, 9)}, {}, {}, {"source": src},
                  {}, "local", _timing(5))
    newer = results.digest(prj, "processing", SUBJ, "filt")
    before = _snapshot(prj.folder)
    assert results.load_folder(prj, out.folder, only=set()) == {"loaded": [], "refused": []}
    assert _snapshot(prj.folder) == before
    got = results.load_folder(prj, out.folder, only={rel["det"], "analysis/no/such.json"})
    assert got == {"loaded": [{"layout": "processing", "subject": SUBJ, "step": "det",
                               "replaced": False}], "refused": []}, got
    assert results.digest(prj, "processing", SUBJ, "filt") == newer, "the newer one was replaced"
    assert results.digest(prj, "processing", SUBJ, "det") == \
        results.digest(out, "processing", SUBJ, "det")
    # a named record is judged as ever
    got = results.load_folder(prj, out.folder, only=[rel["ref"]])
    assert got["loaded"] == [] and [q["line"] for q in got["refused"]] == \
        ["computed on another recording"], got
    # every name = no `only`: the older one replaces the newer, as before block 91
    a = results.load_folder(prj, out.folder, only=set(rel.values()))
    b = results.load_folder(prj, out.folder)
    assert a == b and {q["step"] for q in b["loaded"] if q["replaced"]} == {"filt", "det"}, (a, b)
    assert results.digest(prj, "processing", SUBJ, "filt") != newer
    print("[T82j] only: 1 of 3 records loaded, the newer record here kept")


CHECKS = [("test_t82a_roundtrip", test_t82a_roundtrip),
          ("test_t82b_chain", test_t82b_chain),
          ("test_te1_absent_key", test_te1_absent_key),
          ("test_t82c_rerun", test_t82c_rerun),
          ("test_t82d_digests", test_t82d_digests),
          ("test_t82e_load_folder", test_t82e_load_folder),
          ("test_t82f_damaged", test_t82f_damaged),
          ("test_t82g_nothing_outside", test_t82g_nothing_outside),
          ("test_t82h_cache", test_t82h_cache),
          ("test_t82i_node", test_t82i_node),
          ("test_t82j_only", test_t82j_only)]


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
