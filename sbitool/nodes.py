"""Block 89: which windows form a node of the hierarchy (specs/SPEC.md block 89, 89.1, and the
rulings of blocks 84, 85, 89; D-305 "any hierarchy defined").

A NODE is a set of windows of the project's recordings that the user treats as sharing one
parameter vector. This module turns a description into the windows' identity; it computes nothing
on them and opens no recording (`propose_level` excepted: a recording's metadata are read from it).

Levels
    window   "node:window:<label>/<name>:<c>:<j>"   window j of subregion c (both 0-based)
    region   "node:region:<label>/<name>:<c>"       every window of subregion c
    well     "node:well:<label>/<name>"             every window of the recording (the default)
    batch    "node:batch:<label>"                   every window of every recording of a source
    <level>  "node:<level>:<name>"                  a level the user defines, kept in the project's
                                                    config/hierarchy.json (`save_hierarchy`)
A resolved node is also named by its id, "node:<id>", the subject of its records (block 84a).

Identity. A MEMBER is (d, c, J): d the sha256 of the recording's content (results.digest_source),
c a subregion or None (all of them), J a sorted list of window indices or None (all of them).
    id = the first 16 hex digits of sha256(canonical JSON of the sorted list of [d, c, J]),
the same on any machine, after a source is renamed or moved, and whatever the node is called.
Members are kept in that sorted order, so that one id is one order of windows.

A SET of nodes (block E8, D-350) is one or more nodes of ONE level, {"level", "names"}: the names
of nodes_of(level), none twice. As text, the subject of the engine's calls:
    "nodes:<level>:<JSON list of the names>"        e.g. nodes:region:["b/A1:0","b/A1:2"]
    "nodes:<id>"                                    a set that was run or put in a job (`save_set`)
n_1, ..., n_K are its nodes in the hierarchy's order (the project's order of the sources and
recordings, then subregion, then window; the user's own order for a level they defined), whatever
the order of `names`, and
    id = the first 16 hex digits of sha256(canonical JSON of [id(n_1), ..., id(n_K)]).
A set has no records: they are its nodes', so a node is computed once for all the sets it is in. A
set of one node is that node. An id says nothing of the names, so the description of a set that was
run or put in a job is kept in config/node_sets.json, which a job takes along beside hierarchy.json;
the job's own tasks name the nodes.

Where a source's folder is not on this disk (the cluster), its recordings are those that have a
record `windows` or `draws` in the project, and d is the one those records hold.

Pure ASCII, LF only.
"""

import hashlib
import json
import os
import re

from sbitool import cache, results
from sbitool.problems import Refusal
from sbitool.project import subject as subject_of

LAYOUT_ID = "posteriors"
PREFIX = results.NODE_PREFIX                        # "node:"
WINDOW, REGION, WELL, BATCH = "window", "region", "well", "batch"
BUILTIN = (WINDOW, REGION, WELL, BATCH)
NO_DEFAULT = (WINDOW, REGION)                       # a recording has several: no default among them
ID_DIGITS = 16
HIERARCHY_SCHEMA = "sbitool_hierarchy/1"
HIERARCHY_FILE = "hierarchy.json"
HIERARCHY_KEYS = ("schema", "default_level", "levels")
LEVEL_KEYS = ("name", "nodes")
SET_PREFIX = "nodes:"
SETS_SCHEMA = "sbitool_node_sets/1"
SETS_FILE = "node_sets.json"
ALL = "all"                                         # `set_of`: every node the level lists now
SOURCE_RECORDS = ("draws", "windows")               # the records that name a recording's digest
HERE, AWAY, GONE = "here", "away", "gone"           # `place`

NAME = "The node"
NAME_FILE = "The hierarchy"
NAME_SET = "The nodes"
NAME_NONE = "No node is chosen"
_ID_RE = re.compile(r"[0-9a-f]{%d}" % ID_DIGITS)
_LEVEL_RE = re.compile(r"[A-Za-z0-9_-]+")
_TAIL_RE = re.compile(r"(.+):([0-9]+)")


class NodeRefused(Refusal):
    """A description that names no node of this project."""


class NoNodeChosen(NodeRefused):
    """An empty set of nodes. Its problem names the step it concerns, `node`, wherever it is
    shown: the steps of a recording can run without one (block E8b)."""

    def as_problem(self):
        return dict(super().as_problem(), step="node")


def _refuse(line, what, name=NAME):
    raise NodeRefused(name, line, what)


# ------------------------------------------------------------------ the project's recordings
def recordings(project):
    """{subject: listing entry} of the project's recordings; the entry is None for a recording
    whose source's folder is not on this disk (module docstring)."""
    out = {e["subject"]: e for e in project.recordings()}
    for s in project.describe(list_sources=False)["sources"]["recordings"]:
        if s["found"]:
            continue
        d = project.path_for("results", LAYOUT_ID, s["label"])
        for name in sorted(os.listdir(d)) if os.path.isdir(d) else ():
            if any(os.path.isfile(os.path.join(d, name, r + ".json")) for r in SOURCE_RECORDS):
                out.setdefault(subject_of(s["label"], name), None)
    return out


def source_digest(project, subject, known=None):
    """d, the sha256 hex of the recording's content; `known`: recordings(project)."""
    known = recordings(project) if known is None else known
    if subject not in known:
        _refuse("Node: %s is not a recording of this project" % subject,
                "Its source may have been removed or renamed, or the recording deleted.")
    if known[subject] is not None:
        return results.digest_source(project, known[subject]["path"])
    for step in SOURCE_RECORDS:
        rec = results.read_record(project, LAYOUT_ID, subject, step)
        if rec is not None and "source" in rec["inputs"]:
            return rec["inputs"]["source"]
    _refuse("Node: %s is not a recording of this project" % subject,
            "Its source's folder is not on this disk and its records cannot be read.")


def place(project, member, known=None):
    """(subject, where) of a member of a resolved node as the project stands now: the recording
    whose content is member["source"], under its present label (HERE); else the member's own
    subject with AWAY (its source's folder is not on this disk and it has no record here: nothing
    can be compared) or GONE (removed, or its content has changed)."""
    known = recordings(project) if known is None else known
    s = member["subject"]
    for other in [s] * (s in known) + [k for k in known if k != s]:
        if source_digest(project, other, known) == member["source"]:
            return other, HERE
    sources = project.describe(list_sources=False)["sources"]["recordings"]
    absent = [x["label"] for x in sources if not x["found"]]
    return s, AWAY if s.split("/")[0] in absent and s not in known else GONE


# ------------------------------------------------------------------ config/hierarchy.json
def _check_hierarchy(data):
    """The structure of a hierarchy; NodeRefused at the first thing wrong."""
    def bad(line, what):
        _refuse("Hierarchy: " + line, what, NAME_FILE)
    if not isinstance(data, dict) or set(data) != set(HIERARCHY_KEYS):
        bad("not an object with the keys %s" % ", ".join(HIERARCHY_KEYS),
            "The file holds exactly these three.")
    if data["schema"] != HIERARCHY_SCHEMA:
        bad("schema %r is not %s" % (data["schema"], HIERARCHY_SCHEMA),
            "The file was written by another version.")
    if not isinstance(data["levels"], list):
        bad("levels is not a list", "Each level is {name, nodes}.")
    names = []
    for lev in data["levels"]:
        if not isinstance(lev, dict) or set(lev) != set(LEVEL_KEYS) \
                or not isinstance(lev["nodes"], dict):
            bad("a level is not {name, nodes}", "nodes is an object {node name: [members]}.")
        n = lev["name"]
        if not isinstance(n, str) or _LEVEL_RE.fullmatch(n) is None or n in BUILTIN:
            bad("%r is not a level's name" % (n,), "Letters, digits, '_' and '-'; not %s, which "
                "are built in." % ", ".join(BUILTIN))
        if n in names:
            bad("the level \"%s\" is there twice" % n, "Give each level its own name.")
        names.append(n)
        for k, v in lev["nodes"].items():
            if not k.strip() or not isinstance(v, list) or not all(isinstance(t, str) for t in v):
                bad("%s: the node %r is not a named list of members" % (n, k),
                    "A member is \"<label>/<name>\", \"...:<c>\" or \"...:<c>:<j>\".")
    d = data["default_level"]
    if d in NO_DEFAULT or d not in BUILTIN + tuple(names):
        bad("default_level %r is not one of %s"
            % (d, ", ".join([WELL, BATCH] + names)),
            "The default level gives a recording one node: a recording has several regions and "
            "windows.")


def read_hierarchy(project):
    """The project's hierarchy: config/hierarchy.json, or {schema, default_level "well", levels []}
    without the file. Its members are not looked up here."""
    path = project.path_for("config", HIERARCHY_FILE)
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        return {"schema": HIERARCHY_SCHEMA, "default_level": WELL, "levels": []}
    except (OSError, ValueError) as exc:
        _refuse("Hierarchy: %s cannot be read" % HIERARCHY_FILE, str(exc) or type(exc).__name__,
                NAME_FILE)
    _check_hierarchy(data)
    return data


def save_hierarchy(project, data):
    """Checks `data` (structure, then every member of every node against the project) and writes
    config/hierarchy.json; returns its path. A refusal leaves the file as it was."""
    _check_hierarchy(data)
    known = recordings(project)
    for lev in data["levels"]:
        for name in lev["nodes"]:
            _resolve(project, "%s%s:%s" % (PREFIX, lev["name"], name), data, known)
    return _write(project, data)


def _write(project, data):
    path = project.path_for("config", HIERARCHY_FILE, parents=True)
    # the order of the levels and of their nodes is the user's: kept
    text = json.dumps(data, indent=1, ensure_ascii=True, allow_nan=False) + "\n"
    results._write_atomic(path, text.encode("ascii"))
    return path


def rename_label(project, old, new):
    """Rewrites the members "<old>/..." of the project's own levels as "<new>/..." in
    config/hierarchy.json (atomically), for a recordings source whose label is renamed; returns
    whether anything changed. Without the file, or when no member names `old`: False, nothing
    written. The members are not looked up, so it may be called before or after the label itself
    changes; the nodes' ids do not depend on it. NodeRefused for a file that cannot be read."""
    if old == new:
        return False
    moved = _rename_in_sets(project, old, new)
    data, changed = read_hierarchy(project), False
    for lev in data["levels"]:
        for name, texts in lev["nodes"].items():
            # a label holds no "/", so the text up to the first one is the whole label
            renamed = [new + t[len(old):] if t.startswith(old + "/") else t for t in texts]
            changed = changed or renamed != texts
            lev["nodes"][name] = renamed
    if changed:
        _write(project, data)
    return changed or moved


# ------------------------------------------------------------------ a description -> its members
def _member_of(text, known):
    """(subject, c or None, j or None) of "<subject>[:<c>[:<j>]]". A recording's name may itself
    hold ":", so the longest reading that is a recording wins."""
    rest, tail = text, []
    while True:
        if rest in known:
            return (rest,) + tuple(tail + [None] * (2 - len(tail)))
        m = _TAIL_RE.fullmatch(rest)
        if m is None or len(tail) == 2:
            break
        rest, tail = m.group(1), [int(m.group(2))] + tail
    _refuse("Node: %s is not a recording of this project" % rest,
            "Its source may have been removed or renamed, or the recording deleted.")


def _members(project, texts, known):
    """The members of the listed recordings, regions and windows, in the identity's order. The
    same window twice is refused, also through two copies of one recording: the product over the
    windows would count it twice."""
    if not texts:
        _refuse("Node: empty", "A node needs at least one window.")
    seen, found = [], {}
    for text in texts:
        s, c, j = _member_of(text, known)
        d = source_digest(project, s, known)
        for d2, c2, j2 in seen:
            if d == d2 and (c is None or c2 is None or c == c2) \
                    and (j is None or j2 is None or j == j2):
                _refuse("Node: window %s is listed twice" % text,
                        "A window counts once in a node: remove one of the two, or the wider "
                        "entry that already holds it.")
        seen.append((d, c, j))
        m = found.setdefault((d, c, j is None), {"subject": s, "source": d, "subregion": c,
                                                 "window_idx": None if j is None else []})
        if j is not None:
            m["window_idx"].append(j)
    for m in found.values():
        if m["window_idx"] is not None:
            m["window_idx"].sort()
    return sorted(found.values(), key=lambda m: (
        m["source"], -1 if m["subregion"] is None else m["subregion"], m["window_idx"] or []))


def _id_of(members):
    rows = [[m["source"], m["subregion"], m["window_idx"]] for m in members]
    return hashlib.sha256(cache.canonical_json(rows, "node").encode("utf-8")).hexdigest()[:ID_DIGITS]


def _not_a_node(spec):
    _refuse("Node: \"%s\" is not a node" % (spec,),
            "A node is \"node:<level>:<name>\", or \"node:<id>\" once it is known.")


def _texts(project, spec, level, name, hierarchy, known):
    """The members, as text, of the node `name` of `level`."""
    if level == BATCH:
        labels = [s["label"] for s in
                  project.describe(list_sources=False)["sources"]["recordings"]]
        if name not in labels:
            _refuse("Node: %s has no \"%s\"" % (level, name),
                    "A batch is a recordings source, by its label.")
        return [s for s in known if s.split("/")[0] == name]
    if level in BUILTIN:
        s, c, j = _member_of(name, known)
        if (c is not None, j is not None) != {WELL: (False, False), REGION: (True, False),
                                              WINDOW: (True, True)}[level]:
            _not_a_node(spec)
        return [name]
    for lev in hierarchy["levels"]:
        if lev["name"] == level:
            if name not in lev["nodes"]:
                _refuse("Node: %s has no \"%s\"" % (level, name),
                        "The level's nodes are in the project's hierarchy.")
            return lev["nodes"][name]
    _refuse("Level: \"%s\" is not defined in this project" % level,
            "The levels are %s and those of the project's hierarchy." % ", ".join(BUILTIN))


def _resolve(project, spec, hierarchy, known):
    level, _sep, name = spec[len(PREFIX):].partition(":") \
        if isinstance(spec, str) and spec.startswith(PREFIX) else ("", "", "")
    if not level or not name:
        _not_a_node(spec)
    members = _members(project, _texts(project, spec, level, name, hierarchy, known), known)
    return {"spec": spec, "level": level, "name": name, "id": _id_of(members),
            "members": members}


def _by_id(project, nid, known):
    """The node `nid`: from its record `node`, as recorded, each member under its recording's
    present label; else among the nodes of every level."""
    rec = results.read_record(project, LAYOUT_ID, PREFIX + nid, "node")
    if rec is not None:
        s = rec["summary"]
        members = [dict(m, subject=place(project, m, known)[0]) for m in s["members"]]
        return {"spec": s["spec"], "level": s["level"], "name": s["name"], "id": nid,
                "members": members}
    hierarchy = read_hierarchy(project)
    for level in [WELL, BATCH] + [v["name"] for v in hierarchy["levels"]] + [REGION, WINDOW]:
        for n in _nodes_of(project, level, hierarchy, known):
            try:
                node = _resolve(project, n["spec"], hierarchy, known)
            except NodeRefused:
                continue                    # a node of the file that no longer resolves
            if node["id"] == nid:
                return node
    _not_a_node(PREFIX + nid)


def resolve(project, spec):
    """{"spec", "level", "name", "id", "members": [{"subject", "source": sha256 hex, "subregion":
    int | None, "window_idx": [int] | None}]} of a description or of "node:<id>".

    Whether a region or a window exists is not checked here (it depends on the span): the engine's
    step `node` does. NodeRefused, name "The node"."""
    known = recordings(project)
    if isinstance(spec, str) and spec.startswith(PREFIX) \
            and _ID_RE.fullmatch(spec[len(PREFIX):]):
        return _by_id(project, spec[len(PREFIX):], known)
    return _resolve(project, spec, read_hierarchy(project), known)


# ------------------------------------------------------------------ the lists a page shows
def _windows_known(project, known):
    """[(subject, [(c, j), ...])] of the recordings whose record `windows` is there."""
    out = []
    for s in known:
        rec = results.read(project, LAYOUT_ID, s, "windows")
        if rec is not None:
            out.append((s, list(zip(rec["arrays"]["subregion"].tolist(),
                                    rec["arrays"]["window_idx"].tolist()))))
    return out


def _nodes_of(project, level, hierarchy, known):
    def node(name, subjects):
        return {"spec": "%s%s:%s" % (PREFIX, level, name), "name": name, "subjects": subjects}
    if level == WELL:
        return [node(s, [s]) for s in known]
    if level == BATCH:
        by = {}
        for s in known:
            by.setdefault(s.split("/")[0], []).append(s)
        return [node(b, v) for b, v in by.items()]
    if level == REGION:
        return [node("%s:%d" % (s, c), [s]) for s, cj in _windows_known(project, known)
                for c in sorted({c for c, _j in cj})]
    if level == WINDOW:
        return [node("%s:%d:%d" % (s, c, j), [s]) for s, cj in _windows_known(project, known)
                for c, j in cj]
    for lev in hierarchy["levels"]:
        if lev["name"] == level:
            out = []
            for name, texts in lev["nodes"].items():
                subjects = []
                for t in texts:
                    try:
                        s = _member_of(t, known)[0]
                    except NodeRefused:     # listed; `resolve` says what is wrong with it
                        continue
                    if s not in subjects:
                        subjects.append(s)
                out.append(node(name, subjects))
            return out
    _refuse("Level: \"%s\" is not defined in this project" % (level,),
            "The levels are %s and those of the project's hierarchy." % ", ".join(BUILTIN))


def nodes_of(project, level):
    """[{"spec", "name", "subjects"}] of a level. The regions and windows are those of the records
    `windows`: a recording whose windows have not been cut has none yet."""
    return _nodes_of(project, level, read_hierarchy(project), recordings(project))


def levels(project):
    """[{"name", "builtin", "n_nodes"}]: the built-in levels, then the project's own."""
    h, known = read_hierarchy(project), recordings(project)
    return [{"name": n, "builtin": n in BUILTIN, "n_nodes": len(_nodes_of(project, n, h, known))}
            for n in BUILTIN + tuple(v["name"] for v in h["levels"])]


def default_node(project, subject):
    """The description of the recording's node at the hierarchy's default level; its well when
    that level has no node with it."""
    h, known = read_hierarchy(project), recordings(project)
    if subject not in known:
        _refuse("Node: %s is not a recording of this project" % (subject,),
                "Its source may have been removed or renamed, or the recording deleted.")
    for n in _nodes_of(project, h["default_level"], h, known):
        if subject in n["subjects"]:
            return n["spec"]
    return "%s%s:%s" % (PREFIX, WELL, subject)


# ------------------------------------------------------------------ a set of nodes (block E8)
def is_set(subject):
    """Whether `subject` describes a set: its text, or {"level", "names"}."""
    return isinstance(subject, dict) or isinstance(subject, str) and subject.startswith(SET_PREFIX)


def _set_text(level, names):
    return "%s%s:%s" % (SET_PREFIX, level, json.dumps(names, separators=(",", ":")))


def _read_sets(project):
    """{id: {"level", "names"}} of config/node_sets.json; {} without the file."""
    try:
        with open(project.path_for("config", SETS_FILE), encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as exc:
        _refuse("Nodes: %s cannot be read" % SETS_FILE, str(exc) or type(exc).__name__, NAME_SET)
    if not isinstance(data, dict) or data.get("schema") != SETS_SCHEMA \
            or not isinstance(data.get("sets"), dict):
        _refuse("Nodes: %s is not of the schema %s" % (SETS_FILE, SETS_SCHEMA),
                "The file was written by another version.", NAME_SET)
    return data["sets"]


def _write_sets(project, sets):
    text = json.dumps({"schema": SETS_SCHEMA, "sets": sets}, indent=1, sort_keys=True) + "\n"
    results._write_atomic(project.path_for("config", SETS_FILE, parents=True), text.encode("ascii"))


def _rename_in_sets(project, old, new):
    """`rename_label` for the sets: the names of the built-in levels begin with the source's label,
    or are it. A set of a user's level names the user's nodes, which keep their names."""
    sets, changed = _read_sets(project), False
    for s in sets.values():
        if s["level"] in BUILTIN:
            names = [new + n[len(old):] if n == old or n.startswith(old + "/") else n
                     for n in s["names"]]
            changed, s["names"] = changed or names != s["names"], names
    if changed:
        _write_sets(project, sets)
    return changed


def _set_parts(project, spec):
    """(level, names) of a set's text or object, unchecked."""
    if isinstance(spec, dict) and set(spec) == {"level", "names"}:
        return spec["level"], spec["names"]
    if isinstance(spec, str) and spec.startswith(SET_PREFIX):
        rest = spec[len(SET_PREFIX):]
        if _ID_RE.fullmatch(rest):
            kept = _read_sets(project).get(rest)
            if kept is not None:
                return kept["level"], kept["names"]
        level, _sep, text = rest.partition(":")
        try:
            return level, json.loads(text)
        except ValueError:
            pass
    _refuse("Nodes: \"%s\" is not a set of nodes" % (spec,), "A set is {level, names}, "
            "\"nodes:<level>:[names]\", or \"nodes:<id>\" once it was run.", NAME_SET)


def _rank(project, node, listed, known):
    """The place of a node in the hierarchy's order. Of a region or a window from what it names, so
    that the order does not depend on which recordings have had their windows cut."""
    if node["level"] in (WELL, REGION, WINDOW):
        s, c, j = _member_of(node["name"], known)
        labels = [x["label"] for x in project.describe(list_sources=False)["sources"]["recordings"]]
        return (labels.index(s.split("/")[0]), list(known).index(s), c or 0, j or 0)
    return (listed.index(node["name"]),)


def resolve_set(project, spec):
    """{"spec" (canonical text), "level", "names", "id", "nodes": [`resolve`'s dicts]}, in the
    hierarchy's order (module docstring). `names` may be ALL: every node the level lists now.
    NodeRefused: "No node is chosen" for an empty list, else named "The nodes" or, for a name that
    is no node of the level, as `resolve` names it."""
    level, names = _set_parts(project, spec)
    known, hierarchy = recordings(project), read_hierarchy(project)
    if not isinstance(level, str) or not level:
        _refuse("Nodes: no level", "A set of nodes is of one level.", NAME_SET)
    if names == ALL:
        names = [n["name"] for n in _nodes_of(project, level, hierarchy, known)]
    if not isinstance(names, (list, tuple)) or not all(isinstance(n, str) for n in names):
        _refuse("Nodes: the names are not a list of names", "Give the nodes of the level by their "
                "names.", NAME_SET)
    if not names:
        raise NoNodeChosen(NAME_NONE, "level %s" % level,
                           "Choose at least one node of this level.")
    found = [_resolve(project, "%s%s:%s" % (PREFIX, level, n), hierarchy, known) for n in names]
    seen = {}
    for n in found:
        if n["id"] in seen:
            _refuse("Nodes: %s is there twice" % n["name"], "It holds the same windows as %s: each "
                    "node counts once in an average." % seen[n["id"]], NAME_SET)
        seen[n["id"]] = n["name"]
    listed = [] if level in (WELL, REGION, WINDOW) else \
        [n["name"] for n in _nodes_of(project, level, hierarchy, known)]
    found.sort(key=lambda n: _rank(project, n, listed, known))
    names = [n["name"] for n in found]
    text = cache.canonical_json([n["id"] for n in found], "nodes")
    return {"spec": _set_text(level, names), "level": level, "names": names, "nodes": found,
            "id": hashlib.sha256(text.encode("utf-8")).hexdigest()[:ID_DIGITS]}


def set_of(project, level, names=ALL):
    """`resolve_set` of a level and names."""
    return resolve_set(project, {"level": level, "names": names})


def save_set(project, resolved):
    """Keeps the description of a set of two nodes or more, so that "nodes:<id>" names it here and
    in a job; a set already there is not written again. Returns "nodes:<id>"."""
    sets = _read_sets(project)
    mine = {"level": resolved["level"], "names": list(resolved["names"])}
    if len(mine["names"]) > 1 and sets.get(resolved["id"]) != mine:
        _write_sets(project, dict(sets, **{resolved["id"]: mine}))
    return SET_PREFIX + resolved["id"]


def saved_sets(project):
    """[`resolve_set`'s dict] of the sets kept in config/node_sets.json, in the order of their ids;
    one that no longer names nodes of this project is left out."""
    out = []
    for _nid, s in sorted(_read_sets(project).items()):
        try:
            out.append(resolve_set(project, s))
        except NodeRefused:
            continue
    return out


# ------------------------------------------------------------------ a proposal from the metadata
def _field(value, key):
    """[the value at the dotted `key`], or [] (a dict's own keys may hold dots)."""
    if not key:
        return [value]
    if isinstance(value, list):
        i, _sep, rest = key.partition(".")
        return _field(value[int(i)], rest) if i.isdigit() and int(i) < len(value) else []
    for k in value if isinstance(value, dict) else ():
        if key == k or key.startswith(k + "."):
            got = _field(value[k], key[len(k) + 1:])
            if got:
                return got
    return []


def propose_level(project, field):
    """{"nodes": {value: [subjects]}, "without": [subjects]}: the recordings grouped by ONE field
    of their metadata (recmeta.metadata through the Processing engine; a dotted key such as
    "annotations.<name>"). A proposal: nothing is written, the user edits and saves it. `without`:
    the recordings without the field, or whose field is empty or not a single value. A recording
    that cannot be read is refused as Processing refuses it."""
    from sbitool import processing
    out, without = {}, []
    for s, entry in recordings(project).items():
        got = _field(processing.metadata(project, s), field) if entry is not None else []
        if not got or got[0] is None or isinstance(got[0], (dict, list)) or got[0] == "":
            without.append(s)
        else:
            v = got[0]
            out.setdefault(v if isinstance(v, str) else json.dumps(v), []).append(s)
    return {"nodes": out, "without": without}
