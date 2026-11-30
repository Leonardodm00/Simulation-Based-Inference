"""Block 58: saved results of a recording (specs/SPEC.md block 58; D-207).

CONTRACT (wave G): the names and signatures below are fixed; the bodies are
the implementer's.

Pure ASCII, LF only.
"""

MAX_ARRAY_BYTES = 2 ** 30


class CacheError(ValueError):
    """Arguments the store refuses (a kind, parameters or an array)."""


def default_root(recordings_folder, recording_name):
    """<recordings_folder>/sbitool_cache/<recording_name>."""
    raise NotImplementedError


def key(kind, params):
    """sha256 hex of the canonical JSON of {"kind": kind, "params": params}."""
    raise NotImplementedError


class Cache:
    """The saved results of one recording, in one folder (block 58)."""

    def __init__(self, root):
        raise NotImplementedError

    def save(self, kind, params, source, arrays, meta=None):
        """Writes the arrays and their manifest; returns the npz's path."""
        raise NotImplementedError

    def load(self, kind, params, source):
        """{name: array} when a matching manifest exists, else None."""
        raise NotImplementedError

    def entries(self):
        """The manifests of the folder, each with "valid"."""
        raise NotImplementedError

    def clear(self, kind=None):
        """Removes the results (of one kind); returns how many."""
        raise NotImplementedError
