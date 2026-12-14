"""Block 58: saved results of a recording (specs/SPEC.md block 58; D-207).

CONTRACT (wave G): the names and signatures below are fixed; the bodies are
the implementer's.

A result is two files in the store's folder `root`: `<kind>-<key[:16]>.npz`
(the arrays, `numpy.savez`, no pickled object) and beside it `<same stem>.json`,
its manifest. A result is read back only when its manifest's key, package
version and source size and mtime all equal the present ones exactly (D-226);
anything else, including a damaged file, is a miss. A recording is identified
by its path's size and modification time (of a folder: the sum of the sizes and
the largest mtime over its files, as the listing computes them), not by a hash
of its content (a recording can be gigabytes).

Never saved: raw voltage. That is the caller's rule; the store refuses any
array above MAX_ARRAY_BYTES.

Pure ASCII, LF only.
"""

import datetime
import glob
import json
import os
import re
import tempfile
import hashlib

import numpy as np

from sbitool.recordings.listing import _stat_source

MAX_ARRAY_BYTES = 2 ** 30
# the store's folder in a recordings folder (default_root); the listing never
# lists a path of this base name (block 75, F2)
STORE_DIR = "sbitool_cache"

_KIND_RE = re.compile(r"[a-z0-9_]+")
_RESULT_RE = re.compile(r"([a-z0-9_]+)-([0-9a-f]{16})\.(npz|json)")
_RESERVED = ("file", "allow_pickle")    # the keyword arguments of numpy.savez


class CacheError(ValueError):
    """Arguments the store refuses (a kind, parameters or an array)."""


def default_root(recordings_folder, recording_name, project=None, label=None):
    """The store's folder of one recording.

    Without `project`: <recordings_folder>/STORE_DIR/<recording_name>,
    STORE_DIR = "sbitool_cache" (the command lines without a project; plan F
    risk 5). With `project` (any object with block 80's
    `path_for(folder, *parts, parents=False)`) and `label` (the recordings
    source's label in that project): `project.path_for("processed", label,
    recording_name)`, i.e. <project>/processed/<label>/<recording_name>
    (block 82; D-242 (4)); `recordings_folder` is then not used. CacheError
    for a project without a label, or a label without a project."""
    if project is None:
        if label is not None:
            raise CacheError("label %r given without a project" % (label,))
        return os.path.join(recordings_folder, STORE_DIR, recording_name)
    if not isinstance(label, str) or not label:
        raise CacheError("a project's store needs the recordings source's label, got %r"
                         % (label,))
    return project.path_for("processed", label, recording_name)


def _check_kind(kind):
    if not isinstance(kind, str) or _KIND_RE.fullmatch(kind) is None:
        raise CacheError("kind must be a non-empty string of [a-z0-9_], got %r" % (kind,))


def _check_json(value, where):
    """CacheError unless `value` is built of dict (str keys), list, str, int,
    float, bool and None only (a tuple, a numpy scalar or another type is
    refused rather than converted)."""
    if value is None or isinstance(value, (str, bool, int, float)):
        if type(value) not in (type(None), str, bool, int, float):
            raise CacheError("%s: %r is of type %s, not a plain JSON type"
                             % (where, value, type(value).__name__))
        return
    if isinstance(value, list) and type(value) is list:
        for i, v in enumerate(value):
            _check_json(v, "%s[%d]" % (where, i))
        return
    if isinstance(value, dict) and type(value) is dict:
        for k, v in value.items():
            if not isinstance(k, str):
                raise CacheError("%s: the key %r is not a string" % (where, k))
            _check_json(v, "%s[%r]" % (where, k))
        return
    raise CacheError("%s: %r of type %s is not JSON-serialisable (dict, list, str, int, "
                     "float, bool, None)" % (where, value, type(value).__name__))


def canonical_json(obj, where):
    """The canonical JSON text of `obj` (the form `key` hashes):
    `json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)`.
    CacheError, naming `where`, unless `obj` is plain JSON (dict with str keys,
    list, str, int, float, bool, None; no NaN or infinity). Public name of the
    form, used by block 82 (sbitool.results)."""
    _check_json(obj, where)
    try:
        return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except ValueError as exc:   # NaN or infinity
        raise CacheError("%s is not JSON-serialisable: %s" % (where, exc))


_canonical = canonical_json     # the name block 58 used inside this module


def key(kind, params):
    """sha256 hex of the canonical JSON of {"kind": kind, "params": params}.

    Canonical: `json.dumps(..., sort_keys=True, separators=(",", ":"),
    allow_nan=False)`, UTF-8. Dict keys in another order give one key. The
    JSON text, not the value, is hashed: the parameters 1 and 1.0 have
    different JSON ("1" and "1.0") and so different keys; True and 1 too.
    CacheError for a bad kind, parameters that are not plain JSON types (dict
    with string keys, list, str, int, float, bool, None) or a NaN / infinity."""
    _check_kind(kind)
    text = _canonical({"kind": kind, "params": params}, "params")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _version():
    import sbitool
    return sbitool.__version__


def _remove(path):
    try:
        os.remove(path)
        return True
    except FileNotFoundError:
        return False


class Cache:
    """The saved results of one recording, in one folder (block 58)."""

    def __init__(self, root):
        if not isinstance(root, str) or not root:
            raise CacheError("root must be a folder's path, got %r" % (root,))
        self.root = os.path.abspath(root)

    def _stem(self, kind, k):
        return os.path.join(self.root, "%s-%s" % (kind, k[:16]))

    def _write_atomic(self, final, write):
        """write(file object) into a temporary file of root, then rename."""
        fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=".part", dir=self.root)
        try:
            with os.fdopen(fd, "wb") as f:
                write(f)
            os.replace(tmp, final)
        except BaseException:
            _remove(tmp)
            raise

    def save(self, kind, params, source, arrays, meta=None):
        """Writes the arrays and their manifest; returns the npz's path.

        `source`: the path of the recording's file or folder (stat as in the
        listing); `arrays`: {name: numpy.ndarray}, names non-empty strings
        other than "file" and "allow_pickle" (numpy.savez's own arguments), no
        object dtype, none above MAX_ARRAY_BYTES; `meta`: None or plain JSON.
        The npz is written first under a temporary name and renamed, then the
        manifest; an older manifest of the same stem is removed before, so that
        a result without its manifest is never read. CacheError otherwise."""
        k = key(kind, params)
        if not isinstance(arrays, dict) or not arrays:
            raise CacheError("arrays must be a non-empty dict {name: numpy.ndarray}")
        for name, a in arrays.items():
            if not isinstance(name, str) or not name or name in _RESERVED:
                raise CacheError("array name %r refused (a non-empty string other than %s)"
                                 % (name, ", ".join(_RESERVED)))
            if not isinstance(a, np.ndarray):
                raise CacheError("arrays[%r] is a %s, not a numpy.ndarray"
                                 % (name, type(a).__name__))
            if a.dtype.hasobject:
                raise CacheError("arrays[%r] has dtype %s holding objects: never pickled"
                                 % (name, a.dtype))
            if a.nbytes > MAX_ARRAY_BYTES:
                raise CacheError("arrays[%r] has %d bytes, above MAX_ARRAY_BYTES = %d (raw "
                                 "voltage is never saved)" % (name, a.nbytes, MAX_ARRAY_BYTES))
        if meta is not None:
            _canonical(meta, "meta")
        try:
            size, mtime = _stat_source(source)
        except (OSError, TypeError) as exc:
            raise CacheError("the source %r cannot be stat'ed: %s" % (source, exc))
        manifest = {"kind": kind, "params": params, "key": k,
                    "source": {"path": os.path.abspath(source), "size_bytes": size,
                               "mtime_ns": mtime},
                    "sbitool_version": _version(),
                    "created_utc": datetime.datetime.now(datetime.timezone.utc)
                    .strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "meta": meta}
        text = json.dumps(manifest, sort_keys=True, indent=1, allow_nan=False) + "\n"
        os.makedirs(self.root, exist_ok=True)
        stem = self._stem(kind, k)
        _remove(stem + ".json")
        # No allow_pickle argument: numpy.savez gained it only in recent versions and an
        # older one would save it as an array; object arrays are refused above instead.
        self._write_atomic(stem + ".npz", lambda f: np.savez(f, **arrays))
        self._write_atomic(stem + ".json", lambda f: f.write(text.encode("ascii")))
        return stem + ".npz"

    def load(self, kind, params, source):
        """{name: array} when a matching manifest exists, else None.

        Matching: the manifest's `key`, `sbitool_version` and source
        `size_bytes` and `mtime_ns` all equal the present ones exactly. No
        manifest, a manifest or an npz that cannot be read, a source that
        cannot be stat'ed: None (a miss, never an error). CacheError only for
        a bad kind or parameters (as `key`)."""
        k = key(kind, params)
        stem = self._stem(kind, k)
        try:
            with open(stem + ".json", "rb") as f:
                man = json.loads(f.read().decode("utf-8"))
            src = man["source"]
            if not (man["key"] == k and man["sbitool_version"] == _version()):
                return None
            size, mtime = _stat_source(source)
            if not (type(src["size_bytes"]) is int and type(src["mtime_ns"]) is int
                    and src["size_bytes"] == size and src["mtime_ns"] == mtime):
                return None
            with np.load(stem + ".npz", allow_pickle=False) as z:
                return {name: z[name] for name in z.files}
        except Exception:   # a damaged or missing result is a miss (SPEC block 58)
            return None

    def entries(self):
        """The manifests of the folder, each with "valid" (its npz exists) and
        "manifest" (the manifest's path), sorted by file name. A manifest that
        cannot be read is listed as {"manifest": path, "valid": False}."""
        out = []
        if not os.path.isdir(self.root):
            return out
        for p in sorted(glob.glob(os.path.join(glob.escape(self.root), "*.json"))):
            if _RESULT_RE.fullmatch(os.path.basename(p)) is None:
                continue
            try:
                with open(p, "rb") as f:
                    man = json.loads(f.read().decode("utf-8"))
                if not isinstance(man, dict):
                    raise ValueError("not an object")
            except Exception:   # an unreadable manifest is listed, not raised
                out.append({"manifest": p, "valid": False})
                continue
            man = dict(man)
            man["manifest"] = p
            man["valid"] = os.path.isfile(p[:-len(".json")] + ".npz")
            out.append(man)
        return out

    def clear(self, kind=None):
        """Removes the results (of one kind); returns how many: the number of
        stems `<kind>-<16 hex>` of which a manifest or an npz was removed
        (the manifest first)."""
        if kind is not None:
            _check_kind(kind)
        if not os.path.isdir(self.root):
            return 0
        stems = set()
        for name in os.listdir(self.root):
            m = _RESULT_RE.fullmatch(name)
            if m is None or (kind is not None and m.group(1) != kind):
                continue
            stems.add(name[:-len(m.group(3)) - 1])
        n = 0
        for s in sorted(stems):
            p = os.path.join(self.root, s)
            a = _remove(p + ".json")
            b = _remove(p + ".npz")
            n += int(a or b)
        return n
