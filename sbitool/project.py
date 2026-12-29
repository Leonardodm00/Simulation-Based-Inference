"""Block 80: the project (specs/SPEC.md block 80; D-242, D-206 as amended by
D-242, D-280 Q14; CONTRACT V16.3, V16.5 a-f, U3).

A project is a NAME and a FOLDER `<parent>/<name>/` created by the tool. Every
file the tool generates on this computer is written inside that folder and
nowhere else; `Project.path_for` is the ONLY way any engine obtains a write
path. The folder holds the project file `project.json` (PROJECT_FILE) and the
seven FOLDERS:

    <parent>/<name>/
        project.json   the labelled sources, the model, the route, the settings
        config/        the tool's configuration (block 81)
        processed/     per label: processed recordings
        analysis/      per label: Processing and Neuronal dynamics records
        results/       per layout, per label: Posteriors and Embeddings records
        exports/       exported sets (block 94)
        jobs/          jobs written for the cluster
        logs/          logs of the tool's runs

The project file (a JSON object with exactly these top-level keys):

    {"schema": "sbitool_project/1",
     "project": {"name": str},
     "data": {"recordings": [{"label", "path", "adapter", "pattern", "options"}],
              "simulations": [{"label", "path"}],
              "model": abs str | None},
     "run": {"route": "local" | "hpc"},
     "settings": {"layer", "explanations", "motion", "palette"},
     "summary": {}, "export": {"sets": []},
     "created_utc": "YYYY-MM-DDTHH:MM:SSZ", "sbitool_version": str}

The project's folder is not stored: it is the folder that holds the file, so a
moved project stays valid (O4). A recording is identified by (label, name),
written `subject(label, name) = "<label>/<name>"` (D-242 (2)).

Label positions (this block's definition; block 82 puts per-recording records
only under them): `processed/<label>`, `analysis/<label>` and
`results/<layout>/<label>` for every folder `<layout>` under `results/`.

Every refusal is a ProjectRefused (a problems.Refusal): `name` the dialog's
title, `line` the one-line cause (the frame's wording where it has one),
`what` a sentence of explanation, `key` the field, `problems` every problem
found. Sources are never copied, moved or opened; nothing is ever deleted.

Pure ASCII, LF only.
"""

import copy
import datetime
import io
import json
import ntpath
import os
import re
import tempfile

from sbitool import __version__
from sbitool.bundle import EXTENSION as BUNDLE_EXTENSION
from sbitool.problems import Refusal, problem
from sbitool.recordings import ADAPTERS
from sbitool.recordings import listing

PROJECT_SCHEMA = "sbitool_project/1"
PROJECT_FILE = "project.json"
FOLDERS = ("config", "processed", "analysis", "results", "exports", "jobs", "logs")
FOLDER_ROLES = {"config": "the tool's configuration (config/sbitool.json)",
                "processed": "per source label: processed recordings",
                "analysis": "per source label: Processing and Neuronal dynamics results",
                "results": "per layout, per source label: Posteriors and Embeddings results",
                "exports": "exported sets",
                "jobs": "jobs written for the cluster",
                "logs": "logs of the tool's runs"}
KINDS = ("recordings", "simulations")
ROUTES = ("local", "hpc")
LAYERS = ("guided", "standard", "expert", "author")
PALETTES = ("forest", "teal", "rose", "olive")
SETTINGS_DEFAULT = {"layer": "guided", "explanations": False, "motion": True, "palette": "rose"}
SECTIONS = ("summary", "export")
NAME_MAX = 64
FORBIDDEN_CHARS = '/\\:*?"<>|'
# the workbench engine's own options, never an adapter option (restated here, O1:
# workbench._ENGINE_OPTIONS is private)
ENGINE_OPTIONS = ("detection", "preprocessing", "name")
TOP_KEYS = ("schema", "project", "data", "run", "settings", "summary", "export",
            "created_utc", "sbitool_version")
RECORDINGS_SOURCE_KEYS = ("label", "path", "adapter", "pattern", "options")
SIMULATIONS_SOURCE_KEYS = ("label", "path")
LABEL_POSITIONS = ("processed", "analysis")     # plus results/<layout>/
RESULTS_FOLDER = "results"
NODES_FOLDER = "nodes"        # results/nodes/<id>/ (results.NODES_FOLDER; block 84a): never a label position
CREATED_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
# the frame's absolute path (gen3.py badPath): "/", "~/" or a drive "X:\"
_ABS_RE = re.compile(r"^(/|~/|[A-Za-z]:\\)")
_KIND_WORD = {"recordings": "recordings", "simulations": "simulations"}


class ProjectRefused(Refusal):
    """Anything block 80 refuses (a problems.Refusal)."""


# ---------------------------------------------------------------- the rules
# Custom: the frame's name, label and path rules (gen3.py badName, badPath,
# defLabel), restated in Python: no library has them.

def _name_reason(n):
    """The reason a folder name (a project's name, a source's label) is
    refused, without its field word, or None when it is valid. Order: empty
    (also only spaces), a space at either end, a forbidden character, a
    control character (code < 32 or 127; added here), "." or "..", more than
    NAME_MAX characters."""
    if not isinstance(n, str) or not n.strip():
        return "empty"
    if n != n.strip():
        return "no space at either end"
    if any(c in FORBIDDEN_CHARS for c in n):
        return 'not a valid folder name (no / \\ : * ? " < > |)'
    if any(ord(c) < 32 or ord(c) == 127 for c in n):
        return "not a valid folder name (no control characters)"
    if n in (".", ".."):
        return "not a valid folder name"
    if len(n) > NAME_MAX:
        return "at most %d characters" % NAME_MAX
    return None


def _path_reason(p):
    """The reason a path is refused by the frame's rule (after trimming), or
    None: "empty", "not an absolute path"."""
    if not isinstance(p, str) or not p.strip():
        return "empty"
    if not _ABS_RE.match(p.strip()):
        return "not an absolute path"
    return None


def _shown(p):
    """A path as the dialogs show it: trimmed, trailing separators removed
    (the root stays "/")."""
    s = p.strip()
    t = s.rstrip("/")
    return t if t else ("/" if s.startswith("/") else s)


def _local(p):
    """The absolute normalised path on this computer of a path the rule
    accepted ("~" expanded), or None when it cannot be one here (a drive path
    on a POSIX system)."""
    q = os.path.expanduser(p.strip())
    if not os.path.isabs(q):
        return None
    return os.path.abspath(q)


def _inside(path, folder):
    """True when `path` is `folder` or lies under it, both resolved with
    os.path.realpath (symbolic links followed)."""
    rp, rf = os.path.realpath(path), os.path.realpath(folder)
    try:
        return os.path.commonpath([rp, rf]) == rf
    except ValueError:      # different drives
        return False


def default_label(path):
    """The default label of a source: its folder's base name (gen3.py
    defLabel)."""
    return os.path.basename(_shown(path).rstrip("/\\")) if isinstance(path, str) else ""


def subject(label, name):
    """A recording's identity as one string: "<label>/<name>" (D-242 (2)).
    A label never holds "/", a listing's name never does."""
    if not isinstance(label, str) or "/" in label or not label:
        raise ProjectRefused("Subject", "Subject: %r is not a label" % (label,),
                             "A label is a non-empty folder name without '/'.")
    if not isinstance(name, str) or "/" in name or not name:
        raise ProjectRefused("Subject", "Subject: %r is not a recording's name" % (name,),
                             "A recording's name is a non-empty name without '/'.")
    return "%s/%s" % (label, name)


def parse_subject(s):
    """(label, name) of a subject string "<label>/<name>"."""
    if not isinstance(s, str) or s.count("/") != 1 or s.startswith("/") or s.endswith("/"):
        raise ProjectRefused("Subject", "Subject: %r is not <label>/<name>" % (s,),
                             "A recording is named by its source's label and its own name, "
                             "joined by one '/'.")
    label, name = s.split("/")
    return label, name


def _is_plain_json(v):
    """True for a value JSON writes back as it is: dict with str keys, list,
    str, bool, None, int, finite float."""
    if v is None or isinstance(v, (str, bool, int)):
        return True
    if isinstance(v, float):
        return v == v and v not in (float("inf"), float("-inf"))
    if isinstance(v, list):
        return all(_is_plain_json(x) for x in v)
    if isinstance(v, dict):
        return all(isinstance(k, str) and _is_plain_json(x) for k, x in v.items())
    return False


# ---------------------------------------------------------------- validate

def _p(key, reason, what):
    """A problem of the project file at the dotted `key` ("" = the whole
    value, shown as "project.json")."""
    return problem("Project file", "%s: %s" % (key or PROJECT_FILE, reason), what,
                   key=key or None)


def _keys_problems(obj, key, expected, out):
    """Problems of a dict that must hold exactly `expected` keys; False when
    `obj` is not a dict (nothing more can be checked)."""
    if not isinstance(obj, dict):
        out.append(_p(key, "not a JSON object", "This entry must be a JSON object."))
        return False
    for k in expected:
        if k not in obj:
            out.append(_p("%s.%s" % (key, k) if key else k, "missing",
                          "The project file must hold this key."))
    for k in sorted(obj, key=str):
        if k not in expected:
            out.append(_p("%s.%s" % (key, k) if key else str(k), "unknown key",
                          "The project file holds exactly the keys of schema %s."
                          % PROJECT_SCHEMA))
    return True


def _abs_path_problem(key, v, out):
    r = _path_reason(v) if isinstance(v, str) else "not a string"
    if r:
        out.append(_p(key, r, "A path in the project file is an absolute path."))
        return False
    return True


def _source_problems(kind, i, src, labels, out):
    key = "data.%s[%d]" % (kind, i)
    expected = RECORDINGS_SOURCE_KEYS if kind == "recordings" else SIMULATIONS_SOURCE_KEYS
    if not _keys_problems(src, key, expected, out):
        return
    if "label" in src:
        r = _name_reason(src["label"])
        if r:
            out.append(_p(key + ".label", r, "A label is a valid folder name: it names the "
                          "source's folders inside the project."))
        else:
            low = src["label"].lower()
            if low in labels:
                out.append(_p(key + ".label", '"%s" is already used in this project'
                              % src["label"], "Labels are unique in a project, recordings and "
                              "simulations together, ignoring case."))
            labels.add(low)
    if "path" in src:
        _abs_path_problem(key + ".path", src["path"], out)
    if kind != "recordings":
        return
    if "adapter" in src and src["adapter"] not in ADAPTERS:
        out.append(_p(key + ".adapter", "%r is not one of %s" % (src["adapter"], ", ".join(ADAPTERS)),
                      "A recordings source names its format; it is never guessed."))
    if "pattern" in src and src["pattern"] is not None and (
            not isinstance(src["pattern"], str) or not src["pattern"]):
        out.append(_p(key + ".pattern", "not a non-empty string or null",
                      "The pattern is a glob string, or null."))
    if "options" in src:
        o = src["options"]
        if not isinstance(o, dict) or not _is_plain_json(o):
            out.append(_p(key + ".options", "not a plain JSON object",
                          "The adapter's options are a JSON object."))
        else:
            for k in ENGINE_OPTIONS:
                if k in o:
                    out.append(_p("%s.options.%s" % (key, k), "an engine option, not an "
                                  "adapter option", "The options of a source are the "
                                  "adapter's; %s are the engine's." % ", ".join(ENGINE_OPTIONS)))


def validate(data):
    """Every problem of a project file's JSON value, as problems.problem dicts
    (name "Project file", line "<dotted key>: <reason>", key the dotted path,
    e.g. "data.recordings[1].label"); [] when valid. Never raises on a JSON
    value (a non-JSON Python value is reported, not raised on).

    Rules: exactly TOP_KEYS; schema == PROJECT_SCHEMA; project = {"name"} a
    valid name; data = {recordings, simulations, model}, each source exactly
    its keys, labels valid and unique case-insensitively across recordings AND
    simulations, paths absolute, adapter in ADAPTERS, pattern a non-empty
    string or None, options plain JSON without ENGINE_OPTIONS; model None or
    an absolute path ending in BUNDLE_EXTENSION; run = {"route"} in ROUTES;
    settings exactly the four keys with their values; summary a JSON object;
    export a JSON object whose "sets" is a list; created_utc
    "YYYY-MM-DDTHH:MM:SSZ"; sbitool_version a string."""
    out = []
    if not _keys_problems(data, "", TOP_KEYS, out):
        return out
    if "schema" in data and data["schema"] != PROJECT_SCHEMA:
        out.append(_p("schema", "%s is not %s" % (data["schema"], PROJECT_SCHEMA),
                      "This is not a project file of this tool, or of another version of it."))
    if "project" in data and _keys_problems(data["project"], "project", ("name",), out):
        if "name" in data["project"]:
            r = _name_reason(data["project"]["name"])
            if r:
                out.append(_p("project.name", r, "A project's name is a valid folder name."))
    if "data" in data and _keys_problems(data["data"], "data", ("recordings", "simulations",
                                                                "model"), out):
        d, labels = data["data"], set()
        for kind in KINDS:
            if kind not in d:
                continue
            if not isinstance(d[kind], list):
                out.append(_p("data." + kind, "not a list", "The sources are a JSON list."))
                continue
            for i, src in enumerate(d[kind]):
                _source_problems(kind, i, src, labels, out)
        if "model" in d and d["model"] is not None:
            if _abs_path_problem("data.model", d["model"], out) and \
                    not d["model"].strip().endswith(BUNDLE_EXTENSION):
                out.append(_p("data.model", "not a %s file" % BUNDLE_EXTENSION,
                              "The model is a bundle file written by the tool."))
    if "run" in data and _keys_problems(data["run"], "run", ("route",), out):
        if "route" in data["run"] and data["run"]["route"] not in ROUTES:
            out.append(_p("run.route", "%s is not one of %s" % (data["run"]["route"],
                                                              ", ".join(ROUTES)),
                          "The route says where the runs go: this computer or the cluster."))
    if "settings" in data and _keys_problems(data["settings"], "settings",
                                             tuple(SETTINGS_DEFAULT), out):
        for k, v in sorted(data["settings"].items(), key=lambda kv: str(kv[0])):
            if k in SETTINGS_DEFAULT:
                r = _setting_reason(k, v)
                if r:
                    out.append(_p("settings." + k, r, "A tool-wide setting (U3)."))
    if "summary" in data and (not isinstance(data["summary"], dict)
                              or not _is_plain_json(data["summary"])):
        out.append(_p("summary", "not a JSON object", "Reserved for the summary (block 94)."))
    if "export" in data:
        e = data["export"]
        if not isinstance(e, dict) or not _is_plain_json(e):
            out.append(_p("export", "not a JSON object", "Reserved for the exports (block 94)."))
        elif not isinstance(e.get("sets"), list):
            out.append(_p("export.sets", "not a list", "The export sets are a JSON list."))
    if "created_utc" in data and not (isinstance(data["created_utc"], str)
                                      and CREATED_RE.fullmatch(data["created_utc"])):
        out.append(_p("created_utc", "not YYYY-MM-DDTHH:MM:SSZ",
                      "The creation time is written in UTC."))
    if "sbitool_version" in data and not isinstance(data["sbitool_version"], str):
        out.append(_p("sbitool_version", "not a string", "The version that wrote the file."))
    return out


def _setting_reason(k, v):
    if k == "layer" and v not in LAYERS:
        return "%s is not one of %s" % (v, ", ".join(LAYERS))
    if k == "palette" and v not in PALETTES:
        return "%s is not one of %s" % (v, ", ".join(PALETTES))
    if k in ("explanations", "motion") and not isinstance(v, bool):
        return "must be true or false"
    return None


# ---------------------------------------------------------------- the file

def _dumps(data):
    return json.dumps(data, ensure_ascii=True, sort_keys=True, indent=1, allow_nan=False) + "\n"


def _file_mode():
    """0o666 less the process's umask (the mode open() would give a new file;
    mkstemp's is 0o600)."""
    um = os.umask(0)
    os.umask(um)
    return 0o666 & ~um


def _write_atomic(folder, data):
    """Write `data` as the project file of `folder`: a temporary file in the
    folder, then os.replace."""
    text = _dumps(data)
    fd, tmp = tempfile.mkstemp(prefix="." + PROJECT_FILE + ".", suffix=".tmp", dir=folder)
    try:
        os.chmod(tmp, _file_mode())
        with io.open(fd, "w", encoding="ascii", newline="\n") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, os.path.join(folder, PROJECT_FILE))
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)      # our own temporary file only
        raise


def _read_json(path, name, word):
    """The JSON value of a file, or ProjectRefused naming it."""
    try:
        with io.open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as exc:
        raise ProjectRefused(name, "%s: not a readable JSON file" % word,
                             " ".join(str(exc).split()), key=word)


def _now_utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _new_data(name, base=None):
    d = {"schema": PROJECT_SCHEMA, "project": {"name": name},
         "data": {"recordings": [], "simulations": [], "model": None},
         "run": {"route": "local"}, "settings": dict(SETTINGS_DEFAULT),
         "summary": {}, "export": {"sets": []},
         "created_utc": _now_utc(), "sbitool_version": __version__}
    if base is not None:
        for k in ("data", "run", "settings", "summary", "export"):
            d[k] = copy.deepcopy(base[k])
    return d


# ---------------------------------------------------------------- create / open

def create(parent, name, from_file=None):
    """Create the project `<parent>/<name>/`: the folder (or an existing EMPTY
    one), the seven FOLDERS (empty) and project.json; nothing else, nowhere
    else. With `from_file` (an absolute path of a project file) its data,
    run, settings, summary and export are copied and the new name is taken.

    Checks in this order, the first failing one raised as ProjectRefused
    (name "New project"), all of them in `exc.problems` with key "from_file",
    "name", "parent" or "folder" (the file's own problems keep their dotted
    keys): the project file; the name; the parent (absolute, existing, a
    folder; the parent is never created); the folder (absent or empty)."""
    T = "New project"
    probs, base = [], None
    if from_file is not None:
        r = _path_reason(from_file)
        if r:
            probs.append(problem(T, "Project file: " + r, "Give the absolute path of a project "
                                 "file to start from.", key="from_file"))
        elif not from_file.strip().endswith(".json"):
            probs.append(problem(T, "Project file: not a .json file", "A project file is a "
                                 ".json file.", key="from_file"))
        else:
            fp = _local(from_file)
            if fp is None or not os.path.isfile(fp):
                probs.append(problem(T, "Project file: %s does not exist" % _shown(from_file),
                                     "Give the path of an existing project file.",
                                     key="from_file"))
            else:
                try:
                    base = _read_json(fp, T, "Project file")
                except ProjectRefused as exc:
                    probs.append(exc.as_problem())
                else:
                    vp = validate(base)
                    if vp:
                        probs.append(problem(T, "Project file: " + vp[0]["line"],
                                             "The project file to start from is not valid "
                                             "(%d problem(s))." % len(vp), key="from_file"))
                        probs.extend(vp)
                        base = None
    rn = _name_reason(name)
    if rn:
        probs.append(problem(T, "Name: " + rn, "The project's name is the name of its folder.",
                             key="name"))
    rp = _path_reason(parent)
    pdir = None
    if rp:
        probs.append(problem(T, "Path: " + rp, "Give the absolute path of the folder that "
                             "will hold the project.", key="parent"))
    else:
        pdir = _local(parent)
        if pdir is None or not os.path.exists(pdir):
            probs.append(problem(T, "Path: %s does not exist" % _shown(parent),
                                 "The tool does not create the parent folder: it writes only "
                                 "inside the project's folder.", key="parent"))
            pdir = None
        elif not os.path.isdir(pdir):
            probs.append(problem(T, "Path: %s is not a folder" % _shown(parent),
                                 "The project is created inside a folder.", key="parent"))
            pdir = None
    folder = None
    if not rn and pdir is not None:
        folder = os.path.join(pdir, name)
        if os.path.lexists(folder) and (not os.path.isdir(folder) or os.listdir(folder)):
            shown = _shown(parent)
            probs.append(problem(T, "Folder: %s/%s/ exists and is not empty"
                                 % ("" if shown == "/" else shown, name),
                                 "Choose another name, or an empty folder.", key="folder"))
            folder = None
    if probs:
        first = probs[0]
        raise ProjectRefused(T, first["line"], first["what"], key=first["key"], problems=probs)
    data = _new_data(name, base)
    made = []
    try:
        if not os.path.isdir(folder):
            os.mkdir(folder)
            made.append(folder)
        for sub in FOLDERS:
            p = os.path.join(folder, sub)
            os.mkdir(p)
            made.append(p)
        _write_atomic(folder, data)
    except OSError as exc:
        for p in reversed(made):        # only what this call created, all empty
            try:
                os.rmdir(p)
            except OSError:
                pass
        raise ProjectRefused(T, "Folder: %s cannot be written" % folder,
                             " ".join(str(exc).split()), key="folder")
    return Project(folder)


def open(path):    # noqa: A001  (the API's name; the module uses io.open for files)
    """The project whose folder is `path` (absolute). Refusals (name "Open a
    project"): "Folder: empty", "Folder: not an absolute path", "Folder: <p>
    does not exist", "Folder: <p> is not a folder", "Folder: no project.json in
    <p>/", and a file that is not valid: "project.json: <first problem's line>"
    with every problem in exc.problems. Opening writes nothing."""
    T = "Open a project"
    r = _path_reason(path)
    if r:
        raise ProjectRefused(T, "Folder: " + r, "Give the absolute path of a project's folder.",
                             key="folder")
    folder = _local(path)
    if folder is None or not os.path.exists(folder):
        raise ProjectRefused(T, "Folder: %s does not exist" % _shown(path),
                             "Give the path of an existing project's folder.", key="folder")
    if not os.path.isdir(folder):
        raise ProjectRefused(T, "Folder: %s is not a folder" % _shown(path),
                             "A project is a folder holding %s." % PROJECT_FILE, key="folder")
    return Project(folder)


def _load(folder):
    """The project file's value of `folder`, validated (ProjectRefused, name
    "Open a project", otherwise)."""
    T = "Open a project"
    f = os.path.join(folder, PROJECT_FILE)
    if not os.path.isfile(f):
        raise ProjectRefused(T, "Folder: no %s in %s/" % (PROJECT_FILE, folder.rstrip("/")),
                             "A project's folder holds its project file.", key="folder")
    data = _read_json(f, T, PROJECT_FILE)
    vp = validate(data)
    if vp:
        raise ProjectRefused(T, "%s: %s" % (PROJECT_FILE, vp[0]["line"]),
                             "The project file is not valid (%d problem(s))." % len(vp),
                             key=vp[0]["key"], problems=vp)
    return data


# ---------------------------------------------------------------- listing

def _list_source(src, project_folder):
    """(entries, problem) of a recordings source: block 58's listing, entries
    lying inside the project's folder dropped; on any failure of the listing
    ([], its one-line reason)."""
    try:
        es = listing.list_recordings(src["path"], src["adapter"], src["pattern"],
                                     **src["options"])
    except Exception as exc:    # a listing failure is reported, never raised (V16.5)
        return [], " ".join(str(exc).split())
    return [e for e in es if not _inside(e["path"], project_folder)], None


def list_folders(path):
    """{"path": abs, "parent": abs|None, "entries": [{"name", "kind"}]}: the
    DIRECTORIES of `path` (names only, files not listed), sorted by name,
    hidden names (starting with ".") left out; kind "project" when it holds
    project.json, "empty" when it holds nothing, "files" otherwise (also when
    it cannot be read). Refusals (name "Folders"): "Folder: empty", "Folder:
    not an absolute path", "Folder: <p> does not exist", "Folder: <p> is not a
    folder"."""
    T = "Folders"
    r = _path_reason(path)
    if r:
        raise ProjectRefused(T, "Folder: " + r, "Give an absolute path.", key="folder")
    p = _local(path)
    if p is None or not os.path.exists(p):
        raise ProjectRefused(T, "Folder: %s does not exist" % _shown(path),
                             "Give the path of an existing folder.", key="folder")
    if not os.path.isdir(p):
        raise ProjectRefused(T, "Folder: %s is not a folder" % _shown(path),
                             "Only folders are listed.", key="folder")
    entries = []
    with os.scandir(p) as it:
        for e in it:
            if e.name.startswith("."):
                continue
            try:
                if not e.is_dir():
                    continue
            except OSError:
                continue
            d = os.path.join(p, e.name)
            try:
                if os.path.isfile(os.path.join(d, PROJECT_FILE)):
                    kind = "project"
                elif not os.listdir(d):
                    kind = "empty"
                else:
                    kind = "files"
            except OSError:
                kind = "files"
            entries.append({"name": e.name, "kind": kind})
    entries.sort(key=lambda x: x["name"])
    parent = os.path.dirname(p)
    return {"path": p, "parent": None if parent == p else parent, "entries": entries}


# ---------------------------------------------------------------- the project

class Project(object):
    """An open project: `name`, `folder` (absolute), `file` (its project.json).

    Every mutator re-reads the file, applies the change, validates the result
    and writes it atomically, so two Project objects on one folder never lose
    each other's edits except in a true race (no lock: fcntl is not
    portable)."""

    def __init__(self, folder):
        self.folder = os.path.abspath(folder)
        self.file = os.path.join(self.folder, PROJECT_FILE)
        self.name = _load(self.folder)["project"]["name"]

    def __repr__(self):
        return "Project(%r)" % self.folder

    # -- the file
    def _read(self):
        data = _load(self.folder)
        self.name = data["project"]["name"]
        return data

    def _save(self, data, title):
        vp = validate(data)
        if vp:
            raise ProjectRefused(title, vp[0]["line"], vp[0]["what"], key=vp[0]["key"],
                                 problems=vp)
        _write_atomic(self.folder, data)

    # -- describe
    def describe(self, list_sources=True):
        """The project as the front page shows it: {"schema", "name", "folder",
        "file", "sources": {"recordings": [{"label", "path", "adapter",
        "pattern", "options", "found", "n_recordings", "problem"}],
        "simulations": [{"label", "path", "found"}]}, "model": {"path",
        "found"}, "route", "settings", "tree": [[folder, what it holds], ...]}.
        `found`: the path exists now. A source whose listing fails is
        reported (n_recordings None, problem its one-line reason), never
        refused. list_sources=False runs no listing (n_recordings and problem
        None)."""
        data = self._read()
        recs = []
        for s in data["data"]["recordings"]:
            e = dict(copy.deepcopy(s), found=os.path.exists(s["path"]), n_recordings=None,
                     problem=None)
            if list_sources:
                es, prob = _list_source(s, self.folder)
                if prob is None:
                    e["n_recordings"] = len(es)
                else:
                    e["problem"] = prob
            recs.append(e)
        sims = [{"label": s["label"], "path": s["path"], "found": os.path.exists(s["path"])}
                for s in data["data"]["simulations"]]
        m = data["data"]["model"]
        return {"schema": data["schema"], "name": data["project"]["name"],
                "folder": self.folder, "file": self.file,
                "sources": {"recordings": recs, "simulations": sims},
                "model": {"path": m, "found": bool(m) and os.path.exists(m)},
                "route": data["run"]["route"], "settings": dict(data["settings"]),
                "tree": [[f, FOLDER_ROLES[f]] for f in FOLDERS]}

    # -- sources
    def _kind(self, kind, title):
        if kind not in KINDS:
            raise ProjectRefused(title, "Kind: %s is not one of %s" % (kind, ", ".join(KINDS)),
                                 "A source holds recordings or simulations.", key="kind")
        return kind

    @staticmethod
    def _labels(data, except_kind=None, except_index=None):
        out = set()
        for k in KINDS:
            for i, s in enumerate(data["data"][k]):
                if k == except_kind and i == except_index:
                    continue
                out.add(s["label"].lower())
        return out

    @staticmethod
    def _index(data, kind, label, title):
        for i, s in enumerate(data["data"][kind]):
            if s["label"] == label:
                return i
        raise ProjectRefused(title, 'Label: "%s" is not a %s source of this project'
                             % (label, _KIND_WORD[kind]), "Name a label of the list.",
                             key="label")

    def _label_reason(self, data, label, kind=None, index=None):
        r = _name_reason(label)
        if r:
            return "Label: " + r
        if label.lower() in self._labels(data, kind, index):
            return 'Label: "%s" is already used in this project' % label
        return None

    def add_source(self, kind, path, label=None, adapter=None, pattern=None, options=None):
        """Add a source; returns the stored entry ({"label", "path", "adapter",
        "pattern", "options"} for recordings, {"label", "path"} for
        simulations). Label default: the folder's base name. Refusals (name
        "Add a source"): kind; "Folder: empty", "Folder: not an absolute
        path", "Folder: <p> does not exist", "Folder: <p> is inside the
        project's folder"; the label rules; for recordings "Adapter: required
        for a recordings source (ptrain or spikeinterface)", an unknown
        adapter, options not a plain JSON object or holding an engine option,
        and a listing refusal as "Folder: <its one-line message>"; for
        simulations adapter, pattern and options must be None."""
        T = "Add a source"
        self._kind(kind, T)
        r = _path_reason(path)
        if r:
            raise ProjectRefused(T, "Folder: " + r, "Give the absolute path of the source.",
                                 key="path")
        p = _local(path)
        if p is None or not os.path.exists(p):
            raise ProjectRefused(T, "Folder: %s does not exist" % _shown(path),
                                 "A source is added only when it exists (it is read where "
                                 "it is, never copied).", key="path")
        if _inside(p, self.folder):
            raise ProjectRefused(T, "Folder: %s is inside the project's folder" % _shown(path),
                                 "A source lies outside the project: the project's folder holds "
                                 "only what the tool generates.", key="path")
        if label is None:
            label = default_label(p)
        data = self._read()
        lr = self._label_reason(data, label)
        if lr:
            raise ProjectRefused(T, lr, "A label names the source everywhere in the project; "
                                 "it is a folder name, unique ignoring case.", key="label")
        if kind == "simulations":
            if adapter is not None or pattern is not None or options is not None:
                raise ProjectRefused(T, "Adapter: not used by a simulations source",
                                     "Only a recordings source has an adapter, a pattern and "
                                     "options.", key="adapter")
            src = {"label": label, "path": p}
        else:
            if adapter is None:
                raise ProjectRefused(T, "Adapter: required for a recordings source (ptrain or "
                                     "spikeinterface)", "The format of the recordings is never "
                                     "guessed.", key="adapter")
            if adapter not in ADAPTERS:
                raise ProjectRefused(T, "Adapter: %s is not one of %s"
                                     % (adapter, ", ".join(ADAPTERS)),
                                     "The format of the recordings is never guessed.",
                                     key="adapter")
            options = {} if options is None else options
            if not isinstance(options, dict) or not _is_plain_json(options):
                raise ProjectRefused(T, "Options: not a plain JSON object",
                                     "The adapter's options are written in the project file.",
                                     key="options")
            bad = [k for k in ENGINE_OPTIONS if k in options]
            if bad:
                raise ProjectRefused(T, "Options: %s is an engine option, not an adapter option"
                                     % bad[0], "The options of a source are the adapter's.",
                                     key="options")
            src = {"label": label, "path": p, "adapter": adapter, "pattern": pattern,
                   "options": copy.deepcopy(options)}
            try:
                listing.list_recordings(p, adapter, pattern, **src["options"])
            except Exception as exc:    # the listing's refusal, passed on as the frame words it
                raise ProjectRefused(T, "Folder: " + " ".join(str(exc).split()),
                                     "The folder cannot be listed with this adapter.",
                                     key="path")
        data["data"][kind].append(src)
        self._save(data, T)
        return copy.deepcopy(src)

    def rename_source(self, kind, old, new):
        """Rename a source's label. Label rules as add_source; a refusal reads
        "<problem>: refused, the label stays \\"<old>\\"". Every generated
        folder at a label position named `old` is renamed `new` (os.rename);
        refused when `new` exists at one of them: "Label: \\"<new>\\" has
        generated files in this project (<path>)". Returns the stored entry."""
        T = "Rename a source"
        self._kind(kind, T)
        data = self._read()
        i = self._index(data, kind, old, T)
        if new == old:
            return copy.deepcopy(data["data"][kind][i])
        lr = self._label_reason(data, new, kind, i)
        if lr:
            raise ProjectRefused(T, '%s: refused, the label stays "%s"' % (lr, old),
                                 "A label is a folder name, unique ignoring case.", key="label")
        moves = []
        for d in self.label_dirs(old):
            dst = os.path.join(os.path.dirname(d), new)
            if os.path.lexists(dst) and not (os.path.exists(dst) and os.path.samefile(d, dst)):
                raise ProjectRefused(T, 'Label: "%s" has generated files in this project (%s)'
                                     % (new, dst), "Rename or move that folder first: the tool "
                                     "deletes nothing.", key="label")
            moves.append((d, dst))
        done = []
        levels = False      # config/hierarchy.json rewritten (a user level naming the label)
        lists = None        # config/sbitool.json as it was, when a recording's lists moved
        try:
            for a, b in moves:
                os.rename(a, b)
                done.append((a, b))
            if kind == "recordings":
                from sbitool import nodes       # here: nodes imports this module
                levels = nodes.rename_label(self, old, new)
                from sbitool import toolconfig
                lists = toolconfig.rename_label(self, old, new)     # the exclusions (block E1)
                from sbitool import exporting   # here: exporting imports this module
                exporting.rename_label_in(data, old, new)   # the Summary's and the sets' batches
            data["data"][kind][i]["label"] = new
            self._save(data, T)
        except BaseException:
            if levels:
                nodes.rename_label(self, new, old)
            if lists is not None:
                toolconfig.write(self, lists)
            for a, b in reversed(done):
                os.rename(b, a)
            raise
        return copy.deepcopy(data["data"][kind][i])

    def remove_source(self, kind, label):
        """Remove the entry only; generated files are KEPT (nothing is deleted
        without the user); re-adding the label finds them."""
        T = "Remove a source"
        self._kind(kind, T)
        data = self._read()
        i = self._index(data, kind, label, T)
        del data["data"][kind][i]
        self._save(data, T)

    def move_source(self, kind, label, index):
        """Move the entry to position `index` (0-based, clipped to the list)."""
        T = "Move a source"
        self._kind(kind, T)
        if isinstance(index, bool) or not isinstance(index, int):
            raise ProjectRefused(T, "Position: %r is not an integer" % (index,),
                                 "A position in the list counts from 0.", key="index")
        data = self._read()
        i = self._index(data, kind, label, T)
        lst = data["data"][kind]
        src = lst.pop(i)
        lst.insert(min(max(index, 0), len(lst)), src)
        self._save(data, T)

    # -- model, route, settings, sections
    def set_model(self, path):
        """The model's bundle (an absolute path ending in BUNDLE_EXTENSION),
        or None. A missing file is accepted (reported found False); the bundle
        is not opened here."""
        T = "Model"
        if path is not None:
            r = _path_reason(path)
            if r:
                raise ProjectRefused(T, "Model: " + r, "Give the absolute path of the model's "
                                     "bundle.", key="model")
            if not path.strip().endswith(BUNDLE_EXTENSION):
                raise ProjectRefused(T, "Model: not a %s file" % BUNDLE_EXTENSION,
                                     "The model is a bundle written by the tool.", key="model")
            p = _local(path)
            path = p if p is not None else path.strip()
        data = self._read()
        data["data"]["model"] = path
        self._save(data, T)

    def set_route(self, route):
        """"local" or "hpc" (ROUTES)."""
        T = "Route"
        if route not in ROUTES:
            raise ProjectRefused(T, "Route: %s is not one of %s" % (route, ", ".join(ROUTES)),
                                 "The runs go to this computer or to the cluster.", key="route")
        data = self._read()
        data["run"]["route"] = route
        self._save(data, T)

    def settings(self):
        """The tool-wide settings {"layer", "explanations", "motion",
        "palette"} (U3: one setting for the whole tool, saved with the
        project)."""
        return dict(self._read()["settings"])

    def set_settings(self, changes):
        """Change some of the four settings; returns the settings now.
        Refusals (name "Settings"): an unknown key, a value outside LAYERS or
        PALETTES, explanations or motion not a bool."""
        T = "Settings"
        if not isinstance(changes, dict):
            raise ProjectRefused(T, "Settings: not a dict of changes",
                                 "Give the settings to change and their values.", key="settings")
        for k in sorted(changes, key=str):
            if k not in SETTINGS_DEFAULT:
                raise ProjectRefused(T, "Settings: %s is not a setting (%s)"
                                     % (k, ", ".join(SETTINGS_DEFAULT)),
                                     "The tool has four settings.", key="settings")
            r = _setting_reason(k, changes[k])
            if r:
                raise ProjectRefused(T, "%s: %s" % (k.capitalize(), r),
                                     "A tool-wide setting (U3).", key="settings." + k)
        data = self._read()
        data["settings"].update(changes)
        self._save(data, T)
        return dict(data["settings"])

    def _section_name(self, name, title):
        if name not in SECTIONS:
            raise ProjectRefused(title, "Section: %s is not one of %s"
                                 % (name, ", ".join(SECTIONS)),
                                 "Only the summary and the export sections are kept here.",
                                 key="section")

    def section(self, name):
        """A copy of the "summary" or "export" section (block 94 owns their
        meaning)."""
        self._section_name(name, "Section")
        return copy.deepcopy(self._read()[name])

    def set_section(self, name, value):
        """Replace the "summary" or "export" section; only "a JSON object"
        (and for export, "sets" a list) is checked here."""
        T = "Section"
        self._section_name(name, T)
        data = self._read()
        data[name] = copy.deepcopy(value)
        self._save(data, T)

    # -- recordings
    def recordings(self, label=None):
        """For each recordings source in order (or the one labelled `label`;
        an unknown label refused), block 58's listing; each entry the
        listing's dict plus "label" and "subject" = subject(label, name).
        Entries inside the project's folder are dropped; a source whose
        listing fails contributes nothing (its reason is in describe)."""
        T = "Recordings"
        data = self._read()
        srcs = data["data"]["recordings"]
        if label is not None:
            srcs = [srcs[self._index(data, "recordings", label, T)]]
        out = []
        for s in srcs:
            es, _ = _list_source(s, self.folder)
            for e in es:
                e = dict(e, label=s["label"], subject=subject(s["label"], e["name"]))
                out.append(e)
        return out

    # -- write paths
    def path_for(self, folder, *parts, parents=False):
        """The absolute path <project>/<folder>/<part>/... : `folder` in
        FOLDERS; each part a non-empty string, not "." or "..", without "/",
        "\\" or NUL, not absolute (nor a drive); the result must lie inside
        the project's folder after os.path.realpath (a symbolic link leading
        out is refused). parents=True creates the directories above the
        returned path, never the last part. THE way every block obtains a
        write path."""
        T = "Write path"
        if folder not in FOLDERS:
            raise ProjectRefused(T, "Folder: %s is not one of %s" % (folder, ", ".join(FOLDERS)),
                                 "The tool writes only in the project's folders.", key="folder")
        for p in parts:
            if (not isinstance(p, str) or not p or p in (".", "..")
                    or any(c in p for c in ("/", "\\", "\0"))
                    or os.path.isabs(p) or ntpath.splitdrive(p)[0]):
                raise ProjectRefused(T, "Path part: %s is not a single folder or file name"
                                     % (p,), "A write path is built one name at a time "
                                     "inside the project.", key="path")
        out = os.path.join(self.folder, folder, *parts)
        if not _inside(out, self.folder):
            raise ProjectRefused(T, "Path: %s leads outside the project's folder" % out,
                                 "A symbolic link inside the project points elsewhere; the "
                                 "tool writes only inside the project.", key="path")
        if parents:
            os.makedirs(os.path.dirname(out), exist_ok=True)
        return out

    def label_dirs(self, label):
        """The existing generated folders at the label positions of `label`:
        processed/<label>, analysis/<label>, results/<layout>/<label>
        (results/nodes is left out: its folders are node ids)."""
        r = _name_reason(label)
        if r:
            raise ProjectRefused("Label", "Label: " + r, "A label is a folder name.",
                                 key="label")
        cands = [os.path.join(self.folder, pos, label) for pos in LABEL_POSITIONS]
        res = os.path.join(self.folder, RESULTS_FOLDER)
        if os.path.isdir(res):
            for layout in sorted(os.listdir(res)):
                if layout == NODES_FOLDER:      # results/nodes/<id>: node records, not a label
                    continue
                if os.path.isdir(os.path.join(res, layout)):
                    cands.append(os.path.join(res, layout, label))
        return [c for c in cands if os.path.isdir(c)]
