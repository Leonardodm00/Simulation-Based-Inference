#!/usr/bin/env python3
"""Smoke test of block 80: the project (specs/SPEC.md block 80, checks T80*).

A check that cannot run here raises unittest.SkipTest("<reason>"), so the
summary shows why. Temporary folders only.

Checks
    test_t80a_roundtrip       create / open: describe() equal; the seven FOLDERS;
                              project.json valid, ASCII, ends in a newline
    test_t80b_new_refusals    New project: empty name, every forbidden character,
                              "." and "..", a control character, 65 characters; an
                              existing non-empty folder; an existing EMPTY folder
                              accepted; a missing parent; exc.problems lists every field
    test_t80c_open_refusals   a folder without project.json (exact text); an unknown
                              top-level key, a wrong schema, a duplicate label (case-
                              insensitive, across recordings and simulations): each key
    test_t80d_sources         two spikeinterface sources and one ptrain source (the
                              extractor is needed for the last: SKIP otherwise); default
                              label; duplicate refused; rename (a refused rename keeps
                              the old label); reorder; remove; recordings() equals the
                              listing plus label and subject; one name under two labels
    test_t80e_source_gone     a source folder removed after adding: describe() reports
                              found False with a problem, does not raise
    test_t80f_rename_dirs     rename moves processed/<old>, analysis/<old>,
                              results/x/<old>; refused when <new> exists there
    test_t80g_path_for        every refused part; a symbolic link leading out refused;
                              parents=True creates only the parents
    test_t80h_nothing_outside a snapshot of the parent and of the sources before and
                              after a whole sequence of operations: only the project's
                              folder differs
    test_t80i_list_folders    kinds project / empty / files; hidden skipped; files not
                              listed
    test_t80j_settings_route  defaults, a valid change, every refused value; model;
                              create(from_file=...) copies data, run, settings, summary,
                              export and takes the new name

Run
    PYTHONDONTWRITEBYTECODE=1 SBIX_CLONE=/path/to/Sbi-extractor \
        python3 sbitool/tests/test_smoke_tool_project.py [check ...]
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full
        message of every failure. Exit 1 if any check failed, errored or
        is still TODO. Also runs under pytest.

Pure ASCII, LF only.
"""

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


def _need_extractor():
    from sbitool import _sources
    for var in _sources.EXTRACTOR_ENV:
        v = os.environ.get(var)
        if v and os.path.isdir(v):
            return
    raise unittest.SkipTest("the Sbi-extractor's checkout is not named: set SBIX_DIR (or "
                            "SBIX_CLONE in the tests)")


def _refused(fn, line=None, startswith=None):
    """The ProjectRefused that fn() raises; its line equal to `line` (or
    starting with `startswith`)."""
    from sbitool.project import ProjectRefused
    try:
        fn()
    except ProjectRefused as exc:
        if line is not None:
            assert exc.line == line, "line %r, expected %r" % (exc.line, line)
        if startswith is not None:
            assert exc.line.startswith(startswith), "line %r, expected %r..." % (exc.line,
                                                                              startswith)
        assert str(exc) == exc.line + ": " + exc.what
        return exc
    raise AssertionError("not refused (expected %r)" % (line or startswith,))


# the ptrain fixture (as test_smoke_tool_cache.py writes it): 2 x 2 grid, index_base 1
GW, BASE, FS, NSAMP = 2, 1, 10000.0, 2000
PT_OPTS = {"fs_raw_hz": FS, "grid_width": GW, "index_base": BASE}


def _write_raster(folder, trains, n=NSAMP):
    import scipy.io as sio
    os.makedirs(folder, exist_ok=True)
    for e, t in trains.items():
        r = np.zeros((n, 1), dtype=np.uint8)
        r[t, 0] = 1
        sio.savemat(os.path.join(folder, "ptrain_%d.mat" % e), {"ptrain": r}, format="5",
                    do_compression=True)


def _ptrain_source(tag, names, rng):
    top = _tmpdir(tag)
    for name in names:
        _write_raster(os.path.join(top, name),
                      {e: np.sort(rng.choice(NSAMP, size=3, replace=False))
                       for e in range(BASE, BASE + GW * GW)})
    return top


def _si_source(tag, names, sub=None):
    """A folder (or a sub-folder `sub` of a temporary folder) with files
    <name>.dat, listed by the spikeinterface adapter with pattern "*.dat"."""
    top = _tmpdir(tag)
    d = os.path.join(top, sub) if sub else top
    os.makedirs(d, exist_ok=True)
    for i, n in enumerate(names):
        with open(os.path.join(d, n + ".dat"), "wb") as f:
            f.write(b"\x00" * (10 + i))
    with open(os.path.join(d, "notes.txt"), "w") as f:
        f.write("not listed\n")
    return d


SI = {"adapter": "spikeinterface", "pattern": "*.dat", "options": {"reader": "binary"}}


def _new(tag="p", name="proj"):
    from sbitool import project
    parent = _tmpdir(tag)
    return project.create(parent, name), parent


def test_t80a_roundtrip():
    from sbitool import project
    pj, parent = _new("t80a", "My project 1")
    assert pj.folder == os.path.join(parent, "My project 1") and pj.name == "My project 1"
    assert sorted(os.listdir(pj.folder)) == sorted(project.FOLDERS + (project.PROJECT_FILE,)), \
        os.listdir(pj.folder)
    for f in project.FOLDERS:
        assert os.listdir(os.path.join(pj.folder, f)) == [], f
    raw = open(pj.file, "rb").read()
    raw.decode("ascii")
    assert raw.endswith(b"\n") and b"\r" not in raw
    data = json.loads(raw.decode("ascii"))
    assert project.validate(data) == [], project.validate(data)
    assert data["schema"] == project.PROJECT_SCHEMA and data["run"] == {"route": "local"}
    assert data["settings"] == project.SETTINGS_DEFAULT
    d1 = pj.describe()
    d2 = project.open(pj.folder).describe()
    d3 = project.open(pj.folder + "/").describe()
    assert d1 == d2 == d3, (d1, d2)
    assert [t[0] for t in d1["tree"]] == list(project.FOLDERS)
    assert d1["model"] == {"path": None, "found": False} and d1["route"] == "local"
    print("[T80a] created %s: %d folders + %s; describe() equal after open"
          % (pj.folder, len(project.FOLDERS), project.PROJECT_FILE))


def test_t80b_new_refusals():
    from sbitool import project
    parent = _tmpdir("t80b")
    before = sorted(os.listdir(parent))
    _refused(lambda: project.create(parent, ""), "Name: empty")
    _refused(lambda: project.create(parent, "   "), "Name: empty")
    _refused(lambda: project.create(parent, " a"), "Name: no space at either end")
    for c in project.FORBIDDEN_CHARS:
        _refused(lambda: project.create(parent, "a%sb" % c),
                 'Name: not a valid folder name (no / \\ : * ? " < > |)')
    for n in (".", ".."):
        _refused(lambda: project.create(parent, n), "Name: not a valid folder name")
    for c in ("\x01", "\x1f", "\x7f"):
        _refused(lambda: project.create(parent, "a%sb" % c),
                 "Name: not a valid folder name (no control characters)")
    _refused(lambda: project.create(parent, "x" * 65), "Name: at most 64 characters")
    project.create(parent, "x" * 64)                        # 64 is accepted
    _refused(lambda: project.create("", "a"), "Path: empty")
    _refused(lambda: project.create("rel/dir", "a"), "Path: not an absolute path")
    _refused(lambda: project.create(os.path.join(parent, "nope"), "a"),
             "Path: %s does not exist" % os.path.join(parent, "nope"))
    with open(os.path.join(parent, "afile"), "w") as f:
        f.write("x")
    _refused(lambda: project.create(os.path.join(parent, "afile"), "a"),
             "Path: %s is not a folder" % os.path.join(parent, "afile"))
    os.makedirs(os.path.join(parent, "full"))
    with open(os.path.join(parent, "full", "x.txt"), "w") as f:
        f.write("x")
    _refused(lambda: project.create(parent + "/", "full"),
             "Folder: %s/full/ exists and is not empty" % parent)
    os.makedirs(os.path.join(parent, "empty"))
    pj = project.create(parent, "empty")
    assert os.path.isfile(pj.file)
    # every failing field listed, in the dialog's order
    exc = _refused(lambda: project.create("rel", "a/b", from_file="x.txt"),
                   "Project file: not an absolute path")
    assert [p["key"] for p in exc.problems] == ["from_file", "name", "parent"], exc.problems
    assert [p["line"] for p in exc.problems] == [
        "Project file: not an absolute path",
        'Name: not a valid folder name (no / \\ : * ? " < > |)',
        "Path: not an absolute path"], exc.problems
    exc = _refused(lambda: project.create(parent, "", from_file="/a/b.txt"),
                   "Project file: not a .json file")
    assert [p["key"] for p in exc.problems] == ["from_file", "name"]
    _refused(lambda: project.create(parent, "y", from_file=""), "Project file: empty")
    after = sorted(os.listdir(parent))
    assert after == sorted(before + ["x" * 64, "afile", "full", "empty"]), after
    print("[T80b] every name / path / folder refusal with its exact line; empty folder "
          "accepted; problems keys %s" % [p["key"] for p in exc.problems])


def _write_file(folder, data):
    with open(os.path.join(folder, "project.json"), "w") as f:
        json.dump(data, f)


def test_t80c_open_refusals():
    from sbitool import project
    d = _tmpdir("t80c")
    _refused(lambda: project.open(d), "Folder: no project.json in %s/" % d)
    _refused(lambda: project.open(""), "Folder: empty")
    _refused(lambda: project.open("rel"), "Folder: not an absolute path")
    pj, _ = _new("t80c_ok")
    good = json.load(open(pj.file))
    bad = dict(good, extra=1)
    _write_file(d, bad)
    exc = _refused(lambda: project.open(d), "project.json: extra: unknown key")
    assert [p["key"] for p in exc.problems] == ["extra"], exc.problems
    bad = dict(good, schema="sbitool_project/2")
    _write_file(d, bad)
    exc = _refused(lambda: project.open(d),
                   "project.json: schema: sbitool_project/2 is not sbitool_project/1")
    assert [p["key"] for p in exc.problems] == ["schema"]
    bad = json.loads(json.dumps(good))
    bad["data"]["recordings"] = [{"label": "Batch", "path": "/x", "adapter": "ptrain",
                                  "pattern": None, "options": {}}]
    bad["data"]["simulations"] = [{"label": "batch", "path": "/y"}]
    _write_file(d, bad)
    exc = _refused(lambda: project.open(d), startswith="project.json: data.simulations[0].label")
    assert [p["key"] for p in exc.problems] == ["data.simulations[0].label"], exc.problems
    # several problems at once, each keyed; validate never raises
    bad["data"]["recordings"][0].update(adapter="nope", options={"detection": 1})
    bad["run"]["route"] = "cluster"
    del bad["settings"]["palette"]
    keys = [p["key"] for p in project.validate(bad)]
    for k in ("data.recordings[0].adapter", "data.recordings[0].options.detection",
              "data.simulations[0].label", "run.route", "settings.palette"):
        assert k in keys, (k, keys)
    for v in (None, [], 3, "x", {"schema": float("nan")}, {1: 2}):
        assert project.validate(v), v
    with open(os.path.join(d, "project.json"), "w") as f:
        f.write("{not json")
    _refused(lambda: project.open(d), "project.json: not a readable JSON file")
    print("[T80c] open refused: no file, unknown key, schema, duplicate label; keys %s" % keys)


def test_t80d_sources():
    from sbitool import project
    from sbitool.recordings import listing
    pj, _ = _new("t80d")
    s1 = _si_source("t80d1", ["rec_a", "rec_b"], sub="Batch1")
    s2 = _si_source("t80d2", ["rec_a", "rec_c"], sub="Batch2")
    e1 = pj.add_source("recordings", s1, **SI)
    assert e1 == dict(SI, label="Batch1", path=s1), e1                 # default label
    _refused(lambda: pj.add_source("recordings", s2, label="batch1", **SI),
             'Label: "batch1" is already used in this project')
    e2 = pj.add_source("recordings", s2 + "/", **SI)
    assert e2["label"] == "Batch2" and e2["path"] == s2
    _refused(lambda: pj.add_source("recordings", s2, label="Other"),
             "Adapter: required for a recordings source (ptrain or spikeinterface)")
    _refused(lambda: pj.add_source("recordings", s2, label="Other", adapter="xx"),
             startswith="Adapter: xx is not one of")
    _refused(lambda: pj.add_source("recordings", s2, label="Other", adapter="spikeinterface",
                                   pattern="*.dat", options={"reader": "b", "name": "n"}),
             "Options: name is an engine option, not an adapter option")
    exc = _refused(lambda: pj.add_source("recordings", s2, label="Other",
                                         adapter="spikeinterface"), startswith="Folder: ")
    assert "pattern" in exc.line, exc.line
    _refused(lambda: pj.add_source("simulations", s2, label="Other", adapter="ptrain"),
             "Adapter: not used by a simulations source")
    _refused(lambda: pj.add_source("bogus", s2), startswith="Kind: bogus")
    _refused(lambda: pj.add_source("recordings", ""), "Folder: empty")
    _refused(lambda: pj.add_source("recordings", "a/b"), "Folder: not an absolute path")
    _refused(lambda: pj.add_source("recordings", s1 + "_nope", **SI),
             "Folder: %s_nope does not exist" % s1)
    _refused(lambda: pj.add_source("recordings", pj.path_for("processed"), **SI),
             "Folder: %s is inside the project's folder" % pj.path_for("processed"))
    sim = _tmpdir("t80d_sim")
    pj.add_source("simulations", sim, label="S")
    # recordings(): the listing plus label and subject; one name under two labels
    got = pj.recordings()
    want = []
    for s in (e1, e2):
        for e in listing.list_recordings(s["path"], s["adapter"], s["pattern"], **s["options"]):
            want.append(dict(e, label=s["label"], subject=s["label"] + "/" + e["name"]))
    assert got == want, (got, want)
    subs = [e["subject"] for e in got]
    assert "Batch1/rec_a" in subs and "Batch2/rec_a" in subs and len(set(subs)) == len(subs)
    assert pj.recordings("Batch2") == want[2:]
    _refused(lambda: pj.recordings("nope"), startswith='Label: "nope"')
    assert project.parse_subject("Batch2/rec_a") == ("Batch2", "rec_a")
    assert project.subject("Batch2", "rec_a") == "Batch2/rec_a"
    # rename; refused renames keep the old label
    pj.rename_source("recordings", "Batch2", "B2")
    _refused(lambda: pj.rename_source("recordings", "B2", "s"),
             'Label: "s" is already used in this project: refused, the label stays "B2"')
    _refused(lambda: pj.rename_source("recordings", "B2", ""),
             'Label: empty: refused, the label stays "B2"')
    _refused(lambda: pj.rename_source("recordings", "B2", "a:b"), startswith=
             'Label: not a valid folder name (no / \\ : * ? " < > |): refused, the label stays')
    pj.rename_source("recordings", "B2", "b2")                     # a change of case only
    labels = lambda: [s["label"] for s in pj.describe(False)["sources"]["recordings"]]
    assert labels() == ["Batch1", "b2"], labels()
    # reorder, remove
    pj.move_source("recordings", "b2", 0)
    assert labels() == ["b2", "Batch1"]
    pj.move_source("recordings", "b2", 99)
    assert labels() == ["Batch1", "b2"]
    pj.move_source("recordings", "b2", -5)
    assert labels() == ["b2", "Batch1"]
    pj.remove_source("recordings", "b2")
    assert labels() == ["Batch1"] and os.path.isdir(s2), "remove deletes nothing"
    _refused(lambda: pj.remove_source("recordings", "b2"), startswith='Label: "b2"')
    # a second Project object on the folder sees every edit
    other = project.open(pj.folder)
    other.add_source("recordings", s2, **SI)
    assert labels() == ["Batch1", "Batch2"]
    print("[T80d] spikeinterface: %d recordings, subjects %s" % (len(got), subs))
    # ptrain (the extractor is needed)
    _need_extractor()
    rng = np.random.default_rng(SEED)
    pt = _ptrain_source("t80d_pt", ["well_A1", "well_B2"], rng)
    e3 = pj.add_source("recordings", pt, label="PT", adapter="ptrain", options=PT_OPTS)
    assert e3 == {"label": "PT", "path": pt, "adapter": "ptrain", "pattern": None,
                  "options": PT_OPTS}
    _refused(lambda: pj.add_source("recordings", pt, label="PT2", adapter="ptrain",
                                   pattern="*", options=PT_OPTS), startswith="Folder: ptrain:")
    want = [dict(e, label="PT", subject="PT/" + e["name"])
            for e in listing.list_recordings(pt, "ptrain", **PT_OPTS)]
    assert pj.recordings("PT") == want and [e["name"] for e in want] == ["well_A1", "well_B2"]
    d = pj.describe()
    assert [s["n_recordings"] for s in d["sources"]["recordings"]] == [2, 2, 2], d
    print("[T80d] ptrain source: %s" % [e["subject"] for e in want])


def test_t80e_source_gone():
    pj, _ = _new("t80e")
    s1 = _si_source("t80e1", ["r1"], sub="Gone")
    pj.add_source("recordings", s1, **SI)
    sim = _tmpdir("t80e_sim")
    pj.add_source("simulations", sim, label="S")
    shutil.rmtree(s1)
    shutil.rmtree(sim)
    d = pj.describe()
    r = d["sources"]["recordings"][0]
    assert r["found"] is False and r["n_recordings"] is None and r["problem"], r
    assert "does not exist" in r["problem"], r
    assert d["sources"]["simulations"] == [{"label": "S", "path": sim, "found": False}]
    assert pj.recordings() == []
    d0 = pj.describe(list_sources=False)["sources"]["recordings"][0]
    assert d0["problem"] is None and d0["n_recordings"] is None and d0["found"] is False
    print("[T80e] reported: %s" % r["problem"])


def test_t80f_rename_dirs():
    pj, _ = _new("t80f")
    s1 = _si_source("t80f1", ["r1"], sub="Old")
    pj.add_source("recordings", s1, **SI)
    made = [pj.path_for("processed", "Old", "f.txt", parents=True),
            pj.path_for("analysis", "Old", "f.txt", parents=True),
            pj.path_for("results", "x", "Old", "f.txt", parents=True)]
    for p in made:
        with open(p, "w") as f:
            f.write("x")
    os.makedirs(pj.path_for("results", "y"))                  # a layout without the label
    assert pj.label_dirs("Old") == [os.path.dirname(p) for p in made], pj.label_dirs("Old")
    # a node's folder whose id equals a label is not a label position (block 84a)
    from sbitool import project, results as _results
    assert project.NODES_FOLDER == _results.NODES_FOLDER
    _node = os.path.join(pj.folder, "results", project.NODES_FOLDER, "Old")
    os.makedirs(_node)
    assert _node not in pj.label_dirs("Old"), pj.label_dirs("Old")
    os.rmdir(_node)
    os.rmdir(os.path.dirname(_node))
    pj.rename_source("recordings", "Old", "New")
    for p in made:
        q = os.path.join(os.path.dirname(os.path.dirname(p)), "New", "f.txt")
        assert os.path.isfile(q) and not os.path.exists(os.path.dirname(p)), q
    assert not os.path.exists(pj.path_for("results", "y", "New"))
    os.makedirs(pj.path_for("analysis", "Third"))
    exc = _refused(lambda: pj.rename_source("recordings", "New", "Third"),
                   'Label: "Third" has generated files in this project (%s)'
                   % pj.path_for("analysis", "Third"))
    assert [s["label"] for s in pj.describe(False)["sources"]["recordings"]] == ["New"]
    assert os.path.isdir(pj.path_for("processed", "New")), "a refused rename moved a folder"
    print("[T80f] moved %d folders; refused: %s" % (len(made), exc.line))


def test_te1_rename():
    """block E1: the lists of a recording (its excluded electrodes E_r, its discarded subregions
    D_r) go with it when its source is renamed: the same sets, every step still done; a label
    that begins like the renamed one is not touched; a rename that fails changes nothing; a
    source of simulations with the same label moves no list; a removed source keeps its lists."""
    from unittest import mock
    from sbitool import processing as PR, project as P, toolconfig as T
    from sbitool.tests import test_smoke_tool_processing as TP
    _need_extractor()
    H, D = T.EXCLUDED_HERE, T.DROPPED_HERE
    try:
        prj = TP._project("te1ren", (("a", "rec_A"), ("ab", "rec_B")))
        prj.add_source("simulations", _tmpdir("te1sim"), label="a")
        eng = PR.Processing(prj)
        TP._run_all(eng, "a/rec_A")
        center = int(eng.read("a/rec_A", "win")["arrays"]["sub_center"][0])
        gone = next(e for e in range(8) if e != center)
        # "b/rec_A": the list of a source that was removed
        T.set_value(prj, H, {"a/rec_A": [gone], "ab/rec_B": [1], "b/rec_A": [7]})
        T.set_value(prj, D, {"ab/rec_B": [2]})
        TP._run_all(eng, "a/rec_A", TP.ORDER[3:])
        c2 = [int(c) for c in eng.read("a/rec_A", "win")["arrays"]["sub_center"]]
        T.set_value(prj, D, {"a/rec_A": [c2[0]], "ab/rec_B": [2]})
        TP._run_all(eng, "a/rec_A", TP.ORDER[3:])

        def sets(subject):
            return T.exclusions(T.read(prj), subject, range(8))

        def states(subject):
            return {v["state"] for v in PR.Processing(prj).states(subject).values()}
        mine, other, was = sets("a/rec_A"), sets("ab/rec_B"), T.stored(prj)
        assert (mine["excluded"], mine["dropped"]) == ([gone], [c2[0]]), mine
        assert states("a/rec_A") == {"done"}
        path = prj.path_for(*T.CONFIG_FILE)
        with open(path, "rb") as f:
            raw = f.read()
        save = P.Project._save

        def failing(self, value, title):
            assert "b/rec_A" in T.stored(prj)[D], "the lists had not moved when it failed"
            raise OSError(28, "No space left on device")
        with mock.patch.object(P.Project, "_save", failing):
            try:
                prj.rename_source("recordings", "a", "b")
                raise AssertionError("the save did not fail")
            except OSError:
                pass
        assert P.Project._save is save
        with open(path, "rb") as f:
            assert f.read() == raw and T.stored(prj) == was
        assert sets("a/rec_A") == mine and states("a/rec_A") == {"done"}
        prj.rename_source("simulations", "a", "s")
        assert T.stored(prj) == was
        prj.rename_source("recordings", "a", "b")
        assert T.stored(prj)[H] == {"b/rec_A": [gone], "ab/rec_B": [1]}
        assert T.stored(prj)[D] == {"b/rec_A": [c2[0]], "ab/rec_B": [2]}
        assert sets("b/rec_A") == mine and sets("ab/rec_B") == other
        assert sets("a/rec_A")["excluded"] == [] and states("b/rec_A") == {"done"}
        prj.rename_source("recordings", "b", "a")
        prj.rename_source("recordings", "ab", "a b")
        assert sets("a/rec_A") == mine and sets("a b/rec_B") == other
        was = T.stored(prj)
        prj.remove_source("recordings", "a")            # its records and its lists are kept
        assert T.stored(prj) == was
    finally:
        for d in TP._TMP:
            shutil.rmtree(d, ignore_errors=True)
    print("[TE1] a -> b: E_r %s and D_r %s with the recording, its eight steps done; 'ab' as it "
          "was; a failed rename leaves the file's bytes" % (mine["excluded"], mine["dropped"]))


def test_t80g_path_for():
    pj, _ = _new("t80g")
    for part in ("..", ".", "a/b", "a\\b", "/abs", "", "a\0b", "C:x"):
        _refused(lambda: pj.path_for("results", part),
                 "Path part: %s is not a single folder or file name" % part)
    _refused(lambda: pj.path_for("elsewhere", "a"), startswith="Folder: elsewhere is not one")
    out = _tmpdir("t80g_out")
    os.symlink(out, os.path.join(pj.folder, "results", "link"))
    _refused(lambda: pj.path_for("results", "link", "f.npz"), startswith="Path: ")
    p = pj.path_for("results", "a", "b", "f.npz", parents=True)
    assert p == os.path.join(pj.folder, "results", "a", "b", "f.npz")
    assert os.path.isdir(os.path.dirname(p)) and not os.path.exists(p)
    q = pj.path_for("logs", "deep", parents=True)
    assert not os.path.exists(q)
    assert os.listdir(out) == []
    print("[T80g] 8 refused parts, a link out refused; parents only")


def _snapshot(root):
    """{relative path: (size or -1 for a folder, mtime_ns)} of everything under
    `root` (symbolic links not followed)."""
    out = {}
    for dp, dns, fns in os.walk(root):
        dns.sort()
        for n in dns + sorted(fns):
            p = os.path.join(dp, n)
            st = os.lstat(p)
            out[os.path.relpath(p, root)] = (st.st_size if n in fns else -1, st.st_mtime_ns)
    return out


def test_t80h_nothing_outside():
    from sbitool import project
    parent = _tmpdir("t80h")
    with open(os.path.join(parent, "neighbour.txt"), "w") as f:
        f.write("x")
    s1 = _si_source("t80h1", ["r1", "r2"], sub="A")
    sim = _tmpdir("t80h_sim")
    srcs = [os.path.dirname(s1), sim]
    snaps = [_snapshot(parent)] + [_snapshot(s) for s in srcs]
    time.sleep(0.01)
    pj = project.create(parent, "P")
    pj.add_source("recordings", s1, **SI)
    pj.add_source("simulations", sim)
    pj.describe()
    pj.recordings()
    pj.path_for("analysis", "A", "x.json", parents=True)
    pj.rename_source("recordings", "A", "AA")
    pj.set_route("hpc")
    pj.set_settings({"palette": "teal"})
    pj.set_model(os.path.join(sim, "m.sbibundle"))
    pj.set_section("summary", {"k": [1, 2]})
    project.open(pj.folder).describe()
    project.list_folders(parent)
    after = [_snapshot(parent)] + [_snapshot(s) for s in srcs]
    inside = [k for k in after[0] if k == "P" or k.startswith("P" + os.sep)]
    assert inside and "P" in inside, inside
    for k in inside:
        after[0].pop(k)
    assert after == snaps, "something changed outside the project's folder"
    print("[T80h] parent and %d source folders unchanged but for the project's folder"
          % len(srcs))


def test_t80i_list_folders():
    from sbitool import project
    d = _tmpdir("t80i")
    pj = project.create(d, "proj")
    os.makedirs(os.path.join(d, "empty"))
    os.makedirs(os.path.join(d, "full", "sub"))
    os.makedirs(os.path.join(d, ".hidden"))
    with open(os.path.join(d, "file.txt"), "w") as f:
        f.write("x")
    r = project.list_folders(d + "/")
    assert r == {"path": d, "parent": os.path.dirname(d),
                 "entries": [{"name": "empty", "kind": "empty"},
                             {"name": "full", "kind": "files"},
                             {"name": "proj", "kind": "project"}]}, r
    assert project.list_folders("/")["parent"] is None
    _refused(lambda: project.list_folders(""), "Folder: empty")
    _refused(lambda: project.list_folders("x"), "Folder: not an absolute path")
    _refused(lambda: project.list_folders(d + "/nope"), "Folder: %s/nope does not exist" % d)
    _refused(lambda: project.list_folders(d + "/file.txt"), startswith="Folder: ")
    assert pj.name == "proj"
    print("[T80i] %s" % r["entries"])


def test_t80j_settings_route():
    from sbitool import project
    pj, parent = _new("t80j")
    assert pj.settings() == project.SETTINGS_DEFAULT
    assert pj.set_settings({"layer": "expert", "motion": False}) == dict(
        project.SETTINGS_DEFAULT, layer="expert", motion=False)
    _refused(lambda: pj.set_settings({"layer": "god"}), startswith="Layer: god is not one of")
    _refused(lambda: pj.set_settings({"palette": "red"}), startswith="Palette: red is not one of")
    _refused(lambda: pj.set_settings({"explanations": 1}), "Explanations: must be true or false")
    _refused(lambda: pj.set_settings({"motion": "yes"}), "Motion: must be true or false")
    _refused(lambda: pj.set_settings({"font": 1}), startswith="Settings: font is not a setting")
    assert pj.settings()["layer"] == "expert"
    assert pj.describe(False)["route"] == "local"
    pj.set_route("hpc")
    assert pj.describe(False)["route"] == "hpc"
    _refused(lambda: pj.set_route("cluster"), "Route: cluster is not one of local, hpc")
    _refused(lambda: pj.set_model("/a/model.zip"), "Model: not a .sbibundle file")
    _refused(lambda: pj.set_model("model.sbibundle"), "Model: not an absolute path")
    m = os.path.join(parent, "m.sbibundle")
    pj.set_model(m)
    assert pj.describe(False)["model"] == {"path": m, "found": False}
    open(m, "w").close()
    assert pj.describe(False)["model"] == {"path": m, "found": True}
    pj.set_section("export", {"sets": [{"name": "s1"}], "note": "kept"})
    _refused(lambda: pj.set_section("export", {"sets": 3}), "export.sets: not a list")
    _refused(lambda: pj.set_section("summary", [1]), "summary: not a JSON object")
    _refused(lambda: pj.set_section("data", {}), startswith="Section: data")
    assert pj.section("export") == {"sets": [{"name": "s1"}], "note": "kept"}
    s1 = _si_source("t80j1", ["r1"], sub="R")
    pj.add_source("recordings", s1, **SI)
    pj.add_source("simulations", _tmpdir("t80j_sim"), label="S")
    # create from an existing project file: everything but the name and the times copied
    parent2 = _tmpdir("t80j2")
    pj2 = project.create(parent2, "Copy", from_file=pj.file)
    a, b = json.load(open(pj.file)), json.load(open(pj2.file))
    for k in ("data", "run", "settings", "summary", "export"):
        assert a[k] == b[k], k
    assert b["project"] == {"name": "Copy"} and pj2.name == "Copy"
    bad = os.path.join(parent2, "bad.json")
    with open(bad, "w") as f:
        json.dump(dict(a, schema="other"), f)
    exc = _refused(lambda: project.create(parent2, "C2", from_file=bad),
                   "Project file: schema: other is not sbitool_project/1")
    assert [p["key"] for p in exc.problems] == ["from_file", "schema"], exc.problems
    assert not os.path.exists(os.path.join(parent2, "C2"))
    print("[T80j] settings, route, model, sections; from_file copied into %s" % pj2.folder)


CHECKS = [("test_t80a_roundtrip", test_t80a_roundtrip),
          ("test_t80b_new_refusals", test_t80b_new_refusals),
          ("test_t80c_open_refusals", test_t80c_open_refusals),
          ("test_t80d_sources", test_t80d_sources),
          ("test_t80e_source_gone", test_t80e_source_gone),
          ("test_t80f_rename_dirs", test_t80f_rename_dirs),
          ("test_te1_rename", test_te1_rename),
          ("test_t80g_path_for", test_t80g_path_for),
          ("test_t80h_nothing_outside", test_t80h_nothing_outside),
          ("test_t80i_list_folders", test_t80i_list_folders),
          ("test_t80j_settings_route", test_t80j_settings_route)]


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
