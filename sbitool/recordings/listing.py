"""Block 58: the recordings a folder holds (specs/SPEC.md block 58; D-206).

CONTRACT (wave G): the name and signature below are fixed; the body is the
implementer's.

Pure ASCII, LF only.
"""


class ListingError(ValueError):
    """A folder, adapter or pattern that cannot be listed."""


def list_recordings(folder, adapter, pattern=None, **options):
    """[{"name", "path", "adapter", "size_bytes", "mtime_ns", "options"}],
    sorted by name (block 58)."""
    raise NotImplementedError
