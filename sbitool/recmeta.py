"""Block 69: what a recording object records about itself (specs/SPEC.md
block 69; D-218).

CONTRACT (wave V1): the names and signatures below are fixed; the bodies are
the implementer's.

Pure ASCII, LF only.
"""

MAX_ITEMS = 4096


class RecMetaError(ValueError):
    """An object that is neither a SpikeInterface recording nor a Recording."""


def metadata(obj):
    raise NotImplementedError


def chain(recording):
    raise NotImplementedError


def is_filtered(recording):
    raise NotImplementedError
