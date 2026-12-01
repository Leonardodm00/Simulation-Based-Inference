"""Block 58: the recordings a folder holds (specs/SPEC.md block 58; D-206).

CONTRACT (wave G): the name and signature below are fixed; the body is the
implementer's.

Data are given as folders (D-206): the tool names a folder and lists what it
finds there; nothing is read beyond `os.stat` and the adapter's own discovery.

- adapter "ptrain": a recording is, as `recordings.ptrain.read` defines it, a
  folder of per-electrode files whose names match `ptrain_name_pattern` (the
  extractor's `load_ptrain_folder` discovers them by matching each name of
  `os.listdir(folder)` with the compiled pattern). An entry is each immediate
  sub-folder of `folder` holding at least one such name. The pattern is
  compiled by the extractor's own `compile_name_pattern` (None = its default),
  so that its rule is not re-implemented here.
- adapter "spikeinterface": the paths of `folder` matching the glob `pattern`
  (required: the format is never guessed), a file or a folder (a SpikeInterface
  recording may be saved as a folder); `options` must hold `reader`.

The store's folder is never listed (block 75, F2): a path whose base name is
`sbitool.cache.STORE_DIR` ("sbitool_cache", where `cache.default_root` puts a
recording's saved results) is left out, for both adapters.

`size_bytes`, `mtime_ns`: of a file, its own; of a folder, the sum of the sizes
and the largest mtime over the regular files under it (recursively), as
`_stat_source` computes them; the cache (block 58, `sbitool.cache`) identifies a
recording by the same function, so that the listing and the store agree.

Pure ASCII, LF only.
"""

import glob
import os

from sbitool.recordings import ADAPTERS


class ListingError(ValueError):
    """A folder, adapter or pattern that cannot be listed."""


def _stat_source(path):
    """(size_bytes, mtime_ns) of a recording at `path`: a file's own; for a
    folder, the sum of the sizes and the largest mtime_ns over the regular
    files under it, recursively (0, 0 for a folder without files). Only
    `os.stat` is used; symbolic links are followed. OSError when `path` does
    not exist."""
    st = os.stat(path)
    if not os.path.isdir(path):
        return int(st.st_size), int(st.st_mtime_ns)
    size, mtime = 0, 0
    for dirpath, dirnames, filenames in os.walk(path):
        dirnames.sort()
        for fn in sorted(filenames):
            p = os.path.join(dirpath, fn)
            if not os.path.isfile(p):
                continue
            s = os.stat(p)
            size += int(s.st_size)
            mtime = max(mtime, int(s.st_mtime_ns))
    return size, mtime


def _name(path):
    """A recording's name: for a file its stem (the base name without the last
    suffix), for a folder its whole base name (the name ptrain.read gives it;
    SPEC block 58, corrected 2026-11-30)."""
    base = os.path.basename(os.path.normpath(path))
    if os.path.isdir(path):
        return base
    return os.path.splitext(base)[0]


def _ptrain_paths(folder, options):
    """The sub-folders of `folder` that recordings.ptrain would read: each holds
    at least one name matching the adapter's ptrain_name_pattern."""
    from sbitool.recordings import ptrain
    cse = ptrain._extractor()
    try:
        rx = cse.compile_name_pattern(options.get("ptrain_name_pattern"))
    except ValueError as exc:
        raise ListingError("ptrain: the name pattern is refused by the extractor: %s" % exc)
    out = []
    for sub in sorted(os.listdir(folder)):
        d = os.path.join(folder, sub)
        if not os.path.isdir(d):
            continue
        # the extractor's discovery (load_ptrain_folder): a name of os.listdir
        # matched by the compiled pattern.
        if any(rx.match(name) is not None for name in os.listdir(d)):
            out.append(d)
    return out


def _si_paths(folder, pattern, options):
    if pattern is None:
        raise ListingError("spikeinterface: a glob `pattern` is required (the format of the "
                           "files is never guessed)")
    if not isinstance(pattern, str) or not pattern:
        raise ListingError("spikeinterface: `pattern` must be a non-empty glob string, got %r"
                           % (pattern,))
    if not options.get("reader"):
        raise ListingError("spikeinterface: the option `reader` is required (the name of the "
                           "SpikeInterface extractor; the format is never guessed)")
    return sorted(glob.glob(os.path.join(glob.escape(folder), pattern)))


def list_recordings(folder, adapter, pattern=None, **options):
    """[{"name", "path", "adapter", "size_bytes", "mtime_ns", "options"}],
    sorted by name (block 58).

    `path` is absolute; `options` is a copy of the keyword options, so that
    `recordings.read(e["path"], e["adapter"], **e["options"])` opens entry e.
    `name` is, for a file, its stem; for a folder, its whole base name (so a
    ptrain folder "well.1" is named "well.1", as `recordings.read` names it).
    ListingError (a ValueError) for an unknown adapter, a folder that does not
    exist, a missing `pattern` or `reader` (spikeinterface), a `pattern` given
    to "ptrain" (its files are named by the option `ptrain_name_pattern`), a
    name pattern the extractor refuses, and two entries of one name. A path
    whose base name is cache.STORE_DIR (the store's folder) is never listed."""
    if adapter not in ADAPTERS:
        raise ListingError("unknown recording adapter %r; the adapters are %s"
                           % (adapter, ", ".join(ADAPTERS)))
    if not isinstance(folder, str) or not os.path.isdir(folder):
        raise ListingError("the recordings' folder %r does not exist" % (folder,))
    folder = os.path.abspath(folder)
    if adapter == "ptrain":
        if pattern is not None:
            raise ListingError("ptrain: `pattern` is not used; the files are named by the "
                               "option ptrain_name_pattern")
        paths = _ptrain_paths(folder, options)
    else:
        paths = _si_paths(folder, pattern, options)
    from sbitool.cache import STORE_DIR     # here: sbitool.cache imports this module
    paths = [p for p in paths if os.path.basename(os.path.normpath(p)) != STORE_DIR]
    entries, seen = [], {}
    for p in paths:
        p = os.path.abspath(p)
        name = _name(p)
        if name in seen:
            raise ListingError("two recordings of one name %r: %s and %s"
                               % (name, seen[name], p))
        seen[name] = p
        size, mtime = _stat_source(p)
        entries.append({"name": name, "path": p, "adapter": adapter, "size_bytes": size,
                        "mtime_ns": mtime, "options": dict(options)})
    entries.sort(key=lambda e: e["name"])
    return entries
