"""Block 94: the Summary's selection and the export sets (specs/SPEC.md block 94 and the rulings
of wave E3; D-242 (3), (4), D-280, D-311). Not `export.py`, which writes the model's bundle.

An EXPORT SET is a named selection: batches (labels of recordings sources), contents (CONTENTS),
formats, and where it is written. `plan` says what an export would write, and writes nothing;
`write` writes it, as CSV tables, the records' own NPZ and JSON files copied byte for byte, the
PNG figures the page has drawn, and `export.json`, the manifest: what every file was computed
from. Nothing is computed here but the affine map from the unit box to physical values.

The tree. <base> is exports/<set name>/ of the project, or the set's destination. Every export
goes to its own new folder <root> = <base>/<UTC date and time, YYYYMMDDTHHMMSSZ>/, so that no
export replaces another; an existing <root> is refused.

    <label>/<layout>/<table>.csv                          show "side", "both"
    <label>/<layout>/<recording>/<step>.npz, <step>.json  always (ARRAYS)
    <label>/<layout>/<recording>/<panel>.png              always
    pooled/<layout>/<table>.csv                           show "pooled", "both"
    nodes/nodes.csv, nodes/<level>-<id>/...               with the posteriors
    nodes/average-<level>-<id>/<table>.csv                the average over a set of nodes (below)
    diagnostics/<table>.csv, <panel>.png                  the model's, once
    config/<file>, project.json                           when the set asks
    export.json                                           written last: without it, unfinished

"pooled" is ONE table with the rows of every batch, its first column `label`: no statistic is
computed over batches (an average of windows' posteriors is not the posterior of a batch,
infer.MIXTURE_NOTE; the posterior given several recordings is a node's).

The AVERAGE over a set of K >= 2 nodes of one level (block E8, D-350; node_sets.average) is the mean
of the K nodes' results with the weight 1/K, with their sample SD, least and greatest value: of the
sets kept in config/node_sets.json whose nodes are all in the export. A table is there only when the
records it reads are done for every node of the set; else the manifest's notes say so. Every row
names K and the nodes.

Tables (`TABLES`). UTF-8, "\\n", one header row, the unit in the column's name. A cell is str() of
the NumPy value (it reads back to the same value in its dtype); NaN and missing: empty; a bool:
true, false. First `recording` (after `label` in pooled/) for what is per recording, last `state`:
stale when any record the row reads is. `subregion` counts from 0, as in the records.

Notation
    u_k, theta_k   parameter k in the unit box, and theta_k = lo_k + u_k (hi_k - lo_k), its
                   physical value, [lo_k, hi_k] its bounds in the record (theta = u without
                   bounds). The map is increasing, so a quantile of theta_k is the image of the
                   quantile of u_k: q05 is computed from q05_u (poststruct.to_physical)
    used record    a record that a table, a copied array or a figure of the set comes from
    record's name  "<layout>|<subject>|<step>"; the subject of a diagnostics record is "model"

Whether a record is done or stale is what its engine's `states` says, never judged here. Two
records joined in one table are of one computation when both are done (results.state's rule 4).
The per-window tables join by row only when both records name the same upstream record, else the
later one's columns stay empty; this is said in the manifest's notes.

`plan` calls the engines' `states`, which may write results/.digests.json (block 82's memo of the
sources' checksums) when a source was not hashed before; nothing else.

Pure ASCII, LF only.
"""

import csv
import hashlib
import io
import json
import os
import re
import shutil
import struct
from collections import Counter, namedtuple

import numpy as np

from sbitool import cache, diagnostics, embeddings, infer, node_sets, nodes, panels as PN
from sbitool import conditionals as CO
from sbitool import posteriors, processing, results, toolconfig
from sbitool import poststruct as PS
from sbitool import project as P
from sbitool.problems import Cancelled, Refusal, problem
from sbitool.progress import Reporter

EXPORT_SCHEMA = "sbitool_export/1"
MANIFEST = "export.json"
CONTENTS = ("processing", "diagnostics", "posteriors", "embeddings")
SHOWS = ("pooled", "side", "both")
SUMMARY_DEFAULT = {"batches": None, "show": "side", "contents": list(CONTENTS) + ["configuration"]}
SET_KEYS = ("name", "batches", "contents", "formats", "with_config", "with_project_file",
            "destination")
FORMATS = {"figures": "png", "tables": "csv", "arrays": "npz"}
FORMATS_LINE = "Format: %s is not built (figures png, tables csv, arrays npz)"
POOLED, NODES, DIAGNOSTICS, CONFIG = "pooled", "nodes", "diagnostics", "config"
ROOT_FOLDERS = (POOLED, NODES, DIAGNOSTICS, CONFIG)     # no batch may have one of these names
ROOT_FILES = (P.PROJECT_FILE, MANIFEST)
STALE_CHOICES = ("refuse", "keep")
STAGES = ("records", "tables", "arrays", "figures", "manifest")
STAGE_OF = {"table": "tables", "array": "arrays", "record": "arrays", "figure": "figures",
            "config": "manifest", "project": "manifest", "manifest": "manifest"}
RECORD_FIELDS = ("params", "inputs", "needs", "route", "timing", "software")
ENGINES = {"processing": processing, "diagnostics": diagnostics,
           "posteriors": posteriors, "embeddings": embeddings}
PER_RECORDING = ("processing", "posteriors", "embeddings")
# the steps whose npz and json are copied, by group (a group: a layout, or the nodes)
ARRAYS = {"posteriors": ("draws",), "embeddings": ("load",),
          NODES: ("sample",)}
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG_HEAD = 24                   # signature, the IHDR chunk's length and name, width, height

NAME = "Export set"
NAME_SUMMARY = "Summary"
NAME_NOTHING = "Nothing to save"
CONFIGURATION_NOTE = (
    "configuration: the values in force when this was saved, those never set taken from the "
    "model's file (draws per window, seed) or from the tool's defaults; a span's end of null is "
    "the recording's end. configuration_set: the values that were set, which is all that "
    "config/sbitool.json holds (the file is copied as it is, and is absent when nothing was set). "
    "What a result was computed with is in its own entry of records.")
LINE_NOT_RUN = "not computed yet"
LINE_DAMAGED = "the file is damaged"
LINE_OTHER_BATCH = "it also holds recordings of other batches"
LINE_NOT_LISTED = "it holds a recording that the project does not list now"
_PANEL_RE = re.compile(r"[A-Za-z0-9_-]+")


class ExportRefused(Refusal):
    """Something the export refuses (block 94)."""


def _refuse(line, what, name=NAME, key=None, problems=None):
    raise ExportRefused(name, line, what, key=key, problems=problems)


def _raise_first(probs):
    p = probs[0]
    _refuse(p["line"], p["what"], p["name"], p["key"], probs)


# ------------------------------------------------------------------ the Summary's selection
def _labels(project):
    return [s["label"] for s in project.describe(list_sources=False)["sources"]["recordings"]]


def _current(contents):
    """`contents` without the names of the layouts that left the tool (their section's name is the
    layout's: toolconfig.RETIRED_SECTIONS); what is not a list is left as it is."""
    if not isinstance(contents, list):
        return contents
    return [c for c in contents if c not in toolconfig.RETIRED_SECTIONS]


def _current_sets(sets):
    """`sets` with the contents of each as _current gives them."""
    return [dict(s, contents=_current(s["contents"]))
            if isinstance(s, dict) and "contents" in s else s for s in sets]


def _list_problem(name, word, value, allowed, what, key):
    """The problem of a list of distinct names out of `allowed`, or None."""
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        return problem(name, "%s: not a list of names" % word, what, key=key)
    for i, v in enumerate(value):
        if v not in allowed:
            return problem(name, "%s: \"%s\" is not one of %s"
                           % (word, v, ", ".join(allowed) or "none"), what, key=key)
        if v in value[:i]:
            return problem(name, "%s: \"%s\" is there twice" % (word, v), what, key=key)
    return None


def _summary_problems(d, labels):
    """The problems of the keys that `d` holds; `labels` None: the batches' names are not looked
    up (a stored selection may name a source removed since)."""
    out = []
    for k in d:
        if k not in SUMMARY_DEFAULT:
            out.append(problem(NAME_SUMMARY, "%s: unknown key" % (k,), "The Summary has batches, "
                               "show and contents.", key="summary"))
    if d.get("batches") is not None:
        names = d["batches"] if labels is None and isinstance(d["batches"], list) else labels or []
        out.append(_list_problem(NAME_SUMMARY, "Batches", d["batches"], names, "A batch is a "
                                 "recordings source of this project, by its label; null is all "
                                 "of them.", "summary.batches"))
    if "show" in d and d["show"] not in SHOWS:
        out.append(problem(NAME_SUMMARY, "Show: %s is not one of %s" % (d["show"],
                                                                       ", ".join(SHOWS)),
                           "How several batches are laid out.", key="summary.show"))
    if "contents" in d:
        out.append(_list_problem(NAME_SUMMARY, "Contents", d["contents"],
                                 SUMMARY_DEFAULT["contents"], "What the Summary shows.",
                                 "summary.contents"))
    return [p for p in out if p]


def read_summary(project):
    """{"batches": None (all) | [label], "show": one of SHOWS, "contents": [names of CONTENTS or
    "configuration"]}: the project's section "summary", completed with SUMMARY_DEFAULT; a layout
    that left the tool is dropped from the contents."""
    d = project.section("summary")
    if "contents" in d:
        d = dict(d, contents=_current(d["contents"]))
    probs = _summary_problems(d, None)
    if probs:
        _raise_first(probs)
    return dict({k: list(v) if isinstance(v, list) else v for k, v in SUMMARY_DEFAULT.items()},
                **d)


def save_summary(project, changes):
    """Lays `changes` (some of the three keys) over the Summary's selection, saves it and returns
    it; a refusal changes nothing."""
    if not isinstance(changes, dict):
        _refuse("Summary: not an object", "Give the keys to change.", NAME_SUMMARY, "summary")
    probs = _summary_problems(changes, _labels(project))
    if probs:
        _raise_first(probs)
    project.set_section("summary", dict(read_summary(project), **changes))
    return read_summary(project)


# ------------------------------------------------------------------ the sets
def read_sets(project):
    """The export sets of the project, as saved but for the layouts that left the tool, dropped
    from their contents."""
    return _current_sets(project.section("export")["sets"])


def save_sets(project, sets):
    """Validates every set (against the others too) and saves the list; returns it. A refusal
    (the first problem, all of them in exc.problems) changes nothing."""
    if not isinstance(sets, list):
        _refuse("Export sets: not a list", "The sets are saved as one list.", key="export.sets")
    probs = [p for i, s in enumerate(sets)
             for p in validate_set(project, s, sets[:i] + sets[i + 1:])]
    if probs:
        _raise_first(probs)
    project.set_section("export", dict(project.section("export"),
                                       sets=_current_sets(sets)))
    return read_sets(project)


def validate_set(project, set, others=()):    # noqa: A002 (the entry's name)
    """[problems.problem] of a set, [] when it is valid. `others`: the other sets, whose names it
    may not take (case ignored)."""
    def told(line, what, key):
        out.append(problem(NAME, line, what, key="export.sets[]" + ("." + key if key else "")))

    out = []
    if not isinstance(set, dict):
        told("Set: not an object", "A set has the keys %s." % ", ".join(SET_KEYS), "")
        return out
    for k in SET_KEYS:
        if k not in set:
            told("%s: missing" % k, "A set has exactly the keys %s." % ", ".join(SET_KEYS), k)
    for k in set:
        if k not in SET_KEYS:
            told("%s: unknown key" % (k,), "A set has exactly the keys %s." % ", ".join(SET_KEYS),
                 str(k))
    if out:
        return out

    n = set["name"]
    r = P._name_reason(n)
    if r:
        told("Name of the set: " + r, "The set's name is the name of a folder.", "name")
    elif any(isinstance(o, dict) and str(o.get("name")).lower() == n.lower() for o in others):
        told("Name of the set: \"%s\" is already used" % n, "Each set has its own folder; case is "
             "ignored.", "name")

    p = _list_problem(NAME, "Batches", set["batches"], _labels(project), "A batch is a recordings "
                      "source of this project, by its label.", "export.sets[].batches")
    if p:
        out.append(p)
    else:
        for lab in set["batches"]:
            if lab.lower() in ROOT_FOLDERS + ROOT_FILES:
                told("Label: \"%s\" is also a %s of the export"
                     % (lab, "folder" if lab.lower() in ROOT_FOLDERS else "file"),
                     "Rename the source to save it.", "batches")
    p = _list_problem(NAME, "Contents", _current(set["contents"]), CONTENTS,
                      "What the set holds.", "export.sets[].contents")
    if p:
        out.append(p)

    f = set["formats"]
    if not isinstance(f, dict) or sorted(f, key=str) != sorted(FORMATS):
        told("Format: not {figures, tables, arrays}", "One format for each kind of file.",
             "formats")
    else:
        for k, v in FORMATS.items():
            if f[k] != v:
                told(FORMATS_LINE % (f[k],), "Choose the format that is built.", "formats." + k)
    for k in ("with_config", "with_project_file"):
        if not isinstance(set[k], bool):
            told("%s: must be true or false" % k, "Whether these files go with the set.", k)

    d = set["destination"]
    if d is not None:
        r, p = P._path_reason(d), None
        if not r:
            p = P._local(d)
            r = None if p else "not a path of this computer"
        if r:
            told("Destination: " + r, "Give the absolute path of a folder; null writes into the "
                 "project's exports/.", "destination")
        elif P._inside(p, project.folder):
            told("Destination: %s is inside the project's folder" % P._shown(d), "Leave the "
                 "destination empty to write into the project's exports/.", "destination")
        else:
            src = project.describe(list_sources=False)["sources"]
            for s in src["recordings"] + src["simulations"]:
                if P._inside(p, s["path"]):
                    told("Destination: %s is inside the source \"%s\"" % (P._shown(d), s["label"]),
                         "The files of an export would be listed as data.", "destination")
    return out


def rename_label_in(data, old, new):
    """Rewrites the batch `old` as `new` in summary.batches and in every export.sets[].batches of
    `data`, the project file's value, IN PLACE; returns whether anything changed. Reads and writes
    no file: Project.rename_source calls it on the value it is about to save, so that the source's
    label and the selections naming it change in one write, or not at all. Whole labels only, case
    respected. A list that already names `new` (a source removed since) keeps it once. What is not
    a list of batches is left as it is: validate_set and read_summary report it."""
    if old == new:
        return False
    sets = data["export"]["sets"]
    changed = False
    for holder in [data["summary"]] + (sets if isinstance(sets, list) else []):
        names = holder.get("batches") if isinstance(holder, dict) else None
        if isinstance(names, list) and old in names:
            renamed = [new if n == old else n for n in names]
            holder["batches"] = [n for i, n in enumerate(renamed) if n not in renamed[:i]]
            changed = True
    return changed


# ------------------------------------------------------------------ the tables' rows
# Each: fn(get, info) -> the rows, without `label`, `recording` and `state`. get(step) is the
# record of the table's group and subject with its arrays, None when it is not there; info: `_Info`.

# note(text): adds a line to the manifest's notes; parameters(): {"names", "units", "bounds"} of a
# node, None when no source knows them
_Info = namedtuple("_Info", "subject note parameters")


def _column(rec, name):
    """{electrode id: value} of an array along the record's `electrodes`; {} without it."""
    if rec is None or name not in rec["arrays"]:
        return {}
    return dict(zip(rec["arrays"]["electrodes"].tolist(), rec["arrays"][name]))


def _physical(u, bounds):
    """theta of the quantiles u (..., p) in the unit box; u itself without bounds."""
    return u if bounds is None else PS.to_physical(np.atleast_2d(u), bounds).reshape(np.shape(u))


def _electrodes(get, info):
    det, win, rates, bursts = (get(s) for s in ("det", "win", "rates", "bursts"))
    ids = next(r for r in (win, det, rates, bursts) if r is not None)["arrays"]["electrodes"]
    pos = (det["summary"]["positions_um"] if det else None) or {}
    raw = det is not None and "noise_level" in det["arrays"]
    unit = det["summary"]["unit"] if raw else None
    cols = [_column(r, k) for r, k in (
        (win, "status"), (win, "rate_hz"), (rates, "n"), (rates, "isi_cv"),
        (rates, "mean_isi_s"), (bursts, "burst_counts"), (bursts, "burst_rate_per_min"),
        (bursts, "burst_spike_fraction"), (det, "noise_level"), (det, "threshold"))]
    cols[0] = {e: PN.STATUSES[v] for e, v in cols[0].items()}
    return [[e] + list(pos.get(str(e)) or (None, None)) + [c.get(e) for c in cols] + [unit]
            for e in ids.tolist()]


def _boxes(get, info):
    keys = ("n", "q1", "med", "q3", "whislo", "whishi", "min", "max", "n_fliers")
    box = get("stats")["summary"]["box"]
    return [[s] + [(box[s] or {}).get(k) for k in keys] for s in processing.STATS if s in box]


def _subregions(get, info):
    a = get("win")["arrays"]
    return [[c, a["sub_center"][c], " ".join(str(e) for e in m)]
            for c, m in enumerate(a["sub_members"].tolist())]


def _posterior_windows(get, info):
    draws, gate = get("draws"), get("gate")
    a, par = draws["arrays"], draws["summary"]["parameters"]
    need = "posteriors:windows"
    if gate is not None and gate["needs"].get(need) != draws["needs"].get(need):
        info.note("%s: the gate judged other windows than the posterior draws: its columns are "
                  "empty" % info.subject)
        gate = None
    phys = [_physical(a[q], par["bounds"]) for q in ("q05", "q50", "q95")]
    values = phys + [a[k] for k in ("q05", "q50", "q95", "contraction")]
    rows = []
    for i in range(a["subregion"].size):
        of_gate = [None, None] if gate is None else [gate["arrays"][k][i]
                                                     for k in ("gate_p", "gate_flag")]
        for k, (name, unit) in enumerate(zip(par["names"], par["units"])):
            rows.append([a["subregion"][i], a["window_idx"][i], a["t_start_s"][i], name, unit]
                        + [v[i, k] for v in values] + of_gate)
    return rows


def _node(get, info):
    s, smp = get("node")["summary"], get("sample")
    q = {} if smp is None else smp["summary"]
    return [[s["level"], s["name"], s["id"], s["n_used"], info.subject, s["J_best"],
             q.get("method"), q.get("mixed")]]


def _axes(p, info):
    """(names, units, bounds, known) of the p parameters of a node."""
    par = info.parameters()
    if par is not None:
        return par["names"], par["units"], par["bounds"], True
    return [str(k + 1) for k in range(p)], [None] * p, None, False


def _node_parameters(get, info):
    node, st, smp = get("node"), get("structure"), get("sample")
    p = node["arrays"]["best_u"].size
    names, units, bounds, known = _axes(p, info)
    none = [None] * p
    qs = [none] * 3 if st is None else [st["arrays"][q] for q in ("q05", "q50", "q95")]
    cols = [names, units, node["arrays"]["best_theta"] if known else none]
    cols += [_physical(q, bounds) if known and st is not None else none for q in qs] + qs
    cols += [none if st is None else st["arrays"]["contraction"]]
    cols += [none, none, none] if smp is None else [
        smp["arrays"]["rhat"], smp["arrays"]["ess"], [smp["summary"]["mixed"]] * p]
    return [list(row) for row in zip(*cols)]


def _correlations(get, info):
    st, cc = get("structure"), get("ccorr")
    mats = [None if r is None else r["arrays"][k] for r, k in (
        (st, "r"), (st, "r_se"), (cc, "Rc"), (cc, "se"), (cc, "n_resolved"))]
    p = next(m for m in mats if m is not None).shape[0]
    names = _axes(p, info)[0]
    return [[names[a], names[b]] + [None if m is None else m[a, b] for m in mats]
            for a, b in (CO.pairs(p).tolist() if p > 1 else ())]


# of an average: get(step) is node_sets.average's dict of the step, None when not every node is done
def _of_nodes(get, *steps):
    """(K, the nodes' names in one cell)."""
    v = next(get(s) for s in steps if get(s) is not None)
    return [v["K"], RECORDINGS_SEP.join(v["names"])]


def _result(get, step, name):
    return None if get(step) is None else get(step)["results"].get(name)


_SPREAD = ("mean", "sd", "min", "max")


def _average_parameters(get, info):
    of = _of_nodes(get, "node", "structure", "sample")
    best, worst = _result(get, "node", "best_u"), get("sample") and get("sample")["worst"]
    p = next(len(v) for v in (best and best["mean"], (_result(get, "structure", "q50") or {}).get(
        "mean"), worst and worst["ess"]["value"]) if v is not None)
    names, units, bounds, known = _axes(p, info)
    none, cols = [None] * p, [names, units] + [[v] * p for v in of]
    cols.append(_physical(best["mean"], bounds) if known and best else none)
    for q in ("q05", "q50", "q95"):
        v = _result(get, "structure", q)
        cols.append(_physical(v["mean"], bounds) if known and v else none)
        cols += [v[k] if v else none for k in _SPREAD]
    v = _result(get, "structure", "contraction")
    cols += [v[k] if v else none for k in _SPREAD]
    cols += [worst[k]["value"] if worst and worst[k] else none for k in ("rhat", "ess")]
    bad = get("sample") and get("sample")["not_mixed"]
    cols.append([None if not get("sample") else bad["count"] if bad else 0] * p)
    return [list(row) for row in zip(*cols)]


def _average_correlations(get, info):
    of, mats = _of_nodes(get, "structure", "ccorr"), []
    for v in (_result(get, "structure", "r"), _result(get, "ccorr", "Rc")):
        mats += [v and v[k] for k in _SPREAD + ("n_missing",)]
    p = next(m for m in mats if m is not None).shape[0]
    names = _axes(p, info)[0]
    return [[names[a], names[b]] + of + [None if m is None else m[a, b] for m in mats]
            for a, b in (CO.pairs(p).tolist() if p > 1 else ())]


def _average_marginals(get, info):
    of, v = _of_nodes(get, "structure"), _result(get, "structure", "marginals")
    p, bins = v["mean"].shape
    names = _axes(p, info)[0]
    return [[names[k], b / bins, (b + 1) / bins] + of + [v[q][k, b] for q in ("mean", "min", "max")]
            for k in range(p) for b in range(bins)]


def _embedding_windows(get, info):
    load, test = get("load"), get("test")
    a = load["arrays"]
    if test is not None and test["needs"].get("embeddings:load") != load["digest"]:
        info.note("%s: the discrepancy test judged other embeddings than those saved: its columns "
                  "are empty" % info.subject)
        test = None
    n = a["subregion"].size
    cols = [a[k] for k in ("subregion", "window_idx", "t_start_s")]
    cols += [[None] * n if test is None else test["arrays"][k] for k in ("t", "p", "flag")]
    return [list(row) for row in zip(*cols)]


def _embedding_test(get, info):
    s = get("test")["summary"]
    return [[s[k] for k in ("n", "T", "p_one", "p_group", "alpha", "share_flagged", "size_lo",
                            "size_hi")]]


def _diagnostics_parameters(get, info):
    held, sbc, con, rec = (get(s) for s in ("heldout", "sbc", "contraction", "recovery"))
    cols = [[q[k] for q in sbc["summary"]["per"]] if sbc else None
            for k in ("D", "out", "fam", "verdict")]
    cols += [con["arrays"][k] if con else None for k in ("c", "p10", "p90")]
    cols += [rec["summary"][k] if rec else None for k in ("bias", "rmse", "inside")]
    p = len(next(c for c in cols if c is not None))
    if held is None:
        info.note("diagnostics: the held-out record is not there: the parameters have no names")
        names, units = [str(k + 1) for k in range(p)], [None] * p
    else:
        names, units = held["summary"]["names"], held["summary"]["units"]
    return [list(row) for row in zip(names, units, *[[None] * p if c is None else c
                                                     for c in cols])]


def _curves(get, info):
    """As the others, but with the header first: it depends on the ensemble's size M."""
    cov, tarp = get("coverage"), get("tarp")
    cols = {"level": cov["arrays"]["grid"] if cov else diagnostics.GRID}
    if cov:
        cols["coverage"] = cov["arrays"]["curve"]
        for m, c in enumerate(cov["arrays"]["curve_members"]):
            cols["coverage_member_%d" % (m + 1)] = c
    for name, rec, k in (("coverage", cov, "curve"), ("tarp_random", tarp, "curve_random"),
                         ("tarp_x", tarp, "curve_x")):
        cols[name] = rec["arrays"][k] if rec else [None] * len(cols["level"])
    return [list(cols)] + [list(row) for row in zip(*cols.values())]


def _scalars(d, prefix=""):
    """(name, value) of the single values of a summary, those of an object in it as
    "<object>.<name>"; its lists are not single values (`parameters.csv`, `curves.csv` hold the
    per-parameter ones). The evaluation's folder, an absolute path, is left out, as in the
    manifest."""
    for k in sorted(d):
        if isinstance(d[k], dict):
            for pair in _scalars(d[k], prefix + k + "."):
                yield pair
        elif not isinstance(d[k], list) and prefix + k != "path":
            yield prefix + k, d[k]


def _quantities(get, info):
    return [[s, name, v] for s in _DIAGNOSTIC_STEPS if get(s) is not None
            for name, v in _scalars(get(s)["summary"])]


# name; basis: the steps of which at least one record makes the table (its rows come from them);
# steps: every step it reads; columns: without label, recording and state (None: given by the
# rows' function); rows: the function; what: a line for the plan
Table = namedtuple("Table", "name basis steps columns rows what")
_DIAGNOSTIC_STEPS = tuple(s.id for s in diagnostics.LAYOUT.steps)
_QUANTILES = "q05 q50 q95 q05_u q50_u q95_u contraction"
_PROC = ("det", "win", "rates", "bursts")
_SHAPE = ("sbc", "contraction", "recovery")
TABLES = {
    "processing": (
        Table("electrodes", _PROC, _PROC,
              "electrode x_um y_um status rate_hz n_spikes isi_cv mean_isi_s burst_count "
              "burst_rate_per_min burst_spike_fraction noise_level threshold signal_unit".split(),
              _electrodes, "one row per electrode"),
        Table("boxes", ("stats",), ("stats",),
              "statistic n q1 med q3 whislo whishi min max n_fliers".split(), _boxes,
              "one row per statistic"),
        Table("subregions", ("win",), ("win",), "subregion center members".split(), _subregions,
              "one row per subregion")),
    "posteriors": (
        Table("windows", ("draws",), ("draws", "gate"),
              ("subregion window_idx t_start_s parameter unit " + _QUANTILES
               + " gate_p gate_flag").split(), _posterior_windows,
              "one row per window and parameter"),),
    "embeddings": (
        Table("windows", ("load",), ("load", "test"),
              "subregion window_idx t_start_s t p flag".split(), _embedding_windows,
              "one row per window"),
        Table("recordings", ("test",), ("test",),
              "n T p_one p_group alpha share_flagged size_lo size_hi".split(), _embedding_test,
              "one row per recording")),
    NODES: (
        Table("parameters", ("node",), ("node", "structure", "sample"),
              ("parameter unit best " + _QUANTILES + " rhat ess mixed").split(),
              _node_parameters, "one row per parameter"),
        Table("correlations", ("structure", "ccorr"), ("structure", "ccorr"),
              ("parameter_a parameter_b r r_se r_conditional r_conditional_se "
               "n_resolved").split(), _correlations, "one row per pair of parameters")),
    DIAGNOSTICS: (
        Table("parameters", _SHAPE, ("heldout",) + _SHAPE,
              ("parameter unit sbc_D sbc_outside sbc_family sbc_verdict contraction "
               "contraction_p10 contraction_p90 bias rmse inside80").split(),
              _diagnostics_parameters, "one row per parameter"),
        Table("curves", ("coverage", "tarp"), ("coverage", "tarp"), None, _curves,
              "one row per level"),
        Table("summary", _DIAGNOSTIC_STEPS, _DIAGNOSTIC_STEPS, "step quantity value".split(),
              _quantities, "one row per quantity")),
}
# nodes/nodes.csv: one row per node, all nodes in one table
NODE_LIST = Table("nodes", ("node",), ("node", "sample"),
                  "level name id n_used recordings J_best_nats sampled mixed".split(), _node,
                  "one row per node")
RECORDINGS_SEP = "; "           # between the recordings of a node ("<label>/<name>")
# nodes/average-<level>-<id>/: the averages over a set of nodes
AVERAGES = "averages"           # their group; its subject is the set's id
AVERAGE_TABLES = (
    Table("parameters", ("node", "structure", "sample"), ("node", "structure", "sample"),
          ("parameter unit K nodes mean_best " + " ".join(
              ("mean_%s " % q) + " ".join("%s_%s_u" % (s, q) for s in _SPREAD)
              for q in ("q05", "q50", "q95"))
           + " mean_contraction sd_contraction min_contraction max_contraction worst_rhat "
             "worst_ess nodes_not_mixed").split(), _average_parameters,
          "the average over the nodes: one row per parameter"),
    Table("correlations", ("structure", "ccorr"), ("structure", "ccorr"),
          ("parameter_a parameter_b K nodes " + " ".join(
              "mean_%s sd_%s min_%s max_%s nodes_without_%s" % ((m,) * 5)
              for m in ("r", "r_conditional"))).split(), _average_correlations,
          "the average over the nodes: one row per pair of parameters"),
    Table("marginals", ("structure",), ("structure",),
          ("parameter bin_from_u bin_to_u K nodes mean_density_u min_density_u "
           "max_density_u").split(),
          _average_marginals, "the average over the nodes: one row per parameter and bin"),
)
AVERAGE_NOTE = ("An average over nodes is the mean of the nodes' own results, each node with the "
                "weight 1/K: it is not the posterior given all their windows, nor a statistic of "
                "their pooled draws; an averaged quantile is the mean of the K quantiles.")


def _cell(v):
    """The text of one cell (module docstring, Tables)."""
    if v is None or isinstance(v, (float, np.floating)) and np.isnan(v):
        return ""
    if isinstance(v, (bool, np.bool_)):
        return "true" if v else "false"
    return str(v)


def _csv(columns, rows):
    f = io.StringIO()
    w = csv.writer(f, lineterminator="\n")
    w.writerow(columns)
    w.writerows([_cell(v) for v in row] for row in rows)
    return f.getvalue().encode("utf-8")


# ------------------------------------------------------------------ the records of a set
def _layout_of(group):
    return "posteriors" if group in (NODES, AVERAGES) else group


def _key(layout, subject, step):
    """A record's name in the manifest."""
    return "|".join((layout, results.MODEL_SUBJECT if subject is None else subject, step))


def _check_panels(panels):
    """{group: [{"id", "title", "step"}]} of `panels`; refused when it cannot be read. A panel of
    Posteriors is a node's when its step is."""
    out = {}
    if panels is None:
        return out
    if not isinstance(panels, dict):
        _refuse("Panels: not an object", "Panels are {layout: [{id, title, step}]}.")
    for layout, rows in panels.items():
        if layout not in CONTENTS or not isinstance(rows, list):
            _refuse("Panels: %s is not a layout with a list of panels" % (layout,),
                    "The layouts are %s." % ", ".join(CONTENTS))
        steps, seen = [s.id for s in ENGINES[layout].LAYOUT.steps], []
        for q in rows:
            q = q if isinstance(q, dict) else {}
            i, step = q.get("id"), q.get("step")
            if not isinstance(i, str) or _PANEL_RE.fullmatch(i) is None or i.lower() in seen:
                _refuse("Panels: %s: %r is not a panel's name, or is there twice" % (layout, i),
                        "Letters, digits, '_' and '-': it names a file.")
            if step not in steps:
                _refuse("Panels: %s: %s: %r is not a step" % (layout, i, step),
                        "The steps are %s." % ", ".join(steps))
            seen.append(i.lower())
            group = NODES if layout == "posteriors" and step in posteriors.NODE_STEPS else layout
            out.setdefault(group, []).append({"id": i, "title": str(q.get("title") or i),
                                              "step": step})
    return out


class _Found(object):
    """The records a set uses, as they are now.

    records   {record's name: {"layout", "subject", "step", "record" (no arrays), "state",
              "reasons"}}; missing, stale, left_out: the plan's lists; problems: the refusals of
    the engines' `states`; recordings: {label: [name]}; nodes: [{"id", "subject", "level",
    "recordings": [subject]}]; averages: {id: the set, nodes.resolve_set's dict}, those whose nodes
    are all in `nodes`
    """

    def __init__(self, project, s, panels):
        self.project, self.panels = project, panels
        self.records, self.missing, self.stale, self.left_out = {}, [], [], []
        self.problems, self.nodes, self.averages = [], [], {}
        self.recordings = {b: [] for b in s["batches"]}
        listed = []
        for e in project.recordings():
            listed.append(e["subject"])
            if e["label"] in self.recordings:
                self.recordings[e["label"]].append(e["name"])
        for b, names in self.recordings.items():
            for group in PER_RECORDING:
                for name in names if group in s["contents"] else ():
                    self._look(group, P.subject(b, name))
        if "posteriors" in s["contents"]:
            self._look_nodes(s["batches"], listed)
            there = {n["id"] for n in self.nodes}
            for q in nodes.saved_sets(project) if there else ():
                if there.issuperset(n["id"] for n in q["nodes"]):
                    self.averages[q["id"]] = q
        if DIAGNOSTICS in s["contents"]:
            self._look(DIAGNOSTICS, None)

    def _steps(self, group):
        """The steps whose records the group uses, in the layout's order."""
        used = [x for t in TABLES[group] for x in t.steps] + list(ARRAYS.get(group, ())) \
            + [q["step"] for q in self.panels.get(group, ())]
        return [x.id for x in ENGINES[_layout_of(group)].LAYOUT.steps if x.id in used]

    def _missing(self, layout, subject, step):
        there = os.path.lexists(os.path.join(results.record_dir(self.project, layout, subject),
                                             step + ".json"))
        self.missing.append({"layout": layout, "subject": subject, "step": step,
                             "line": LINE_DAMAGED if there else LINE_NOT_RUN})

    def _look(self, group, subject):
        layout, steps = _layout_of(group), self._steps(group)
        recs = {x: results.read_record(self.project, layout, subject, x) for x in steps}
        states = {}
        if any(r is not None for r in recs.values()):   # else nothing to judge, no source to hash
            try:
                states = ENGINES[layout].states(self.project, subject)
            except Refusal as exc:
                self.problems += [p for p in exc.problems or [exc.as_problem()]
                                  if p not in self.problems]
                return
        for x in steps:
            if recs[x] is None or states[x]["state"] == "not_run":
                self._missing(layout, subject, x)
                continue
            st = states[x]
            self.records[_key(layout, subject, x)] = {
                "layout": layout, "subject": subject, "step": x, "record": recs[x],
                "state": st["state"], "reasons": list(st["reasons"])}
            if st["state"] == "stale":
                self.stale.append({"layout": layout, "subject": subject, "step": x,
                                   "reasons": list(st["reasons"])})

    def _look_nodes(self, batches, listed):
        found = [e["subject"] for e in results.entries(self.project, "posteriors")]
        for subject in dict.fromkeys(x for x in found if x.startswith(results.NODE_PREFIX)):
            rec = results.read_record(self.project, "posteriors", subject, "node")
            if rec is None:                 # without it nothing says whose windows they are
                self._missing("posteriors", subject, "node")
                continue
            try:
                members = nodes.resolve(self.project, subject)["members"]
            except Refusal as exc:
                self.left_out.append({"node": subject, "line": exc.line})
                continue
            of = list(dict.fromkeys(m["subject"] for m in members))
            line = LINE_NOT_LISTED if any(x not in listed for x in of) else \
                LINE_OTHER_BATCH if any(P.parse_subject(x)[0] not in batches for x in of) else None
            if line:
                self.left_out.append({"node": subject, "line": line})
                continue
            self._look(NODES, subject)
            if _key("posteriors", subject, "node") in self.records:
                self.nodes.append({"id": rec["summary"]["id"], "subject": subject,
                                   "level": rec["summary"]["level"], "recordings": of})

    def has(self, group, subject, steps):
        """The names of the records there are among the steps; of an average, those of the steps
        that are done for every node of the set."""
        if group == AVERAGES:
            out = []
            for x in steps:
                keys = [_key("posteriors", nodes.PREFIX + n["id"], x)
                        for n in self.averages[subject]["nodes"]]
                if all(k in self.records and self.records[k]["state"] == "done" for k in keys):
                    out += keys
            return out
        keys = [_key(_layout_of(group), subject, x) for x in steps]
        return [k for k in keys if k in self.records]

    def state(self, keys):
        return "stale" if any(self.records[k]["state"] == "stale" for k in keys) else "done"


# ------------------------------------------------------------------ the tree
class _Tree(object):
    """The files of an export, in the tree's order: `items`, each {"path", "kind", "what",
    "layout", "subject", "records": [names]} with, by kind, "table" (a Table), "places" [(group,
    subject, leading cells)], "leading" (their columns); "figure" (its name), "panel"; "source"
    (an absolute path)."""

    def __init__(self, project, s, show, found):
        self.found, self.items = found, []
        f = found
        groups = [g for g in PER_RECORDING if g in s["contents"]]
        for b in s["batches"] if groups else ():
            for g in groups:
                if show != POOLED:
                    self._tables([b, g], g, [(b, n) for n in f.recordings[b]], False)
                for n in f.recordings[b]:
                    self._one([b, g, n], g, P.subject(b, n), "%s/%s/%s/" % (g, b, n), n)
        if show != "side":
            for g in groups:
                self._tables([POOLED, g], g, [(b, n) for b in s["batches"]
                                              for n in f.recordings[b]], True)
        self._table([NODES], NODE_LIST, [(NODES, n["subject"], []) for n in f.nodes], [])
        for n in f.nodes:
            path = [NODES, "%s-%s" % (n["level"], n["id"])]
            for t in TABLES[NODES]:
                self._table(path, t, [(NODES, n["subject"], [])], [], n["subject"])
            self._one(path, NODES, n["subject"], "%s/%s/" % (NODES, n["id"]), "the node")
        for i, q in f.averages.items():
            for t in AVERAGE_TABLES:
                self._table([NODES, "average-%s-%s" % (q["level"], i)], t, [(AVERAGES, i, [])], [],
                            nodes.SET_PREFIX + i)
        if DIAGNOSTICS in s["contents"]:
            for t in TABLES[DIAGNOSTICS]:
                self._table([DIAGNOSTICS], t, [(DIAGNOSTICS, None, [])], [])
            self._one([DIAGNOSTICS], DIAGNOSTICS, None, DIAGNOSTICS + "/", "the model")
        if s["with_config"]:
            top = project.path_for("config")
            for rel in _files_below(top):
                self._add([CONFIG] + rel, "config", "a configuration file",
                          source=os.path.join(top, *rel))
        if s["with_project_file"]:
            self._add([P.PROJECT_FILE], "project", "the project file, with the paths of your data",
                      source=project.file)
        self.empty = not self.items
        self._add([MANIFEST], "manifest", "what every file was computed from")

    def _add(self, parts, kind, what, layout=None, subject=None, records=(), **more):
        self.items.append(dict(more, path="/".join(parts), kind=kind, what=what, layout=layout,
                               subject=subject, records=list(records)))

    def _tables(self, parts, group, recordings, pooled):
        for t in TABLES[group]:
            self._table(parts, t, [(group, P.subject(b, n), [b, n] if pooled else [n])
                                   for b, n in recordings],
                        ["label", "recording"] if pooled else ["recording"])

    def _table(self, parts, table, places, leading, subject=None):
        """The table over the places that have a record of its basis; none: no table."""
        places = [q for q in places if self.found.has(q[0], q[1], table.basis)]
        if places:
            self._add(parts + [table.name + ".csv"], "table", table.what, _layout_of(places[0][0]),
                      subject, [k for q in places for k in self.found.has(q[0], q[1],
                                                                          table.steps)],
                      table=table, places=places, leading=leading)

    def _one(self, parts, group, subject, prefix, of):
        """The copied records and the figures of one recording, one node or the model."""
        layout = _layout_of(group)
        names = {x.id: x.name for x in ENGINES[layout].LAYOUT.steps}
        for step in ARRAYS.get(group, ()):
            for k in self.found.has(group, subject, (step,)):
                rec = self.found.records[k]["record"]
                src = rec["path"][:-len(".json")]
                if rec["outputs"]["npz"] is not None:
                    self._add(parts + [step + ".npz"], "array", "%s of %s: the arrays"
                              % (names[step], of), layout, subject, [k], source=src + ".npz")
                self._add(parts + [step + ".json"], "record", "%s of %s: their record"
                          % (names[step], of), layout, subject, [k], source=src + ".json")
        for q in self.found.panels.get(group, ()):
            for k in self.found.has(group, subject, (q["step"],)):
                self._add(parts + [q["id"] + ".png"], "figure", q["title"], layout, subject, [k],
                          figure=prefix + q["id"], panel=q["id"])

    def problems(self):
        """Two files, or a file and a folder, of one path: a recording may bear any name."""
        files, out = Counter(i["path"] for i in self.items), []
        folders = {f for p in files for f in _folders_of(p)}
        for p, n in files.items():
            if n > 1 or p in folders:
                out.append(problem(NAME, "Name: \"%s\" would be two things in the export" % p,
                                   "Rename the recording: its name is also the name of a file "
                                   "written beside it."))
        return out

    def rows(self):
        """The plan's rows: every file, each folder before the first file in it."""
        out, seen = [], {}
        for i in self.items:
            for f in _folders_of(i["path"]):
                if f not in seen:
                    seen[f] = True
                    out.append(_row(f, "folder", _what_folder(f)))
            recs = [self.found.records[k] for k in i["records"]]
            out.append(_row(i["path"], i["kind"], i["what"], i["layout"], i["subject"],
                            list(dict.fromkeys(r["step"] for r in recs)),
                            self.found.state(i["records"]) if recs else None))
        return out

    def figures(self):
        """{name: {"name", "layout", "subject", "panel", "digests"}}: what the page must draw."""
        out = {}
        for i in self.items:
            if i["kind"] == "figure":
                r = self.found.records[i["records"][0]]
                out[i["figure"]] = {
                    "name": i["figure"], "layout": i["layout"], "subject": i["subject"],
                    "panel": i["panel"],
                    "digests": {"%s:%s" % (r["layout"], r["step"]): r["record"]["digest"]}}
        return out


_WHAT_FOLDER = {POOLED: "the batches in one table each", NODES: "the posteriors of the nodes",
                DIAGNOSTICS: "the model's diagnostics", CONFIG: "the configuration files"}


def _what_folder(path):
    parts = path.split("/")
    if path in _WHAT_FOLDER:
        return _WHAT_FOLDER[path]
    if parts[0] == NODES:
        return "the average over several nodes" if parts[1].startswith("average-") else "one node"
    if len(parts) == 2 and parts[1] in ENGINES:
        return ENGINES[parts[1]].LAYOUT.name
    return {1: "one batch", 3: "one recording"}.get(len(parts), "a folder")


def _row(path, kind, what, layout=None, subject=None, steps=(), state=None):
    return {"path": path, "depth": path.count("/") + 1, "kind": kind, "what": what,
            "layout": layout, "subject": subject, "steps": list(steps), "state": state}


def _folders_of(path):
    """"a", "a/b" of "a/b/c"."""
    parts = path.split("/")[:-1]
    return ["/".join(parts[:i + 1]) for i in range(len(parts))]


def _files_below(top):
    """The files under `top` as lists of names, sorted; hidden ones (temporary files) left out."""
    out = []
    for d, dirs, files in os.walk(top):
        dirs[:] = sorted(x for x in dirs if not x.startswith("."))
        rel = [] if d == top else os.path.relpath(d, top).split(os.sep)
        out += [rel + [f] for f in sorted(files) if not f.startswith(".")]
    return out


# ------------------------------------------------------------------ the plan
def _place(project, s, stamp):
    """(<root>, [problem] of the destination)."""
    if s["destination"] is None:
        return project.path_for("exports", s["name"], stamp), []
    base, line = P._local(s["destination"]), None
    if os.path.lexists(base) and not os.path.isdir(base):
        line = "Destination: %s is not a folder" % base
    elif not os.path.isdir(os.path.dirname(base)):
        line = "Destination: %s does not exist" % os.path.dirname(base)
    return os.path.join(base, stamp), [] if line is None else [
        problem(NAME, line, "The tool creates the export's own folder, never the one above it.",
                key="export.sets[].destination")]


def _exists(root):
    """{"created_utc", "set": its name} of an export of ours in `root`, else None."""
    try:
        with open(os.path.join(root, MANIFEST), encoding="ascii") as f:
            d = json.load(f)
        if d["schema"] == EXPORT_SCHEMA:
            return {"created_utc": d["created_utc"], "set": d["set"]["name"]}
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


class _Plan(object):
    """What `plan` answers and `write` works from. `problems`: what `write` refuses for, the stale
    records apart; with an invalid set nothing else is looked at (tree None)."""

    def __init__(self, project, s, panels):
        self.utc = P._now_utc()
        self.root = self.tree = self.found = self.digest = self.show = None
        self.problems = validate_set(project, s)
        if self.problems:
            return
        self.show = read_summary(project)["show"]
        wanted = _check_panels(panels)
        self.root, self.problems = _place(project, s, re.sub("[-:]", "", self.utc))
        self.found = _Found(project, s, wanted)
        self.tree = _Tree(project, s, self.show, self.found)
        self.problems += self.found.problems + self.tree.problems()
        self.configuration = self.configuration_set = None
        if s["with_config"]:
            try:
                # in force: a value never set follows the model's file where it has one (n_post,
                # seed), else the table. only=(): the file is not held to that model's ranges,
                # which are Posteriors' to refuse when it runs
                self.configuration = toolconfig.read(project, posteriors.context(project), only=())
                self.configuration_set = toolconfig.stored(project)
            except Refusal as exc:
                self.problems += [p for p in exc.problems or [exc.as_problem()]
                                  if p not in self.problems]
        if self.tree.empty and not self.problems:
            self.problems.append(problem(NAME_NOTHING, "none of the chosen results is computed",
                                         "Run the steps first, or choose other contents."))
        text = cache.canonical_json({"set": s, "show": self.show, "panels": wanted, "records": {
            k: r["record"]["digest"] for k, r in self.found.records.items()}}, "plan")
        self.digest = hashlib.sha256(text.encode("utf-8")).hexdigest()


def plan(project, set, panels=None):          # noqa: A002 (the entry's name)
    """What `write` would write now; writes nothing (but see the module docstring's last note).

    panels  None (no figure is listed) or {layout: [{"id", "title", "step"}]}, the panels the
            pages can draw; `step` is the step whose record the panel shows

    {"root": the folder an export made now would have, a new one at every `write`; "outside": it
    is outside the project's folder; "rows": [{"path" relative to root, "depth" (1 at the top),
    "kind", "what", "layout", "subject", "steps", "state"}], folders included; "figures": what the
    page must draw; "missing", "stale", "left_out": lists; "exists": None | {"created_utc", "set"};
    "problems": why `write` would refuse, stale records apart; "digest": sha256 hex of the set, the
    layout, the panels and the records used}. An invalid set gives its problems, root and digest
    None and empty lists."""
    q = _Plan(project, set, panels)
    if q.tree is None:
        return {"root": None, "outside": False, "rows": [], "figures": [], "missing": [],
                "stale": [], "left_out": [], "exists": None, "problems": q.problems,
                "digest": None}
    return {"root": q.root, "outside": not P._inside(q.root, project.folder),
            "rows": q.tree.rows(), "figures": list(q.tree.figures().values()),
            "missing": q.found.missing, "stale": q.found.stale, "left_out": q.found.left_out,
            "exists": _exists(q.root), "problems": q.problems, "digest": q.digest}


# ------------------------------------------------------------------ writing
def _check_figures(project, wanted, figures, drawn_from):
    """{name: (width, height)} [pixels] of the figures given; refused when one is not of the set,
    is not a PNG, or does not say what it was drawn from as the records are now."""
    out = {}
    for name, png in figures.items():
        if name not in wanted:
            _refuse("Figure: %s is not in this set" % name, "The plan lists the figures of the "
                    "set.")
        drawn, want = drawn_from.get(name), wanted[name]
        if not isinstance(drawn, dict) or any(k not in drawn for k in want["digests"]):
            _refuse("Figure: %s names no result" % name, "A figure is saved with the records it "
                    "was drawn from.")
        for k, dg in drawn.items():
            now = want["digests"].get(k)
            if now is None:                     # another record the panel also reads
                layout, _sep, step = k.partition(":")
                now = results.digest(project, layout, None if layout in results.MODEL_LAYOUTS
                                     else want["subject"], step)
            if dg != now:
                _refuse("Figure: %s was drawn from an older result" % name, "Draw it again.")
        try:
            if isinstance(png, (bytes, bytearray)):
                head = bytes(png[:PNG_HEAD])
            else:
                with open(png, "rb") as f:
                    head = f.read(PNG_HEAD)
        except (OSError, TypeError) as exc:
            _refuse("Figure: %s cannot be read" % name, str(exc) or type(exc).__name__)
        w, h = struct.unpack(">II", head[16:]) if len(head) == PNG_HEAD else (0, 0)
        if head[:8] != PNG_SIGNATURE or head[8:16] != b"\x00\x00\x00\rIHDR" or not w or not h:
            _refuse("Figure: %s is not a PNG" % name, "Figures are PNG files.")
        out[name] = (w, h)
    return out


def _changed():
    _refuse("the results changed since this list was made", "Look at the list again, then save.")


class _Writer(object):
    """Writes files under `root`, a new folder, each under a temporary name first; `undo` removes
    what it wrote and the folders it made, nothing else."""

    def __init__(self, root):
        self.root, self.files, self.folders = root, [], []
        self._mkdir(root, True)

    def _mkdir(self, path, new=False):
        above = os.path.dirname(path)
        if not os.path.isdir(above):
            self._mkdir(above)
        try:
            os.mkdir(path)
        except FileExistsError:
            if new:
                old = _exists(path)
                _refuse("%s holds the export of %s" % (path, old["created_utc"]) if old else
                        "%s exists already" % path, "Every export has its own folder, named by the "
                        "second it is made in: save again.")
            return
        self.folders.append(path)

    def put(self, rel, content):
        """Writes `content` (bytes, or the path of a file to copy); returns the file's sha256 and
        its size [bytes]."""
        final = os.path.join(self.root, *rel.split("/"))
        folder = os.path.dirname(final)
        if not os.path.isdir(folder):
            self._mkdir(folder)
        tmp = os.path.join(folder, ".tmp-" + hashlib.sha256(rel.encode("utf-8")).hexdigest())
        self.files.append(tmp)
        if isinstance(content, (bytes, bytearray)):
            with open(tmp, "xb") as f:
                f.write(content)
        else:
            shutil.copyfile(content, tmp)
        sha, size = results.digest_file(tmp), os.path.getsize(tmp)
        os.replace(tmp, final)
        self.files[-1] = final
        return sha, size

    def undo(self):
        for f in self.files:
            try:
                os.remove(f)
            except OSError:
                pass
        for d in reversed(self.folders):
            try:
                os.rmdir(d)
            except OSError:             # something that is not ours lies in it
                pass


class _Content(object):
    """The bytes of the tables; the rows of a recording, a node or the model are made once and
    serve both layouts."""

    def __init__(self, project, found):
        self.project, self.found, self.notes, self._made = project, found, [], {}

    def note(self, text):
        if text not in self.notes:
            self.notes.append(text)

    def _read(self, key):
        r = self.found.records[key]
        rec = results.read(self.project, r["layout"], r["subject"], r["step"])
        if rec is None or rec["digest"] != r["record"]["digest"]:
            _changed()
        return rec

    def _parameters(self, subject, recordings):
        """{"names", "units", "bounds"} of a node: a member's draws of the same model, else the
        project's model file when it is that model; None otherwise."""
        model = self.found.records[_key("posteriors", subject, "node")]["record"]["inputs"]["model"]
        for s in recordings:
            r = results.read_record(self.project, "posteriors", s, "draws")
            if r is not None and r["inputs"].get("model") == model:
                return r["summary"]["parameters"]
        m = self.project.describe(list_sources=False)["model"]
        if m["found"] and results.digest_source(self.project, m["path"]) == model:
            from sbitool import bundle
            try:
                return bundle.read(m["path"]).manifest["parameters"]
            except (bundle.BundleError, OSError):
                pass
        self.note("%s: neither its recordings' draws nor the project's model file are of the "
                  "model it was computed with: its parameters have numbers instead of names, and "
                  "no physical values" % subject)
        return None

    def _rows(self, group, subject):
        """{table name: rows} of every table that the group has for the subject."""
        if (group, subject) in self._made:
            return self._made[(group, subject)]
        if group == AVERAGES:
            self._made[(group, subject)] = out = self._average_rows(subject)
            return out
        read, params = {}, []

        def get(step):
            for k in self.found.has(group, subject, (step,)):
                if step not in read:
                    read[step] = self._read(k)
                return read[step]
            return None

        parameters = None
        tables = list(TABLES[group])
        if group == NODES:
            of = next(n["recordings"] for n in self.found.nodes if n["subject"] == subject)

            def parameters():
                if not params:
                    params.append(self._parameters(subject, of))
                return params[0]
            tables.append(NODE_LIST._replace(rows=lambda g, info: _node(
                g, info._replace(subject=RECORDINGS_SEP.join(of)))))
        out = {t.name: t.rows(get, _Info(subject, self.note, parameters)) for t in tables
               if self.found.has(group, subject, t.basis)}
        self._made[(group, subject)] = out
        return out

    def _average_rows(self, sid):
        """`_rows` of a set of nodes: node_sets.average of its nodes' records."""
        q, made = self.found.averages[sid], {}

        def get(step):
            if step not in made:
                keys, of = self.found.has(AVERAGES, sid, (step,)), None
                if keys:
                    of = None if step != "structure" else [self._read(k) for k in self.found.has(
                        AVERAGES, sid, ("sample",))]
                    keys = [self._read(k) for k in keys]
                made[step] = node_sets.average(step, q["names"], keys, of) if keys else None
            return made[step]
        first = nodes.PREFIX + q["nodes"][0]["id"]
        of = next(n["recordings"] for n in self.found.nodes if n["subject"] == first)
        info = _Info(nodes.SET_PREFIX + sid, self.note, lambda: self._parameters(first, of))
        self.note(AVERAGE_NOTE)
        for t in AVERAGE_TABLES:
            for x in t.steps:
                if not self.found.has(AVERAGES, sid, (x,)):
                    self.note("%s: %s has no average: it is not done for every node of the set"
                              % (nodes.SET_PREFIX + sid, x))
        return {t.name: t.rows(get, info) for t in AVERAGE_TABLES
                if self.found.has(AVERAGES, sid, t.basis)}

    def table(self, item):
        t, columns, rows = item["table"], item["table"].columns, []
        for group, subject, cells in item["places"]:
            got = self._rows(group, subject)[t.name]
            if t.columns is None:
                columns, got = got[0], got[1:]
            state = self.found.state(self.found.has(group, subject, t.steps))
            rows += [cells + row + [state] for row in got]
        return _csv(item["leading"] + columns + ["state"], rows)


def _manifest(project, s, q, files, figures_missing, notes):
    found = q.found
    if any(r["layout"] == "posteriors" for r in found.records.values()):
        notes = [infer.MIXTURE_NOTE] + notes
    for n in found.nodes:
        r = found.records.get(_key("posteriors", n["subject"], "sample"))
        if r is not None and r["record"]["summary"]["mixed"] is False:
            notes = notes + ["%s: its draws are not usable yet: %s"
                             % (n["subject"], "; ".join(r["record"]["summary"]["reasons"]))]
    if q.configuration is not None:
        notes = notes + [CONFIGURATION_NOTE]
    d = {"schema": EXPORT_SCHEMA, "set": {k: s[k] for k in SET_KEYS if k != "destination"},
         "show": q.show, "project": project.name, "created_utc": q.utc,
         "software": results.software(), "files": sorted(files, key=lambda f: f["path"]),
         "records": {k: dict({f: r["record"][f] for f in RECORD_FIELDS},
                             digest=r["record"]["digest"], state=r["state"], reasons=r["reasons"])
                     for k, r in found.records.items()},
         "figures_missing": figures_missing, "missing": found.missing, "stale": found.stale,
         "left_out": found.left_out, "configuration": q.configuration,
         "configuration_set": q.configuration_set, "notes": notes}
    return (json.dumps(d, sort_keys=True, indent=1, ensure_ascii=True, allow_nan=False)
            + "\n").encode("ascii")


def write(project, set, figures=None, drawn_from=None, panels=None, plan_digest=None,
          stale="refuse", progress=None, cancel=None):          # noqa: A002 (the entry's name)
    """Writes one export into a new folder; returns the absolute paths, `export.json` last.

    figures      {name of the plan's: PNG bytes, or the path of a PNG file}; one of the plan that
                 is not given is named in the manifest and stops nothing
    drawn_from   {name: {"<layout>:<step>": digest of the record it was drawn from}}
    panels       as `plan`'s
    plan_digest  None, or the digest of the plan the user has seen: refused when it is another
    stale        "refuse", or "keep": stale records are saved and marked, in the tables' `state`
                 and in the manifest
    progress, cancel   block 71's callback, stages STAGES; polled before every file

    ExportRefused, or problems.Cancelled: then the files this call wrote and the folders it made
    are removed, nothing else."""
    def check():
        if cancel is not None and cancel():
            raise Cancelled("Export: cancelled", "Nothing was saved: the files already written "
                            "were removed.")

    if stale not in STALE_CHOICES:
        _refuse("Stale results: %r is not one of %s" % (stale, ", ".join(STALE_CHOICES)),
                "They are refused, or saved with a mark.")
    rep = Reporter("Export", STAGES, callback=progress)
    rep.start("records", total=1)
    check()
    q = _Plan(project, set, panels)
    if q.problems:
        _raise_first(q.problems)
    if plan_digest is not None and plan_digest != q.digest:
        _changed()
    if q.found.stale and stale == "refuse":
        what = "Run them again, or save them as they are."
        _refuse("%d results are stale" % len(q.found.stale), what, problems=[
            problem(NAME, "%s: stale (%s)" % (_key(r["layout"], r["subject"], r["step"]),
                                              r["reasons"][0]), what) for r in q.found.stale])
    wanted, figures = q.tree.figures(), dict(figures or {})
    sizes = _check_figures(project, wanted, figures, dict(drawn_from or {}))
    rep.update(done=1)
    check()

    content, files, paths = _Content(project, q.found), [], []
    out = None
    try:
        out = _Writer(q.root)
        items = [i for i in q.tree.items if i["kind"] != "figure" or i["figure"] in figures]
        for stage in STAGES[1:]:
            mine = [i for i in items if STAGE_OF[i["kind"]] == stage]
            rep.start(stage, total=len(mine))
            for i in mine:                      # the manifest is the last item of the last stage
                check()
                kind, more = i["kind"], {}
                if kind == "table":
                    data = content.table(i)
                elif kind == "figure":
                    data = figures[i["figure"]]
                    more = dict(zip(("width", "height"), sizes[i["figure"]]))
                elif kind == "manifest":
                    data = _manifest(project, set, q, files, [n for n in wanted
                                                              if n not in figures], content.notes)
                else:
                    data = i["source"]
                sha, size = out.put(i["path"], data)
                if kind in ("array", "record"):
                    rec = q.found.records[i["records"][0]]["record"]
                    if sha != (rec["digest"] if kind == "record" else
                               rec["outputs"]["npz_sha256"]):
                        _changed()
                files.append(dict(more, path=i["path"], sha256=sha, bytes=size, kind=kind,
                                  records=i["records"]))
                paths.append(out.files[-1])
                rep.update(advance=1)
        rep.finish()
        return paths
    except BaseException as exc:
        if out is not None:
            out.undo()
        if isinstance(exc, OSError):
            _refuse("%s cannot be written" % q.root, str(exc) or type(exc).__name__)
        raise
