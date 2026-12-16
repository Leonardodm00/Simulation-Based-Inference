"""runs_summary.py -- part of Block K of specs/GCREDITS_TIMINGS.md: what the
new runs measured (G2, G3, G4's host memory, G5, G8 high-density), read
from their folders under $GC_ROOT/runs/ (run.json, the timing and measure
JSONs, the GPU log, the run log, the runner record) and, when given, from
PBS's records.

Pure ASCII, LF only; stdlib + numpy only; Python 3.8 syntax.
"""

import gc_common as GC


def summarise(gc_root, cfg=None, qstat=None):
    """[one dict per run folder with a run.json], sec. 4 K (Runs summary).
    qstat: {job id: fields} or None."""
    raise NotImplementedError


def rows_runs(summary):
    """Rows of the reply table (gc_common.row) for G2, G3 (the new member),
    G4 (host memory streamed and in memory), G5 (new), G8 (high-density),
    and the seed repeats' wall times, in that order."""
    raise NotImplementedError
