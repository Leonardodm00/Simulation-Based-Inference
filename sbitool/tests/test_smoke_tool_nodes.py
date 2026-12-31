#!/usr/bin/env python3
"""Smoke test of block 89's nodes (sbitool/nodes.py; specs/SPEC.md block 89, 89.1).

The project is a real one whose "recordings" are small files that nothing opens (the listing
names them, their digest is of their bytes); the records `windows` are written by the test. No
model, no simulator, no extractor (one part of T89d apart). Every check is exact.

Checks
    test_t89a_builtin     every built-in level: levels, nodes_of, default_node, resolve; the id by
                          hand; two sources with a recording of one name
    test_t89b_user_level  a level mixing recordings, regions and windows, saved and read back; the
                          id unchanged by the listing's order, by the node's name, after a source is
                          renamed (built-in; user level saved again with the new label) and after its
                          folder is moved; the default level; a node found by its id, with and
                          without its record; place(): here, away, gone
    test_t89c_refusals    each refusal's name and line; a refused save leaves the file; a copy of a
                          recording is the same windows
    test_t89p_rename_label  a user level over three labels, one renamed: the same ids before and
                          after; False and nothing written without the file or the label
    test_te8_sets         (block E8) a set of nodes: its text, order, id, what is refused; kept, found
                          by its id, after a source is renamed; a set of a user's level; "all"
    test_t89d_propose     propose_level on stand-in metadata (nested, dotted and missing keys, a
                          number, a list); on a ptrain folder read by Processing (SKIP without the
                          Sbi-extractor)

Run
    cd <repo> && PYTHONDONTWRITEBYTECODE=1 SBIX_CLONE=<Sbi-extractor> \\
        python3 sbitool/tests/test_smoke_tool_nodes.py [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then the full message of every failure. Exit 1
        if any check failed or errored. Also runs under pytest.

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
import unittest.mock as mock

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np  # noqa: E402

from sbitool import nodes as N  # noqa: E402
from sbitool import processing  # noqa: E402
from sbitool import project as P  # noqa: E402
from sbitool import results as R  # noqa: E402

_TMP = []
T0 = {"started_utc": "2026-12-22T00:00:00Z", "finished_utc": "2026-12-22T00:00:01Z",
      "elapsed_s": 1.0}


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)


def _project(tag, sources):
    """(project, top): sources {label: {name: bytes}}, each a folder <top>/<label>_data of files."""
    top = _tmpdir(tag)
    prj = P.create(top, "prj")
    for label, files in sources.items():
        d = os.path.join(top, label + "_data")
        os.makedirs(d)
        for name, data in files.items():
            with open(os.path.join(d, name + ".rec"), "wb") as fh:
                fh.write(data)
        prj.add_source("recordings", d, label=label, adapter="spikeinterface", pattern="*.rec",
                       options={"reader": "none"})
    return prj, top


def _windows(prj, subject, cj):
    """A record `windows` holding the windows cj [(subregion, index), ...]."""
    sub, win = np.array(cj, dtype=np.int64).T
    R.write(prj, "posteriors", subject, "windows", {"subregion": sub, "window_idx": win}, {}, {},
            {"source": N.source_digest(prj, subject)}, {}, "local", T0)


def _refused(fn, line, name="The node"):
    try:
        fn()
    except N.NodeRefused as exc:
        assert (exc.name, exc.line) == (name, line), (exc.name, exc.line)
        return exc
    raise AssertionError("not refused: %s" % line)


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _id(rows):
    return _sha(json.dumps(sorted(rows, key=lambda r: (r[0], -1 if r[1] is None else r[1],
                                                       r[2] or [])),
                           separators=(",", ":")).encode())[:16]


SOURCES = {"b1": {"A1": b"one", "A2": b"two"}, "b2": {"A1": b"three", "odd:7": b"four"}}


# ------------------------------------------------------------------ T89a
def test_t89a_builtin():
    prj, _top = _project("t89a", SOURCES)
    subjects = ["b1/A1", "b1/A2", "b2/A1", "b2/odd:7"]
    assert N.levels(prj) == [{"name": n, "builtin": True, "n_nodes": k} for n, k in
                             (("window", 0), ("region", 0), ("well", 4), ("batch", 2))]
    _windows(prj, "b1/A1", [(0, 0), (0, 1), (2, 0)])
    _windows(prj, "b2/odd:7", [(1, 3)])
    assert [q["n_nodes"] for q in N.levels(prj)] == [4, 3, 4, 2]
    assert N.nodes_of(prj, "well") == [{"spec": "node:well:" + s, "name": s, "subjects": [s]}
                                       for s in subjects]
    assert N.nodes_of(prj, "batch") == [
        {"spec": "node:batch:b1", "name": "b1", "subjects": subjects[:2]},
        {"spec": "node:batch:b2", "name": "b2", "subjects": subjects[2:]}]
    assert [q["spec"] for q in N.nodes_of(prj, "region")] == [
        "node:region:b1/A1:0", "node:region:b1/A1:2", "node:region:b2/odd:7:1"]
    assert [q["name"] for q in N.nodes_of(prj, "window")] == ["b1/A1:0:0", "b1/A1:0:1",
                                                              "b1/A1:2:0", "b2/odd:7:1:3"]
    assert N.default_node(prj, "b2/A1") == "node:well:b2/A1"
    one, two, three, four = (_sha(v) for q in SOURCES.values() for v in q.values())
    for spec, rows in (("node:well:b1/A1", [[one, None, None]]),
                       ("node:region:b1/A1:2", [[one, 2, None]]),
                       ("node:window:b1/A1:0:1", [[one, 0, [1]]]),
                       ("node:batch:b1", [[one, None, None], [two, None, None]]),
                       ("node:well:b2/A1", [[three, None, None]]),
                       ("node:well:b2/odd:7", [[four, None, None]]),
                       ("node:region:b2/odd:7:1", [[four, 1, None]]),
                       ("node:window:b2/odd:7:1:3", [[four, 1, [3]]])):
        r = N.resolve(prj, spec)
        assert set(r) == {"spec", "level", "name", "id", "members"} and r["spec"] == spec
        assert "node:%s:%s" % (r["level"], r["name"]) == spec
        assert [[m["source"], m["subregion"], m["window_idx"]] for m in r["members"]] == \
            sorted(rows, key=lambda q: q[0])
        assert r["id"] == _id(rows), spec
        assert R.record_dir(prj, "posteriors", "node:" + r["id"]).endswith(r["id"])


# ------------------------------------------------------------------ T89b
H = {"schema": "sbitool_hierarchy/1", "default_level": "condition", "levels": [
    {"name": "condition", "nodes": {"control": ["b1/A1", "b2/A1:1", "b2/A1:0:2", "b2/A1:0:0"],
                                    "DUP: late": ["b1/A2"]}},
    {"name": "pairs", "nodes": {}}]}


def test_t89b_user_level():
    prj, top = _project("t89b", SOURCES)
    assert N.read_hierarchy(prj) == {"schema": "sbitool_hierarchy/1", "default_level": "well",
                                     "levels": []}
    path = N.save_hierarchy(prj, H)
    assert path == os.path.join(prj.folder, "config", "hierarchy.json")
    assert N.read_hierarchy(prj) == H and N.read_hierarchy(P.open(prj.folder)) == H
    assert N.levels(prj)[4:] == [{"name": "condition", "builtin": False, "n_nodes": 2},
                                 {"name": "pairs", "builtin": False, "n_nodes": 0}]
    assert N.nodes_of(prj, "condition")[0] == {"spec": "node:condition:control", "name": "control",
                                               "subjects": ["b1/A1", "b2/A1"]}
    r = N.resolve(prj, "node:condition:control")
    one, three = _sha(b"one"), _sha(b"three")
    rows = [[one, None, None], [three, 1, None], [three, 0, [0, 2]]]
    assert r["id"] == _id(rows) and len(r["members"]) == 3
    assert N.resolve(prj, "node:condition:DUP: late")["name"] == "DUP: late"
    # the default level; a recording outside it has its well
    assert N.default_node(prj, "b2/A1") == "node:condition:control"
    assert N.default_node(prj, "b2/odd:7") == "node:well:b2/odd:7"
    # the listing's order and the names do not enter the identity
    h2 = {"schema": H["schema"], "default_level": "well", "levels": [
        {"name": "other", "nodes": {"x": H["levels"][0]["nodes"]["control"][::-1]}}]}
    N.save_hierarchy(prj, h2)
    assert N.resolve(prj, "node:other:x")["id"] == r["id"]
    assert N.resolve(prj, "node:other:x")["members"] == r["members"]
    # found by its id without a record
    assert N.resolve(prj, "node:" + r["id"])["spec"] == "node:other:x"
    well = N.resolve(prj, "node:well:b1/A1")
    # renamed
    prj.rename_source("recordings", "b1", "new")
    again = N.resolve(prj, "node:well:new/A1")
    assert again["id"] == well["id"] and again["members"][0]["subject"] == "new/A1"
    h3 = json.loads(json.dumps(h2).replace("b1/", "new/"))
    N.save_hierarchy(prj, h3)
    assert N.resolve(prj, "node:other:x")["id"] == r["id"]
    # moved
    os.rename(os.path.join(top, "b2_data"), os.path.join(top, "elsewhere"))
    prj.remove_source("recordings", "b2")
    prj.add_source("recordings", os.path.join(top, "elsewhere"), label="b2",
                   adapter="spikeinterface", pattern="*.rec", options={"reader": "none"})
    assert N.resolve(prj, "node:other:x")["id"] == r["id"]
    # by its id with a record, written under the old label
    R.write(prj, "posteriors", "node:" + well["id"], "node", None,
            {k: well[k] for k in ("spec", "level", "name", "members")}, {}, {}, {}, "local", T0)
    got = N.resolve(prj, "node:" + well["id"])
    assert (got["id"], got["members"]) == (well["id"], again["members"])
    # where a member is
    m = well["members"][0]
    assert N.place(prj, m) == ("new/A1", N.HERE)
    os.rename(os.path.join(top, "b1_data"), os.path.join(top, "gone"))
    assert N.place(prj, dict(m, subject="new/A1")) == ("new/A1", N.AWAY)
    _refused(lambda: N.resolve(prj, "node:well:new/A1"),
             "Node: new/A1 is not a recording of this project")
    _windows_away(prj, "new/A1", m["source"])
    assert N.place(prj, dict(m, subject="new/A1")) == ("new/A1", N.HERE)
    assert N.resolve(prj, "node:well:new/A1")["id"] == well["id"]
    os.rename(os.path.join(top, "gone"), os.path.join(top, "b1_data"))
    with open(os.path.join(top, "b1_data", "A1.rec"), "wb") as fh:
        fh.write(b"changed")
    assert N.place(prj, dict(m, subject="new/A1")) == ("new/A1", N.GONE)


def _windows_away(prj, subject, source):
    R.write(prj, "posteriors", subject, "windows", None, {}, {}, {"source": source}, {}, "local",
            T0)


# ------------------------------------------------------------------ T89p
def test_t89p_rename_label():
    prj, _top = _project("t89p", dict(SOURCES, b11={"A1": b"five"}))
    path = os.path.join(prj.folder, "config", "hierarchy.json")
    assert N.rename_label(prj, "b1", "new") is False and not os.path.exists(path)
    h = json.loads(json.dumps(H))
    h["levels"][0]["nodes"]["control"].append("b11/A1:3")   # a label that begins like the other
    N.save_hierarchy(prj, h)

    def seen():
        return {q["name"]: N.resolve(prj, q["spec"])["id"] for q in N.nodes_of(prj, "condition")}
    before = seen()
    with open(path, "rb") as fh:
        raw = fh.read()
    for old, new in (("b", "x"), ("b9", "x"), ("b1", "b1")):
        assert N.rename_label(prj, old, new) is False
    with open(path, "rb") as fh:
        assert fh.read() == raw, "nothing to change, yet written"
    # whether or not project.rename_source already calls it, one call more changes nothing
    prj.rename_source("recordings", "b1", "new")
    N.rename_label(prj, "b1", "new")
    assert N.rename_label(prj, "b1", "new") is False
    assert seen() == before and len(before) == 2
    assert N.nodes_of(prj, "condition")[0]["subjects"] == ["new/A1", "b2/A1", "b11/A1"]
    want = json.loads(json.dumps(h).replace("b1/", "new/"))
    assert N.read_hierarchy(prj) == want
    assert os.listdir(os.path.dirname(path)) == ["hierarchy.json"], "a temporary file is left"


# ------------------------------------------------------------------ T89c
def test_t89c_refusals():
    prj, _top = _project("t89c", dict(SOURCES, twin={"copy": b"one"}, empty={}))
    for spec in ("well:b1/A1", "node:", "node:well:", "node:well", None, "b1/A1",
                 "node:0123456789abcdef", "node:region:b1/A1", "node:window:b1/A1:0",
                 "node:well:b1/A1:0", "node:region:b1/A1:0:1"):
        _refused(lambda: N.resolve(prj, spec), "Node: \"%s\" is not a node" % spec)
    _refused(lambda: N.resolve(prj, "node:plate:x"), "Level: \"plate\" is not defined in this "
             "project")
    _refused(lambda: N.nodes_of(prj, "plate"), "Level: \"plate\" is not defined in this project")
    _refused(lambda: N.resolve(prj, "node:batch:b9"), "Node: batch has no \"b9\"")
    _refused(lambda: N.resolve(prj, "node:batch:empty"), "Node: empty")
    for name in ("b1/A9", "b1/A9:0:1", "nothing"):
        _refused(lambda: N.resolve(prj, "node:window:" + name),
                 "Node: %s is not a recording of this project" % name.split(":")[0])
    _refused(lambda: N.default_node(prj, "b1/A9"), "Node: b1/A9 is not a recording of this "
             "project")

    def h(nodes, **over):
        return dict({"schema": H["schema"], "default_level": "well",
                     "levels": [{"name": "c", "nodes": nodes}]}, **over)
    N.save_hierarchy(prj, h({"x": ["b1/A1"]}))
    before = N.read_hierarchy(prj)
    _refused(lambda: N.resolve(prj, "node:c:y"), "Node: c has no \"y\"")
    for texts, bad in ((["b1/A1", "b1/A1"], "b1/A1"), (["b1/A1", "b1/A1:0"], "b1/A1:0"),
                       (["b1/A1:0:1", "b1/A1:0"], "b1/A1:0"), (["b1/A1:0:1", "b1/A1"], "b1/A1"),
                       (["b1/A1:0:1", "b1/A1:0:1"], "b1/A1:0:1"),
                       (["b1/A1:0", "twin/copy:0:3"], "twin/copy:0:3")):
        _refused(lambda: N.save_hierarchy(prj, h({"x": texts})),
                 "Node: window %s is listed twice" % bad)
    N._members(prj, ["b1/A1:0:1", "b1/A1:0:2", "b1/A1:1", "twin/copy:2"], N.recordings(prj))
    _refused(lambda: N.save_hierarchy(prj, h({"x": []})), "Node: empty")
    F = "The hierarchy"
    for data, line in (
            ([], "not an object with the keys schema, default_level, levels"),
            (h({}, schema="v0"), "schema 'v0' is not sbitool_hierarchy/1"),
            (h({}, levels={}), "levels is not a list"),
            (h({}, levels=[{"name": "c"}]), "a level is not {name, nodes}"),
            (h({}, levels=[{"name": "well", "nodes": {}}]), "'well' is not a level's name"),
            (h({}, levels=[{"name": "a b", "nodes": {}}]), "'a b' is not a level's name"),
            (h({}, levels=[{"name": "c", "nodes": {}}] * 2), "the level \"c\" is there twice"),
            (h({"x": "b1/A1"}), "c: the node 'x' is not a named list of members"),
            (h({}, default_level="region"), "default_level 'region' is not one of well, batch, c"),
            (h({}, default_level="d"), "default_level 'd' is not one of well, batch, c")):
        _refused(lambda: N.save_hierarchy(prj, data), "Hierarchy: " + line, F)
    assert N.read_hierarchy(prj) == before, "a refused save changed the file"
    with open(prj.path_for("config", "hierarchy.json"), "w") as fh:
        fh.write("{")
    _refused(lambda: N.levels(prj), "Hierarchy: hierarchy.json cannot be read", F)


# ------------------------------------------------------------------ T89d
def test_te8_sets():
    prj, top = _project("te8", {"two": {"a1": b"1", "b": b"2"}, "one": {"c": b"3", "d": b"2"}})
    _windows(prj, "two/b", [(0, 0), (0, 1), (2, 0)])
    names = ["one/c:1", "two/b:2", "two/a1:0", "two/b:0"]
    s = N.set_of(prj, "region", names)
    order = ["two/a1:0", "two/b:0", "two/b:2", "one/c:1"]      # sources, recordings, subregions
    assert s["names"] == order and s["level"] == "region"
    assert s["spec"] == "nodes:region:" + json.dumps(order, separators=(",", ":"))
    ids = [N.resolve(prj, "node:region:" + n)["id"] for n in order]
    assert [n["id"] for n in s["nodes"]] == ids
    assert s["id"] == _sha(json.dumps(ids, separators=(",", ":")).encode())[:16]
    for other in (s["spec"], {"level": "region", "names": names[::-1]}):
        assert N.resolve_set(prj, other) == s and N.is_set(other)
    assert not N.is_set("node:well:two/b") and not N.is_set("two/b") and not N.is_set(None)
    # the order does not wait for the windows; the numbers are compared as numbers
    w = N.set_of(prj, "window", ["two/b:0:10", "two/b:0:9", "two/a1:0:3"])
    assert w["names"] == ["two/a1:0:3", "two/b:0:9", "two/b:0:10"]
    assert N.set_of(prj, "region")["names"] == ["two/b:0", "two/b:2"]           # all it lists now
    assert N.set_of(prj, "batch", ["one", "two"])["names"] == ["two", "one"]
    # refusals
    for spec, line, name in (
            ({"level": "region", "names": []}, "level region", N.NAME_NONE),
            ({"level": "region", "names": ["two/b:0", "two/b:0"]}, "Nodes: two/b:0 is there twice",
             N.NAME_SET),
            ({"level": "well", "names": ["two/b", "one/d"]}, "Nodes: one/d is there twice",
             N.NAME_SET),                                       # a copy of the same recording
            ({"level": "region", "names": ["two/x:0"]},
             "Node: two/x is not a recording of this project", N.NAME),
            ({"level": "nope", "names": ["a"]}, "Level: \"nope\" is not defined in this project",
             N.NAME),
            ({"level": "region", "names": "two/b:0"}, "Nodes: the names are not a list of names",
             N.NAME_SET),
            ("nodes:region:x", "Nodes: \"nodes:region:x\" is not a set of nodes", N.NAME_SET),
            ("nodes:" + s["id"], "Nodes: \"nodes:%s\" is not a set of nodes" % s["id"],
             N.NAME_SET)):
        _refused(lambda: N.resolve_set(prj, spec), line, name)
    try:
        N.set_of(prj, "region", [])
    except N.NodeRefused as exc:
        assert exc.as_problem()["step"] == "node"
    # kept: found by its id; one of one node is that node and is not kept
    assert N.save_set(prj, s) == "nodes:" + s["id"] and N.resolve_set(prj, "nodes:" + s["id"]) == s
    N.save_set(prj, N.set_of(prj, "region", ["two/b:0"]))
    assert N.saved_sets(prj) == [s]
    # a user's level: the user's order; a source renamed: the same sets under the new names
    N.save_hierarchy(prj, {"schema": N.HIERARCHY_SCHEMA, "default_level": "well", "levels": [
        {"name": "mix", "nodes": {"z": ["two/b:0"], "y": ["one/c"], "x": ["two/a1"]}}]})
    m = N.set_of(prj, "mix", ["x", "z"])
    assert m["names"] == ["z", "x"]
    b = N.set_of(prj, "batch", ["one", "two"])
    for q in (m, b):
        N.save_set(prj, q)
    prj.rename_source("recordings", "two", "new")
    for q, want in ((s, ["new/a1:0", "new/b:0", "new/b:2", "one/c:1"]), (m, ["z", "x"]),
                    (b, ["new", "one"])):
        now = N.resolve_set(prj, "nodes:" + q["id"])
        assert (now["id"], now["names"]) == (q["id"], want)


def test_t89d_propose():
    prj, _top = _project("t89d", SOURCES)
    meta = {"b1/A1": {"annotations": {"cond": "DUP", "a.b": 3}, "probe": [{"n": 1}]},
            "b1/A2": {"annotations": {"cond": "WT", "a.b": 3}, "probe": []},
            "b2/A1": {"annotations": {"cond": "DUP", "a.b": [1]}},
            "b2/odd:7": {"annotations": {"cond": ""}}}
    before = sorted(os.listdir(os.path.join(prj.folder, "config")))
    with mock.patch.object(processing, "metadata", lambda project, s: meta[s]):
        assert N.propose_level(prj, "annotations.cond") == {
            "nodes": {"DUP": ["b1/A1", "b2/A1"], "WT": ["b1/A2"]}, "without": ["b2/odd:7"]}
        assert N.propose_level(prj, "annotations.a.b") == {
            "nodes": {"3": ["b1/A1", "b1/A2"]}, "without": ["b2/A1", "b2/odd:7"]}
        assert N.propose_level(prj, "probe.0.n")["nodes"] == {"1": ["b1/A1"]}
        assert N.propose_level(prj, "nope")["without"] == list(meta)
        got = N.propose_level(prj, "annotations.cond")
    assert sorted(os.listdir(os.path.join(prj.folder, "config"))) == before
    N.save_hierarchy(prj, {"schema": H["schema"], "default_level": "cond",
                           "levels": [{"name": "cond", "nodes": got["nodes"]}]})
    assert len(N.resolve(prj, "node:cond:DUP")["members"]) == 2
    from sbitool.tests import test_smoke_tool_project as T80
    T80._need_extractor()
    src = T80._ptrain_source("t89d_pt", ["w1", "w2"], np.random.default_rng(1))
    try:
        q = P.create(_tmpdir("t89d_q"), "prj")
        q.add_source("recordings", src, label="p", adapter="ptrain", options=T80.PT_OPTS)
        assert N.propose_level(q, "recording.n_electrodes") == {"nodes": {"4": ["p/w1", "p/w2"]},
                                                                "without": []}
    finally:
        T80._cleanup()


CHECKS = [(n, f) for n, f in sorted(globals().items()) if n.startswith(("test_t89", "test_te8"))]


def main():
    rows, bad = [], 0
    t0, only = time.time(), set(sys.argv[1:])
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
