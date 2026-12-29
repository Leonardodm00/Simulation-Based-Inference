"""Block 82: result records, staleness, the store inside the project
(specs/SPEC.md block 82; D-207, D-242 (4), D-280 Q13 (a), Q14 (a), Q15 (a));
the records of a node (block 84a: "Blocks 84, 85, 89, section 0", 0.2 (a)).

A step's result is a pair of FILES in its record folder `<dir>`:

    <dir>/<step>.npz    its arrays (numpy.savez, no object array), optional
    <dir>/<step>.json   its record: the values it was computed with

whatever the route that computed it (this computer or the cluster). Whether a
step is "done" or "stale" is decided from what the record holds (the
parameters as at the step's start, the checksums of its inputs, the digests
of the records of the steps it needs), so results computed on the cluster and
copied back are judged by the same rule (`load_folder`).

Where a record lives (`record_dir`; the V16.5 tree, ruling O10), every path
obtained through the project's `path_for` (block 80):

    processing, dynamics     <project>/analysis/<label>/<name>/<layout>/
    posteriors, embeddings   <project>/results/<layout>/<label>/<name>/
    posteriors of a node     <project>/results/nodes/<id>/
    diagnostics              <project>/results/diagnostics/model/

with the subject "<label>/<name>" (a recording's identity, D-242 (2)); the
label always sits at one of block 80's label positions, so that renaming a
source keeps its records reachable. A NODE is a set of windows, of one or of
several recordings; its subject is "node:<id>", <id> its 16 lowercase
hexadecimal digits (block 89 computes them from the windows, so that they do
not change with a label), accepted by the layout "posteriors" only. A
record's subject is taken from its PATH when read.

Notation used below
    record      the JSON object of <step>.json (keys in RECORD_KEYS)
    digest(R)   sha256 hex (64 lowercase hex characters) of the BYTES of the
                JSON file of record R, as on disk
    canon(v)    cache.canonical_json(v): json.dumps(v, sort_keys=True,
                separators=(",", ":"), allow_nan=False), block 58's form
    "<layout>:<step>"   the name of a needed step in a record's "needs"

The staleness rule (kit README "Staleness", on the file's values):
    (1) no record, or a damaged one                      -> not_run
    (2) a key k of params_now with canon(params_now[k]) != canon(record
        params[k]), or k absent from the record, unless
        canon(params_now[k]) is the empty list           -> stale
        (a list-valued setting that is empty asks for nothing: a record
        made before the key existed was computed as with the empty list.
        The convention this makes: a setting added to a step after records
        exist must be list-valued, with the empty list as "no effect"; the
        absence of any other from a record stays a cause; block E1)
    (3) a name n of inputs_now with inputs_now[n] != record inputs[n], or n
        absent from the record                           -> stale
    (4) a needed step N that is not_run or stale (recursively), or with
        digest(N now) != record needs["<layout>:<step>"] (absent too)
                                                         -> stale
    otherwise done. A different `software` is not a cause (ruling O11).

Pure ASCII, LF only.
"""

import hashlib
import json
import os
import platform
import re
import sys
import tempfile

import numpy as np

from sbitool import cache
from sbitool.problems import Refusal
from sbitool.recordings.listing import _stat_source

RECORD_SCHEMA = "sbitool_result/1"
LAYOUTS = ("processing", "dynamics", "diagnostics", "posteriors", "embeddings")
ROUTES = ("local", "hpc")
STATES = ("not_run", "done", "stale")
RESERVED_INPUTS = ("source", "model")     # plus "sim:<label>" (a simulations source)
SIM_PREFIX = "sim:"
MODEL_SUBJECT = "model"                   # the folder of the per-model records

# the layouts whose records live per recording under analysis/<label>/<name>/<layout>/
ANALYSIS_LAYOUTS = ("processing", "dynamics")
# the layouts whose records live per recording under results/<layout>/<label>/<name>/
RESULTS_LAYOUTS = ("posteriors", "embeddings")
MODEL_LAYOUTS = ("diagnostics",)
# the layouts that also hold records of a node, subject "node:<id>", under results/nodes/<id>/
NODE_LAYOUTS = ("posteriors",)
NODE_PREFIX = "node:"
NODES_FOLDER = "nodes"
# a node record's input "draws:<first 12 hex digits of a recording's source digest>" is the
# npz sha256 of that recording's record of this (layout, step)
DRAWS_PREFIX = "draws:"
DRAWS_RECORD = ("posteriors", "draws")

RECORD_KEYS = ("schema", "layout", "subject", "step", "params", "inputs", "needs", "route",
               "timing", "software", "summary", "outputs")
TIMING_KEYS = ("started_utc", "finished_utc", "elapsed_s")
OUTPUT_KEYS = ("npz", "npz_sha256", "arrays", "files")
SOFTWARE_ALWAYS = ("python", "numpy", "scipy", "sbitool")
# reported only when the program has already imported them (never imported here)
SOFTWARE_IF_IMPORTED = (("torch", "torch"), ("sbi", "sbi"), ("sklearn", "sklearn"),
                        ("spikeinterface", "spikeinterface"))
DIGEST_MEMO = ".digests.json"              # <project>/results/.digests.json
DIGEST_MEMO_SCHEMA = "sbitool_digests/1"
HASH_CHUNK_BYTES = 1 << 20
SHORT_HEX = 12                             # digits of a digest quoted in a refusal

_HEX_RE = re.compile(r"[0-9a-f]{64}")
_NODE_ID_RE = re.compile(r"[0-9a-f]{16}")
_DRAWS_INPUT_RE = re.compile(re.escape(DRAWS_PREFIX) + r"([0-9a-f]{12})")
_UTC_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
# Custom: a step's name is a single file name usable in "<layout>:<step>" (no ":")
_STEP_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_-]*")
_RESERVED_ARRAYS = ("file", "allow_pickle")   # numpy.savez's own arguments (block 58)
_NAME = "Results"


class ResultsRefused(Refusal):
    """Arguments or a folder the results store refuses (block 82)."""


def _refuse(line, what, key=None, name=_NAME):
    raise ResultsRefused(name, line, what, key=key)


# ------------------------------------------------------------------ checks

def _canon(value, where):
    """canon(value) (block 58's canonical JSON); ResultsRefused when not plain."""
    try:
        return cache.canonical_json(value, where)
    except cache.CacheError as exc:
        _refuse("%s: not plain JSON" % where, str(exc), key=where)


def _check_layout(layout):
    if layout not in LAYOUTS:
        _refuse("Layout: %r is not one of %s" % (layout, ", ".join(LAYOUTS)),
                "a record belongs to one of the five layouts", key="layout")


def _check_step(step):
    if not isinstance(step, str) or _STEP_RE.fullmatch(step) is None:
        _refuse("Step: %r is not a step's name" % (step,),
                "a step's name is letters, digits, '_' and '-', not starting with '-'",
                key="step")


def _split_subject(subject):
    """(label, name) of "<label>/<name>" (block 80's subject); refused otherwise."""
    if isinstance(subject, str):
        parts = subject.split("/")
        if len(parts) == 2 and all(p and p not in (".", "..") for p in parts):
            return parts[0], parts[1]
    _refuse("Subject: %r is not \"<label>/<name>\"" % (subject,),
            "a per-recording record's subject is a source's label and a recording's name",
            key="subject")


def _node_id(layout, subject):
    """The <id> of a node's subject "node:<id>" in a layout of NODE_LAYOUTS;
    None when the subject is not of that form (no "node:" at its start, or a
    "/" in it: a recording's); refused when <id> is not 16 lowercase
    hexadecimal digits."""
    if layout not in NODE_LAYOUTS or not isinstance(subject, str) \
            or not subject.startswith(NODE_PREFIX) or "/" in subject:
        return None
    nid = subject[len(NODE_PREFIX):]
    if _NODE_ID_RE.fullmatch(nid) is None:
        _refuse("Subject: %r is not \"node:<id>\"" % (subject,),
                "a node's id is 16 lowercase hexadecimal digits", key="subject")
    return nid


def _check_subject(layout, subject):
    """None (per model), (NODES_FOLDER, id) (a node) or (label, name);
    ResultsRefused for a subject the layout does not take."""
    if layout in MODEL_LAYOUTS:
        if subject is not None:
            _refuse("Subject: %s records are per model" % layout,
                    "the subject of a %s record is None, got %r" % (layout, subject),
                    key="subject")
        return None
    if subject is None:
        _refuse("Subject: %s records are per recording" % layout,
                "the subject of a %s record is \"<label>/<name>\", got None" % layout,
                key="subject")
    nid = _node_id(layout, subject)
    return (NODES_FOLDER, nid) if nid is not None else _split_subject(subject)


def _check_hex(value, where):
    if not isinstance(value, str) or _HEX_RE.fullmatch(value) is None:
        _refuse("%s: not a sha256 digest" % where,
                "a digest is 64 lowercase hexadecimal characters, got %r" % (value,), key=where)


def _check_digest_map(d, where):
    if type(d) is not dict:
        _refuse("%s: not an object" % where, "expected {name: sha256 hex}, got %r" % (d,),
                key=where)
    for k, v in d.items():
        if not isinstance(k, str) or not k:
            _refuse("%s: a name is empty or not a string" % where, "got %r" % (k,), key=where)
        _check_hex(v, "%s[%s]" % (where, k))


def _need_name(layout, step):
    return "%s:%s" % (layout, step)


def _parse_need_name(n):
    """(layout, step) of "<layout>:<step>", or None."""
    if not isinstance(n, str) or n.count(":") != 1:
        return None
    layout, step = n.split(":")
    if layout not in LAYOUTS or _STEP_RE.fullmatch(step) is None:
        return None
    return layout, step


def _check_timing(timing):
    if type(timing) is not dict or set(timing) != set(TIMING_KEYS):
        _refuse("Timing: not {%s}" % ", ".join(TIMING_KEYS),
                "got %r" % (timing,), key="timing")
    for k in ("started_utc", "finished_utc"):
        if not isinstance(timing[k], str) or _UTC_RE.fullmatch(timing[k]) is None:
            _refuse("Timing: %s is not YYYY-MM-DDTHH:MM:SSZ" % k, "got %r" % (timing[k],),
                    key="timing." + k)
    e = timing["elapsed_s"]
    if type(e) not in (int, float) or not np.isfinite(e) or e < 0:
        _refuse("Timing: elapsed_s is not a finite number >= 0", "got %r" % (e,),
                key="timing.elapsed_s")


def _check_arrays(arrays):
    """Block 58's name and content rules (cache.Cache.save), restated."""
    if arrays is None:
        return {}
    if type(arrays) is not dict:
        _refuse("Arrays: not a dict", "expected {name: numpy.ndarray}, got %s"
                % type(arrays).__name__, key="arrays")
    for name, a in arrays.items():
        if not isinstance(name, str) or not name or name in _RESERVED_ARRAYS:
            _refuse("Arrays: the name %r is refused" % (name,),
                    "a non-empty string other than %s" % ", ".join(_RESERVED_ARRAYS),
                    key="arrays")
        if not isinstance(a, np.ndarray):
            _refuse("Arrays: %s is not a numpy.ndarray" % name,
                    "got %s" % type(a).__name__, key="arrays." + name)
        if a.dtype.hasobject:
            _refuse("Arrays: %s holds objects" % name,
                    "dtype %s: an array of objects is never pickled" % a.dtype,
                    key="arrays." + name)
        if a.nbytes > cache.MAX_ARRAY_BYTES:
            _refuse("Arrays: %s is too large" % name,
                    "%d bytes, above MAX_ARRAY_BYTES = %d (raw voltage is never saved)"
                    % (a.nbytes, cache.MAX_ARRAY_BYTES), key="arrays." + name)
    return arrays


# ------------------------------------------------------------------ places

def _dir_parts(layout, subject):
    """(folder, parts) of a record folder: project.path_for(folder, *parts)."""
    _check_layout(layout)
    ln = _check_subject(layout, subject)
    if _node_id(layout, subject) is not None:
        return "results", ln
    if layout in ANALYSIS_LAYOUTS:
        return "analysis", (ln[0], ln[1], layout)
    if layout in RESULTS_LAYOUTS:
        return "results", (layout, ln[0], ln[1])
    return "results", (layout, MODEL_SUBJECT)


def record_dir(project, layout, subject):
    """The absolute path of the record folder of (layout, subject), through
    `project.path_for` (nothing is created)."""
    folder, parts = _dir_parts(layout, subject)
    return project.path_for(folder, *parts)


def _file(project, layout, subject, step, ext, parents=False):
    _check_step(step)
    folder, parts = _dir_parts(layout, subject)
    return project.path_for(folder, *(parts + (step + ext,)), parents=parents)


def _iter_record_files(root_analysis, root_results, layout=None):
    """(layout, subject, step, json path) for every *.json at a record's place
    under the two roots (an existing project's or a copied folder's). The
    records of nodes come after every recording's record of their layout."""
    out = []

    def listdir(p):
        try:
            return sorted(n for n in os.listdir(p) if not n.startswith("."))
        except OSError:
            return []

    def steps(d, lay, subj):
        for fn in listdir(d):
            p = os.path.join(d, fn)
            if fn.endswith(".json") and os.path.isfile(p):
                st = fn[:-len(".json")]
                if _STEP_RE.fullmatch(st) is not None:
                    out.append((lay, subj, st, p))

    layouts = LAYOUTS if layout is None else (layout,)
    for lay in layouts:
        if lay in ANALYSIS_LAYOUTS:
            for label in listdir(root_analysis):
                for name in listdir(os.path.join(root_analysis, label)):
                    d = os.path.join(root_analysis, label, name, lay)
                    if os.path.isdir(d):
                        steps(d, lay, "%s/%s" % (label, name))
        elif lay in RESULTS_LAYOUTS:
            for label in listdir(os.path.join(root_results, lay)):
                for name in listdir(os.path.join(root_results, lay, label)):
                    d = os.path.join(root_results, lay, label, name)
                    if os.path.isdir(d):
                        steps(d, lay, "%s/%s" % (label, name))
            if lay in NODE_LAYOUTS:
                for nid in listdir(os.path.join(root_results, NODES_FOLDER)):
                    d = os.path.join(root_results, NODES_FOLDER, nid)
                    if _NODE_ID_RE.fullmatch(nid) is not None and os.path.isdir(d):
                        steps(d, lay, NODE_PREFIX + nid)
        else:
            d = os.path.join(root_results, lay, MODEL_SUBJECT)
            if os.path.isdir(d):
                steps(d, lay, None)
    return out


# ------------------------------------------------------------------ digests

def digest_file(path):
    """sha256 hex of the bytes of the file at `path` (read in chunks)."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(HASH_CHUNK_BYTES), b""):
            h.update(chunk)
    return h.hexdigest()


def _digest_tree(path):
    """Custom: sha256 of the lines "<relative POSIX path>\\0<sha256 of the
    file>\\n" (UTF-8) over every regular file below `path`, in sorted
    relative-path order (the walk of listing._stat_source: os.walk, files
    accepted by os.path.isfile). Independent of the folder's own path, of
    mtimes and of the machine."""
    rels = []
    for dirpath, dirnames, filenames in os.walk(path):
        dirnames.sort()
        for fn in filenames:
            p = os.path.join(dirpath, fn)
            if os.path.isfile(p):
                rels.append(os.path.relpath(p, path).replace(os.sep, "/"))
    h = hashlib.sha256()
    for rel in sorted(rels):
        h.update(rel.encode("utf-8") + b"\0"
                 + digest_file(os.path.join(path, *rel.split("/"))).encode("ascii") + b"\n")
    return h.hexdigest()


def _hash_source(path):
    return _digest_tree(path) if os.path.isdir(path) else digest_file(path)


def _read_memo(memo):
    try:
        with open(memo, "rb") as f:
            m = json.loads(f.read().decode("utf-8"))
        if type(m) is dict and m.get("schema") == DIGEST_MEMO_SCHEMA \
                and type(m.get("entries")) is dict:
            return m["entries"]
    except Exception:   # an absent or damaged memo is an empty one
        pass
    return {}


def _write_atomic(final, data):
    """bytes `data` into a temporary file of final's folder, then os.replace."""
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=".part", dir=os.path.dirname(final))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, final)
    except BaseException:
        try:
            os.remove(tmp)
        except FileNotFoundError:
            pass
        raise


def digest_source(project, path):
    """sha256 hex of a recording at `path`: a file's bytes, or for a folder
    (a ptrain recording) `_digest_tree`. The same content gives the same
    digest on any machine at any path. Memoised in <project>/results/
    .digests.json keyed by the absolute path with (size_bytes, mtime_ns) as
    listing._stat_source computes them: the content is hashed again only when
    those change. ResultsRefused when `path` cannot be read."""
    if not isinstance(path, str) or not path:
        _refuse("Source: not a path", "got %r" % (path,), key="source")
    ap = os.path.abspath(path)
    try:
        size, mtime = _stat_source(ap)
    except OSError as exc:
        _refuse("Source: %s cannot be read" % ap, str(exc), key="source")
    memo = project.path_for("results", DIGEST_MEMO, parents=True)
    entries = _read_memo(memo)
    e = entries.get(ap)
    if type(e) is dict and e.get("size_bytes") == size and e.get("mtime_ns") == mtime \
            and isinstance(e.get("sha256"), str) and _HEX_RE.fullmatch(e["sha256"]):
        return e["sha256"]
    try:
        d = _hash_source(ap)
    except OSError as exc:
        _refuse("Source: %s cannot be read" % ap, str(exc), key="source")
    entries = _read_memo(memo)          # merge with what another call wrote meanwhile
    entries[ap] = {"size_bytes": size, "mtime_ns": mtime, "sha256": d}
    text = json.dumps({"schema": DIGEST_MEMO_SCHEMA, "entries": entries}, sort_keys=True,
                      indent=1, ensure_ascii=True, allow_nan=False) + "\n"
    _write_atomic(memo, text.encode("ascii"))
    return d


# ------------------------------------------------------------------ software

def software():
    """{"python", "numpy", "scipy", "sbitool": version strings} and, only if
    already in sys.modules, torch, sbi, sklearn, spikeinterface."""
    import scipy
    import sbitool
    out = {"python": platform.python_version(), "numpy": np.__version__,
           "scipy": scipy.__version__, "sbitool": sbitool.__version__}
    for key, mod in SOFTWARE_IF_IMPORTED:
        m = sys.modules.get(mod)
        if m is not None:
            out[key] = str(getattr(m, "__version__", "unknown"))
    return out


# ------------------------------------------------------------------ write

def write(project, layout, subject, step, arrays, summary, params, inputs, needs, route,
          timing, software=None, files=()):
    """Writes the record of one step; returns the JSON's absolute path.

    subject  "<label>/<name>"; "node:<id>" (layout "posteriors"); None
             (layout "diagnostics")
    arrays   {name: numpy.ndarray} (block 58's rules; no object dtype, none
             above cache.MAX_ARRAY_BYTES) or {} / None (no npz)
    summary  plain JSON object: small values the pages read
    params   {key: plain JSON value}: the step's configuration AS AT ITS START,
             normalised by the engine (FIXED keys not recorded)
    inputs   {name: sha256 hex}: "source", "model", "sim:<label>" or the
             engine's own names; a node's "draws:<12 hex>" (DRAWS_PREFIX) is
             checked by load_folder
    needs    {"<layout>:<step>": sha256 hex of that record's JSON file as it
             was when this step started}
    route    "local" | "hpc"
    timing   {"started_utc", "finished_utc": "YYYY-MM-DDTHH:MM:SSZ",
             "elapsed_s": float >= 0 (s)}
    software None -> software(); else a plain JSON object
    files    further files the step wrote INTO the record folder (absolute
             or relative to it), existing; recorded as relative POSIX paths

    Order (block 58's): the npz to a temporary name, renamed; an older JSON of
    the step removed BEFORE the npz is replaced, the JSON written last (also
    through a temporary name), so a record whose npz is not its own is never
    read. An older npz of the step is removed when this record has none."""
    _check_layout(layout)
    _check_subject(layout, subject)
    _check_step(step)
    arrays = _check_arrays(arrays)
    if type(summary) is not dict:
        _refuse("Summary: not an object", "got %r" % (summary,), key="summary")
    _canon(summary, "summary")
    if type(params) is not dict:
        _refuse("Params: not an object", "got %r" % (params,), key="params")
    _canon(params, "params")
    _check_digest_map(inputs, "inputs")
    _check_digest_map(needs, "needs")
    for n in needs:
        if _parse_need_name(n) is None:
            _refuse("needs: %r is not \"<layout>:<step>\"" % (n,),
                    "a needed step is named by its layout and its step", key="needs")
    if route not in ROUTES:
        _refuse("Route: %r is not one of %s" % (route, ", ".join(ROUTES)),
                "the route a record was computed on", key="route")
    _check_timing(timing)
    sw = globals()["software"]() if software is None else software
    if type(sw) is not dict:
        _refuse("Software: not an object", "got %r" % (sw,), key="software")
    _canon(sw, "software")

    jpath = _file(project, layout, subject, step, ".json", parents=True)
    npath = jpath[:-len(".json")] + ".npz"
    d = os.path.dirname(jpath)
    os.makedirs(d, exist_ok=True)     # the record folder itself (path_for made its parents)
    real_d = os.path.realpath(d)
    rel_files = []
    if isinstance(files, (str, bytes)):
        _refuse("Files: not a list", "got %r" % (files,), key="files")
    for f in files:
        if not isinstance(f, str) or not f:
            _refuse("Files: %r is not a path" % (f,), "a file of the record folder",
                    key="files")
        p = os.path.realpath(f if os.path.isabs(f) else os.path.join(d, f))
        rel = os.path.relpath(p, real_d)
        if rel == os.curdir or rel.startswith(os.pardir + os.sep) or rel == os.pardir \
                or os.path.isabs(rel):
            _refuse("Files: %s is not inside %s" % (f, d),
                    "a record's further files live in its folder", key="files")
        rel = rel.replace(os.sep, "/")
        if rel in (step + ".json", step + ".npz"):
            _refuse("Files: %s is the record's own file" % rel, "list only further files",
                    key="files")
        if not os.path.isfile(p):
            _refuse("Files: %s does not exist" % f, "a listed file must exist", key="files")
        rel_files.append(rel)

    record = {"schema": RECORD_SCHEMA, "layout": layout, "subject": subject, "step": step,
              "params": params, "inputs": inputs, "needs": needs, "route": route,
              "timing": timing, "software": sw, "summary": summary,
              "outputs": {"npz": None, "npz_sha256": None,
                          "arrays": {n: {"shape": [int(x) for x in a.shape],
                                         "dtype": a.dtype.str} for n, a in arrays.items()},
                          "files": sorted(rel_files)}}
    if os.path.lexists(jpath):
        os.remove(jpath)
    if arrays:
        fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=".part", dir=d)
        try:
            with os.fdopen(fd, "wb") as f:
                # no allow_pickle argument (block 58: older numpy would save it as an array)
                np.savez(f, **arrays)
            sha = digest_file(tmp)
            os.replace(tmp, npath)
        except BaseException:
            try:
                os.remove(tmp)
            except FileNotFoundError:
                pass
            raise
        record["outputs"]["npz"] = step + ".npz"
        record["outputs"]["npz_sha256"] = sha
    elif os.path.lexists(npath):
        os.remove(npath)               # the replaced record's npz: it is no longer anyone's
    text = json.dumps(record, sort_keys=True, indent=1, ensure_ascii=True,
                      allow_nan=False) + "\n"
    _write_atomic(jpath, text.encode("ascii"))
    return jpath


# ------------------------------------------------------------------ read

def _relative_ok(rel):
    """A relative POSIX path of single names (no "", ".", ".." part, no "\\")."""
    return (isinstance(rel, str) and rel and "\\" not in rel and "\0" not in rel
            and all(p and p not in (".", "..") for p in rel.split("/")))


def _load_json_record(jpath, layout, step):
    """(record, digest, None) or (None, None, reason). Checks the JSON and the
    npz's sha256; does not load the arrays."""
    try:
        with open(jpath, "rb") as f:
            raw = f.read()
    except FileNotFoundError:
        return None, None, "absent"
    except OSError as exc:
        return None, None, "not readable: %s" % exc
    try:
        rec = json.loads(raw.decode("utf-8"))
    except Exception:
        return None, None, "the JSON cannot be read"
    if type(rec) is not dict or rec.get("schema") != RECORD_SCHEMA:
        return None, None, "not a %s record" % RECORD_SCHEMA
    if set(rec) != set(RECORD_KEYS):
        return None, None, "its keys are not the record's"
    if rec["layout"] != layout or rec["step"] != step:
        return None, None, "its layout or step is not its place's"
    out = rec["outputs"]
    if type(out) is not dict or set(out) != set(OUTPUT_KEYS):
        return None, None, "its outputs are not the record's"
    for k in ("params", "inputs", "needs", "summary", "software"):
        if type(rec[k]) is not dict:
            return None, None, "its %s is not an object" % k
    if type(out["files"]) is not list or not all(_relative_ok(f) for f in out["files"]):
        return None, None, "its files are not relative paths inside its folder"
    if out["npz"] is not None:
        if out["npz"] != step + ".npz" or not isinstance(out["npz_sha256"], str):
            return None, None, "its npz is not named as the record's"
        npath = os.path.join(os.path.dirname(jpath), out["npz"])
        try:
            sha = digest_file(npath)
        except OSError:
            return None, None, "its npz is missing"
        if sha != out["npz_sha256"]:
            return None, None, "its npz is not the one it was written with"
    return rec, hashlib.sha256(raw).hexdigest(), None


def _software_differs(rec):
    now = software()
    was = rec.get("software", {})
    return sorted(k for k in SOFTWARE_ALWAYS if was.get(k) != now.get(k))


def read_record(project, layout, subject, step):
    """The record (as `read`, without "arrays") or None (absent or damaged)."""
    jpath = _file(project, layout, subject, step, ".json")
    rec, dg, why = _load_json_record(jpath, layout, step)
    if rec is None:
        return None
    rec["subject"] = subject          # the subject is the PATH's (a renamed label)
    rec["digest"] = dg
    rec["path"] = jpath
    rec["software_differs"] = _software_differs(rec)
    return rec


def read(project, layout, subject, step):
    """The record with "arrays" ({name: numpy.ndarray}, numpy.load with
    allow_pickle=False), "digest" (sha256 of the JSON file's bytes), "path"
    (the JSON's) and "software_differs" (the names of SOFTWARE_ALWAYS whose
    version differs now: reported, never a cause of staleness, ruling O11);
    None when absent or damaged (a damaged result is a miss)."""
    rec = read_record(project, layout, subject, step)
    if rec is None:
        return None
    arrays = {}
    if rec["outputs"]["npz"] is not None:
        try:
            with np.load(os.path.join(os.path.dirname(rec["path"]), rec["outputs"]["npz"]),
                         allow_pickle=False) as z:
                arrays = {n: z[n] for n in z.files}
        except Exception:   # damaged between the check and the load: a miss
            return None
    rec["arrays"] = arrays
    return rec


def digest(project, layout, subject, step):
    """sha256 hex of the record's JSON file, or None when absent or damaged."""
    rec = read_record(project, layout, subject, step)
    return None if rec is None else rec["digest"]


# ------------------------------------------------------------------ state

def _state(project, layout, subject, step, params_now, inputs_now, needs, upstream, memo,
           visiting):
    node = (layout, subject, step)
    if node in memo:
        return memo[node]
    if node in visiting:
        _refuse("Needs: a cycle through %s" % _need_name(layout, step),
                "a step cannot need itself, directly or through others", key="needs")
    visiting.add(node)
    rec = read_record(project, layout, subject, step)
    if rec is None:
        res = {"state": "not_run", "reasons": []}
        visiting.discard(node)
        memo[node] = res
        return res
    reasons = []
    if params_now is not None:
        for k in sorted(params_now):
            now = _canon(params_now[k], "params_now[%s]" % k)
            if k not in rec["params"]:
                if now == "[]":     # rule (2): asks for nothing, as when the key did not exist
                    continue
                reasons.append("%s: not recorded, now %s" % (k, now))
                continue
            was = _canon(rec["params"][k], "record params[%s]" % k)
            if was != now:
                reasons.append("%s: ran with %s, now %s" % (k, was, now))
    if inputs_now is not None:
        for n in sorted(inputs_now):
            if n not in rec["inputs"]:
                reasons.append("%s: not recorded" % n)
            elif rec["inputs"][n] != inputs_now[n]:
                if n == "source":
                    reasons.append("source: the recording changed")
                elif n == "model":
                    reasons.append("model: the model file changed")
                elif n.startswith(SIM_PREFIX):
                    reasons.append("%s: the simulations changed" % n)
                else:
                    reasons.append("%s: the input changed" % n)
    if needs is None:   # a needed step the engine gave no current values for: its record's
        needs = [p for p in (_parse_need_name(n) for n in sorted(rec["needs"])) if p]
    for nl, ns in needs:
        nsubj = None if nl in MODEL_LAYOUTS else subject
        if nsubj is None and nl not in MODEL_LAYOUTS:
            _refuse("Needs: %s needs a per-recording step" % _need_name(layout, step),
                    "a per-model step can need only per-model steps", key="needs")
        up = upstream.get((nl, ns)) if upstream else None
        if up is None:
            sub = _state(project, nl, nsubj, ns, None, None, None, upstream, memo, visiting)
        else:
            sub = _state(project, nl, nsubj, ns, up.get("params_now"), up.get("inputs_now"),
                         up.get("needs"), upstream, memo, visiting)
        name = _need_name(nl, ns)
        if sub["state"] == "not_run":
            reasons.append("%s has not run" % name)
        elif sub["state"] == "stale":
            reasons.append("%s is stale" % name)
        else:
            dg = digest(project, nl, nsubj, ns)
            if name not in rec["needs"]:
                reasons.append("%s: not recorded as needed" % name)
            elif rec["needs"][name] != dg:
                reasons.append("%s ran again after it" % name)
    visiting.discard(node)
    res = {"state": "stale" if reasons else "done", "reasons": reasons}
    memo[node] = res
    return res


def _check_needs_list(needs, where):
    if not isinstance(needs, (list, tuple)):
        _refuse("%s: not a list" % where, "expected [(layout, step), ...], got %r" % (needs,),
                key=where)
    out = []
    for item in needs:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            _refuse("%s: %r is not (layout, step)" % (where, item),
                    "a needed step is named by its layout and its step", key=where)
        _check_layout(item[0])
        _check_step(item[1])
        out.append((item[0], item[1]))
    return out


def state(project, layout, subject, step, params_now, inputs_now, needs, upstream=None):
    """{"state": "not_run"|"done"|"stale", "reasons": [str]} of one step.

    params_now  {key: normalised current value} for the keys the step depends
                on (plain JSON values)
    inputs_now  {name: sha256 hex} as the engine computes them now
    needs       [(layout, step), ...] the steps it needs (the same subject;
                a diagnostics step is the model's, subject None)
    upstream    (addition, see the module's rule (4)) None or {(layout,
                step): {"params_now", "inputs_now", "needs"}} giving the
                current values of the needed steps, at any depth, so that a
                needed step's own parameters and inputs are checked; a needed
                step absent from it is judged by rules (1) and (4) only, on
                the needs its record lists.

    The rule is the module docstring's (1)-(4); one reason per cause, e.g.
    "dynamics.rates.bin_s: ran with 0.02, now 0.05", "source: the recording
    changed", "processing:det ran again after it"."""
    _check_layout(layout)
    _check_subject(layout, subject)
    _check_step(step)
    if type(params_now) is not dict:
        _refuse("params_now: not an object", "got %r" % (params_now,), key="params_now")
    _check_digest_map(inputs_now, "inputs_now")
    needs = _check_needs_list(needs, "needs")
    up = {}
    if upstream is not None:
        if type(upstream) is not dict:
            _refuse("upstream: not an object", "got %r" % (upstream,), key="upstream")
        for k, v in upstream.items():
            ks = _check_needs_list([k], "upstream")[0]
            if type(v) is not dict or not set(v) <= {"params_now", "inputs_now", "needs"}:
                _refuse("upstream: %r is not {params_now, inputs_now, needs}" % (k,),
                        "got %r" % (v,), key="upstream")
            e = {"params_now": v.get("params_now"), "inputs_now": v.get("inputs_now"),
                 "needs": None}
            if e["params_now"] is not None and type(e["params_now"]) is not dict:
                _refuse("upstream: params_now of %r is not an object" % (k,), "got %r"
                        % (e["params_now"],), key="upstream")
            if e["inputs_now"] is not None:
                _check_digest_map(e["inputs_now"], "upstream inputs_now")
            if v.get("needs") is not None:
                e["needs"] = _check_needs_list(v["needs"], "upstream needs")
            up[ks] = e
    return _state(project, layout, subject, step, params_now, inputs_now, needs, up, {}, set())


# ------------------------------------------------------------------ listing

def entries(project, layout=None):
    """Every record found in the project (of one layout), sorted by place:
    [{"layout", "subject", "step", "path", "valid": bool, "damaged": bool,
    "reason": None | why it is damaged}]."""
    if layout is not None:
        _check_layout(layout)
    out = []
    for lay, subj, st, p in _iter_record_files(project.path_for("analysis"),
                                               project.path_for("results"), layout):
        rec, dg, why = _load_json_record(p, lay, st)
        out.append({"layout": lay, "subject": subj, "step": st, "path": p,
                    "valid": rec is not None, "damaged": rec is None, "reason": why})
    return out


# ------------------------------------------------------------------ load a folder

def _copy_atomic(src, final):
    with open(src, "rb") as f:
        data = f.read()
    _write_atomic(final, data)


def load_folder(project, path, only=None):
    """Loads records computed elsewhere (a job's --out folder copied back by
    the user, block 91) into the project.

    `path`: a folder laid out as `record_dir` lays records out relative to a
    project (analysis/..., results/...). Every *.json at a record's place
    whose JSON has the record schema is checked: readable, its npz present
    with its sha256, its further files present; its subject's label a
    recordings source of this project and the recording named there listed;
    inputs["source"] equal to `digest_source` of the project's recording of
    that subject; inputs["model"], when present, equal to the digest of the
    project's current model file. A NODE's record has no recording of its own:
    inputs["model"] must be there and equal the project's, and every input
    "draws:<12 hex>" must equal the npz sha256 of the posteriors record
    "draws" of a recording of the project whose `digest_source` starts with
    those 12 digits (as the project stands once the folder's recording
    records, loaded first, are in it); else the line is "computed on other
    windows". Accepted records are COPIED (npz, further
    files, then the JSON, each atomically; an older JSON there removed first)
    to their place in the project; `path` is not changed.

    `only` (block 91): None, every record of the folder; else a set of paths of
    record JSON files relative to `path`, with "/" between the names: the other
    records are not looked at, neither loaded nor refused. A job's folder also
    holds the records that were sent along with it, which would otherwise
    replace newer ones made here meanwhile.

    Returns {"loaded": [{"layout", "subject", "step", "replaced": bool}],
    "refused": [{"path", "name", "line", "what"}]}.

    Uses the project's `path_for`, `recordings()` and `describe(list_sources=
    False)` (block 80)."""
    if not isinstance(path, str) or not path or not os.path.isdir(path):
        _refuse("Folder: %r is not a folder" % (path,), "load results from a folder",
                key="path", name="Load results")
    root = os.path.abspath(path)
    if only is not None:
        only = frozenset(only)
    desc = project.describe(list_sources=False)
    labels = [s["label"] for s in desc["sources"]["recordings"]]
    model_path = desc["model"]["path"]
    model_digest = [None]          # computed once, when first needed
    recs = {}                      # subject -> recording path (the project's listing)
    for e in project.recordings():
        recs[e["subject"]] = e["path"]
    src_digests = {}
    draws_sha = {}                 # subject -> npz sha256 of its draws record, filled once
    loaded, refused = [], []
    title = "Load results"

    def refuse(p, line, what):
        refused.append({"path": p, "name": title, "line": line, "what": what})

    def source_digest(subject):
        if subject not in src_digests:
            src_digests[subject] = digest_source(project, recs[subject])
        return src_digests[subject]

    def other_windows(inputs):
        """The first "draws:" input no recording's draws record answers for, or None."""
        names = sorted(n for n in inputs if n.startswith(DRAWS_PREFIX))
        if names and not draws_sha:
            for s in recs:
                r = read_record(project, DRAWS_RECORD[0], s, DRAWS_RECORD[1])
                draws_sha[s] = None if r is None else r["outputs"]["npz_sha256"]
        for n in names:
            m = _DRAWS_INPUT_RE.fullmatch(n)
            # the npz compared first: only a recording that can answer is hashed
            if m is None or inputs[n] is None or not any(
                    sha == inputs[n] and source_digest(s).startswith(m.group(1))
                    for s, sha in draws_sha.items()):
                return n
        return None

    # every *.json at a record's place; a JSON elsewhere in the folder is not a record's
    for lay, subj, st, p in _iter_record_files(os.path.join(root, "analysis"),
                                               os.path.join(root, "results")):
        if only is not None and os.path.relpath(p, root).replace(os.sep, "/") not in only:
            continue
        try:
            with open(p, "rb") as f:
                head = json.loads(f.read().decode("utf-8"))
        except Exception:
            refuse(p, "not a readable record", "its JSON cannot be read")
            continue
        if type(head) is not dict or head.get("schema") != RECORD_SCHEMA:
            continue                    # another JSON: not a record, not looked at
        rec, dg, why = _load_json_record(p, lay, st)
        if rec is None:
            refuse(p, "a damaged record", why)
            continue
        d = os.path.dirname(p)
        missing = [f for f in rec["outputs"]["files"]
                   if not isinstance(f, str) or not os.path.isfile(os.path.join(d, f))]
        if missing:
            refuse(p, "a damaged record", "its files %s are missing" % missing)
            continue
        is_node = _node_id(lay, subj) is not None
        if subj is not None and not is_node:
            label, name = subj.split("/")
            if label not in labels:
                refuse(p, "an unknown label",
                       "%r is not a recordings source of this project" % label)
                continue
            if subj not in recs:
                refuse(p, "an unknown recording",
                       "the source %r lists no recording %r" % (label, name))
                continue
            got = rec["inputs"].get("source")
            if got is None:
                refuse(p, "no source digest", "the record does not name its recording's digest")
                continue
            if got != source_digest(subj):
                refuse(p, "computed on another recording",
                       "its source digest %s is not the project's %s"
                       % (got[:SHORT_HEX], src_digests[subj][:SHORT_HEX]))
                continue
        if is_node and "model" not in rec["inputs"]:
            refuse(p, "no model digest", "the record does not name its model's digest")
            continue
        if "model" in rec["inputs"]:
            if model_digest[0] is None:
                if model_path is None or not os.path.isfile(model_path):
                    refuse(p, "computed with another model",
                           "the project has no model file to compare with")
                    continue
                model_digest[0] = digest_file(model_path)
            if rec["inputs"]["model"] != model_digest[0]:
                refuse(p, "computed with another model",
                       "its model digest %s is not the project's %s"
                       % (rec["inputs"]["model"][:SHORT_HEX], model_digest[0][:SHORT_HEX]))
                continue
        bad = other_windows(rec["inputs"]) if is_node else None
        if bad is not None:
            refuse(p, "computed on other windows",
                   "its input %s is not the posterior draws of a recording of this project" % bad)
            continue
        # accepted: copy npz and further files, then the JSON
        jdst = _file(project, lay, subj, st, ".json", parents=True)
        ddst = os.path.dirname(jdst)
        os.makedirs(ddst, exist_ok=True)
        if os.path.exists(jdst) and os.path.samefile(jdst, p):
            loaded.append({"layout": lay, "subject": subj, "step": st, "replaced": True})
            continue
        replaced = os.path.lexists(jdst)
        if replaced:
            os.remove(jdst)
        if rec["outputs"]["npz"] is not None:
            _copy_atomic(os.path.join(d, rec["outputs"]["npz"]),
                         os.path.join(ddst, rec["outputs"]["npz"]))
        elif os.path.lexists(jdst[:-len(".json")] + ".npz"):
            os.remove(jdst[:-len(".json")] + ".npz")
        folder, parts = _dir_parts(lay, subj)
        for rel in rec["outputs"]["files"]:
            fdst = project.path_for(folder, *(parts + tuple(rel.split("/"))), parents=True)
            _copy_atomic(os.path.join(d, rel), fdst)
        _copy_atomic(p, jdst)
        loaded.append({"layout": lay, "subject": subj, "step": st, "replaced": replaced})
    return {"loaded": loaded, "refused": refused}
