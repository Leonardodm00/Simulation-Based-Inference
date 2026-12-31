#!/usr/bin/env python3
"""Smoke test of block 94: the Summary's selection and the export sets (sbitool/exporting.py;
specs/SPEC.md block 94 with the rulings of wave E3, checks T94*).

The projects
    hand    recordings as small files; every record written by results.write with hand-made arrays
            (so that each cell's expected value is known), its params, inputs and needs those the
            engines themselves compute: the engines' own `states` judge them. The model file is a
            few bytes that no bundle reader accepts. Two labels: "batch 1" (a space) and
            "lot\\u00e9" (not ASCII); recordings "well A1", "well B2" and "C3, \\"x\\"" (a comma and
            quotes). A node of two recordings and one of a single recording.
    real    the Processing suite's recordings, the eight steps run by
            the engine (SKIP without the extractor's checkout or SpikeInterface)
    diag    the Network diagnostics suite's synthetic evaluation, its steps run by the engine
    post    the Posteriors suite's project: tiny real networks, its steps run by the engine on two
            recordings and one node (the node's sampler on that suite's stand-in density)

Tolerance: none. Every comparison is exact: a cell read back by float in the array's dtype equals
the array's value bit for bit; copied files are equal byte for byte.

Checks
    test_t94a_layouts      side, pooled, both: the rows, the paths written, plan = write; plan
                           writes nothing
    test_t94b_tables       every table of the hand project against its arrays; NaN, commas, quotes
    test_t94c_physical     bounds [2, 10]: 4, 6, 8; without bounds u; parameters without a source
    test_t94d_manifest     copied files, digests, params; ASCII, sorted keys, no absolute path
    test_t94e_states       missing, damaged, stale (refused, kept with its mark), nothing at all
    test_t94f_figures      what is accepted and what is refused; one absent; one by its path
    test_t94g_destination  every refusal; a user's path; two exports, two folders; the same second
    test_t94h_cancel       cancelled at every file: as before; a full disk; nodes left out; labels
    test_t94i_sets         formats, names, keys; save_sets and save_summary
    test_tx1_retired_summary  block X1: a Summary's selection saved before a layout left the tool
    test_tx1_retired_sets  block X1: export sets saved before, one that held that layout alone
    test_t94j_digest       a write with the digest of an older plan
    test_t94k_real         Processing records of real runs
    test_t94l_diagnostics  Network diagnostics records of real runs
    test_t94m_posteriors   Posteriors records of real runs, a node among them
    test_te8_averages      (block E8) the averaged tables of a set of three nodes
    test_t94n_embeddings   Embeddings records run by the engine on that suite's toy model
    test_t94o_rename       rename_label_in inside a real rename_source: the plans follow; a failed
                           save leaves everything as it was

Run
    PYTHONDONTWRITEBYTECODE=1 SBIX_CLONE=/path/to/Sbi-extractor \\
        flock /tmp/heavy.lock python3 sbitool/tests/test_smoke_tool_exporting.py [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then the full message of every failure. Exit 1
        if any check failed or errored.

Not run here: a real bundle, a raw recording at scale, the browser's PNGs.

Pure ASCII, LF only.
"""

import csv
import hashlib
import json
import os
import shutil
import struct
import sys
import tempfile
import time
import traceback
import types
import unittest
import unittest.mock as mock
import zlib

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np  # noqa: E402

from sbitool import diagnostics as DG, embeddings as EM  # noqa: E402
from sbitool import exporting as X, infer, nodes as N, panels as PN  # noqa: E402
from sbitool import posteriors as PO, poststruct as PS, processing as PR  # noqa: E402
from sbitool import project as P, results as R, stepping as S, toolconfig as T  # noqa: E402
from sbitool.problems import Cancelled, Refusal  # noqa: E402

SEED = 20261222
B1, B2 = "batch 1", "lot\u00e9"
A1, A2, C3 = B1 + "/well A1", B1 + "/well B2", B2 + "/C3, \"x\""
TIMING = {"started_utc": "2026-12-22T10:00:00Z", "finished_utc": "2026-12-22T10:00:01Z",
          "elapsed_s": 1.0}
PARS = {"names": ["g_AMPA", "tau, rise"], "units": ["nS", "ms"], "bounds": [[2.0, 10.0],
                                                                           [0.0, 1.0]]}
PANELS = {"processing": [{"id": "map", "title": "The map", "step": "win"},
                         {"id": "hist", "title": "Histograms", "step": "hist"}],
          "posteriors": [{"id": "marginals", "title": "Marginals", "step": "draws"},
                         {"id": "corr", "title": "Correlations", "step": "structure"}],
          "diagnostics": [{"id": "coverage", "title": "Coverage", "step": "coverage"}]}
_TMP, _SUITES = [], []


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)
    for m in _SUITES:
        if hasattr(m, "_cleanup"):
            m._cleanup()
        else:
            for d in m._TMP:
                shutil.rmtree(d, ignore_errors=True)


def snapshot(folder):
    """{path: (bytes' sha256, mtime_ns)} of the files and {path: None} of the folders."""
    out = {}
    for d, dirs, files in os.walk(folder):
        for x in dirs:
            out[os.path.join(d, x)] = None
        for f in files:
            p = os.path.join(d, f)
            out[p] = (R.digest_file(p), os.stat(p).st_mtime_ns)
    return out


def refused(fn, line=None, name=X.NAME, what=None):
    try:
        fn()
    except Refusal as exc:
        assert exc.name == name and (line is None or exc.line == line), (exc.name, exc.line)
        assert what is None or exc.what == what, exc.what
        return exc
    raise AssertionError("not refused: %s, %s" % (name, line))


def the_set(**over):
    s = {"name": "my set", "batches": [B1, B2], "contents": list(X.CONTENTS),
         "formats": dict(X.FORMATS), "with_config": False, "with_project_file": False,
         "destination": None}
    s.update(over)
    return s


def at(utc):
    """The clock of the export."""
    return mock.patch.object(P, "_now_utc", lambda: utc)


def png(w=1, h=1):
    def chunk(name, data):
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name
                                                                                        + data))
    return X.PNG_SIGNATURE + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)) \
        + chunk(b"IDAT", zlib.compress((b"\0" + b"\0" * w) * h)) + chunk(b"IEND", b"")


def table(root, rel):
    """(header, rows) read back by csv; the bytes checked: UTF-8, no CR."""
    with open(os.path.join(root, *rel.split("/")), "rb") as f:
        raw = f.read()
    assert b"\r" not in raw and raw.endswith(b"\n")
    rows = list(csv.reader(raw.decode("utf-8").splitlines(True)))
    assert all(len(q) == len(rows[0]) for q in rows), rel
    return rows[0], rows[1:]


def col(tab, name):
    return [q[tab[0].index(name)] for q in tab[1]]


def same(texts, values):
    """Each cell reads back to the array's value in its own dtype; NaN and None are empty."""
    values = list(values)
    assert len(texts) == len(values), (len(texts), len(values))
    for t, v in zip(texts, values):
        if v is None or (isinstance(v, (float, np.floating)) and np.isnan(v)):
            assert t == "", (t, v)
        elif isinstance(v, (bool, np.bool_)):
            assert t == ("true" if v else "false"), (t, v)
        elif isinstance(v, str):
            assert t == v, (t, v)
        else:
            kind = type(v)
            assert kind(t) == v and np.asarray(kind(t)).tobytes() == np.asarray(v).tobytes(), (t, v)


def files_of(root):
    out = []
    for d, _dirs, files in os.walk(root):
        out += [os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/") for f in files]
    return sorted(out)


def folders_of(root):
    return sorted(os.path.relpath(os.path.join(d, x), root).replace(os.sep, "/")
                  for d, dirs, _f in os.walk(root) for x in dirs)


def export(project, s, **kw):
    """write; checks the paths against the plan's rows, name for name. Returns (root, manifest)."""
    q = X.plan(project, s, kw.get("panels"))
    paths = X.write(project, s, **kw)
    root = os.path.dirname(paths[-1])
    assert os.path.basename(paths[-1]) == "export.json" and os.path.dirname(root) == \
        os.path.dirname(q["root"])
    rows = q["rows"]
    assert all(r["depth"] == len(r["path"].split("/")) and r["what"] for r in rows)
    given = kw.get("figures") or {}
    absent = [f["name"] for f in q["figures"] if f["name"] not in given]
    want = [r["path"] for r in rows if r["kind"] != "folder"]
    got = files_of(root)
    assert len(got) == len(set(got)) == len(paths)
    assert sorted(os.path.join(root, *g.split("/")) for g in got) == sorted(paths)
    with open(paths[-1], "rb") as f:
        raw = f.read()
    man = json.loads(raw.decode("ascii"))
    assert raw == (json.dumps(man, sort_keys=True, indent=1) + "\n").encode("ascii")
    assert man["figures_missing"] == absent
    if not absent:
        assert got == sorted(want), (got, sorted(want))
        assert folders_of(root) == sorted(r["path"] for r in rows if r["kind"] == "folder")
    else:
        assert len(want) - len(got) == len(absent) and set(got) <= set(want)
    assert [f["path"] for f in man["files"]] == [g for g in got if g != "export.json"]
    for f in man["files"]:
        p = os.path.join(root, *f["path"].split("/"))
        assert (R.digest_file(p), os.path.getsize(p)) == (f["sha256"], f["bytes"])
    return root, man


# ------------------------------------------------------------------ the hand-made project
def put(prj, layout, subject, step, arrays, summary, params=None):
    """results.write with the params, inputs and needs the engine computes now."""
    L = X.ENGINES[layout].LAYOUT
    st = next(x for x in L.steps if x.id == step)
    needs = {}
    for lay, need in st.needs:
        needs["%s:%s" % (lay, need)] = R.digest(prj, lay, subject, need)
    return R.write(prj, layout, subject, step, arrays, summary,
                   dict(S.step_params(st, S.config(prj), subject), **(params or {})),
                   L.inputs(prj, subject), needs, "local", TIMING)


def hand_recording(prj, subject, k):
    """The records of one recording, the numbers drawn from seed SEED + k."""
    rng = np.random.default_rng(SEED + k)
    ids = np.array([3, 5, 11, 12], dtype=np.int64)
    nan = np.nan
    given = k == 2                      # the third recording is spike trains
    for step in ("filt", "ref"):
        put(prj, "processing", subject, step, {}, {"rec": subject})
    det = {"electrodes": ids, "counts": np.full(4, 2, dtype=np.int64),
           "samples": np.arange(8, dtype=np.int64)}
    if not given:
        det.update(amplitude=np.zeros(8, np.float32), noise_level=rng.uniform(5, 9, 4),
                   threshold=-rng.uniform(25, 45, 4))
    put(prj, "processing", subject, "det", det, {
        "rec": subject, "unit": None if given else "uV", "fs_hz": 1000.0, "T_rec_s": 10.0,
        "positions_um": None if given else {str(e): [float(e), 0.1 * float(e)] for e in ids}})
    put(prj, "processing", subject, "win", {
        "electrodes": ids, "status": np.array([0, 1, 2, 3], dtype=np.int8),
        "rate_hz": rng.uniform(0, 3, 4), "sub_center": np.array([3, 11], dtype=np.int64),
        "sub_members": np.array([[3, 5], [11, 12]], dtype=np.int64)}, {"rec": subject})
    put(prj, "processing", subject, "rates", {
        "electrodes": ids, "n": np.array([2.0, 2.0, 1.0, 0.0]), "rate_hz": rng.uniform(0, 3, 4),
        "isi_cv": np.array([rng.uniform(), nan, nan, nan]),
        "mean_isi_s": np.array([0.1, 1 / 3, nan, nan])}, {"rec": subject})
    put(prj, "processing", subject, "bursts", {
        "electrodes": ids, "burst_counts": np.array([1, 0, 0, 0], dtype=np.int64),
        "burst_times": np.array([[0.1, 0.2]]), "burst_rate_per_min": rng.uniform(0, 9, 4),
        "burst_spike_fraction": np.array([0.7, 0.0, nan, nan])}, {"rec": subject})
    box = {"n": 3, "q1": 0.1, "med": 1 / 3, "q3": 0.7, "whislo": 0.0, "whishi": 1.0, "min": 0.0,
           "max": 1e-17, "n_fliers": 0}
    put(prj, "processing", subject, "stats", {}, {"rec": subject, "box": dict(
        {s: dict(box, n=i) for i, s in enumerate(PR.STATS)}, isi_cv=None)})
    n, p = 3, 2
    wid = {"subregion": np.array([0, 0, 1], dtype=np.int64),
           "window_idx": np.array([0, 1, 0], dtype=np.int64),
           "t_start_s": np.array([0.0, 0.1 + 0.2, 0.0])}
    put(prj, "posteriors", subject, "windows", dict(wid, x=np.zeros((n, 4), np.float32)),
        {"rec": subject, "n": n})
    q = np.sort(rng.uniform(0.01, 0.99, (3, n, p)), axis=0).astype(np.float32)
    put(prj, "posteriors", subject, "draws", dict(
        wid, q05=q[0], q50=q[1], q95=q[2], contraction=rng.uniform(size=(n, p)).astype(np.float32),
        draws=rng.uniform(size=(n, 10, p)).astype(np.float32)),
        {"rec": subject, "n": n, "parameters": PARS})
    put(prj, "posteriors", subject, "gate", {
        "gate_p": rng.uniform(size=n), "gate_flag": np.array([True, False, False])},
        {"rec": subject, "n": n})
    put(prj, "embeddings", subject, "load", dict(
        wid, z=rng.normal(size=(2, n, 4)).astype(np.float32)), {"rec": subject, "n": n})
    put(prj, "embeddings", subject, "test", {
        "t": rng.uniform(size=n), "p": rng.uniform(size=n), "flag": np.array([False, True, False])},
        {"n": n, "T": 0.1 + 0.2, "p_one": 0.4, "p_group": 0.0625, "alpha": 0.05,
         "share_flagged": 1 / 3, "size_lo": None, "size_hi": None})


def hand_node(prj, spec, mixed=True):
    """The records of a node, by its id; returns its subject. The inputs are the engine's."""
    node = N.resolve(prj, spec)
    subj = N.PREFIX + node["id"]
    rng = np.random.default_rng(int(node["id"][:8], 16))
    p = 2
    of = list(dict.fromkeys(m["subject"] for m in node["members"]))
    best = rng.uniform(size=p)

    def write(step, arrays, summary):
        st = next(x for x in PO.STEPS if x.id == step)
        R.write(prj, "posteriors", subj, step, arrays, summary, S.step_params(st, S.config(prj)),
                PO._node_inputs(prj, node),
                {"%s:%s" % k: R.digest(prj, k[0], subj, k[1]) for k in st.needs}, "hpc", TIMING)
    write("node", {"best_u": best, "best_theta": PS.to_physical(best[None], PARS["bounds"])[0]},
          {"spec": spec, "level": node["level"], "name": node["name"], "id": node["id"],
           "members": node["members"], "subjects": of, "n_used": 5, "J_best": 1 / 3})
    write("sample", {"u": rng.uniform(size=(20, p)).astype(np.float32),
                     "rhat": np.array([1.001, np.nan]), "ess": rng.uniform(100, 900, p)},
          {"S": 20, "method": "slice", "mixed": mixed,
           "reasons": [] if mixed else ["R-hat 1.2 (g_AMPA)"]})
    r = np.array([[1.0, -0.3], [-0.3, 1.0]])
    q = np.sort(rng.uniform(size=(3, p)), axis=0)
    write("structure", {"q05": q[0], "q50": q[1], "q95": q[2], "contraction": rng.uniform(size=p),
                        "r": r, "r_se": r * 0.1}, {"S": 20})
    write("ccorr", {"Rc": r / 3, "se": np.full((p, p), np.nan),
                    "n_resolved": np.full((p, p), 7, dtype=np.int64)}, {"N": 7, "limits_from": "draws"})
    return subj


_HAND = {}


def hand(tag, copy=True):
    """A copy of the hand-made project (built once): (project, [the two nodes' subjects])."""
    if not _HAND:
        top = _tmpdir("t94")
        for folder, names in (("one", ("well A1", "well B2")), ("two", ("C3, \"x\"",))):
            os.makedirs(os.path.join(top, folder))
            for n in names:
                with open(os.path.join(top, folder, n + ".dat"), "wb") as f:
                    f.write((folder + n).encode() * 20)
        model = os.path.join(top, "m.sbibundle")
        with open(model, "wb") as f:
            f.write(b"not a bundle")
        prj = P.create(top, "prj")
        for label, folder in ((B1, "one"), (B2, "two")):
            prj.add_source("recordings", os.path.join(top, folder), label=label,
                           adapter="spikeinterface", pattern="*.dat", options={"reader": "binary"})
        prj.set_model(model)
        T.set_value(prj, "processing.histograms.bins", "sqrt")      # config/sbitool.json exists
        N.save_hierarchy(prj, {"schema": N.HIERARCHY_SCHEMA, "default_level": "well", "levels": [
            {"name": "culture", "nodes": {"both": [A1, C3]}}]})
        for k, s in enumerate((A1, A2, C3)):
            hand_recording(prj, s, k)
        _HAND.update(prj=prj, nodes=[hand_node(prj, "node:culture:both"),
                                     hand_node(prj, "node:well:" + A1, mixed=False)])
    if not copy:
        return _HAND["prj"], _HAND["nodes"]
    d = os.path.join(_tmpdir(tag), "prj")
    shutil.copytree(_HAND["prj"].folder, d)
    return P.open(d), _HAND["nodes"]


NO_DIAG = [c for c in X.CONTENTS if c != "diagnostics"]


# ------------------------------------------------------------------ checks
def test_t94a_layouts():
    prj, _nodes = hand("a")
    s = the_set(with_config=True, with_project_file=True)
    before = snapshot(prj.folder)
    for show in X.SHOWS:
        X.save_summary(prj, {"show": show})
        now = snapshot(prj.folder)
        q = X.plan(prj, s, PANELS)
        assert snapshot(prj.folder) == now, "plan wrote something"
        assert q["problems"] == [] and q["exists"] is None and not q["outside"]
        assert os.path.dirname(q["root"]) == os.path.join(prj.folder, "exports", "my set")
        assert {r["what"] for r in q["rows"] if r["kind"] == "folder"} >= {"one batch"}
        figs = {f["name"]: png() for f in q["figures"]}
        with at("2026-12-22T10:00:0%dZ" % X.SHOWS.index(show)):
            root, man = export(prj, s, panels=PANELS, plan_digest=q["digest"], figures=figs,
                               drawn_from={f["name"]: f["digests"] for f in q["figures"]})
        got = files_of(root)
        tops = {g.split("/")[0] for g in got}
        assert tops == {B1, B2, "nodes", "config", "project.json", "export.json"} | (
            set() if show == "side" else {"pooled"}), tops
        side = B1 + "/processing/electrodes.csv" in got
        assert side == (show != "pooled") and man["show"] == show
        # the arrays and the figures belong to one recording, whatever the layout
        for g in (B1 + "/posteriors/well A1/draws.npz", B2 + "/embeddings/C3, \"x\"/load.json",
                  B1 + "/processing/well B2/map.png", B1 + "/embeddings/well A1/load.npz"):
            assert g in got, g
        assert not any(g.startswith("pooled/") and not g.endswith(".csv") for g in got)
        if side:
            head, rows = tab = table(root, B1 + "/processing/electrodes.csv")
            assert head[0] == "recording" and head[-1] == "state"
            assert col(tab, "recording") == ["well A1"] * 4 + ["well B2"] * 4
        if show != "side":
            head, rows = tab = table(root, "pooled/processing/electrodes.csv")
            assert head[:2] == ["label", "recording"] and len(rows) == 12
            assert col(tab, "label") == [B1] * 8 + [B2] * 4
            if side:            # the pooled table is the batches' rows, nothing computed
                assert rows == [[b] + q for b in (B1, B2)
                                for q in table(root, b + "/processing/electrodes.csv")[1]]
        for name in ("sbitool.json", "hierarchy.json"):
            with open(os.path.join(root, "config", name), "rb") as f, \
                    open(os.path.join(prj.folder, "config", name), "rb") as g:
                assert f.read() == g.read()
        # the model's file cannot be read here: no context
        assert man["configuration"] == T.read(prj) and X.CONFIGURATION_NOTE in man["notes"]
        assert man["configuration_set"] == T.stored(prj) == {"processing.histograms.bins": "sqrt"}
        with open(os.path.join(root, "project.json"), "rb") as f, open(prj.file, "rb") as g:
            assert f.read() == g.read()
    after = snapshot(prj.folder)
    exp = os.path.join(prj.folder, "exports")
    assert {k for k in after if after[k] != before.get(k, 0)} <= {prj.file} | {
        k for k in after if k.startswith(exp + os.sep)}, "written outside the export's folder"
    print("[T94a] side, pooled, both: the files and folders are the plan's rows, name for name "
          "(%d files in 'both'); plan changes no file" % len(files_of(
              os.path.join(exp, "my set", "20261222T100002Z"))))


def test_t94b_tables():
    prj, (both, one) = hand("b")
    X.save_summary(prj, {"show": "both"})
    root, _man = export(prj, the_set())
    n_cells = 0
    for b, name, subj in ((B1, "well A1", A1), (B1, "well B2", A2), (B2, "C3, \"x\"", C3)):
        def rd(layout, step):
            return R.read(prj, layout, subj, step)

        def part(layout, t):
            head, rows = table(root, "%s/%s/%s.csv" % (b, layout, t))
            head2, rows2 = table(root, "pooled/%s/%s.csv" % (layout, t))
            rows = [q for q in rows if q[0] == name]
            assert head2 == ["label"] + head and [q[1:] for q in rows2 if q[:2] == [b, name]] \
                == rows
            assert all(q[-1] == "done" for q in rows)
            return head, rows

        def check(tab, want):
            nonlocal n_cells
            assert tab[0] == ["recording"] + list(want) + ["state"], tab[0]
            for k, v in want.items():
                same(col(tab, k), v)
                n_cells += len(list(v))
        det, win = rd("processing", "det"), rd("processing", "win")
        rates, bur = rd("processing", "rates")["arrays"], rd("processing", "bursts")["arrays"]
        d, w, pos = det["arrays"], win["arrays"], det["summary"]["positions_um"]
        raw, e4 = "noise_level" in d, [None] * 4
        ids = d["electrodes"]
        check(part("processing", "electrodes"), {
            "electrode": ids, "x_um": [pos[str(e)][0] for e in ids] if pos else e4,
            "y_um": [pos[str(e)][1] for e in ids] if pos else e4,
            "status": [PN.STATUSES[v] for v in w["status"]], "rate_hz": w["rate_hz"],
            "n_spikes": rates["n"], "isi_cv": rates["isi_cv"], "mean_isi_s": rates["mean_isi_s"],
            "burst_count": bur["burst_counts"], "burst_rate_per_min": bur["burst_rate_per_min"],
            "burst_spike_fraction": bur["burst_spike_fraction"],
            "noise_level": d["noise_level"] if raw else e4,
            "threshold": d["threshold"] if raw else e4, "signal_unit": ["uV"] * 4 if raw else e4})
        assert raw == (subj != C3) and (pos is None) == (subj == C3)
        box = rd("processing", "stats")["summary"]["box"]
        check(part("processing", "boxes"), dict({"statistic": PR.STATS}, **{
            k: [(box[s] or {}).get(k) for s in PR.STATS]
            for k in ("n", "q1", "med", "q3", "whislo", "whishi", "min", "max", "n_fliers")}))
        check(part("processing", "subregions"), {"subregion": [0, 1], "center": w["sub_center"],
                                                 "members": ["3 5", "11 12"]})
        a, g = rd("posteriors", "draws")["arrays"], rd("posteriors", "gate")["arrays"]
        lo, hi = np.array(PARS["bounds"]).T
        want = {k: np.repeat(a[k], 2) for k in ("subregion", "window_idx", "t_start_s")}
        want.update(parameter=PARS["names"] * 3, unit=PARS["units"] * 3)
        want.update((q, (lo + a[q].astype(np.float64) * (hi - lo)).ravel())
                    for q in ("q05", "q50", "q95"))
        want.update((q + "_u", a[q].ravel()) for q in ("q05", "q50", "q95"))
        want.update(contraction=a["contraction"].ravel(), gate_p=np.repeat(g["gate_p"], 2),
                    gate_flag=np.repeat(g["gate_flag"], 2))
        check(part("posteriors", "windows"), want)
        a, t = rd("embeddings", "load")["arrays"], rd("embeddings", "test")
        check(part("embeddings", "windows"), dict(
            {k: a[k] for k in ("subregion", "window_idx", "t_start_s")},
            **{k: t["arrays"][k] for k in ("t", "p", "flag")}))
        check(part("embeddings", "recordings"), {k: [t["summary"][k]] for k in (
            "n", "T", "p_one", "p_group", "alpha", "share_flagged", "size_lo", "size_hi")})
    # the nodes
    tab = table(root, "nodes/nodes.csv")
    recs = {s: {x: R.read(prj, "posteriors", s, x) for x in ("node", "sample", "structure",
                                                             "ccorr")} for s in (both, one)}
    order = sorted(recs)
    want = {"level": [], "name": [], "id": [], "n_used": [5, 5], "recordings": [],
            "J_best_nats": [1 / 3] * 2, "sampled": ["slice"] * 2, "mixed": [s == both
                                                                           for s in order]}
    for s in order:
        for k in ("level", "name", "id"):
            want[k].append(recs[s]["node"]["summary"][k])
        want["recordings"].append("; ".join(sorted((A1, C3), key=lambda x: N.source_digest(prj, x)))
                                  if s == both else A1)
    assert tab[0] == list(want) + ["state"]
    for k, v in want.items():
        same(col(tab, k), v)
    for s in order:
        top = "nodes/%s-%s/" % ("culture" if s == both else "well", s[5:])
        node, smp, st, cc = (recs[s][k]["arrays"] for k in ("node", "sample", "structure", "ccorr"))
        tab = table(root, top + "parameters.csv")
        want = {"parameter": PARS["names"], "unit": PARS["units"], "best": node["best_theta"]}
        want.update((q, lo + st[q] * (hi - lo)) for q in ("q05", "q50", "q95"))
        want.update((q + "_u", st[q]) for q in ("q05", "q50", "q95"))
        want.update(contraction=st["contraction"], rhat=smp["rhat"], ess=smp["ess"],
                    mixed=[s == both] * 2)
        assert tab[0] == list(want) + ["state"], tab[0]
        for k, v in want.items():
            same(col(tab, k), v)
        tab = table(root, top + "correlations.csv")
        want = {"parameter_a": PARS["names"][:1], "parameter_b": PARS["names"][1:],
                "r": [st["r"][0, 1]], "r_se": [st["r_se"][0, 1]], "r_conditional": [cc["Rc"][0, 1]],
                "r_conditional_se": [cc["se"][0, 1]], "n_resolved": [cc["n_resolved"][0, 1]]}
        assert tab[0] == list(want) + ["state"], tab[0]
        for k, v in want.items():
            same(col(tab, k), v)
    print("[T94b] the 6 tables of three recordings (%d cells), side and pooled, and the nodes' "
          "three tables: every cell reads back to its array's value" % n_cells)


def test_t94c_physical():
    prj, (both, _one) = hand("c")
    s = the_set(contents=["posteriors"], batches=[B1])
    rec = R.read(prj, "posteriors", A1, "draws")

    def draws(bounds):
        a = dict(rec["arrays"])
        for q, v in (("q05", 0.25), ("q50", 0.5), ("q95", 0.75)):
            a[q] = np.full((3, 2), v, dtype=np.float32)
        a["q05"][0, 1] = np.float32(0.1)
        put(prj, "posteriors", A1, "draws", a, dict(rec["summary"], parameters=dict(
            PARS, bounds=bounds)))
        tab = table(export(prj, s, stale="keep")[0], B1 + "/posteriors/windows.csv")
        mine = [q for q in tab[1] if q[0] == "well A1"]
        return tab[0], mine
    with at("2026-12-22T10:00:00Z"):
        tab = draws([[2.0, 10.0], [2.0, 10.0]])
    assert (col(tab, "q05")[0], col(tab, "q50")[0], col(tab, "q95")[0]) == ("4.0", "6.0", "8.0")
    with at("2026-12-22T10:00:01Z"):
        tab = draws(None)
    for q in ("q05", "q50", "q95"):
        assert col(tab, q) == col(tab, q + "_u")
    assert col(tab, "q05")[1] == "0.1"

    # a node whose model neither its recordings' draws nor the project's file is of
    prj, (both, _one) = hand("c2")
    model = prj.describe(list_sources=False)["model"]["path"] + "2.sbibundle"
    with open(model, "wb") as f:
        f.write(b"another")
    prj.set_model(model)
    for x in (A1, A2, C3):
        for step in ("windows", "draws", "gate"):
            r = R.read(prj, "posteriors", x, step)
            put(prj, "posteriors", x, step, r["arrays"], r["summary"])
    root, man = export(prj, the_set(contents=["posteriors"]), stale="keep")
    tab = table(root, "nodes/culture-%s/parameters.csv" % both[5:])
    assert col(tab, "parameter") == ["1", "2"] and set(col(tab, "state")) == {"stale"}
    for k in ("unit", "best", "q05", "q50", "q95"):
        assert col(tab, k) == ["", ""], k
    same(col(tab, "q50_u"), R.read(prj, "posteriors", both, "structure")["arrays"]["q50"])
    assert sum("numbers instead of names" in x for x in man["notes"]) == 2
    print("[T94c] u 0.25, 0.5, 0.75 in [2, 10]: 4, 6, 8; without bounds the u columns, cell for "
          "cell; a node of an unknown model: numbered parameters, no physical value")


def test_t94d_manifest():
    prj, (both, one) = hand("d")
    root, man = export(prj, the_set(with_config=True))
    assert man["schema"] == "sbitool_export/1" and man["project"] == "prj"
    assert man["set"] == {k: v for k, v in the_set(with_config=True).items() if k != "destination"}
    n = 0
    for f in man["files"]:
        assert set(f) == {"path", "sha256", "bytes", "kind", "records"}
        if f["kind"] not in ("array", "record"):
            continue
        layout, subj, step = f["records"][0].split("|")
        rec = R.read_record(prj, layout, subj, step)
        src = os.path.join(R.record_dir(prj, layout, subj), os.path.basename(f["path"]))
        with open(src, "rb") as a, open(os.path.join(root, *f["path"].split("/")), "rb") as b:
            assert a.read() == b.read()
        assert f["sha256"] == (rec["digest"] if f["kind"] == "record"
                               else rec["outputs"]["npz_sha256"])
        n += 1
    assert n == 2 * (3 * 2 + 2)             # draws, load of three recordings; two samples
    for k, r in man["records"].items():
        layout, subj, step = k.split("|")
        rec = R.read_record(prj, layout, subj, step)
        assert r["digest"] == R.digest(prj, layout, subj, step) and r["state"] == "done"
        assert set(r) == {"digest", "state", "reasons"} | set(X.RECORD_FIELDS)
        assert all(r[q] == rec[q] for q in X.RECORD_FIELDS), k
    assert {k for f in man["files"] for k in f["records"]} == set(man["records"])
    with open(os.path.join(root, "export.json")) as f:
        text = f.read()
    for p in (os.path.dirname(prj.folder), os.path.dirname(_HAND["prj"].folder)):
        assert p not in text, "an absolute path in the manifest"
    assert infer.MIXTURE_NOTE in man["notes"]
    assert [x for x in man["notes"] if x.startswith(one)] == [
        one + ": its draws are not usable yet: R-hat 1.2 (g_AMPA)"]
    assert not any(x.startswith(both) for x in man["notes"])
    assert man["configuration_set"] == T.stored(prj)
    man0 = export(prj, the_set(name="no configuration"))[1]
    assert man0["configuration"] is None and man0["configuration_set"] is None
    assert X.CONFIGURATION_NOTE not in man0["notes"]
    assert man["software"] == R.software() and man["figures_missing"] == []
    assert {(m["layout"], m["line"]) for m in man["missing"]} == {("diagnostics",
                                                                   "not computed yet")}
    print("[T94d] %d copied files byte for byte, %d records with the digests and fields of "
          "results; ASCII, sorted keys, no absolute path" % (n, len(man["records"])))


def test_t94e_states():
    prj, (both, _one) = hand("e")
    s = the_set(contents=["processing", "posteriors"])
    # missing and damaged
    d = R.record_dir(prj, "processing", A1)
    os.remove(os.path.join(d, "stats.json"))
    with open(os.path.join(R.record_dir(prj, "posteriors", A2), "gate.npz"), "ab") as f:
        f.write(b"x")
    q = X.plan(prj, s)
    assert {(m["layout"], m["subject"], m["step"], m["line"]) for m in q["missing"]} == {
        ("processing", A1, "stats", "not computed yet"),
        ("posteriors", A2, "gate", "the file is damaged")}, q["missing"]
    assert q["stale"] == [] and q["problems"] == []
    with at("2026-12-22T10:00:00Z"):
        root, man = export(prj, s)
    assert man["missing"] == q["missing"]
    tab = table(root, B1 + "/processing/boxes.csv")
    assert set(col(tab, "recording")) == {"well B2"}
    tab = table(root, B1 + "/posteriors/windows.csv")
    assert [v == "" for v in col(tab, "gate_p")] == [False] * 6 + [True] * 6
    # stale: a changed parameter of `win`, so also what needs it
    T.set_value(prj, "processing.windows.window_bins", 64)
    q = X.plan(prj, s)
    from sbitool import processing
    want = {(x, k): v["reasons"] for x in (A1, A2, C3) for k, v in processing.states(prj, x).items()
            if v["state"] == "stale" and k in ("det", "win", "rates", "bursts", "stats")}
    assert {(r["subject"], r["step"]): r["reasons"] for r in q["stale"]} == want and len(want) == 11
    assert {r["state"] for r in q["rows"] if r["path"].endswith("electrodes.csv")} == {"stale"}
    assert {r["state"] for r in q["rows"] if r["path"].endswith("draws.npz")} == {"done"}
    before = snapshot(prj.folder)
    exc = refused(lambda: X.write(prj, s), "11 results are stale",
                  what="Run them again, or save them as they are.")
    assert len(exc.problems) == 11 and "processing|%s|win" % A1 in exc.problems[0]["line"]
    refused(lambda: X.write(prj, s, stale="yes"))
    assert snapshot(prj.folder) == before
    with at("2026-12-22T10:00:01Z"):
        root, man = export(prj, s, stale="keep")
    assert set(col(table(root, B1 + "/processing/subregions.csv"), "state")) == {"stale"}
    assert set(col(table(root, B1 + "/posteriors/windows.csv"), "state")) == {"done"}
    r = man["records"]["processing|%s|win" % A1]
    assert r["state"] == "stale" and r["reasons"] == want[(A1, "win")]
    assert man["stale"] == q["stale"]
    assert man["records"]["processing|%s|det" % A1]["state"] == "done"
    # rows that cannot be matched: a gate that judged other windows
    prj, _nodes = hand("e2")
    w = R.read(prj, "posteriors", A1, "windows")
    put(prj, "posteriors", A1, "windows", w["arrays"], dict(w["summary"], again=1))
    a = R.read(prj, "posteriors", A1, "draws")
    put(prj, "posteriors", A1, "draws", a["arrays"], a["summary"])
    root, man = export(prj, the_set(batches=[B1], contents=["posteriors"]), stale="keep")
    tab = table(root, B1 + "/posteriors/windows.csv")
    assert col(tab, "gate_p")[:6] == [""] * 6 and "" not in col(tab, "gate_p")[6:]
    assert col(tab, "state") == ["stale"] * 6 + ["done"] * 6
    assert any("the gate judged other windows" in x for x in man["notes"])
    # nothing at all; the configuration alone is something
    prj, _nodes = hand("e3")
    for x in ("analysis", "results"):
        shutil.rmtree(os.path.join(prj.folder, x))
    before = snapshot(prj.folder)
    s = the_set()
    assert [p["line"] for p in X.plan(prj, s)["problems"]] == [
        "none of the chosen results is computed"]
    refused(lambda: X.write(prj, s), "none of the chosen results is computed", X.NAME_NOTHING)
    assert snapshot(prj.folder) == before, "no source needs hashing when nothing is computed"
    root, _man = export(prj, the_set(with_config=True))
    assert files_of(root) == ["config/hierarchy.json", "config/sbitool.json", "export.json"]
    # a model of 40 draws, below the 100 of inference.ppc_draws, which was never set: Posteriors'
    # to refuse, not an export's of other results
    prj, _nodes = hand("e5")
    small = types.SimpleNamespace(manifest={"sample": {"n_post": 40, "seed": 7}, "M": 2})
    assert "inference.ppc_draws" not in T.stored(prj)
    with mock.patch.object(PO, "_bundle", lambda project: small):
        refused(lambda: PO._config(prj, None), "inference.ppc_draws: 100 is above n_post 40",
                T.FILE_PROBLEM_NAME)
        _root, man = export(prj, the_set(contents=["processing"], with_config=True))
    conf = man["configuration"]
    assert (conf[PO.K_N_POST], conf[PO.K_SEED], conf["inference.ppc_draws"]) == (40, 7, 100)
    assert man["configuration_set"] == T.stored(prj)
    # a refusal of an engine's `states` is a problem of the plan, not a traceback
    prj, _nodes = hand("e4")
    with open(os.path.join(prj.folder, "config", "sbitool.json"), "w") as f:
        f.write("{")
    q = X.plan(prj, the_set())
    assert len(q["problems"]) == 1 and q["problems"][0]["name"] == T.FILE_PROBLEM_NAME
    refused(lambda: X.write(prj, the_set()), name=T.FILE_PROBLEM_NAME)
    print("[T94e] missing and damaged listed; 11 stale results refused, then kept with `state` "
          "stale and the engine's reasons; nothing at all refused")


def test_t94f_figures():
    prj, (both, _one) = hand("f")
    s = the_set(contents=["processing", "posteriors"])
    q = X.plan(prj, s, PANELS)
    names = {f["name"]: f for f in q["figures"]}
    m1, m2 = "processing/%s/well A1/map" % B1, "nodes/%s/corr" % both[5:]
    assert set(names) == {"processing/%s/map" % x for x in (A1, A2, C3)} \
        | {"posteriors/%s/marginals" % x for x in (A1, A2, C3)} \
        | {"nodes/%s/corr" % x[5:] for x in _HAND["nodes"]}
    assert names[m1]["digests"] == {"processing:win": R.digest(prj, "processing", A1, "win")}
    assert {(m["subject"], m["step"]) for m in q["missing"]} == {(x, "hist") for x in (A1, A2, C3)}
    good = png(3, 2)
    up = os.path.join(_tmpdir("up"), "x.png")
    with open(up, "wb") as f:
        f.write(good)
    drawn = {n: f["digests"] for n, f in names.items()}
    before = snapshot(prj.folder)

    def w(figures, d, panels=PANELS):
        return lambda: X.write(prj, s, figures=figures, drawn_from=d, panels=panels)
    refused(w({m1: b"a text, not a picture, long enough"}, drawn), "Figure: %s is not a PNG" % m1)
    refused(w({m1: good[:20]}, drawn), "Figure: %s is not a PNG" % m1)
    refused(w({m1: png(0, 0)}, drawn), "Figure: %s is not a PNG" % m1)
    refused(w({"x/y": good}, drawn), "Figure: x/y is not in this set")
    refused(w({m1: good}, drawn, None), "Figure: %s is not in this set" % m1)
    refused(w({m1: good}, {}), "Figure: %s names no result" % m1)
    refused(w({m1: good}, {m1: {}}), "Figure: %s names no result" % m1)
    refused(w({m1: good}, {m1: {"processing:win": "0" * 64}}),
            "Figure: %s was drawn from an older result" % m1)
    refused(w({m1: good}, {m1: dict(drawn[m1], **{"processing:det": "0" * 64})}),
            "Figure: %s was drawn from an older result" % m1)
    refused(w({m1: os.path.join(up, "no")}, drawn), "Figure: %s cannot be read" % m1)
    for bad in ({"processing": [{"id": "a/b", "title": "", "step": "win"}]},
                {"processing": [{"id": "a", "title": "", "step": "nope"}]},
                {"nope": []}, {"processing": [PANELS["processing"][0]] * 2}):
        refused(lambda: X.plan(prj, s, bad))
    assert snapshot(prj.folder) == before
    drawn[m1] = dict(drawn[m1], **{"processing:det": R.digest(prj, "processing", A1, "det")})
    root, man = export(prj, s, panels=PANELS, figures={m1: good, m2: up}, drawn_from=drawn)
    assert sorted(man["figures_missing"]) == sorted(set(names) - {m1, m2})
    f1, f2 = (next(f for f in man["files"] if f["path"] == p) for p in (
        B1 + "/processing/well A1/map.png", "nodes/culture-%s/corr.png" % both[5:]))
    assert all((f["width"], f["height"], f["sha256"]) == (3, 2, hashlib.sha256(good).hexdigest())
               for f in (f1, f2)) and f1["records"] == ["processing|%s|win" % A1]
    print("[T94f] 8 figures wanted; two saved (bytes; an uploaded file), six named as missing; a "
          "text, an unknown name, no digest, an older digest refused")


def test_t94g_destination():
    prj, _nodes = hand("g")
    top = _tmpdir("dest")
    outer = snapshot(os.path.dirname(prj.folder))
    src = prj.describe()["sources"]["recordings"][0]["path"]
    for d, line in (("", "Destination: empty"), ("a/b", "Destination: not an absolute path"),
                    (prj.folder + "/x", "Destination: %s/x is inside the project's folder"
                     % prj.folder),
                    (src + "/x", "Destination: %s/x is inside the source \"%s\"" % (src, B1))):
        s = the_set(destination=d)
        assert [p["line"] for p in X.validate_set(prj, s)] == [line], d
        q = X.plan(prj, s)
        assert [p["line"] for p in q["problems"]] == [line] and q["rows"] == []
        refused(lambda: X.write(prj, s), line)
    s = the_set(destination=os.path.join(top, "no", "such"))
    assert X.validate_set(prj, s) == []         # a disk that is away does not spoil the set
    refused(lambda: X.write(prj, s), "Destination: %s does not exist" % os.path.join(top, "no"))
    with open(os.path.join(top, "file"), "w") as f:
        f.write("mine")
    refused(lambda: X.write(prj, the_set(destination=os.path.join(top, "file"))),
            "Destination: %s is not a folder" % os.path.join(top, "file"))
    assert os.listdir(top) == ["file"] and snapshot(os.path.dirname(prj.folder)) == outer
    # a user's path, first absent, then holding another export and a file of the user's
    dest = os.path.join(top, "my results")
    s = the_set(destination=dest, contents=["processing"])
    with at("2026-12-22T10:00:00Z"):
        q = X.plan(prj, s)
        assert q["outside"] and q["root"] == os.path.join(dest, "20261222T100000Z")
        assert not os.path.exists(dest)
        root, man = export(prj, s)
        assert root == q["root"] and man["created_utc"] == "2026-12-22T10:00:00Z"
        first = snapshot(root)
        with open(os.path.join(dest, "notes.txt"), "w") as f:
            f.write("mine")
        held = snapshot(top)
        assert X.plan(prj, s)["exists"] == {"created_utc": "2026-12-22T10:00:00Z", "set": "my set"}
        refused(lambda: X.write(prj, s), "%s holds the export of 2026-12-22T10:00:00Z" % root)
        assert snapshot(top) == held
    with at("2026-12-22T10:00:01Z"):
        root2, _man = export(prj, s)
    assert root2 == os.path.join(dest, "20261222T100001Z") and snapshot(root) == first
    assert sorted(os.listdir(dest)) == ["20261222T100000Z", "20261222T100001Z", "notes.txt"]
    assert files_of(root) == files_of(root2)
    assert snapshot(os.path.dirname(prj.folder)) == outer, "an outside export wrote in the project"
    # by default, two folders below exports/<set>/, with the real clock
    s = the_set(contents=["processing"], batches=[B2])
    r1, _m = export(prj, s)
    s1 = snapshot(r1)
    refused_or = None
    while refused_or is None:                   # the second export, as soon as the second changes
        try:
            refused_or, _m = export(prj, s)
        except Refusal as exc:
            assert " holds the export of " in exc.line, exc.line
            time.sleep(0.2)
    assert refused_or != r1 and snapshot(r1) == s1
    assert os.path.dirname(r1) == os.path.join(prj.folder, "exports", "my set")
    # an unfinished folder of that second
    with at("2026-12-22T11:00:00Z"):
        left = X.plan(prj, s)["root"]
        os.mkdir(left)
        refused(lambda: X.write(prj, s), "%s exists already" % left)
        assert os.listdir(left) == []
    print("[T94g] six refusals; a user's folder created and then shared with a file of the user's; "
          "two exports in two dated folders, the first unchanged; the same second refused")


def test_t94h_cancel():
    prj, (both, one) = hand("h")
    s = the_set(with_config=True)
    q = X.plan(prj, s)
    n = sum(r["kind"] != "folder" for r in q["rows"])
    before = snapshot(prj.folder)
    for stop in (0, 1, 2, 3, n // 2, n + 1):     # polled twice before the first file
        left = [stop]

        def cancel():
            left[0] -= 1
            return left[0] < 0
        exc = refused(lambda: X.write(prj, s, cancel=cancel), "Export: cancelled", "Cancelled")
        assert isinstance(exc, Cancelled) and snapshot(prj.folder) == before, stop
    seen = []
    put_, made = X._Writer.put, []

    def full(self, rel, content):
        if len(made) == 5:
            raise OSError(28, "No space left on device")
        made.append(rel)
        return put_(self, rel, content)
    with mock.patch.object(X._Writer, "put", full):
        exc = refused(lambda: X.write(prj, s))
    assert exc.line.endswith(" cannot be written") and "No space left" in exc.what
    assert len(made) == 5 and snapshot(prj.folder) == before
    # a record that changes between the look and the copy
    real = R.read

    def changed(project, layout, subject, step):
        out = real(project, layout, subject, step)
        return dict(out, digest="0" * 64) if step == "stats" else out
    with mock.patch.object(R, "read", changed):
        refused(lambda: X.write(prj, s), "the results changed since this list was made")
    assert snapshot(prj.folder) == before
    with at("2026-12-22T10:00:00Z"):        # its own second: another export follows below
        X.write(prj, s, progress=seen.append, cancel=lambda: False)
    assert list(dict.fromkeys(r["stage"] for r in seen)) == list(X.STAGES)
    assert seen[-1]["stage"] == "manifest" and seen[-1]["done"] == seen[-1]["total"]
    # nodes with recordings of another batch, or of a source removed since
    q = X.plan(prj, the_set(batches=[B1]))
    assert q["left_out"] == [{"node": both, "line": "it also holds recordings of other batches"}]
    assert [r["path"] for r in q["rows"] if r["path"].startswith("nodes/") and r["depth"] == 2] \
        == ["nodes/nodes.csv", "nodes/well-" + one[5:]]
    prj.remove_source("recordings", B2)
    q = X.plan(prj, the_set(batches=[B1]))
    assert q["left_out"] == [{"node": both,
                              "line": "it holds a recording that the project does not list now"}]
    # labels that are names of the export's own
    for new, word in (("Pooled", "folder"), ("nodes", "folder"), ("export.json", "file")):
        old = prj.describe(list_sources=False)["sources"]["recordings"][0]["label"]
        prj.rename_source("recordings", old, new)
        refused(lambda: X.write(prj, the_set(batches=[new])),
                "Label: \"%s\" is also a %s of the export" % (new, word),
                what="Rename the source to save it.")
    # a renamed source: the records, the node's recordings and the folders follow
    prj.rename_source("recordings", "export.json", "day 2")
    root, man = export(prj, the_set(batches=["day 2"], contents=["processing", "posteriors"]))
    assert col(table(root, "nodes/nodes.csv"), "recordings") == ["day 2/well A1"]
    assert all("day 2" in k or "node:" in k for k in man["records"])
    # a recording whose name is the name of a table beside it
    prj2, _n = hand("h2")
    data = os.path.join(_tmpdir("odd"), "odd")
    os.makedirs(os.path.join(data, "pool"))
    for name in ("windows.csv", "x"):
        with open(os.path.join(data, name + ".dat"), "wb") as f:
            f.write(name.encode())
    prj2.add_source("recordings", data, label="odd", adapter="spikeinterface", pattern="*.dat",
                    options={"reader": "binary"})
    hand_recording(prj2, "odd/windows.csv", 5)
    s = the_set(batches=["odd"], contents=["embeddings"])
    refused(lambda: X.write(prj2, s),
            "Name: \"odd/embeddings/windows.csv\" would be two things in the export")
    print("[T94h] cancelled at six points, a full disk, a record changed under way: the folder is "
          "as before; %d files otherwise; nodes left out; labels and names that collide" % n)


def test_t94i_sets():
    prj, _nodes = hand("i")
    ok = the_set()
    assert X.validate_set(prj, ok) == [] and X.read_sets(prj) == []
    for kind, f in (("tables", "parquet"), ("arrays", "h5"), ("figures", "svg"),
                    ("figures", "pdf")):
        s = the_set(formats=dict(X.FORMATS, **{kind: f}))
        want = "Format: %s is not built (figures png, tables csv, arrays npz)" % f
        assert [p["line"] for p in X.validate_set(prj, s)] == [want]
        refused(lambda: X.write(prj, s), want)
    for over, line in (({"name": " "}, "Name of the set: empty"),
                       ({"name": "a/b"}, "Name of the set: not a valid folder name (no / \\ : * ? "
                                         "\" < > |)"),
                       ({"name": "MY other"}, "Name of the set: \"MY other\" is already used"),
                       ({"batches": ["zz"]}, None), ({"batches": B1}, None),
                       ({"batches": [B1, B1]}, None), ({"contents": ["configuration"]}, None),
                       ({"formats": {}}, None), ({"with_config": 1}, None), ({"more": 1}, None)):
        got = X.validate_set(prj, the_set(**over), [the_set(name="my Other")])
        assert len(got) == 1 and (line is None or got[0]["line"] == line), (over, got)
        assert got[0]["name"] == X.NAME and got[0]["key"].startswith("export.sets[]")
    s = the_set()
    del s["contents"]
    assert X.validate_set(prj, s)[0]["line"] == "contents: missing"
    with open(prj.file) as f:
        before = json.load(f)
    exc = refused(lambda: X.save_sets(prj, [ok, the_set(name="My Set"), the_set(name="")]))
    assert len(exc.problems) == 3 and X.read_sets(prj) == []        # the two alike, the empty one
    sets = [ok, the_set(name="\u00e9t\u00e9", destination="/data/out")]
    assert X.save_sets(prj, sets) == sets == X.read_sets(prj)
    with open(prj.file) as f:
        after = json.load(f)
    assert {k for k in after if after[k] != before[k]} == {"export"}
    # the Summary's selection
    assert X.read_summary(prj) == X.SUMMARY_DEFAULT and X.SUMMARY_DEFAULT["show"] == "side"
    got = X.save_summary(prj, {"batches": [B2], "contents": ["embeddings", "configuration"]})
    assert got == {"batches": [B2], "show": "side", "contents": ["embeddings", "configuration"]}
    for bad in ({"show": "all"}, {"batches": ["zz"]}, {"contents": ["zz"]}, {"x": 1}, [1]):
        refused(lambda: X.save_summary(prj, bad), name=X.NAME_SUMMARY)
    assert X.read_summary(prj) == got and X.save_summary(prj, {"batches": None})["batches"] is None
    with open(prj.file) as f:
        last = json.load(f)
    assert {k for k in last if last[k] != after[k]} == {"summary"}
    print("[T94i] four formats, ten set problems, five Summary problems refused; the other "
          "sections of project.json unchanged")


# sections "summary" and "export" of project.json as saved before block X1 (commit 1087be7)
OLD_SUMMARY = {"batches": None, "contents": ["processing", "dynamics", "configuration"],
               "show": "side"}
OLD_SETS = [{"batches": [B1], "contents": c, "destination": None, "formats":
             {"arrays": "npz", "figures": "png", "tables": "csv"}, "name": n, "with_config": False,
             "with_project_file": False} for n, c in (("both", ["processing", "dynamics"]),
                                                      ("only", ["dynamics"]))]


def _old_project(tag):
    """The hand project with the two sections written straight into its file."""
    prj, _nodes = hand(tag)
    with open(prj.file) as f:
        data = json.load(f)
    data.update(summary=json.loads(json.dumps(OLD_SUMMARY)),
                export={"sets": json.loads(json.dumps(OLD_SETS))})
    with open(prj.file, "w") as f:
        json.dump(data, f)
    return P.open(prj.folder)


def test_tx1_retired_summary():
    prj = _old_project("x1a")
    assert X.read_summary(prj) == dict(OLD_SUMMARY, contents=["processing", "configuration"])
    assert prj.section("summary") == OLD_SUMMARY, "a read wrote"
    got = X.save_summary(prj, {"show": "both"})
    assert got == {"batches": None, "contents": ["processing", "configuration"], "show": "both"}
    assert prj.section("summary") == got            # not written back
    # the retired layout alone: an empty selection, which the Summary accepts as before
    prj.set_section("summary", dict(OLD_SUMMARY, contents=["dynamics"]))
    assert X.read_summary(prj)["contents"] == [] and X.save_summary(prj, {"contents": []})
    prj.set_section("summary", dict(OLD_SUMMARY, contents=["dynamic"]))
    refused(lambda: X.read_summary(prj), name=X.NAME_SUMMARY)       # unknown: refused as before


def test_tx1_retired_sets():
    prj = _old_project("x1b")
    both, only = sets = X.read_sets(prj)
    assert [s["contents"] for s in sets] == [["processing"], []]
    assert prj.section("export")["sets"] == OLD_SETS, "a read wrote"
    assert [X.validate_set(prj, s) for s in OLD_SETS] == [[], []]
    assert X.plan(prj, both)["problems"] == []
    # nothing left in it: a valid set with nothing to save, as an empty one was before
    assert [p["name"] for p in X.plan(prj, only)["problems"]] == [X.NAME_NOTHING]
    refused(lambda: X.write(prj, only), name=X.NAME_NOTHING)
    assert X.save_sets(prj, OLD_SETS) == sets == prj.section("export")["sets"]  # not written back
    bad = dict(both, contents=["dynamic"])
    assert [p["key"] for p in X.validate_set(prj, bad)] == ["export.sets[].contents"]


def test_t94j_digest():
    prj, _nodes = hand("j")
    s = the_set(contents=["processing"])
    dg = X.plan(prj, s)["digest"]
    assert dg == X.plan(prj, s)["digest"] and len(dg) == 64
    assert dg != X.plan(prj, s, PANELS)["digest"]
    X.save_summary(prj, {"show": "pooled"})
    assert dg != X.plan(prj, s)["digest"]
    X.save_summary(prj, {"show": "side"})
    r = R.read(prj, "processing", A1, "stats")
    put(prj, "processing", A1, "stats", {}, dict(r["summary"], again=1))
    before = snapshot(prj.folder)
    refused(lambda: X.write(prj, s, plan_digest=dg), "the results changed since this list was made")
    assert snapshot(prj.folder) == before
    export(prj, s, plan_digest=X.plan(prj, s)["digest"])
    print("[T94j] the digest follows the set, the layout, the panels and the records; an older "
          "one is refused")


def test_t94k_real():
    from sbitool.tests import test_smoke_tool_processing as TP
    TP._need(True)
    _SUITES.append(TP)
    prj = TP._project("t94k", (("batch1", "rec_[AB]"), ("trains", "trains_*.npz")))
    eng, subjects = PR.Processing(prj), ("batch1/rec_A", "batch1/rec_B", "trains/trains_C")
    for x in subjects:
        TP._run_all(eng, x)
    X.save_summary(prj, {"show": "both"})
    s = the_set(batches=["batch1", "trains"], contents=["processing"])
    before = snapshot(prj.folder)
    q = X.plan(prj, s, PANELS)
    assert snapshot(prj.folder) == before and q["stale"] == q["missing"] == q["problems"] == []
    assert len(q["figures"]) == 6
    root, man = export(prj, s, panels=PANELS, figures={f["name"]: png() for f in q["figures"]},
                       drawn_from={f["name"]: f["digests"] for f in q["figures"]})
    els = table(root, "pooled/processing/electrodes.csv")
    for x in subjects:
        lab, name = x.split("/")

        def of(tab):
            return tab[0], [r for r in tab[1] if r[:2] == [lab, name]]
        a = {k: PR.read(prj, x, k) for k in ("det", "win", "rates", "bursts", "stats")}
        e = of(els)
        same(col(e, "electrode"), a["win"]["arrays"]["electrodes"])
        same(col(e, "rate_hz"), a["win"]["arrays"]["rate_hz"])
        same(col(e, "status"), [PN.STATUSES[v] for v in a["win"]["arrays"]["status"]])
        same(col(e, "n_spikes"), a["rates"]["arrays"]["n"])
        same(col(e, "isi_cv"), a["rates"]["arrays"]["isi_cv"])
        same(col(e, "mean_isi_s"), a["rates"]["arrays"]["mean_isi_s"])
        same(col(e, "burst_count"), a["bursts"]["arrays"]["burst_counts"])
        same(col(e, "burst_rate_per_min"), a["bursts"]["arrays"]["burst_rate_per_min"])
        same(col(e, "burst_spike_fraction"), a["bursts"]["arrays"]["burst_spike_fraction"])
        pos = a["det"]["summary"]["positions_um"]
        same(col(e, "x_um"), [pos[k][0] for k in col(e, "electrode")])
        raw = a["det"]["summary"]["kind"] == "raw"
        for k in ("noise_level", "threshold"):
            same(col(e, k), a["det"]["arrays"][k] if raw else [None] * 8)
        same(col(e, "signal_unit"), [a["det"]["summary"]["unit"] if raw else None] * 8)
        b = of(table(root, "pooled/processing/boxes.csv"))
        box = a["stats"]["summary"]["box"]
        for k in ("n", "med", "whishi", "min", "n_fliers"):
            same(col(b, k), [(box[t] or {}).get(k) for t in PR.STATS])
        r = of(table(root, "pooled/processing/subregions.csv"))
        same(col(r, "center"), a["win"]["arrays"]["sub_center"])
        assert [[int(v) for v in t.split()] for t in col(r, "members")] \
            == a["win"]["arrays"]["sub_members"].tolist()
    # a threshold changed: every step of the raw recordings and of the trains that uses it
    T.set_value(prj, TP.THR, 6.0)
    n = len(X.plan(prj, s)["stale"])
    refused(lambda: X.write(prj, s), "%d results are stale" % n)
    assert n == 3 * 5                   # det, win, rates, bursts, stats
    print("[T94k] real Processing records of %d recordings: %d files, %d "
          "electrode rows, all equal to the records"
          % (len(subjects), len(man["files"]) + 1, len(els[1])))


def test_t94l_diagnostics():
    from sbitool.tests import test_smoke_tool_diagnostics as TD
    _SUITES.append(TD)
    prj, _folder = TD._project("t94l", TD._sim(SEED, rows=2, n_nets=60))
    steps = ("coverage", "sbc", "tarp", "recovery", "contraction", "logprob", "spectrum")
    T.set_value(prj, DG.K_DRAWS, 100, context={"heldout_arrays": {"n_post": TD.M_ * TD.PER}})
    for x in steps:
        DG.run(prj, None, x)
    s = the_set(batches=[], contents=["diagnostics", "posteriors"])
    q = X.plan(prj, s, PANELS)
    assert [f["name"] for f in q["figures"]] == ["diagnostics/coverage"] and q["stale"] == []
    assert {m["step"] for m in q["missing"]} == {"local", "embedding", "info", "replicate"}
    root, man = export(prj, s, panels=PANELS, figures={"diagnostics/coverage": png()},
                       drawn_from={"diagnostics/coverage": q["figures"][0]["digests"]})
    assert files_of(root) == ["diagnostics/coverage.png", "diagnostics/curves.csv",
                              "diagnostics/parameters.csv", "diagnostics/summary.csv",
                              "export.json"]
    r = {x: DG.read(prj, None, x) for x in ("heldout",) + steps}
    tab, per = table(root, "diagnostics/parameters.csv"), r["sbc"]["summary"]["per"]
    want = {"parameter": r["heldout"]["summary"]["names"], "unit": r["heldout"]["summary"]["units"],
            "sbc_D": [v["D"] for v in per], "sbc_outside": [v["out"] for v in per],
            "sbc_family": [v["fam"] for v in per], "sbc_verdict": [v["verdict"] for v in per],
            "contraction": r["contraction"]["arrays"]["c"],
            "contraction_p10": r["contraction"]["arrays"]["p10"],
            "contraction_p90": r["contraction"]["arrays"]["p90"],
            "bias": r["recovery"]["summary"]["bias"], "rmse": r["recovery"]["summary"]["rmse"],
            "inside80": r["recovery"]["summary"]["inside"]}
    assert tab[0] == list(want) + ["state"], tab[0]
    for k, v in want.items():
        same(col(tab, k), v)
    tab, c = table(root, "diagnostics/curves.csv"), r["coverage"]["arrays"]
    want = {"level": c["grid"], "coverage": c["curve"]}
    want.update(("coverage_member_%d" % (m + 1), v) for m, v in enumerate(c["curve_members"]))
    want.update(tarp_random=r["tarp"]["arrays"]["curve_random"],
                tarp_x=r["tarp"]["arrays"]["curve_x"])
    assert tab[0] == list(want) + ["state"] and len(tab[1]) == 51
    for k, v in want.items():
        same(col(tab, k), v)
    tab = table(root, "diagnostics/summary.csv")
    assert tab[0] == ["step", "quantity", "value", "state"]
    got = {(a, b): v for a, b, v, _s in tab[1]}
    assert len(got) == len(tab[1])
    same([got[("coverage", "eps")], got[("tarp", "random.dev")], got[("heldout", "N")],
          got[("logprob", "mean_ens")], got[("tarp", "x.inside")]],
         [r["coverage"]["summary"]["eps"], r["tarp"]["summary"]["random"]["dev"],
          r["heldout"]["summary"]["N"], r["logprob"]["summary"]["mean_ens"],
          r["tarp"]["summary"]["x"]["inside"]])
    assert ("heldout", "path") not in got and not any(v.startswith("/") for v in got.values())
    n_scalar = sum(1 for x in r for k, v in r[x]["summary"].items() if not isinstance(
        v, (dict, list)) and k != "path") + 2 * sum(
            not isinstance(v, list) for v in r["tarp"]["summary"]["x"].values())
    assert len(got) == n_scalar, (len(got), n_scalar)
    assert "diagnostics|model|sbc" in man["records"]
    # TARP alone: the levels are the engine's, the coverage empty
    for x in ("coverage", "sbc", "contraction", "recovery"):
        os.remove(os.path.join(R.record_dir(prj, "diagnostics", None), x + ".json"))
    with at("2026-12-22T10:00:00Z"):
        root, _man = export(prj, s)
    tab = table(root, "diagnostics/curves.csv")
    assert tab[0] == ["level", "coverage", "tarp_random", "tarp_x", "state"]
    same(col(tab, "level"), DG.GRID)
    assert set(col(tab, "coverage")) == {""} and "diagnostics/parameters.csv" not in files_of(root)
    # without its model file the engine refuses to judge the records: said, nothing written
    os.remove(prj.describe(list_sources=False)["model"]["path"])
    refused(lambda: X.write(prj, s), "the project has no model file", "No model")
    print("[T94l] real diagnostics records: %d parameters, 51 levels, %d scalars"
          % (len(want) and len(per), len(got)))


def test_t94m_posteriors():
    from sbitool.tests import test_smoke_tool_posteriors as T89
    _SUITES.append(T89)
    c = T89.ctx()
    prj = T89.clone("t94m")
    for k, v in T89.SHORT.items():
        T.set_value(prj, k, v)
    spec = "node:batch:b"
    with T89.cheap():
        for step in ("node", "sample", "structure", "ccorr"):
            PO.run(prj, spec, step)
        subj = N.PREFIX + N.resolve(prj, spec)["id"]
        q = X.plan(prj, the_set(batches=["b"], contents=["posteriors"]))
        assert q["stale"] == [] and q["problems"] == [] == q["left_out"] == q["missing"], q
        root, man = export(prj, the_set(batches=["b"], contents=["posteriors"], with_config=True))
    # the configuration in force: the model's draws and seed, not the table's
    smp, conf, given = c.b.manifest["sample"], man["configuration"], man["configuration_set"]
    free = T.read(prj)
    assert (free[PO.K_N_POST], free[PO.K_SEED]) != (smp["n_post"], smp["seed"])
    assert (conf[PO.K_N_POST], conf[PO.K_SEED]) == (smp["n_post"], smp["seed"])
    assert {k for k in conf if conf[k] != free[k]} <= {PO.K_N_POST, PO.K_SEED}
    for x in ("b/A1", "b/A2"):
        used = man["records"]["posteriors|%s|draws" % x]["params"]
        assert used == {k: conf[k] for k in used} and PO.K_N_POST in used
    assert conf[PO.K_END] is None and given == T.stored(prj) and PO.K_N_POST not in given
    assert all(conf[k] == v for k, v in given.items()) and set(T89.SHORT) <= set(given)
    with open(os.path.join(root, "config", "sbitool.json"), "rb") as f, \
            open(os.path.join(prj.folder, "config", "sbitool.json"), "rb") as g:
        assert f.read() == g.read()
    par = c.b.manifest["parameters"]
    p = len(par["names"])
    tab = table(root, "b/posteriors/windows.csv")
    for name in ("A1", "A2"):
        t = tab[0], [r for r in tab[1] if r[0] == name]
        a = PO.read(prj, "b/" + name, "draws")["arrays"]
        g = PO.read(prj, "b/" + name, "gate")["arrays"]
        assert col(t, "parameter") == par["names"] * c.n and col(t, "unit") == par["units"] * c.n
        for k in ("q05", "q50", "q95"):
            same(col(t, k + "_u"), a[k].ravel())
            same(col(t, k), (a[k] if par["bounds"] is None else
                             PS.to_physical(a[k], par["bounds"])).ravel())
        same(col(t, "gate_p"), np.repeat(g["gate_p"], p))
        same(col(t, "gate_flag"), np.repeat(g["gate_flag"], p))
        same(col(t, "t_start_s"), np.repeat(a["t_start_s"], p))
    r = {x: PO.read(prj, subj, x) for x in ("node", "sample", "structure", "ccorr")}
    top = "nodes/batch-%s/" % subj[5:]
    t = table(root, top + "parameters.csv")
    same(col(t, "best"), r["node"]["arrays"]["best_theta"])
    same(col(t, "q50_u"), r["structure"]["arrays"]["q50"])
    same(col(t, "rhat"), r["sample"]["arrays"]["rhat"])
    same(col(t, "mixed"), [r["sample"]["summary"]["mixed"]] * p)
    t = table(root, top + "correlations.csv")
    i, j = np.triu_indices(p, 1)
    same(col(t, "r"), r["structure"]["arrays"]["r"][i, j])
    same(col(t, "r_conditional"), r["ccorr"]["arrays"]["Rc"][i, j])
    same(col(t, "n_resolved"), r["ccorr"]["arrays"]["n_resolved"][i, j])
    t = table(root, "nodes/nodes.csv")
    same(col(t, "J_best_nats"), [r["node"]["summary"]["J_best"]])
    assert set(col(t, "recordings")[0].split("; ")) == {"b/A1", "b/A2"}
    assert top + "sample.npz" in files_of(root) and man["records"][
        "posteriors|%s|sample" % subj]["digest"] == r["sample"]["digest"]
    print("[T94m] real Posteriors records: %d windows x %d parameters, a node of %d windows with "
          "%d pairs" % (2 * c.n, p, r["node"]["summary"]["n_used"], len(i)))


def test_te8_averages():
    """Block E8: the averaged tables of a set of nodes that was run, beside the nodes' own."""
    from sbitool.tests import test_smoke_tool_posteriors as T89
    _SUITES.append(T89)
    c, prj = T89.ctx(), T89.clone("te8x")
    for k, v in T89.SHORT.items():
        T.set_value(prj, k, v)
    names, sel = T89.REGIONS[:3], the_set(batches=["b"], contents=["posteriors"])
    of = {"level": "region", "names": names}
    with T89.cheap():
        for step in ("node", "sample", "structure", "ccorr"):
            PO.run(prj, of, step)
        root, man = export(prj, sel)
        A = {s: PO.read(prj, of, s)["average"] for s in ("node", "sample", "structure", "ccorr")}
    q = N.resolve_set(prj, of)
    top = "nodes/average-region-%s/" % q["id"]
    assert {f for f in files_of(root) if "average" in f} == {
        top + t + ".csv" for t in ("parameters", "correlations", "marginals")}
    assert len([f for f in files_of(root) if f.endswith("parameters.csv")]) == 4
    par, res = c.b.manifest["parameters"], A["structure"]["results"]
    p = len(par["names"])
    t = table(root, top + "parameters.csv")
    assert col(t, "K") == ["3"] * p and col(t, "nodes") == ["; ".join(names)] * p
    for k in ("q05", "q50", "q95"):
        for s in ("mean", "sd", "min", "max"):
            same(col(t, "%s_%s_u" % (s, k)), res[k][s])
        same(col(t, "mean_" + k), res[k]["mean"] if par["bounds"] is None else
             PS.to_physical(res[k]["mean"][None], par["bounds"])[0])
    same(col(t, "sd_contraction"), res["contraction"]["sd"])
    same(col(t, "worst_rhat"), A["sample"]["worst"]["rhat"]["value"])
    same(col(t, "nodes_not_mixed"), [A["sample"]["not_mixed"]["count"]] * p)
    i, j = np.triu_indices(p, 1)
    t = table(root, top + "correlations.csv")
    same(col(t, "mean_r"), res["r"]["mean"][i, j])
    same(col(t, "sd_r_conditional"), A["ccorr"]["results"]["Rc"]["sd"][i, j])
    same(col(t, "nodes_without_r_conditional"), A["ccorr"]["results"]["Rc"]["n_missing"][i, j])
    t = table(root, top + "marginals.csv")
    same(col(t, "mean_density_u"), res["marginals"]["mean"].ravel())
    assert X.AVERAGE_NOTE in man["notes"] and set(col(t, "state")) == {"done"}
    # one node's matrix out of date: that average alone goes, and the manifest says so
    r = R.read(prj, "posteriors", "node:" + q["nodes"][1]["id"], "ccorr")
    R.write(prj, "posteriors", r["subject"], "ccorr", r["arrays"], r["summary"],
            dict(r["params"], **{PO.K_GRID: 99}), r["inputs"], r["needs"], "local", r["timing"])
    with T89.cheap(), at("20271231T000000Z"):
        root, man = export(prj, sel, stale="keep")
    t = table(root, top + "correlations.csv")
    assert set(col(t, "mean_r_conditional")) == {""} and "" not in col(t, "mean_r")
    assert [x for x in man["notes"] if "ccorr has no average" in x], man["notes"]


def test_t94n_embeddings():
    from sbitool.tests import test_smoke_tool_embeddings as TE
    _SUITES.append(TE)
    prj, _model = TE.new_project("t94n")
    with TE.toys():
        for x in (TE.SUBJ, TE.OTHER):
            EM.run(prj, x, "load")
        EM.run(prj, TE.SUBJ, "test")
        s = the_set(batches=["batch1"], contents=["embeddings"])
        q = X.plan(prj, s)
        assert q["stale"] == [] and [(m["subject"], m["step"]) for m in q["missing"]] == [
            (TE.OTHER, "test")]
        root, _man = export(prj, s)
    tab = table(root, "batch1/embeddings/windows.csv")
    test = EM.read(prj, TE.SUBJ, "test")
    for x in (TE.SUBJ, TE.OTHER):
        t = tab[0], [r for r in tab[1] if r[0] == x.split("/")[1]]
        a = EM.read(prj, x, "load")["arrays"]
        n = a["subregion"].size
        for k in ("subregion", "window_idx", "t_start_s"):
            same(col(t, k), a[k])
        for k in ("t", "p", "flag"):
            same(col(t, k), test["arrays"][k] if x == TE.SUBJ else [None] * n)
    tab = table(root, "batch1/embeddings/recordings.csv")
    assert len(tab[1]) == 1
    for k in tab[0][1:-1]:
        same(col(tab, k), [test["summary"][k]])
    print("[T94n] Embeddings run by its engine: %d windows of two recordings, one tested" % (2 * n))


def test_t94o_rename():
    prj, _nodes = hand("o")
    third = B1 + "0"                            # begins like the label that is renamed
    data = os.path.join(_tmpdir("third"), "d")
    os.makedirs(data)
    with open(os.path.join(data, "D4.dat"), "wb") as f:
        f.write(b"third")
    prj.add_source("recordings", data, label=third, adapter="spikeinterface", pattern="*.dat",
                   options={"reader": "binary"})
    hand_recording(prj, third + "/D4", 6)
    X.save_summary(prj, {"batches": [third, B1], "show": "both"})
    X.save_sets(prj, [the_set(name="all", batches=[B1, third, B2]),
                      the_set(name="others", batches=[third, B2])])
    new = "day 2"
    save = P.Project._save

    def saving(fail=False):
        """The call as rename_source is to make it: on its `data`, before it saves (once
        project.py makes it itself, this one finds nothing left to change)."""
        def _save(self, value, title):
            if title == "Rename a source":
                X.rename_label_in(value, B1, new)
                if fail:
                    raise OSError(28, "No space left on device")
            save(self, value, title)
        return mock.patch.object(P.Project, "_save", _save)

    def plans():
        out = []
        for s in X.read_sets(prj):
            q = X.plan(prj, s, PANELS)
            assert q["problems"] == [] and q["stale"] == [], q["problems"]
            out.append((q["rows"], q["figures"], q["missing"], q["left_out"]))
        return out

    def renamed(v):
        if isinstance(v, (list, tuple)):
            return [renamed(x) for x in v]
        if isinstance(v, dict):
            return {k: renamed(x) for k, x in v.items()}
        return "/".join(new if x == B1 else x for x in v.split("/")) if isinstance(v, str) else v
    before, disk = plans(), snapshot(prj.folder)
    with saving(fail=True):
        try:
            prj.rename_source("recordings", B1, new)
            raise AssertionError("the save did not fail")
        except OSError:
            pass
    now = snapshot(prj.folder)
    levels = os.path.join(prj.folder, "config", "hierarchy.json")   # rewritten, the same bytes
    assert now.pop(levels)[0] == disk.pop(levels)[0] and now == disk
    assert plans() == [tuple(x) for x in before]
    with saving():
        prj.rename_source("recordings", B1, new)
    after = plans()
    assert renamed(after) == renamed(before) and after[1] == before[1]
    assert any(q["path"] == new + "/processing/electrodes.csv" for q in after[0][0])
    assert not any(q["path"].split("/")[0] == B1 for q in after[0][0])
    assert X.read_summary(prj)["batches"] == [third, new]
    assert [s["batches"] for s in X.read_sets(prj)] == [[new, third, B2], [third, B2]]
    X.write(prj, X.read_sets(prj)[0])
    # nothing to change; a list that named the new label already; nothing chosen
    with open(prj.file) as f:
        value = json.load(f)
    held = json.dumps(value)
    assert X.rename_label_in(value, B1, "x") is False
    assert X.rename_label_in(value, new, new) is False
    assert json.dumps(value) == held
    assert X.rename_label_in(value, new, B2) is True
    assert value["export"]["sets"][0]["batches"] == [B2, third]
    assert X.rename_label_in({"summary": {}, "export": {"sets": []}}, B1, new) is False
    print("[T94o] three labels, two sets and the selection: after the rename the same rows under "
          "the new name; a failed save leaves the files' contents as they were")


CHECKS = [(k, v) for k, v in list(globals().items()) if k.startswith("test_") and callable(v)]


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
    for name, res, _msg, dt in rows:
        print("| %s | %s | %.1f |" % (name, res, dt))
    for name, res, msg, _dt in rows:
        if msg:
            print("\n== %s: %s\n%s" % (name, res, msg))
    print("\n%d of %d checks pass in %.0f s" % (sum(1 for r in rows if r[1] == "PASS"), len(rows),
                                               time.time() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
