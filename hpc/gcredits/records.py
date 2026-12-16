"""records.py -- Block H2 of specs/GCREDITS_TIMINGS.md: what davinci's
pipelines already record about time and memory -- the search trials' jobs,
the best fits' members (G3, CPU and GPU), the bank builds (G6), the
recordings evaluations (G7), the re-detections (G5) and the LindDUPCoarse
real extraction (G8). D-294 (1).

Read-only: every source is opened for reading; the scheduler is queried
only through gc_common.qstat_fields when the caller passes qstat records.
A value no source holds is None with a `why`; nothing is estimated (sec. 2).

Pure ASCII, LF only; stdlib + numpy only; Python 3.8 syntax.
"""

import glob
import json
import os
import re

import gc_common as GC


def stage_jobs(state, stage):
    """The stage's jobs from state.json (`stages[stage]["jobs"]`), each
    normalised to {"id", "role", "submitted_utc", "finished", "exit_status",
    "walltime_s", "host", "ncpus", "ngpus", "mem_gib", "log"} (ncpus, ngpus,
    mem_gib from the job's qsub `cmd` by gc_common.parse_select). [] when the
    state or the stage is absent."""
    raise NotImplementedError


def trial_status(state, stage):
    """{trial id: status} from `stages[stage]["sub"]["trials"]`; {} when
    absent."""
    raise NotImplementedError


def trial_walltimes(state, stage):
    """{trial id: {"wall_s", "n_jobs", "hosts", "why"}}: the sum of the
    trial's finished jobs' walltime_s (sec. 4 H2); wall_s None when a
    finished job lacks it."""
    raise NotImplementedError


def members_report(best_fit_root, state, stage, device, cfg=None, qstat=None):
    """G3 from a best fit (sec. 4 H2): one dict per member folder
    `member_seed<k>` under best_fit_root. device: "cpu" or "cuda" (the best
    fit's). qstat: {job id: fields} from gc_common.qstat_fields, or None."""
    raise NotImplementedError


def bank_report(task_logs_dir, bank_root, state, stage, cfg=None, qstat=None):
    """G6 from one bank build (sec. 4 H2)."""
    raise NotImplementedError


def eval_report(eval_root, cfg=None, qstat=None):
    """G7 from one recordings evaluation (sec. 4 H2)."""
    raise NotImplementedError


def redetect_report(out_root, cfg=None):
    """G5 from one re-detection run's records (sec. 4 H2)."""
    raise NotImplementedError


def extract_report(state, stage, out_root, cfg=None, qstat=None):
    """G8 from the LindDUPCoarse real extraction (sec. 4 H2)."""
    raise NotImplementedError


def rows_records(reports):
    """Rows of the reply table (gc_common.row) for G3 (existing members), G5
    (existing re-detections), G6, G7 and G8 (LindDUPCoarse), in that order.
    reports: {"members": {project: [...]}, "bank": {project: {...}},
    "eval": {project: {...}}, "redetect": {project: {...}}, "extract":
    {project: {...}}}; a project absent or None gives "not recorded" rows."""
    raise NotImplementedError
