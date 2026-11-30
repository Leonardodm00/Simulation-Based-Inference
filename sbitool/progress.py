"""Block 71: the progress record (specs/SPEC.md block 71; sec. 2.8,
"Progress while something runs", D-192).

CONTRACT (wave V1): the names and signatures below are fixed; the bodies are
the implementer's.

Pure ASCII, LF only.
"""

import time

RECORD_KEYS = ("operation", "stage", "stage_index", "n_stages", "done", "total",
               "total_is_bound", "elapsed_s", "remaining_s", "detail")
MIN_UNITS = 2


class ProgressError(ValueError):
    """A misuse of a Reporter."""


class Reporter:
    """One operation's progress, as the record of sec. 2.8 (block 71)."""

    def __init__(self, operation, stages, callback=None, min_interval_s=0.2,
                 clock=time.monotonic):
        raise NotImplementedError

    def start(self, stage, total=None, total_is_bound=False):
        raise NotImplementedError

    def update(self, done=None, advance=None, detail=None):
        raise NotImplementedError

    def finish(self):
        raise NotImplementedError

    def record(self):
        raise NotImplementedError


def null():
    """An object with a Reporter's methods that does nothing."""
    raise NotImplementedError
