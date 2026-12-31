"""Block 93: the open project as the server's engines (specs/SPEC.md block 93,
sections 93.3 and 93.4; wave E3's rulings; D-190, D-207, D-242, D-311).

`engines(project)` gives one adapter object per engine name. An adapter holds
the open project and calls the engine module's functions with it: no HTTP
here, no computation, no default chosen, no result kept. What a method may do
while something runs is its ACCESS class; the locks and the jobs that carry
the classes out are sbitool.server's.

The access classes
    read    works on files only: answered at any time, also during a run
    write   a parameter, a setting or a job's folder: one writer at a time,
            answered at any time
    hold    moves or replaces what a running step reads (sources, model,
            hierarchy): refused while any job is active
    short   Processing's kept Workbench: refused while a job of Processing is
            active
    show    a job of the lane "show": seconds to minutes, writes no record
    run     a job of the lane "run": writes records, or loads the processor;
            one at a time for ALL engines (the pipeline seeds torch's global
            generator)

Every method of the classes show and run accepts `progress` (None or a
callable given block 71's record), and those of CANCELLABLE `cancel` (None or
a callable returning bool); the server passes them, a client never does
(SERVER_ARGS).

The module of an engine is imported at its first call; Processing's when the
project is opened. `sbitool.exporting` (block 94), `sbitool.jobs` (block 91)
and `sbitool.builder` (block 95) may not be there: NotAvailable.

Pure ASCII, LF only.
"""

import importlib
import json
import os
import re
import secrets
import threading

from sbitool import nodes, results, stepping, toolconfig
from sbitool import progress as PG
from sbitool import project as project_mod
from sbitool.bundle import EXTENSION as BUNDLE_EXTENSION
from sbitool.problems import Refusal

READ, WRITE, HOLD, SHORT, SHOW, RUN = "read", "write", "hold", "short", "show", "run"
LANES = (RUN, SHOW)             # the classes that are jobs

_LAYOUT = {"steps": READ, "states": READ, "read": READ, "problems": READ, "run": RUN}
ACCESS = {
    "project": {
        "describe": READ, "settings": READ, "recordings": READ,
        "set_settings": WRITE, "set_route": WRITE,
        "add_source": HOLD, "rename_source": HOLD, "remove_source": HOLD, "move_source": HOLD,
        "set_model": HOLD, "prepare": SHOW},
    "config": {"values": READ, "params": READ, "diff": READ, "stored": READ, "set_value": WRITE,
               "reset": WRITE},
    "processing": dict(_LAYOUT, problems=SHORT, view=SHOW, compliance=SHORT, metadata=SHORT),
    "diagnostics": dict(_LAYOUT, load_evaluation=RUN, compute_heldout=RUN, training=READ,
                        model=READ),
    "posteriors": dict(_LAYOUT, average_pairs=READ, expected_cost=RUN, parts=READ,
                       needs_on_disk=READ, job_plan=READ),
    "nodes": {"levels": READ, "nodes_of": READ, "default_node": READ, "resolve": READ,
              "resolve_set": READ,
              "read_hierarchy": READ, "save_hierarchy": HOLD, "propose_level": SHOW},
    "embeddings": dict(_LAYOUT, overlay=READ, neighbour_parameters=READ, verdict=READ),
    "results": {"entries": READ, "load_folder": RUN},
    "export": {"summary": READ, "sets": READ, "plan": READ, "save_summary": WRITE,
               "save_sets": WRITE, "write": RUN},
    # expected times a node's density, as posteriors.expected_cost; so does write, once for each
    # node's step, and its times are longer beside a run
    "jobs": {"write": WRITE, "expected": RUN, "progress": READ, "read_plan": READ, "load": RUN,
             "read_cluster": READ, "save_cluster": WRITE, "cluster_from_pipeline": WRITE},
    "builder": {"architecture": READ, "validate_search": READ, "space": READ, "read_search": READ,
                "save_search": WRITE, "write_pipeline": WRITE},
    # start answers once the detached run is under way; describe follows it (block E5)
    "pipeline": {"describe": READ, "estimate": READ, "problems": READ, "start": RUN,
                 "stop": WRITE, "job_folder": WRITE, "load": RUN}}
CANCELLABLE = {
    "processing": ("run",),
    "diagnostics": ("run", "load_evaluation", "compute_heldout"),
    "posteriors": ("run",), "embeddings": ("run",), "export": ("write",)}

SERVER_ARGS = ("project", "progress", "cancel", "route")    # never the client's ...
OWN_ARGS = {("project", "set_route"): ("route",),           # ... but where they are the argument
            ("pipeline", "problems"): ("route",), ("pipeline", "start"): ("route",)}

CANCEL_LINE = "it stops at its next unit of work; nothing of this step is recorded"
_ONE_CALL = "%s is one call and cannot be stopped inside: it runs to its end, then nothing is " \
            "recorded"
CANCEL_LINES = {("processing", "det"): _ONE_CALL % "SpikeInterface's detection",
                ("posteriors", "draws"): _ONE_CALL % "the drawing of the samples"}

FILE_KINDS = {"model": BUNDLE_EXTENSION, "project": ".json"}    # `files` of folder_listing
UPLOAD_PREFIX = ".upload-"          # exports/.upload-<id>/
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_PNG_HEAD = PNG_SIGNATURE + b"\x00\x00\x00\rIHDR"
# block 94's names of a figure: "<layout>/<label>/<recording>/<panel>", "diagnostics/<panel>",
# "nodes/<id>/<panel>"
_PART, _PANEL = r"(?!\.{1,2}/)[^/\\\x00-\x1f\x7f]+", r"[A-Za-z0-9_-]+"
_FIGURE_RE = re.compile(r"(?:(?:%s)/%s/%s|diagnostics|nodes/[0-9a-f]{16})/%s" % (
    "|".join(x for x in results.LAYOUTS if x not in results.MODEL_LAYOUTS), _PART, _PART, _PANEL))


class NotAvailable(Exception):
    """An engine whose module is not written yet."""

    def __init__(self, engine):
        self.line = "%s: its module is not written" % engine
        super().__init__(self.line)


# ------------------------------------------------------------------ the folders
def folder_listing(path=None, files=None):
    """project.list_folders(path) (path None: the user's home); with `files`,
    a kind of FILE_KINDS, also "files": the names, sorted, of the folder's
    files with that kind's extension, hidden ones left out. Names only."""
    if files is not None and files not in FILE_KINDS:
        raise Refusal("Folders", "Files: %s is not one of %s" % (files, ", ".join(FILE_KINDS)),
                      "Only the names of model files or of project files are listed.", key="files")
    path = os.path.expanduser("~") if path is None else path
    try:
        out = project_mod.list_folders(path)
        if files is not None:
            with os.scandir(out["path"]) as it:
                out["files"] = sorted(e.name for e in it if not e.name.startswith(".")
                                      and e.name.endswith(FILE_KINDS[files]) and e.is_file())
    except OSError as exc:
        raise Refusal("Folders", "Folder: %s cannot be read" % path, exc.strerror or
                      type(exc).__name__, key="folder") from exc
    return out


# ------------------------------------------------------------------ the uploads
class Uploads(object):
    """The figures of an export, sent one by one before it: each upload is a
    folder exports/.upload-<id>/ made here, and only what was made here is
    removed. A figure's name holds "/", so the files are numbered and the
    names kept in memory."""

    def __init__(self, project):
        self._project = project
        self._lock = threading.Lock()
        self._made = {}             # id -> {"dir", "n", "files": {name: (path, drawn_from)}}

    def _get(self, uid):
        up = self._made.get(uid) if isinstance(uid, str) else None
        if up is None:
            raise KeyError(uid)
        return up

    def new(self):
        """The id of a new, empty upload."""
        uid = secrets.token_hex(8)
        d = self._project.path_for("exports", UPLOAD_PREFIX + uid, parents=True)
        os.mkdir(d)
        with self._lock:
            self._made[uid] = {"dir": d, "n": 0, "files": {}}
        return uid

    def put(self, uid, name, data, drawn_from=None):
        """Keeps the PNG `data` (bytes) as the figure `name`; drawn_from: the
        JSON text of {"<layout>:<step>": digest}, or None. Returns {"name",
        "bytes"}. KeyError for an unknown id."""
        def no(line, what):
            raise Refusal("Export set", "Figure: " + line, what, key="figures")
        if not isinstance(name, str) or _FIGURE_RE.fullmatch(name) is None:
            no("%r is not a figure's name" % (name,), "A figure is named <layout>/<label>/"
               "<recording>/<panel>, diagnostics/<panel> or nodes/<id>/<panel>.")
        if not data.startswith(_PNG_HEAD):
            no("%s is not a PNG" % name, "The page sends its figures as PNG images.")
        if drawn_from is not None:
            try:
                drawn_from = json.loads(drawn_from)
            except ValueError:
                drawn_from = False
            if not isinstance(drawn_from, dict) \
                    or not all(isinstance(v, str) for v in drawn_from.values()):
                no("%s does not say what it draws" % name,
                   "What it was drawn from is an object {\"<layout>:<step>\": digest}.")
        with self._lock:
            up = self._get(uid)
            old = up["files"].get(name)
            path = old[0] if old else os.path.join(up["dir"], "%04d.png" % up["n"])
            with open(path, "wb") as f:
                f.write(data)
            up["n"] += not old
            up["files"][name] = (path, drawn_from)
        return {"name": name, "bytes": len(data)}

    def has(self, uid):
        with self._lock:
            return isinstance(uid, str) and uid in self._made

    def files(self, uid):
        """({name: path}, {name: drawn_from}) of an upload, as exporting.write
        takes them; a figure that said nothing is not in the second."""
        with self._lock:
            try:
                f = dict(self._get(uid)["files"])
            except KeyError:
                raise Refusal("Export set", "Upload: %s is not there" % (uid,), "Its figures were "
                              "removed or never sent: send them again.", key="upload") from None
        return {n: p for n, (p, _d) in f.items()}, \
            {n: d for n, (_p, d) in f.items() if d is not None}

    def remove(self, uid):
        """Removes an upload's files and its folder; nothing for an id that is
        not one made here."""
        with self._lock:
            up = self._made.pop(uid, None) if isinstance(uid, str) else None
        if up is None:
            return
        try:
            for path, _d in up["files"].values():
                os.remove(path)
            os.rmdir(up["dir"])
        except OSError:             # moved or emptied by hand meanwhile: nothing more to do
            pass

    def clear(self):
        for uid in list(self._made):
            self.remove(uid)


# ------------------------------------------------------------------ the adapters
def _without_path(record):
    """A record as it travels: without the absolute path of its file."""
    return record and {k: v for k, v in record.items() if k != "path"}


def _records_light(of_set):
    """node_sets.read's answer as it travels: its nodes' records without arrays and paths; of the
    averages over pairs of parameters, `two` (step cond) without its tables, their "shape" in
    their place (`average_pairs` gives those asked for), and `pairs` (step structure) with its mean
    alone, float32 (block E8b: with 23 parameters `two` is 15 MB at 50 points per axis)."""
    if not of_set:
        return of_set
    out = dict(of_set, nodes=[dict(n, record=n["record"] and {
        k: v for k, v in n["record"].items() if k not in ("arrays", "path")})
        for n in of_set["nodes"]])
    if out["average"]:
        res = dict(out["average"]["results"])
        for name in ("two", "pairs"):
            if name in res:
                v = {k: a for k, a in res[name].items() if k not in ("mean", "min", "max")}
                mean = res[name]["mean"]
                res[name] = dict(v, shape=list(mean.shape)) if name == "two" else \
                    dict(v, mean=mean.astype("f4"))
        out["average"] = dict(out["average"], results=res)
    return out


def _is_by_recording(key):
    return key in toolconfig.keys() and toolconfig.row(key)["kind"] == toolconfig.BY_RECORDING


def _is_node(subject):
    """Whether `subject` is a node or a set of nodes (block E8), not a recording."""
    return nodes.is_set(subject) or \
        isinstance(subject, str) and subject.startswith(nodes.PREFIX)


def _whole(project, params, subject):
    """`params` as the engines take them (block E1): a page shows and sends, for a
    by_recording key, the LIST of its own recording `subject`; here it becomes the
    mapping of every recording, the others' lists as the project's file holds them. A
    value that is a mapping already, and every other key, is left as it is. A list
    without a recording stays one: the configuration refuses it by name.

    For a node (block E2) the list is left out and the file's mapping is what the engine
    reads: the list is that of the recording the page shows, which a node's description
    need not name ("node:batch:<label>", "node:<id>"), and `set_value` has already written
    it there under that recording."""
    if not isinstance(params, dict) or not (isinstance(subject, str) or _is_node(subject)):
        return params
    if _is_node(subject):
        return {k: v for k, v in params.items()
                if not (isinstance(v, (list, tuple)) and _is_by_recording(k))}
    return {k: toolconfig.with_subject(project, k, v, subject)
            if isinstance(v, (list, tuple)) and _is_by_recording(k) else v
            for k, v in params.items()}


def _problems(fn, *args, **kw):
    """The list of problems `fn` returns, or that of the Refusal it raises."""
    try:
        return fn(*args, **kw)
    except Refusal as exc:
        return exc.problems or [exc.as_problem()]


class _Adapter(object):
    NAME = ""                   # as the page names the engine
    MODULE = None               # the module's name in sbitool

    def __init__(self, project):
        self._project = project

    def _module(self):
        return importlib.import_module("sbitool." + self.MODULE)

    def title(self, method, step=None):
        """How a run of `method` is named to the user."""
        return "%s, %s" % (self.NAME, method)


class ProjectEngine(_Adapter):
    """Block 80's Project."""
    NAME = "Project"

    def _shown(self):
        return self._project.describe(list_sources=False)

    def describe(self, list_sources=True):
        return self._project.describe(list_sources=list_sources)

    def settings(self):
        return self._project.settings()

    def recordings(self, label=None):
        return self._project.recordings(label)

    def set_settings(self, changes):
        return self._project.set_settings(changes)

    def set_route(self, route):
        return self._project.set_route(route)

    def add_source(self, kind, path, label=None, adapter=None, pattern=None, options=None):
        self._project.add_source(kind, path, label=label, adapter=adapter, pattern=pattern,
                                 options=options)
        return self._shown()

    def rename_source(self, kind, old, new):
        self._project.rename_source(kind, old, new)
        return self._shown()

    def remove_source(self, kind, label):
        self._project.remove_source(kind, label)
        return self._shown()

    def move_source(self, kind, label, index):
        self._project.move_source(kind, label, index)
        return self._shown()

    def set_model(self, path):
        self._project.set_model(path)
        return self._shown()

    def prepare(self, subject=None, progress=None):
        """Hashes the recording `subject` and the model, which results.
        digest_source keeps: {"source": sha256 hex or None, "model": the same}."""
        source, model = None, self._shown()["model"]
        if subject is not None:
            label = project_mod.parse_subject(subject)[0]
            source = next((e["path"] for e in self._project.recordings(label)
                           if e["subject"] == subject), None)
            if source is None:
                raise Refusal("Unknown recording", "%s is not a recording of the project" % subject,
                              "Its source may have been removed, renamed or disconnected.")
        rep = PG.Reporter("project:prepare", ("recording", "model"), callback=progress)
        out = {}
        for stage, key, path in (("recording", "source", source),
                                 ("model", "model", model["path"] if model["found"] else None)):
            rep.start(stage, total=0 if path is None else 1)
            out[key] = None if path is None else results.digest_source(self._project, path)
            if path is not None:
                rep.update(advance=1)
        rep.finish()
        return out


class ConfigEngine(_Adapter):
    """Block 81's configuration file, with what the project's records and its
    model file say of the data (toolconfig.CONTEXTS)."""
    NAME = "Configuration"

    def _summary(self, layout, subject, step, key):
        rec = results.read_record(self._project, layout, subject, step)
        return None if rec is None else rec["summary"].get(key)

    def _context(self, name, subject, node):
        """The value of one context, None when it cannot be had. No recording
        is opened."""
        if name == "T_rec":
            if subject is None:
                return None
            T = self._summary("processing", subject, "det", "T_rec_s")
            return T if T is not None else self._summary("posteriors", subject, "windows", "T_rec")
        if name == "draws":
            if node is None:
                return None
            try:                # of a set of nodes: a draw that every one of them has
                of = nodes.resolve_set(self._project, node)["nodes"] if nodes.is_set(node) else \
                    [nodes.resolve(self._project, node)]
            except Refusal:
                return None
            S = [self._summary("posteriors", nodes.PREFIX + n["id"], "sample", "S") for n in of]
            return None if None in S else min(S)
        if name == "heldout_arrays":
            n = self._summary("diagnostics", None, "heldout", "n_post")
            return None if n is None else {"n_post": n}
        from sbitool import bundle
        m = self._project.describe(list_sources=False)["model"]
        if not m["found"]:
            return None
        try:
            man = bundle.read(m["path"]).manifest
        except (bundle.BundleError, OSError):
            return None
        smp = man.get("sample") or {}
        if "n_post" not in smp or "seed" not in smp or "M" not in man:
            # a model file whose manifest does not say how its evaluation was sampled: the context
            # "cannot be had", as the docstring says, instead of an error of the server
            return None
        return {"n_post": smp["n_post"], "seed": smp["seed"], "M": man["M"]}

    def _contexts(self, section, subject, node):
        """{name: value} of the contexts the section's rows name."""
        names = {toolconfig.row(k)["context"] for k in toolconfig.keys(section)} - {None}
        got = {n: self._context(n, subject, node) for n in sorted(names)}
        return {n: v for n, v in got.items() if v is not None}

    def values(self, section=None, subject=None, node=None):
        """{key: value} in force of the section's keys (None: every key), the
        defaults that depend on the data completed with it.

        No value is held to a range that comes from the data (`keys` = ()): a
        stored value that does not fit THIS recording or model is shown as it
        is, beside the range `params` gives, and its engine's `problems` and
        run judge it. Holding it here would make the whole section unreadable,
        so that the value could not even be corrected.

        Of a by_recording key (block E1) a `subject` gets its own list, as
        `params` describes it; without one, the mapping of every recording."""
        cfg = stepping.config(self._project, None, self._contexts(section, subject, node), ())
        return {k: toolconfig.of_subject(k, cfg[k], subject) for k in toolconfig.keys(section)}

    def params(self, section, subject=None, node=None):
        return toolconfig.params_for_kit(section, self._contexts(section, subject, node))

    def diff(self):
        return toolconfig.diff(toolconfig.read(self._project))

    def stored(self):
        """{key: value} of the keys that were set; the others follow their
        defaults."""
        return toolconfig.stored(self._project)

    def _own_context(self, key, subject, node):
        """The context of that key alone, and never the recording's duration
        (ruling P8), or None."""
        c = toolconfig.row(key)["context"]
        v = None if c in (None, "T_rec") else self._context(c, subject, node)
        return None if v is None else {c: v}

    def set_value(self, key, value, subject=None, node=None):
        """toolconfig.set_value, then `values` of the key's section. For a
        by_recording key (block E1) and a `subject`, `value` is that recording's list
        and no other recording's is touched; without a subject, the whole mapping."""
        if subject is not None and _is_by_recording(key):
            value = toolconfig.with_subject(self._project, key, value, subject)
        toolconfig.set_value(self._project, key, value, self._own_context(key, subject, node))
        return self.values(toolconfig.row(key)["section"], subject, node)

    def reset(self, key, subject=None, node=None):
        """toolconfig.reset (the key follows its default again), then `values`
        of its section. For a by_recording key and a `subject`: that recording's
        list is emptied, the others stay."""
        if subject is not None and _is_by_recording(key):
            left = toolconfig.with_subject(self._project, key, [], subject)
            if left:
                toolconfig.set_value(self._project, key, left)
                return self.values(toolconfig.row(key)["section"], subject, node)
        toolconfig.reset(self._project, key, self._own_context(key, subject, node))
        return self.values(toolconfig.row(key)["section"], subject, node)


class _LayoutEngine(_Adapter):
    """What the four layouts share. A subclass names its module."""
    SUBJECT = "recording"

    def title(self, method, step=None):
        layout = self._module().LAYOUT
        name = method if method != "run" else \
            next((s.name for s in layout.steps if s.id == step), step)
        return "%s, %s" % (layout.name, name)

    def record_subject(self, subject):
        """The subject the records of `subject` are stored under."""
        return subject

    def steps(self):
        return [{"id": s.id, "name": s.name, "needs": [list(n) for n in s.needs],
                 "keys": list(s.keys), "subject": self.SUBJECT, "parts": False, "route": "both"}
                for s in self._module().LAYOUT.steps]

    def states(self, subject=None):
        return self._module().states(self._project, subject)

    def read(self, subject, step):
        """results.read_record (with "path", which the server keeps to itself
        and answers with the arrays in its place), or None."""
        return results.read_record(self._project, self._module().LAYOUT.layout,
                                   self.record_subject(subject), step)

    def problems(self, subject=None, params=None):
        return _problems(lambda: self._module().problems(
            self._project, subject, params=_whole(self._project, params, subject)))

    def run(self, subject, step, params=None, progress=None, cancel=None):
        params = _whole(self._project, params, subject)
        return _without_path(self._module().run(self._project, subject, step, params=params,
                                                progress=progress, cancel=cancel, route="local"))


class ProcessingEngine(_LayoutEngine):
    """Block 86, one engine kept for the open project (its Workbenches hold
    the recordings opened)."""
    MODULE = "processing"

    def __init__(self, project):
        super().__init__(project)
        self._engine = self._module().Processing(project)

    def states(self, subject=None):
        return self._engine.states(subject)

    def problems(self, subject=None, params=None):
        return _problems(lambda: self._engine.problems(
            subject, params=_whole(self._project, params, subject)))

    def run(self, subject, step, params=None, progress=None, cancel=None):
        params = _whole(self._project, params, subject)
        return _without_path(self._engine.run(subject, step, params=params, progress=progress,
                                              cancel=cancel, route="local"))

    def view(self, subject, t0, t1, n_px, electrodes=None, stage="raw", progress=None):
        return self._engine.view(subject, t0, t1, n_px, electrodes=electrodes, stage=stage,
                                 progress=progress)

    def compliance(self, subject, simulations=None):
        return self._engine.compliance(subject, simulations=simulations)

    def metadata(self, subject):
        return self._engine.metadata(subject)


class DiagnosticsEngine(_LayoutEngine):
    """Block 88: the records are the model's, subject None."""
    MODULE = "diagnostics"
    SUBJECT = "model"

    def load_evaluation(self, path, progress=None, cancel=None):
        return _without_path(self._module().load_evaluation(self._project, path,
                                                            progress=progress, cancel=cancel))

    def compute_heldout(self, simulations, rows_per_network=2, params=None, progress=None,
                        cancel=None):
        return _without_path(self._module().compute_heldout(
            self._project, simulations, rows_per_network=rows_per_network, params=params,
            progress=progress, cancel=cancel, route="local"))

    def training(self):
        return self._module().training(self._project)

    def model(self):
        return self._module().model(self._project)


class PosteriorsEngine(_LayoutEngine):
    """Block 89: a recording, or a node by its description or its id; block E8: a set of nodes."""
    MODULE = "posteriors"

    def record_subject(self, subject):
        if nodes.is_set(subject):
            chosen = nodes.resolve_set(self._project, subject)
            if len(chosen["nodes"]) > 1:
                raise Refusal("The nodes", "a set of nodes has no record", "Its records are its "
                              "nodes': ask for the array of one of them.")
            return nodes.PREFIX + chosen["nodes"][0]["id"]
        if _is_node(subject):
            return nodes.PREFIX + nodes.resolve(self._project, subject)["id"]
        return subject

    def _several(self, subject):
        return nodes.is_set(subject) and \
            len(nodes.resolve_set(self._project, subject)["nodes"]) > 1

    def read(self, subject, step, params=None):
        """Of a set of two nodes or more: node_sets.read under `params`, the average with its
        arrays, the nodes' records WITHOUT theirs (a page reads those of the node it shows by that
        node's own subject). Else the record, whatever `params`."""
        if not self._several(subject):
            return super().read(subject, step)
        got = self._module().read(self._project, subject, step,
                                  _whole(self._project, params, subject))
        return _records_light(got)

    def average_pairs(self, subject, pairs, params=None):
        """posteriors.average_pairs: the tables that `read` leaves out."""
        return self._module().average_pairs(self._project, subject, pairs,
                                            _whole(self._project, params, subject))

    def run(self, subject, step, params=None, progress=None, cancel=None):
        got = super().run(subject, step, params=params, progress=progress, cancel=cancel)
        return _records_light(got) if self._several(subject) else got

    def steps(self):
        return self._module().steps()

    def states(self, subject=None, params=None):
        return self._module().states(self._project, subject,
                                     _whole(self._project, params, subject))

    def expected_cost(self, subject, step, params=None, progress=None):
        return self._module().expected_cost(self._project, subject, step,
                                            _whole(self._project, params, subject))

    def parts(self, subject, step, params=None):
        return self._module().parts(self._project, subject, step,
                                    _whole(self._project, params, subject))

    def needs_on_disk(self, step):
        return self._module().needs_on_disk(step)

    def job_plan(self, subject, step, params=None, n_parts=None):
        return self._module().job_plan(self._project, subject, step,
                                       _whole(self._project, params, subject), n_parts)


class EmbeddingsEngine(_LayoutEngine):
    """Block 90."""
    MODULE = "embeddings"

    def overlay(self, subject, other):
        return self._module().overlay(self._project, subject, other)

    def neighbour_parameters(self, subject):
        return self._module().neighbour_parameters(self._project, subject)

    def verdict(self, subject):
        """embeddings.verdict of the record `test`; None without one."""
        rec = self.read(subject, "test")
        return None if rec is None else self._module().verdict(rec["summary"])


class NodesEngine(_Adapter):
    """Block 89's hierarchy (sbitool.nodes)."""
    NAME = "Hierarchy"

    def levels(self):
        return nodes.levels(self._project)

    def nodes_of(self, level):
        return nodes.nodes_of(self._project, level)

    def default_node(self, subject):
        return nodes.default_node(self._project, subject)

    def resolve(self, spec):
        return nodes.resolve(self._project, spec)

    def resolve_set(self, level, names=nodes.ALL):
        """nodes.set_of: the text that names the set in every other call is its "spec"."""
        return nodes.set_of(self._project, level, names)

    def read_hierarchy(self):
        return nodes.read_hierarchy(self._project)

    def save_hierarchy(self, data):
        nodes.save_hierarchy(self._project, data)
        return nodes.read_hierarchy(self._project)

    def propose_level(self, field, progress=None):
        return nodes.propose_level(self._project, field)


class ResultsEngine(_Adapter):
    """Block 82's store."""
    NAME = "Results"

    def entries(self, layout=None):
        return results.entries(self._project, layout)

    def load_folder(self, path, progress=None):
        return results.load_folder(self._project, path)


class _Later(_Adapter):
    """An engine whose module may not be there."""
    ENGINE = ""

    def load_module(self):
        """The module; NotAvailable when it is not written. Another module
        missing inside it is an error, as for a command (__main__.main)."""
        try:
            return self._module()
        except ModuleNotFoundError as exc:
            if exc.name != "sbitool." + self.MODULE:
                raise
            raise NotAvailable(self.ENGINE) from None


class ExportEngine(_Later):
    """Block 94 (sbitool.exporting), and the figures uploaded for an export."""
    NAME, ENGINE, MODULE = "Export", "export", "exporting"

    def __init__(self, project):
        super().__init__(project)
        self.uploads = Uploads(project)

    def close(self):
        self.uploads.clear()

    def summary(self):
        return self.load_module().read_summary(self._project)

    def sets(self):
        return self.load_module().read_sets(self._project)

    def plan(self, set, panels=None):   # noqa: A002  (the API's name)
        return self.load_module().plan(self._project, set, panels=panels)

    def save_summary(self, changes):
        return self.load_module().save_summary(self._project, changes)

    def save_sets(self, sets):
        return self.load_module().save_sets(self._project, sets)

    def write(self, set, upload=None, panels=None, plan_digest=None,    # noqa: A002
              stale="refuse", progress=None, cancel=None):
        """exporting.write with the figures of `upload` (None: none)."""
        figures, drawn = (None, None) if upload is None else self.uploads.files(upload)
        return self.load_module().write(
            self._project, set, figures=figures, drawn_from=drawn, panels=panels,
            plan_digest=plan_digest, stale=stale, progress=progress, cancel=cancel)


class JobsEngine(_Later):
    """Block 91 (sbitool.jobs): writes a job's folder in the project, reads
    one, loads one copied back; nothing is submitted.

    A job's folder may lie anywhere: it is named by an absolute path ("~/"
    accepted) of an existing folder, never relative to where the server was
    started, and only as a folder holding a plan.json of block 91's schema;
    `read_plan` and `progress` give that plan and the tasks' states, no other
    file. `load` only reads it and writes through results.load_folder and
    Project.path_for."""
    NAME, ENGINE, MODULE = "Cluster jobs", "jobs", "jobs"

    @staticmethod
    def _folder(folder):
        return folder_listing("" if folder is None else folder)["path"]

    def write(self, layout, subjects, steps, params=None, heldout=None, n_parts=None):
        # a page's list of its own recording (`_whole`) can be told only for one recording, its
        # nodes beside it or not
        if isinstance(subjects, (list, tuple)):
            own = [s for s in subjects if not _is_node(s)] or list(subjects[:1])
            if len(own) == 1:
                params = _whole(self._project, params, own[0])
        return self.load_module().write(self._project, layout, subjects, steps, params=params,
                                        heldout=heldout, n_parts=n_parts)

    def expected(self, layout, subject, steps, params=None, progress=None):
        params = _whole(self._project, params, subject)
        return self.load_module().expected(self._project, layout, subject, steps, params)

    def progress(self, folder):
        return self.load_module().progress(self._folder(folder))

    def read_plan(self, folder):
        return self.load_module().read_plan(self._folder(folder))

    def load(self, folder, progress=None):
        return self.load_module().load(self._project, self._folder(folder))

    def read_cluster(self):
        return self.load_module().read_cluster(self._project)

    def save_cluster(self, data):
        """Result: `read_cluster`, not the path."""
        self.load_module().save_cluster(self._project, data)
        return self.read_cluster()

    def cluster_from_pipeline(self, config_path):
        """Four values of a .json file named by its absolute path."""
        path = os.path.expanduser(config_path) if isinstance(config_path, str) else ""
        why = "not an absolute path" if not os.path.isabs(path) else \
            "not a .json file" if not path.endswith(".json") else \
            "%s does not exist" % path if not os.path.isfile(path) else None
        if why is not None:
            raise Refusal("The cluster", "Configuration: " + why, "Give the absolute path of a "
                          "configuration of the pipeline.", key="config_path")
        return self.load_module().cluster_from_pipeline(path)


class BuilderEngine(_Later):
    """Block 95 (sbitool.builder)."""
    NAME, ENGINE, MODULE = "Builder", "builder", "builder"

    def architecture(self):
        return self.load_module().architecture(self._project)

    def validate_search(self, ranges):
        return self.load_module().validate_search(self._project, ranges)

    def space(self, shape=None):
        return self.load_module().space(self._project, shape)

    def read_search(self):
        return self.load_module().read_search(self._project)

    def save_search(self, block):
        return self.load_module().save_search(self._project, block)

    def write_pipeline(self, base_path):
        return self.load_module().write_pipeline(self._project, base_path)


class PipelineEngine(_Later):
    """Block E5 (sbitool.pipeline_run)."""
    NAME, ENGINE, MODULE = "Search and training", "pipeline", "pipeline_run"

    def describe(self):
        return self.load_module().describe(self._project)

    def estimate(self):
        return self.load_module().estimate(self._project)

    def problems(self, route="local"):
        return _problems(self.load_module().problems, self._project, route)

    def start(self, route="local", until="evaluation", cores=None, progress=None):
        return self.load_module().start(self._project, route=route, until=until, cores=cores,
                                        progress=progress)

    def stop(self):
        return self.load_module().stop(self._project)

    def job_folder(self, dest):
        return self.load_module().job_folder(self._project, dest)

    def load(self, folder, model=None, progress=None):
        return self.load_module().load(self._project, folder, model=model, progress=progress)


ADAPTERS = {"project": ProjectEngine, "config": ConfigEngine, "processing": ProcessingEngine,
            "diagnostics": DiagnosticsEngine,
            "posteriors": PosteriorsEngine, "nodes": NodesEngine, "embeddings": EmbeddingsEngine,
            "results": ResultsEngine, "export": ExportEngine, "jobs": JobsEngine,
            "builder": BuilderEngine, "pipeline": PipelineEngine}


def engines(project):
    """{engine name: its adapter} on the open project."""
    return {name: cls(project) for name, cls in ADAPTERS.items()}
